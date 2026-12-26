"""Calendar-month baselines by year, computed one station at a time from local Silver."""
import argparse
from pathlib import Path

import pandas as pd

from wq import contracts

OUTPUT = Path(__file__).resolve().parents[1] / "data/annual_features.parquet"


def extract(df, station):
    frame = df.set_index("ts").sort_index()
    frame.index = pd.to_datetime(frame.index, utc=True)
    # Exact lag, including across a month boundary. Never bridge a missing reading.
    frame["rise_1h"] = frame.discharge - frame.discharge.shift(freq="1h")
    groups = frame.groupby([frame.index.year.rename("year"), frame.index.month.rename("month")])
    features = pd.concat([groups.count().add_suffix("_n"), groups.median().add_suffix("_median"),
                          groups.quantile(.01).add_suffix("_p01"), groups.quantile(.99).add_suffix("_p99")], axis=1)
    return features.reset_index().assign(station_id=station)


def build(root, output):
    parts = []
    for folder in sorted(root.glob("station_id=*")):
        df = pd.read_parquet(folder, columns=["ts", *contracts.VARIABLE_NAMES])
        parts.append(extract(df, folder.name.split("=", 1)[1]))
    if not parts:
        raise ValueError(f"No station partitions in {root}")
    combined = pd.concat(parts, ignore_index=True)
    output.parent.mkdir(exist_ok=True, parents=True)
    temp = output.with_suffix(".tmp")
    combined.to_parquet(temp, index=False)
    temp.replace(output)
    print(f"{len(parts)} stations, {len(combined)} station-months, {combined.year.min()}–{combined.year.max()}")
    print(combined.groupby("year").discharge_n.agg(["sum", "median"]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path("data/lake_235/silver/measurements"))
    parser.add_argument("--output", type=Path, default=OUTPUT)
    options = parser.parse_args()
    build(options.root, options.output)
