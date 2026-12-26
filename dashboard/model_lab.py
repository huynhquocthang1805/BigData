"""Bounded, chronological experiments on one station's silver Parquet data."""
from __future__ import annotations

from io import BytesIO
from time import perf_counter

import joblib
import pandas as pd

from wq import contracts
from wq.evaluation import apply_mask, make_mask, score_imputation
from wq.io import read_silver
from wq.models.baselines import AnnualImputer, LOCFImputer, WindowImputer
from batch.annual_features import OUTPUT
from wq.tuning import load
from wq.models.forecast_experiment import FEATURES, evaluate_forecast
from wq.models.imputers_tv3 import KalmanImputer
from wq.models.adversarial import AdversarialImputer, METHODS


def train_station(station: str, split: str, task: str, missing_type: str, missing_rate: float,
                  target: str = "dissolved_oxygen", *, selected=None, seed=42, block_steps=(4, 96),
                  period=None, progress=None, lake=None):
    if split not in ("valid", "test"):
        raise ValueError("Chọn valid hoặc test.")
    from dashboard.station_catalog import station_profile
    windows, _ = station_profile(station, lake)
    start, end = windows[split]
    if period is not None:
        if not start <= period[0] < period[1] <= end:
            raise ValueError("Khoảng đánh giá nằm ngoài tập đã chọn.")
        start, end = period
    train = read_silver([station], *windows["train"], lake=lake)
    evaluation = read_silver([station], start, end, lake=lake)
    if train.empty or evaluation.empty:
        raise ValueError("Trạm cần có dữ liệu Silver trong cả giai đoạn huấn luyện và đánh giá.")

    config = load()
    if task == "imputation":
        mask = make_mask(evaluation, missing_rate, missing_type, seed=seed, block_steps=block_steps)
        masked = apply_mask(evaluation, mask)
        scores = []
        models = [LOCFImputer(), WindowImputer("ewm", config.window),
                  WindowImputer("rolling_median", config.window), KalmanImputer()]
        if OUTPUT.is_file():
            models.append(AnnualImputer(config.year_decay))
        models.extend(AdversarialImputer(m, steps=config.gan_steps, lr=config.gan_lr,
                                         top_k=config.pearson_k, seed=seed) for m in METHODS)
        if selected is not None:
            models = [m for m in models if m.name in selected]
        if not models:
            raise ValueError("Chọn ít nhất một mô hình có sẵn.")
        preview = evaluation[["ts", target]].rename(columns={target: "observed"}).copy()
        preview["masked"] = mask[target]
        artifacts = {}
        for i, model in enumerate(models):
            if progress:
                progress(i, len(models), model.name)
            started = perf_counter()
            model.fit(train)
            if model.name in METHODS and windows != contracts.SPLITS:
                model.stations_[station].available_from = windows["valid"][0]
            fit_s = perf_counter() - started
            started = perf_counter()
            predictions = model.transform(masked)
            transform_s = perf_counter() - started
            preview[model.name] = predictions[target].where(mask[target])
            artifacts[model.name] = _serialize(model)
            score = score_imputation(evaluation, predictions, mask, contracts.CORE_VARIABLES)
            scores.append(score.assign(
                model=model.name, fit_s=fit_s, transform_s=transform_s, missing_type=missing_type,
                missing_rate=missing_rate, seed=seed, start=start, end_exclusive=end,
                gan_steps=config.gan_steps if model.name in METHODS else float("nan"),
                gan_lr=config.gan_lr if model.name in METHODS else float("nan"),
                pearson_k=config.pearson_k if model.name == "pgain" else float("nan"),
                block_steps=str(block_steps) if missing_type == "block" else None,
            ))
        result = pd.concat(scores, ignore_index=True)
        if not result["n_scored"].any():
            raise ValueError("Không đủ điểm quan trắc để chấm điểm điền khuyết.")
        result["coverage_pct"] = 100 * result.n_scored.div(result.n_masked.where(result.n_masked.gt(0)))
        return result.assign(station_id=station, split=split), preview, artifacts

    scores, preview, estimators = evaluate_forecast(train, evaluation, target=target, include_preview=True,
                                                    alpha=config.ridge_alpha)
    scores["ridge_alpha"] = config.ridge_alpha
    if scores.empty:
        raise ValueError(f"Trạm chưa đủ số đo {contracts.LABELS_VI[target]} để huấn luyện và chấm dự báo.")
    artifact = {"station_id": station, "target": target,
                "features": FEATURES, "estimators_by_horizon_min": estimators}
    return scores.assign(station_id=station, target=target, unit=contracts.UNITS[target], split=split), preview, _serialize(artifact)


def _serialize(model) -> bytes:
    buffer = BytesIO()
    joblib.dump(model, buffer)
    return buffer.getvalue()
