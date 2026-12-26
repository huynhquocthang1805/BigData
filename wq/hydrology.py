"""Review signals from measured flow only. No classification of disasters."""
from datetime import timedelta
from functools import lru_cache

import numpy as np
import pandas as pd

from batch.annual_features import OUTPUT

FIELDS = ["discharge_p01", "discharge_median", "discharge_p99", "rise_1h_p99"]
COLUMNS = ["station_id", "ts", "parameter", "value", "threshold", "rule", "severity", "message"]


@lru_cache(maxsize=1)
def _read(path, version):
    return pd.read_parquet(path)


def annual(path=OUTPUT):
    return _read(path, path.stat().st_mtime_ns) if path.is_file() else pd.DataFrame()


@lru_cache(maxsize=12)
def _reference(path, version, year, decay):
    return reference(_read(path, version), year, decay)


def reference(features, year, decay):
    # No statistics from the year under evaluation or later.
    good = features[(features.year < year) & (features.discharge_n >= 96 * 7)
                    & (features.rise_1h_n >= 96 * 7)].dropna(subset=FIELDS)
    ix = good.set_index(["station_id", "month"])
    weights = decay ** (year - 1 - ix.year)
    levels = [0, 1]
    return (ix[FIELDS].mul(weights, axis=0).groupby(level=levels).sum()
            .div(weights.groupby(level=levels).sum(), axis=0))


def detect(history, ref, factor):
    joined = history.join(ref, on=["station_id", "month"])
    alerts = []
    for row in joined.itertuples():
        high = row.discharge_p99
        low = row.discharge_p01
        if not np.isfinite(high) or high <= low or low < 0 or row.discharge < 0:
            continue
        if (row.discharge > high and row.previous >= 0
                and row.discharge - row.previous > max(0, factor * row.rise_1h_p99)):
            rule = "FLOW_SURGE"
            threshold = high
            message = (f"Lưu lượng cao và tăng nhanh (+{row.discharge - row.previous:.2f} ft³/s trong 1 giờ). "
                       "Cần kiểm tra nguy cơ lũ và đối chiếu bản tin địa phương.")
        elif row.discharge < low and row.samples == 25 and row.max_6h < low and row.min_6h >= 0:
            rule = "FLOW_LOW_6H"
            threshold = low
            message = "Lưu lượng thấp liên tục 6 giờ. Cần kiểm tra tình trạng thiếu nước tại trạm."
        else:
            continue
        alerts.append((row.station_id, row.ts, "discharge", row.discharge, threshold, rule, "warning", message))
    return alerts


def record(conn, stations, start, end, config, path=OUTPUT):
    if not path.is_file():
        return 0
    # Bound memory during high-speed replays and when a delayed message widens the batch.
    size = timedelta(days=max(2, min(30, 500 // max(len(stations), 1))))
    total = 0
    while start <= end:
        until = min(start + size, end)
        total += _record_window(conn, stations, start, until, config, path)
        start = until + timedelta(minutes=15)
    return total


def _record_window(conn, stations, start, end, config, path):
    from wq.db import upsert_sql
    # Use the exact 1h lag and require all 25 observations for a 6h low-flow signal.
    rows = conn.execute("""
        WITH series AS (
          SELECT station_id, ts, discharge,
                 lag(discharge, 4) OVER w AS previous, lag(ts, 4) OVER w AS prev_ts,
                 count(discharge) OVER w AS samples, max(discharge) OVER w AS max_6h,
                 min(discharge) OVER w AS min_6h
          FROM measurements WHERE station_id = ANY(%s) AND ts BETWEEN %s AND %s
          WINDOW w AS (PARTITION BY station_id ORDER BY ts RANGE BETWEEN interval '6 hours' PRECEDING AND CURRENT ROW)
        )
        SELECT station_id, ts, discharge,
               CASE WHEN ts - prev_ts = interval '1 hour' THEN previous END AS previous,
               samples, max_6h, min_6h
        FROM series WHERE ts >= %s AND discharge IS NOT NULL
        """, (stations, start - timedelta(hours=6), end, start)).fetchall()
    if not rows:
        return 0
    df = pd.DataFrame(rows, columns=["station_id", "ts", "discharge", "previous", "samples", "max_6h", "min_6h"])
    df["previous"] = df.previous.astype(float)
    df["ts"] = pd.to_datetime(df.ts, utc=True)
    df["month"] = df.ts.dt.month
    alerts = []
    for year, group in df.groupby(df.ts.dt.year):
        ref = _reference(path, path.stat().st_mtime_ns, int(year), config.year_decay)
        alerts.extend(detect(group, ref, config.rise_factor))
    if not alerts:
        return 0
    with conn.cursor() as cur:
        cur.executemany(upsert_sql("alerts", COLUMNS, ["station_id", "ts", "parameter", "rule"], []), alerts)
        return cur.rowcount
