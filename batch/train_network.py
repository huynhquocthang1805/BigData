"""Fit all three station imputers from the local partitioned Silver lake."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from pathlib import Path
from tempfile import NamedTemporaryFile
from time import perf_counter

import joblib
import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits

from wq import contracts, tuning
from wq.io import core_station_ids
from wq.station_windows import late_windows
from wq.models.adversarial import AdversarialImputer, METHODS
from wq.models.baselines import LOCFImputer
from wq.spark_ml import aggregate, station_benchmark


def new_model(name, cfg):
    return AdversarialImputer(name, steps=cfg.gan_steps, lr=cfg.gan_lr, top_k=cfg.pearson_k)


def fit_one(station, root, cfg):
    with threadpool_limits(limits=1):
        df = pd.read_parquet(root / f"station_id={station}", columns=["ts", *contracts.CORE_VARIABLES])
        df["station_id"] = station
        df["ts"] = pd.to_datetime(df.ts, utc=True)
        df = df.sort_values("ts").reset_index(drop=True)
        if df.ts.duplicated().any():
            raise ValueError(f"Duplicate timestamp in Silver for {station}")

        late = late_windows(df)

        def split(key):
            start, end = (late or contracts.SPLITS)[key]
            return df.loc[(df.ts >= start) & (df.ts < end)].reset_index(drop=True)

        train, valid = split("train"), split("valid")
        if train.empty or valid.empty:
            raise ValueError(f"Missing training or validation interval for {station}")
        models = {name: new_model(name, cfg) for name in METHODS}
        factories = {name: (lambda model=model: model) for name, model in models.items()}
        factories["locf"] = LOCFImputer
        parts = station_benchmark(station, train, valid, factories, [42], ("block", "random"), (.1,))
        states = {name: model.stations_[station] for name, model in models.items()}
        if late:
            for state in states.values():
                state.available_from = late["valid"][0]
        if not all(np.isfinite(state.losses).all() for state in states.values()):
            raise ValueError(f"Non-finite training loss for {station}")
        return station, states, parts, len(train), len(valid), late


def run(lake, catalog, workers, cfg, output, report):
    root = Path(lake) / "silver/measurements"
    ids = core_station_ids(str(catalog))
    if not ids or len(set(ids)) != len(ids):
        raise ValueError("Expected unique stations in the catalog")
    missing = [sid for sid in ids if not any((root / f"station_id={sid}").glob("*.parquet"))]
    if missing:
        raise ValueError(f"Missing {len(missing)} Silver partitions in {root}, including {missing[:3]}")
    models = {name: new_model(name, cfg) for name in METHODS}
    parts, late_parts = [], []
    intervals = {}
    started = perf_counter()
    n_train = n_valid = 0
    with ProcessPoolExecutor(max_workers=workers) as pool:
        results = pool.map(partial(fit_one, root=root, cfg=cfg), ids)
        for i, (station, states, scores, train, valid, late) in enumerate(results, 1):
            n_train += train
            n_valid += valid
            (late_parts if late else parts).append(scores)
            intervals[station] = late or contracts.SPLITS
            if late:
                print("Separate rolling split", station, late, flush=True)
            for name, state in states.items():
                models[name].stations_[station] = state
            if i == 1 or i % 10 == 0 or i == len(ids):
                print(f"{i}/{len(ids)} stations in {perf_counter()-started:.1f}s", flush=True)
    summary = aggregate(pd.concat(parts, ignore_index=True)) if parts else None
    output.mkdir(parents=True, exist_ok=True)
    report.mkdir(parents=True, exist_ok=True)
    pending = {}
    try:
        for name, model in models.items():
            with NamedTemporaryFile(dir=output, delete=False) as tmp:
                pending[name] = Path(tmp.name)
            model.save(pending[name])
            restored = joblib.load(pending[name])
            if restored.name != name or set(restored.stations_) != set(ids):
                raise ValueError(f"Incomplete model {name}")
        for name, path in pending.items():
            path.replace(output / f"imputer_{name}.joblib")
    finally:
        for path in pending.values():
            path.unlink(missing_ok=True)
    coverage = pd.DataFrame([{"station_id": sid, **{c: c in state.columns for c in contracts.CORE_VARIABLES},
                              **{key: bounds[0] for key, bounds in intervals[sid].items()},
                              "end": intervals[sid]["test"][1]}
                             for sid, state in models["pgain"].stations_.items()])
    coverage.to_csv(report / "network-coverage.csv", index=False)
    if late_parts:
        aggregate(pd.concat(late_parts, ignore_index=True)).to_csv(report / "imputation-late-valid.csv", index=False)
    if summary is not None:
        summary.to_csv(report / f"imputation-adversarial-{len(parts)}-valid.csv", index=False)
    print(f"{n_train:,} train rows, {n_valid:,} validation rows, {len(ids)*len(models)} fitted models")
    print(coverage[contracts.CORE_VARIABLES].sum())
    if summary is None:
        return
    print(summary.loc[summary.variable == "dissolved_oxygen",
                      ["method", "missing_type", "n_masked", "n_scored", "rmse"]].to_string(index=False))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lake", type=Path, default=Path("data/lake_235"))
    parser.add_argument("--catalog", type=Path, default=Path("config/stations_large.json"))
    parser.add_argument("--workers", type=int, default=4, choices=range(1, 17))
    parser.add_argument("--output", type=Path, default=Path("models"))
    parser.add_argument("--report", type=Path, default=Path("data/report"))
    args = parser.parse_args()
    run(args.lake, args.catalog, args.workers, tuning.load(), args.output, args.report)
