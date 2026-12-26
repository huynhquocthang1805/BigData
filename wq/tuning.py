"""Validated, atomically published settings shared by the dashboard, API and Spark driver."""
import os
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

ROOT = Path(__file__).resolve().parents[1] / "data"
SETTINGS = ROOT / "tuning.json"


class Tuning(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, allow_inf_nan=False, strict=True)
    imputer: Literal["default", "locf", "ewm", "rolling_median", "annual", "gan", "gain", "pgain"] = "default"
    gan_steps: int = Field(300, ge=50, le=1000)
    gan_lr: float = Field(.002, ge=.0001, le=.01)
    pearson_k: int = Field(2, ge=1, le=4)
    window: int = Field(12, ge=2, le=96)
    ridge_alpha: float = Field(1., ge=0.001, le=1000.)
    year_decay: float = Field(.8, ge=.1, le=1.)
    rise_factor: float = Field(1., ge=.5, le=5.)


def load(path=SETTINGS):
    try:
        return Tuning.model_validate_json(path.read_bytes())
    except FileNotFoundError:
        return Tuning()


def publish(path, body):
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        tmp.write(body.encode())
    os.replace(tmp.name, path)


def save(config: Tuning, path=SETTINGS):
    publish(path, config.model_dump_json())


def trained_path(method):
    if method not in ("gan", "gain", "pgain"):
        raise ValueError("Unknown adversarial imputer")
    return ROOT.parent / "models" / f"imputer_{method}.joblib"


def configured_imputer(default, config):
    from wq.models.registry import load_imputer
    from wq.models.baselines import AnnualImputer, WindowImputer
    method = default if config.imputer == "default" else config.imputer
    if method in ("gan", "gain", "pgain"):
        model = load_imputer(str(trained_path(method)))
        if model.name != method or not model.causal:
            raise ValueError("Unexpected imputer artifact")
        return model
    if method == "annual":
        return AnnualImputer(config.year_decay)
    if method in ("ewm", "rolling_median"):
        return WindowImputer(method, config.window)
    return load_imputer(method)
