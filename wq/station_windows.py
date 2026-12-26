"""Chronological day boundaries for stations commissioned after the standard training period."""
import pandas as pd

from wq import contracts


def late_windows(df):
    observed = df[contracts.CORE_VARIABLES].notna()
    ts = pd.to_datetime(df.ts, utc=True)
    start, stop = contracts.SPLITS["train"]
    if observed[(ts >= start) & (ts < stop)].sum().max() >= 32:
        return None
    eligible = observed.any(axis=1) & (ts >= stop) & (ts < contracts.SPLITS["test"][1])
    days = ts[eligible].dt.normalize().drop_duplicates().sort_values()
    if len(days) < 7:
        raise ValueError("Need at least seven observed days for a late station")
    edges = [days.iloc[0], days.iloc[int(.7 * len(days))], days.iloc[int(.85 * len(days))],
             days.iloc[-1] + pd.Timedelta(days=1)]
    return {key: (a.date().isoformat(), b.date().isoformat())
            for key, a, b in zip(("train", "valid", "test"), edges, edges[1:])}
