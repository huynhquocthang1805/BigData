"""Keep the experiment station selector and the Silver lake in sync."""
import json
from pathlib import Path

import pandas as pd
import streamlit as st

from wq import contracts
from wq.station_windows import late_windows

NETWORK = Path("data/lake_235")
LARGE_CATALOG = Path("config/stations_large.json")
REPORT = Path("data/report/network-coverage.csv")


def available_sources(lake, catalog, network=NETWORK, large_catalog=LARGE_CATALOG):
    choices = {}
    for path, file in [(str(network), large_catalog), (lake, Path(catalog))]:
        if not file.is_file():
            continue
        rows = json.loads(file.read_text(encoding="utf-8"))["stations"]
        if not path.startswith("hdfs://"):
            root = Path(path) / "silver/measurements"
            found = {p.parent.name.split("=", 1)[1] for p in root.glob("station_id=*/*.parquet")}
            rows = [r for r in rows if r["station_id"] in found]
        if rows:
            choices[path] = {row["station_id"]: f"{row['station_id']} · {row['name']}" for row in rows}
    return choices


@st.cache_data(ttl=60, show_spinner=False)
def sources(lake, catalog):
    return available_sources(lake, catalog)


def network_coverage(lake):
    if lake and not lake.startswith("hdfs://") and Path(lake).resolve() == NETWORK.resolve() and REPORT.is_file():
        return pd.read_csv(REPORT).set_index("station_id")
    return pd.DataFrame()


def station_profile(station, lake):
    if not lake or lake.startswith("hdfs://") or Path(lake).resolve() != NETWORK.resolve():
        return contracts.SPLITS, list(contracts.CORE_VARIABLES)
    coverage = network_coverage(lake)
    if station not in coverage.index:
        # A fresh checkout can run a single experiment before the full batch.
        frame = pd.read_parquet(NETWORK / "silver/measurements" / f"station_id={station}",
                                columns=["ts", *contracts.CORE_VARIABLES])
        frame["ts"] = pd.to_datetime(frame.ts, utc=True)
        bounds = late_windows(frame) or contracts.SPLITS
        start, end = bounds["train"]
        counts = frame.loc[(frame.ts >= start) & (frame.ts < end), contracts.CORE_VARIABLES].count()
        return bounds, list(counts[counts >= 32].index)
    row = coverage.loc[station]
    bounds = {key: (row[key], row[stop]) for key, stop in
              (("train", "valid"), ("valid", "test"), ("test", "end"))}
    channels = [c for c in contracts.CORE_VARIABLES if row[c]]
    return bounds, channels
