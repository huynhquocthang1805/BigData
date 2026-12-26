"""Score the saved station models and validate the historical benchmark on equal masks."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path
from time import perf_counter

import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits

from benchmarks.bench_imputation_tv3 import FACTORIES
from wq import contracts
from wq.evaluation import apply_mask, make_mask
from wq.models.adversarial import METHODS
from wq.models.baselines import AnnualImputer, LOCFImputer, WindowImputer
from wq.models.registry import load_imputer
from wq.spark_ml import PART_SCHEMA, _score_parts, aggregate, station_seed
from wq.station_windows import late_windows

REPORT = Path("data/report")
OUT = REPORT / "network-benchmark"
KEY = ["station_id", "seed", "missing_type", "missing_rate", "variable"]
SCORES = ["n_masked", "n_scored", "sae", "sse", "sy", "syy"]
SPLITS = ("valid", "test")


@lru_cache(maxsize=1)
def models():
    learned = [load_imputer(f"models/imputer_{m}.joblib") for m in METHODS]
    return [LOCFImputer(), WindowImputer("ewm", 12), WindowImputer("rolling_median", 12),
            AnnualImputer(.8), *learned]


def measure(sid):
    with threadpool_limits(limits=1):
        frame = pd.read_parquet(Path("data/lake_235/silver/measurements") / f"station_id={sid}",
                                columns=["ts", *contracts.CORE_VARIABLES])
        frame["station_id"] = sid
        frame["ts"] = pd.to_datetime(frame.ts, utc=True)
        frame = frame.sort_values("ts").reset_index(drop=True)
        late = late_windows(frame)
        bounds = late or contracts.SPLITS

        def period(key):
            start, stop = bounds[key]
            return frame.loc[(frame.ts >= start) & (frame.ts < stop)].reset_index(drop=True)

        candidates = list(models())
        for m in candidates:
            if m.name in METHODS:
                state = m.stations_[sid]
                if state.available_from != (bounds["valid"][0] if late else None):
                    raise ValueError(f"Model and split disagree for {sid}")
        if late:
            train = period("train")
            candidates += [factory().fit(train) for k, factory in FACTORIES.items() if k != "locf"]
        rows = []
        for split in SPLITS:
            truth = period(split)
            for seed in (42, 43, 44):
                for kind in ("block", "random"):
                    for rate in (.05, .1, .2, .3):
                        mask = make_mask(truth, rate, kind, seed=station_seed(seed, sid))
                        masked = apply_mask(truth, mask)
                        for m in candidates:
                            t = perf_counter()
                            filled = m.transform(masked)
                            elapsed = perf_counter() - t
                            for var, *sums in _score_parts(truth, filled, mask, contracts.CORE_VARIABLES):
                                rows.append((m.name, m.causal, kind, rate, seed, var, sid, *sums, np.nan,
                                             elapsed, split, "late" if late else "standard"))
        return pd.DataFrame(rows, columns=[c.split()[0] for c in PART_SCHEMA.split(", ")] + ["split", "group"])


def combine(fresh):
    results = []
    for (group, split), rows in fresh.groupby(["group", "split"]):
        if group == "standard":
            old = pd.read_csv(REPORT / f"imputation-{split}-stations.csv")
            old = old[old.station_id.isin(rows.station_id.unique())]
            # Replaying LOCF checks the mask, target sums and errors at each station.
            def control(df):
                return df[df.method == "locf"].set_index(KEY)[SCORES].sort_index()
            pd.testing.assert_frame_equal(control(rows), control(old), check_dtype=False,
                                          check_exact=False, rtol=1e-7, atol=1e-7)
            rows = pd.concat([rows, old[old.method != "locf"]], ignore_index=True)
        per_mask = rows.groupby(KEY)
        if (not per_mask.method.nunique().eq(11).all() or not per_mask.size().eq(11).all()
                or not per_mask.n_masked.nunique().eq(1).all()):
            raise ValueError("Incomplete method grid or incompatible masks")
        summary = aggregate(rows).drop(columns=["fit_s", "transform_s"])
        results.append(summary.assign(group=group, split=split))
    return pd.concat(results, ignore_index=True)


def main(workers):
    start = perf_counter()
    ids = pd.read_csv(REPORT / "network-coverage.csv").station_id
    if len(ids) != 235 or not ids.is_unique:
        raise ValueError("Expected 235 unique stations")
    OUT.mkdir(exist_ok=True)
    pieces = []
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for i, result in enumerate(pool.map(measure, ids), 1):
            pieces.append(result)
            if i == 1 or i % 20 == 0 or i == len(ids):
                print(f"{i}/{len(ids)} stations after {perf_counter()-start:.1f}s", flush=True)
    fresh = pd.concat(pieces, ignore_index=True)
    fresh.to_parquet(OUT / "by_station.parquet", index=False)
    summary = combine(fresh)
    summary.to_csv(OUT / "scores.csv", index=False)
    print(len(summary), "scores in", OUT)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workers", type=int, default=4, choices=range(1, 17))
    main(parser.parse_args().workers)
