"""Historical estimates for live forecast inputs only. Never write them as observations."""
from functools import lru_cache
from pathlib import Path

import pandas as pd

from wq import contracts

PROFILE = Path(__file__).resolve().parents[1] / "data/live_profile_2023_2025.parquet"
END = pd.Timestamp("2026-01-01", tz="UTC")


def slots(ts):
    return ts.month * contracts.STEPS_PER_DAY + (ts.hour * 60 + ts.minute) // contracts.FREQ_MINUTES


def build_profile():
    root = Path("data/lake_235/silver/measurements")
    profiles = []
    for folder in sorted(root.glob("station_id=*")):
        df = pd.read_parquet(folder, columns=["ts", *contracts.VARIABLE_NAMES]).set_index("ts")
        df.index = pd.to_datetime(df.index, utc=True)
        df = df[(df.index >= pd.Timestamp("2023-01-01", tz="UTC")) & (df.index < END)]
        medians = df.groupby(slots(df.index)).median().rename_axis("slot").reset_index()
        profiles.append(medians.assign(station_id=folder.name.split("=", 1)[1]))
    tmp = PROFILE.with_suffix(".tmp")
    pd.concat(profiles, ignore_index=True).to_parquet(tmp, index=False)
    tmp.replace(PROFILE)
    print(f"{len(profiles)} stations -> {PROFILE}")


@lru_cache(maxsize=1)
def read_profile(path):
    return pd.read_parquet(path).set_index(["station_id", "slot"]).sort_index()


def supplement(history, target, method, path=PROFILE):
    if method not in ("ridge", "seasonal_naive") or history.empty:
        return history, 0
    issued = history.ts.max()
    grid = pd.date_range(end=issued, periods=contracts.STEPS_PER_DAY + 1, freq=contracts.FREQ)
    if grid[0] < END or pd.isna(history.loc[history.ts == issued, target].iloc[0]):
        return history, 0
    station = history.station_id.iloc[0]
    window = history.set_index("ts").reindex(grid)
    missing = window[target].isna()
    if not missing.any() or not path.is_file():
        return history, 0
    profile = read_profile(path)
    if station not in profile.index.levels[0]:
        return history, 0
    estimates = profile.loc[station, target].reindex(slots(grid)).to_numpy()
    window[target] = window[target].fillna(pd.Series(estimates, index=grid))
    count = int((missing & window[target].notna()).sum())
    if not count:
        return history, 0
    window["station_id"] = station
    return window.rename_axis("ts").reset_index(), count


if __name__ == "__main__":
    build_profile()
