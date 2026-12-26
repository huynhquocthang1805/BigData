import numpy as np
import pandas as pd
import pytest

from wq.models.adversarial import AdversarialImputer, METHODS, _network, _forward, _backward
from wq.models.registry import load_imputer


@pytest.mark.parametrize("method", METHODS)
def test_adversarial_is_station_local_causal_and_serializable(sample_df, tmp_path, method):
    train = sample_df.loc[sample_df.station_id == "S1"].iloc[:120].copy()
    train["water_temp"] = train.dissolved_oxygen * 2
    model = AdversarialImputer(method, steps=12, top_k=1).fit(train)
    params = model.stations_["S1"]
    assert np.isfinite(params.losses).all() and len(params.losses) == 12
    if method == "pgain":
        ix = params.columns.index("dissolved_oxygen")
        assert params.columns[params.neighbors[ix, 1]] == "water_temp"
    truth = sample_df.drop(index=train.index).copy()
    truth.loc[123:138, ["dissolved_oxygen", "ph"]] = np.nan
    truth.loc[209, "ph"] = np.nan
    path = model.save(tmp_path / "imp.joblib")
    got = load_imputer(str(path)).transform(truth)
    assert np.isfinite(got.loc[123:138, "dissolved_oxygen"]).all()
    assert (got.loc[123:138, "ph"] == 7.5).all()
    assert np.isnan(got.loc[209, "ph"])
    pd.testing.assert_frame_equal(got.where(truth.notna()), truth)
    later = truth.copy()
    later.loc[130:, "dissolved_oxygen"] = 18.
    pd.testing.assert_frame_equal(model.transform(later).loc[:129], got.loc[:129])
    repeat = AdversarialImputer(method, steps=12, top_k=1).fit(train)
    pd.testing.assert_frame_equal(repeat.transform(truth), got)


def test_tanh_network_gradient():
    rng = np.random.default_rng(42)
    p = _network(3, 5, 2, rng)
    x = rng.normal(size=(4, 3))
    gradient = rng.normal(size=(4, 2))
    dx, dp = _backward(p, _forward(p, x)[1], gradient)
    for param, deriv in zip([x, *p], [dx, *dp], strict=True):
        direction = rng.normal(size=param.shape)
        old = param.copy()
        def value(eps):
            param[:] = old + eps * direction
            return (_forward(p, x)[0] * gradient).sum()
        numeric = (value(1e-6) - value(-1e-6)) / 2e-6
        param[:] = old
        assert numeric == pytest.approx((direction * deriv).sum(), abs=1e-7)
