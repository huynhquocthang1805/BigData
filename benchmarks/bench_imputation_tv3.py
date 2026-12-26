"""So sánh các imputer TV3 trên các mask dùng chung từ giao thức TV3.1.

    python -m benchmarks.bench_imputation_tv3 --out models/results_imputation.csv            # 10 trạm, pandas
    python -m benchmarks.bench_imputation_tv3 --stations all --master spark://spark-master:7077 \
        --out models/results_imputation_235.csv                                               # 235 trạm, Spark

Với ``--stations all`` (hoặc ``--engine spark``) mỗi trạm chạy trên một executor qua ``wq.spark_ml``; mask dùng
seed riêng cho từng trạm nên số liệu khác chút so với bản pandas 10 trạm (mask chung cho cả bảng).
"""
from __future__ import annotations

import argparse
from functools import partial
from pathlib import Path
from time import perf_counter

import pandas as pd

from wq.contracts import CORE_VARIABLES, SPLITS, UNITS
from wq.evaluation import apply_mask, make_mask, score_imputation
from wq.io import read_silver
from wq.models.baselines import LOCFImputer
from wq.models.adversarial import AdversarialImputer, METHODS
from wq.models.imputers_tv3 import IterativeImputer, KalmanImputer, KNNImputer, LinearInterpolationImputer


def run_benchmark(train: pd.DataFrame, truth: pd.DataFrame, seeds: list[int], factories=None) -> pd.DataFrame:
    if train.empty or truth.empty or train["ts"].max() >= truth["ts"].min():
        raise ValueError("Cần dữ liệu train và đánh giá ở hai khoảng thời gian tách biệt.")

    models = [factory() for factory in (factories or FACTORIES).values()]
    fit_times = {}
    for model in models:
        started = perf_counter()
        model.fit(train)
        fit_times[model.name] = perf_counter() - started

    results = []
    for seed in seeds:
        for kind in ("random", "block"):
            for rate in (0.05, 0.10, 0.20, 0.30):
                mask = make_mask(truth, rate, kind, seed=seed)
                masked = apply_mask(truth, mask)
                for model in models:
                    started = perf_counter()
                    filled = model.transform(masked)
                    elapsed = perf_counter() - started
                    scores = score_imputation(truth, filled, mask, CORE_VARIABLES)
                    results.append(scores.assign(
                        method=model.name, causal=model.causal, missing_type=kind, missing_rate=rate,
                        seed=seed, fit_s=fit_times[model.name], transform_s=elapsed,
                    ))
    columns = [
        "method", "causal", "missing_type", "missing_rate", "variable", "seed", "n_masked", "n_scored",
        "mae", "rmse", "r2", "fit_s", "transform_s",
    ]
    return pd.concat(results, ignore_index=True)[columns]


def plot_rmse(scores: pd.DataFrame, path: Path) -> None:
    import matplotlib.pyplot as plt

    average = scores.groupby(["variable", "missing_type", "missing_rate", "method"])["rmse"].mean()
    fig, axes = plt.subplots(len(CORE_VARIABLES), 2, figsize=(11, 12), layout="constrained")
    for row, variable in enumerate(CORE_VARIABLES):
        for column, kind in enumerate(("random", "block")):
            ax = axes[row, column]
            values = average.loc[variable, kind].unstack("method")
            for method in values:
                ax.plot(values.index * 100, values[method], marker="o", label=method)
            ax.set(title=f"{variable} · {kind}", ylabel=f"RMSE ({UNITS[variable]})",
                   xlabel="Tỷ lệ che (%)", xticks=values.index * 100)
            ax.grid(alpha=0.25)
    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="outside upper center", ncols=len(labels))
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=130)
    plt.close(fig)


FACTORIES = {cls().name: cls for cls in (LOCFImputer, LinearInterpolationImputer, KNNImputer, IterativeImputer,
                                          KalmanImputer)}
AVAILABLE = {**FACTORIES, **{m: partial(AdversarialImputer, m) for m in METHODS}}


def run_spark(args) -> tuple[pd.DataFrame, pd.DataFrame]:
    from wq.config import get_settings
    from wq.io import core_station_ids
    from wq.spark_ml import imputation_benchmark, read_silver_sdf
    from wq.spark_utils import build_spark

    lake = get_settings().lake_path
    spark = build_spark("wq-bench-imputation-tv3", master=args.master)
    ids = core_station_ids() if args.stations == "core" else None
    train = read_silver_sdf(spark, args.train_lake or lake, ids, *SPLITS["train"])
    truth = read_silver_sdf(spark, args.eval_lake or lake, ids, *SPLITS[args.split])
    return imputation_benchmark(train, truth, {m: AVAILABLE[m] for m in args.methods}, args.seeds)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--train-lake", help="Data lake chứa split train. Mặc định đọc WQ_LAKE_PATH.")
    parser.add_argument("--eval-lake", help="Data lake chứa split đánh giá. Mặc định đọc WQ_LAKE_PATH.")
    parser.add_argument("--split", choices=("valid", "test"), default="test")
    parser.add_argument("--seeds", type=int, nargs="+", default=[42, 43, 44])
    parser.add_argument("--methods", nargs="+", choices=list(AVAILABLE), default=list(FACTORIES))
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--plot", type=Path, help="Đường dẫn xuất biểu đồ RMSE.")
    parser.add_argument("--stations", choices=("core", "all"), default="core",
                        help="core = 10 trạm chuẩn; all = mọi trạm trong lake (bộ 235 trạm, chạy bằng Spark)")
    parser.add_argument("--engine", choices=("pandas", "spark"), help="mặc định: pandas cho core, spark cho all")
    parser.add_argument("--master", help="Spark master, ví dụ spark://spark-master:7077 (mặc định WQ_SPARK_MASTER)")
    parser.add_argument("--per-station-out", type=Path, help="(Spark) ghi tổng sai số theo từng trạm")
    args = parser.parse_args()

    if (args.engine or ("spark" if args.stations == "all" else "pandas")) == "spark":
        t0 = perf_counter()
        scores, parts = run_spark(args)
        args.out.parent.mkdir(parents=True, exist_ok=True)
        scores.to_csv(args.out, index=False)
        if args.per_station_out:
            parts.to_csv(args.per_station_out, index=False)
        if args.plot:
            plot_rmse(scores, args.plot)
        print(f"Spark: {parts['station_id'].nunique()} stations, {len(scores):,} scores in {perf_counter() - t0:.1f} s"
              f" -> {args.out}")
        return

    train = read_silver("core", *SPLITS["train"], lake=args.train_lake)
    truth = read_silver("core", *SPLITS[args.split], lake=args.eval_lake)
    scores = run_benchmark(train, truth, args.seeds, {m: AVAILABLE[m] for m in args.methods})
    args.out.parent.mkdir(parents=True, exist_ok=True)
    scores.to_csv(args.out, index=False)
    if args.plot:
        plot_rmse(scores, args.plot)
    print(f"{len(train):,} train rows, {len(truth):,} {args.split} rows, {len(scores):,} scores -> {args.out}")


if __name__ == "__main__":
    main()
