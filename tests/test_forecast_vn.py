import numpy as np
import pandas as pd
import pytest

from batch.forecast_vn import estimate, read_observations


def test_station_forecast_selection_precedes_test(tmp_path):
    path = tmp_path / "observations.csv"
    dates = pd.date_range("2025-01-01", periods=96 * 15, freq="15min")
    pd.DataFrame({"station_id": "001", "ts": dates, "ph": 7 + np.sin(np.arange(len(dates)) / 16)}).to_csv(
        path, index=False)
    frame = read_observations(path, "ph")
    assert frame.station_id.iloc[0] == "001"
    result = estimate(frame, "ph", "2025-01-08", "2025-01-12")
    assert result.horizon_min.tolist() == [60, 180, 360, 1440]
    assert result.target_ts.iloc[0] == pd.Timestamp("2025-01-16T00:45:00+07:00")
    assert result.prediction.notna().all()
    frame.loc[frame.ts >= "2025-01-12", "ph"] = 6
    changed = estimate(frame, "ph", "2025-01-08", "2025-01-12")
    pd.testing.assert_frame_equal(result[["model", "valid_rmse"]], changed[["model", "valid_rmse"]])


def test_same_instant_different_offsets_rejected(tmp_path):
    path = tmp_path / "observations.csv"
    path.write_text("station_id,ts,ph\nA,2025-01-01T07:00,7\nA,2025-01-01T00:00Z,8\n")
    with pytest.raises(ValueError, match="15"):
        read_observations(path, "ph")
