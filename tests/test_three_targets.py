"""Regression checks for gapped histories and exact labels in the Colab benchmark."""
import numpy as np
import pandas as pd
import pytest

pytest.importorskip("torch")
from benchmarks.three_targets import train_indices, windows


def test_monthly_target_uses_calendar_and_station():
    dates = pd.to_datetime(["2019-01-01", "2019-03-01", "2019-07-01", "2019-08-01", "2019-10-01"])
    data = pd.DataFrame({"station_id": "A", "ts": dates, "value": [1., 2., 3., 4., 5.]})
    x, k = windows(pd.concat([data, data.assign(station_id="B", value=data.value+10)]), "COD")
    assert k.station_id.tolist() == ["A", "B"]
    assert k.actual.tolist() == [5., 15.]
    np.testing.assert_equal(x[0], [[1, 6], [2, 4], [3, 0]])


def test_daily_windows_restart_after_missing_day():
    dates = pd.date_range("2025-01-01", periods=17).delete(8)
    data = pd.DataFrame({"station_id": "S", "ts": dates, "value": np.arange(len(dates))})
    _, k = windows(data, "WQI")
    assert k.ts.tolist() == [dates[7], dates[-1]]


def test_capped_train_keeps_station_with_one_window():
    keys = pd.DataFrame({"station_id": ["A"] * 30000 + ["B"]})
    ids = np.arange(len(keys))
    picked = train_indices(ids, keys)
    assert len(np.unique(picked)) == 20000
    assert set(keys.loc[picked, "station_id"]) == {"A", "B"}
