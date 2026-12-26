import numpy as np
import pandas as pd
import pytest
from pydantic import ValidationError

from batch.annual_features import extract
from dashboard import admin_auth
from wq import hydrology, tuning
from wq.models.baselines import AnnualImputer
from wq.models.registry import load_imputer


def series(year, values):
    return pd.DataFrame({"station_id": "S", "ts": pd.date_range(f"{year}-01-01", periods=len(values),
                                                               freq="15min", tz="UTC"), "discharge": values})


@pytest.mark.parametrize("method", ["ewm", "rolling_median"])
def test_causal_and_bounded(method):
    data = series(2023, [1., 2., 3., np.nan, np.nan, np.nan, 10.])
    model = tuning.configured_imputer("locf", tuning.Tuning(imputer=method, window=3))
    assert model.name == load_imputer(method).name
    full = model.transform(data)
    assert np.isfinite(full.discharge.iloc[3]) and np.isnan(full.discharge.iloc[5])
    assert full.discharge.iloc[-1] == 10
    pd.testing.assert_frame_equal(full.iloc[:4], model.transform(data.iloc[:4]))


def test_annual_excludes_current_and_future(monkeypatch):
    profiles = pd.concat([extract(series(year, [value] * 900).drop(columns="station_id"), "S")
                          for year, value in [(2023, 10.), (2024, 16.), (2025, 1000.)]], ignore_index=True)
    monkeypatch.setattr(hydrology, "annual", lambda: profiles)
    filled = AnnualImputer(.5).transform(series(2025, [np.nan, 7.]))
    assert filled.discharge.tolist() == [14., 7.]
    ref = hydrology.reference(profiles, 2025, .5)
    assert ref.loc[("S", 1), "discharge_median"] == pytest.approx(14.)
    assert hydrology.reference(profiles, 2023, .5).empty


def test_rise_and_sustained_low_flow_require_observations():
    ref = pd.DataFrame([["S", 1, 5., 40., 100., 30.]], columns=["station_id", "month", *hydrology.FIELDS])
    ref = ref.set_index(["station_id", "month"])
    rows = series(2025, [150., 150., 150., 3., 3.]).assign(
        month=1, previous=[70., 130., np.nan, 3., 3.], samples=[25, 25, 24, 24, 25],
        max_6h=[150., 150., 150., 4., 4.], min_6h=1.)
    assert [r[5] for r in hydrology.detect(rows, ref, 1.)] == ["FLOW_SURGE", "FLOW_LOW_6H"]
    assert len(hydrology.detect(rows, ref, 3.)) == 1


def test_auth_rotation_and_settings(tmp_path):
    path = tmp_path / "pw"
    assert not admin_auth.valid(None, path)
    with pytest.raises(ValueError):
        admin_auth.provision("short", path)
    admin_auth.provision("test passphrase 1", path)
    assert not admin_auth.authenticate("user", "test passphrase 1", path)
    assert not admin_auth.authenticate("admin", "wrong", path)
    session = admin_auth.authenticate("admin", "test passphrase 1", path)
    assert admin_auth.valid(session, path)
    admin_auth.provision("test passphrase 2", path)
    assert not admin_auth.valid(session, path)
    for kw in (dict(imputer="linear"), dict(window=0), dict(year_decay=float("nan")), dict(ridge_alpha=-1)):
        with pytest.raises(ValidationError):
            tuning.Tuning(**kw)
    cfg = tuning.Tuning(window=15)
    tuning.save(cfg, tmp_path / "settings")
    assert tuning.load(tmp_path / "settings") == cfg
