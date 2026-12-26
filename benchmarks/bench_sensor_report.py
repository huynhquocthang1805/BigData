"""Run the same per-station prediction comparison as bench_forecast on local Silver."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pandas as pd
from threadpoolctl import threadpool_limits

from benchmarks.bench_forecast import summarize
from wq import contracts
from wq.io import core_station_ids
from wq.models.forecast_experiment import evaluate_forecast


def station(sid):
    with threadpool_limits(limits=1):
        frame = pd.read_parquet(Path("data/lake_235/silver/measurements") / f"station_id={sid}",
                                columns=["ts", *contracts.VARIABLE_NAMES])
        frame["ts"] = pd.to_datetime(frame.ts, utc=True)
        pieces = {key: frame.loc[(frame.ts >= start) & (frame.ts < stop)]
                  for key, (start, stop) in contracts.SPLITS.items()}
        results = []
        for split in ("valid", "test"):
            for target in contracts.VARIABLE_NAMES:
                stats, _, _ = evaluate_forecast(pieces["train"], pieces[split], target=target, alpha=1.)
                if len(stats):
                    results.append(stats.assign(station_id=sid, target=target, split=split))
        if results:
            return pd.concat(results, ignore_index=True)


def main(workers):
    ids = core_station_ids("config/stations_large.json")
    with ProcessPoolExecutor(max_workers=workers) as pool:
        parts = []
        for i, table in enumerate(pool.map(station, ids), 1):
            if table is not None:
                parts.append(table)
            if i % 40 == 0 or i == len(ids):
                print(i, "of", len(ids), flush=True)
    parts = pd.concat(parts, ignore_index=True)
    out = Path("data/report/network-benchmark")
    out.mkdir(parents=True, exist_ok=True)
    parts.to_csv(out / "sensors-by-station.csv", index=False)
    combined = []
    for (split, target), subset in parts.groupby(["split", "target"]):
        stats = summarize(subset).drop(columns="fit_s_sum")
        if target == "dissolved_oxygen":
            source = pd.read_csv(f"data/report/forecast-{split}.csv")[stats.columns]
            keys = ["horizon_min", "model"]
            pd.testing.assert_frame_equal(stats.set_index(keys).sort_index(), source.set_index(keys).sort_index(),
                                          check_dtype=False, rtol=1e-7, atol=1e-7)
        combined.append(stats.assign(split=split, target=target))
    pd.concat(combined, ignore_index=True).to_csv(out / "sensors.csv", index=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workers", type=int, default=4, choices=range(1, 17))
    main(parser.parse_args().workers)
