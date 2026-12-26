import pandas as pd
import pytest
from fastapi import HTTPException

from api import main
from wq.models.forecast_experiment import evaluate_forecast


def test_sensor_forecast_uses_last_measurement_of_selected_channel(monkeypatch):
    ts = pd.date_range("2025-07-01", periods=110, freq="15min", tz="UTC")
    rows = [{"station_id": "S1", "ts": t, "ph": 6 + i / 100 if i < 105 else None, "dissolved_oxygen": 15.0}
            for i, t in enumerate(ts)]
    monkeypatch.setattr(main, "q", lambda *_: rows)
    forecast = main.forecast_on_demand("S1", history_hours=48, target="ph")
    preds = forecast["predictions"]
    assert forecast["last_observed_at"] == ts[104]
    assert forecast["forecaster"] == "seasonal_naive"
    assert [row["horizon_min"] for row in preds] == [60, 180, 360, 1440]
    for row, steps in zip(preds, (4, 12, 24, 96), strict=True):
        assert row["target"] == "ph"
        assert row["issued_at"] == ts[104]
        assert row["target_ts"] == ts[104] + pd.Timedelta(minutes=15 * steps)
        assert row["y_pred"] == pytest.approx(rows[104 + steps - 96]["ph"])
    assert main.forecast_on_demand("S1", history_hours=48, target="turbidity")["predictions"] == []
    with pytest.raises(HTTPException) as exc:
        main.forecast_on_demand("S1", model="ridge", history_hours=48, target="ph")
    assert exc.value.status_code == 400


def test_ridge_warmup_only_falls_back_in_auto_mode(monkeypatch):
    from dataclasses import replace
    from wq.models import registry
    from wq.models.forecasters_tv4 import RidgeForecaster

    load = registry.load_forecaster
    monkeypatch.setattr(registry, "load_forecaster", lambda name: RidgeForecaster() if name == "ridge" else load(name))
    monkeypatch.setattr(main, "settings", replace(main.settings, forecaster="ridge", imputer="locf"))
    ts = pd.date_range("2025-07-01", periods=58, freq="15min", tz="UTC")
    rows = [{"station_id": "S1", "ts": t, "dissolved_oxygen": 7.5 if i < 57 else None}
            for i, t in enumerate(ts)]
    monkeypatch.setattr(main, "q", lambda *_: rows)
    auto = main.forecast_on_demand("S1", history_hours=48)
    assert auto["forecaster"] == "persistence" and auto["history_points"] == 57
    assert "97" in auto["fallback_reason"]
    assert len(auto["predictions"]) == 4
    assert all(p["model"] == "persistence" and p["issued_at"] == ts[56] for p in auto["predictions"])
    strict = main.forecast_on_demand("S1", model="ridge", history_hours=48)
    assert strict["forecaster"] == "ridge" and strict["predictions"] == []


def test_auto_returns_to_ridge_with_full_day(monkeypatch):
    from dataclasses import replace

    monkeypatch.setattr(main, "settings", replace(main.settings, forecaster="ridge", imputer="locf"))
    station = "USGS-01184000"
    ts = pd.date_range("2025-07-01", periods=97, freq="15min", tz="UTC")
    rows = [{"station_id": station, "ts": t, "dissolved_oxygen": 7.5} for t in ts]
    monkeypatch.setattr(main, "q", lambda *_: rows)
    auto = main.forecast_on_demand(station, history_hours=48)
    assert auto["forecaster"] == "ridge" and auto["fallback_reason"] is None
    assert len(auto["predictions"]) == 4


def test_lab_evaluates_selected_channel_independently_from_do():
    ts = pd.date_range("2024-01-01", periods=768, freq="15min", tz="UTC")
    df = pd.DataFrame({"ts": ts, "ph": 7.25, "dissolved_oxygen": float("nan")})
    scores, preview, models = evaluate_forecast(df[:384], df[384:], target="ph", include_preview=True)
    assert set(models) == {60, 180, 360, 1440}
    assert len(scores) == 12 and (scores.rmse == 0).all()
    assert (preview.observed == 7.25).all()
    assert evaluate_forecast(df[:384], df[384:])[0].empty
