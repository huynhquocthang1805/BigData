import json

import joblib
import numpy as np
import pandas as pd
import pytest

from batch.train_network import run
from dashboard import station_catalog
from wq import contracts, tuning
from wq.models.adversarial import METHODS
from wq.station_windows import late_windows


def frame(start, days):
    ts = pd.date_range(start, periods=days * 96, freq="15min", tz="UTC")
    df = pd.DataFrame({"ts": ts})
    for c in contracts.CORE_VARIABLES:
        df[c] = np.arange(len(df)) % 10 if c != "ph" else np.nan
    return df


def test_windows_use_observed_days_only():
    late = frame("2025-12-17", 15)
    empty = frame("2024-01-01", 10)
    empty[contracts.CORE_VARIABLES] = np.nan
    assert late_windows(pd.concat([late, empty, frame("2026-01-01", 10)], ignore_index=True)) == {
        "train": ("2025-12-17", "2025-12-27"), "valid": ("2025-12-27", "2025-12-29"),
        "test": ("2025-12-29", "2026-01-01")}
    with pytest.raises(ValueError, match="seven observed days"):
        late_windows(late.iloc[:96 * 6])
    assert late_windows(frame("2024-01-01", 1)) is None


def test_network_training_and_selection(tmp_path, monkeypatch):
    lake, catalog = tmp_path / "silver_lake", tmp_path / "stations.json"
    report, models = tmp_path / "reports", tmp_path / "models"
    monkeypatch.setattr(station_catalog, "NETWORK", lake)
    monkeypatch.setattr(station_catalog, "REPORT", report / "network-coverage.csv")
    catalog.write_text(json.dumps({"stations": [{"station_id": s, "name": s} for s in ["A", "B"]]}))
    standard = pd.concat([frame("2024-01-01", 2), frame("2025-01-01", 2)], ignore_index=True)
    for sid, rows in [("A", standard), ("B", frame("2025-12-17", 15))]:
        part = lake / "silver/measurements" / f"station_id={sid}"
        part.mkdir(parents=True)
        if sid == "B":
            choices = station_catalog.available_sources(str(lake), catalog, lake, catalog)
            assert list(choices[str(lake)]) == ["A"]  # Empty partition is excluded.
            with pytest.raises(ValueError, match="Missing 1"):
                run(lake, catalog, 1, tuning.Tuning(gan_steps=50), models, report)
            assert not models.exists()
        rows.to_parquet(part / "part.parquet", index=False)

    before = station_catalog.station_profile("B", str(lake))
    run(lake, catalog, 1, tuning.Tuning(gan_steps=50), models, report)
    assert before == station_catalog.station_profile("B", str(lake))
    assert "ph" not in before[1]
    assert station_catalog.station_profile("A", str(lake))[0] == contracts.SPLITS
    for path in ("imputation-adversarial-1-valid.csv", "imputation-late-valid.csv"):
        scores = pd.read_csv(report / path)
        assert set(scores.method) == {"locf", *METHODS}
        assert scores.n_stations.eq(1).all()
        assert scores.groupby(["variable", "missing_type"]).n_masked.nunique().eq(1).all()

    gaps = frame("2025-12-26", 2).assign(station_id="B", water_temp=np.nan)
    for method in METHODS:
        model = joblib.load(models / f"imputer_{method}.joblib")
        assert set(model.stations_) == {"A", "B"}
        filled = model.transform(gaps)
        assert filled.water_temp.iloc[:96].isna().all()
        assert filled.water_temp.iloc[96:].notna().all()
        assert filled.ph.isna().all()
        pd.testing.assert_series_equal(filled.turbidity, gaps.turbidity)
