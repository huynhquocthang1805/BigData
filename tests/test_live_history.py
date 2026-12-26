import pandas as pd

from wq.live_history import slots, supplement


def test_only_missing_slots_use_same_station_month_and_time(tmp_path):
    path = tmp_path / "profile.parquet"
    ts = pd.date_range("2026-02-28 19:00", periods=97, freq="15min", tz="UTC")
    profile = pd.DataFrame({"station_id": "S", "slot": slots(ts), "ph": range(97)})
    pd.concat([profile, profile.assign(station_id="OTHER", ph=-1)]).to_parquet(path)
    history = pd.DataFrame({"station_id": "S", "ts": ts, "ph": 7.1})
    for available in (69, 85, 97):
        live = history.tail(available)
        result, n = supplement(live, "ph", "seasonal_naive", path)
        assert n == 97 - available
        assert result.ph.tolist() == list(range(n)) + [7.1] * available
        assert result.ts.iloc[-1] == ts[-1]
        assert len(live) == available
    for invalid in (live.assign(ph=float("nan")), live.assign(station_id="missing"),
                    live.assign(ts=ts - pd.Timedelta(days=365))):
        assert supplement(invalid.tail(10), "ph", "ridge", path)[1] == 0
    assert supplement(live.tail(10), "ph", "persistence", path)[1] == 0
    assert supplement(live.tail(10), "ph", "ridge", tmp_path / "missing")[1] == 0
