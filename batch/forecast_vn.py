"""Evaluate and forecast a Vietnamese 15-minute sensor CSV, independently for each station."""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from wq import contracts
from wq.models.forecast_experiment import evaluate_forecast, training_features


def local_time(value):
    ts = pd.Timestamp(value)
    if pd.isna(ts):
        raise ValueError("Thiếu thời gian")
    return ts.tz_localize("Asia/Ho_Chi_Minh") if ts.tzinfo is None else ts.tz_convert("Asia/Ho_Chi_Minh")


def read_observations(path, target):
    data = pd.read_csv(path, usecols=["station_id", "ts", target], dtype={"station_id": "string"})
    data["station_id"] = data.station_id.str.strip()
    data["ts"] = data.ts.map(local_time)
    if data.empty or data.station_id.fillna("").eq("").any():
        raise ValueError("CSV rỗng hoặc thiếu mã trạm")
    if data.duplicated(["station_id", "ts"]).any() or not data.ts.eq(data.ts.dt.floor("15min")).all():
        raise ValueError("Mỗi trạm cần một dòng duy nhất trên mỗi mốc 15 phút")
    values = pd.to_numeric(data[target], errors="raise")
    if not values.dropna().between(*contracts.VALID_RANGES[target]).all():
        raise ValueError(f"Kiểm tra phạm vi và đơn vị {contracts.UNITS[target]} của {target}")
    data[target] = values
    return data.sort_values(["station_id", "ts"])


def estimate(data, target, valid_from, test_from):
    valid_from, test_from = local_time(valid_from), local_time(test_from)
    if valid_from >= test_from:
        raise ValueError("Ngày bắt đầu validation phải trước ngày bắt đầu test")
    results = []
    for station, frame in data.groupby("station_id"):
        train = frame[frame.ts < valid_from]
        valid = frame[(frame.ts >= valid_from) & (frame.ts < test_from)]
        test = frame[frame.ts >= test_from]
        if any(part[target].count() < contracts.STEPS_PER_DAY for part in (train, valid, test)):
            raise ValueError(f"{station}: thiếu lịch sử ở train, validation hoặc test")
        validation, _, _ = evaluate_forecast(train, valid, target=target)
        if validation.empty:
            raise ValueError(f"{station}: không có cửa sổ validation hợp lệ")
        selected = validation.loc[validation.groupby("horizon_min").rmse.idxmin()]
        scores, _, models = evaluate_forecast(train, test, target=target, include_preview=True)
        series = frame.set_index("ts")[target].dropna().asfreq(contracts.FREQ)
        for minutes in (h * contracts.FREQ_MINUTES for h in contracts.FORECAST_HORIZONS_STEPS):
            winner = selected[selected.horizon_min == minutes]
            if winner.empty or minutes not in models:
                raise ValueError(f"{station}: thiếu mẫu đánh giá cho kỳ {minutes} phút")
            model = winner.iloc[0].model
            score = scores[(scores.horizon_min == minutes) & (scores.model == model)].iloc[0]
            features = training_features(series, minutes // contracts.FREQ_MINUTES).tail(1)
            if model == "ridge":
                prediction = models[minutes].predict(features)[0] if features.notna().all().all() else np.nan
            else:
                prediction = features[model].iloc[0]
            issued = series.index[-1]
            results.append(dict(station_id=station, target=target, unit=contracts.UNITS[target],
                                issued_at=issued, target_ts=issued + pd.Timedelta(minutes=minutes),
                                horizon_min=minutes, model=model, prediction=prediction,
                                valid_rmse=winner.iloc[0].rmse, test_n=score.n_scored,
                                test_mae=score.mae, test_rmse=score.rmse))
    return pd.DataFrame(results)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--target", choices=contracts.CORE_VARIABLES, default="dissolved_oxygen")
    parser.add_argument("--valid-from", required=True)
    parser.add_argument("--test-from", required=True)
    parser.add_argument("--out", type=Path, default=Path("data/report/vn_forecast.csv"))
    args = parser.parse_args()
    if args.input.resolve() == args.out.resolve():
        parser.error("Chọn tệp kết quả khác tệp đầu vào")
    result = estimate(read_observations(args.input, args.target), args.target, args.valid_from, args.test_from)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    result.to_csv(args.out, index=False)
    print(result.to_string(index=False))
