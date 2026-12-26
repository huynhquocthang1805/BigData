"""Chronological, pooled-station benchmark for the three assignment targets."""
import argparse
import json
from pathlib import Path
from tempfile import TemporaryFile

import numpy as np
import pandas as pd
import torch
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from torch import nn

from wq.contracts import SPLITS

LOOKBACK = {"pH": 24, "WQI": 7, "COD": 3}
HORIZON = {"pH": "1 giờ", "WQI": "1 ngày", "COD": "3 tháng"}
COD_SPLITS = {"train": ("2017-01-01", "2021-01-01"), "valid": ("2021-01-01", "2022-01-01"),
              "test": ("2022-01-01", "2023-01-01")}
MODELS = ["Persistence", "Random Forest", "GRU"]
OUTPUT = Path("docs/report/three_targets")
SEED = 42


def station_windows(series, target):
    """Match exact target times within each station. COD histories retain elapsed months."""
    width = LOOKBACK[target]
    for station, group in series.groupby("station_id"):
        s = group.set_index("ts")["value"].sort_index().dropna()
        if not s.index.is_unique:
            raise ValueError(f"Duplicate observation at {station}")
        if target == "COD":
            future = s.index + pd.DateOffset(months=3)
            age = s.index.year.to_numpy() * 12 + s.index.month.to_numpy()
        else:
            step = pd.Timedelta(hours=1) if target == "pH" else pd.Timedelta(days=1)
            s = s.asfreq(step)
            future = s.index + step
            age = np.arange(len(s))
        if len(s) < width:
            continue
        values = np.lib.stride_tricks.sliding_window_view(s.to_numpy(dtype="float32"), width)
        times = np.lib.stride_tricks.sliding_window_view(age, width)
        end = s.index[width - 1:]
        future = future[width - 1:]
        y = s.reindex(future).to_numpy()
        valid = np.isfinite(values).all(axis=1) & np.isfinite(y)
        if valid.any():
            elapsed = times[:, -1:] - times
            x = np.stack([values[valid], elapsed[valid]], axis=2).astype("float32")
            yield x, pd.DataFrame({"station_id": str(station), "origin": end[valid],
                                   "ts": future[valid], "actual": y[valid]})


def windows(series, target, backing=None):
    # Write one station at a time. A full pH matrix can exceed the available Colab RAM.
    batches, keys = [], []
    used = 0
    if backing is not None and len(series):
        matrix = np.memmap(backing, mode="w+", dtype="float32", shape=(len(series), LOOKBACK[target], 2))
    for x, k in station_windows(series, target):
        if backing is None:
            batches.append(x)
        else:
            matrix[used:used+len(x)] = x
            used += len(x)
        keys.append(k)
    if not keys:
        raise ValueError(f"No observed history and exact future label for {target}")
    return (np.concatenate(batches) if backing is None else matrix[:used]), pd.concat(keys, ignore_index=True)


def batched_predict(predict, x, indices):
    return np.concatenate([predict(x[indices[start:start+4096]]) for start in range(0, len(indices), 4096)])


def train_indices(ids, keys):
    if len(ids) <= 20000:
        return ids
    rng = np.random.default_rng(SEED)
    by_station = keys.loc[ids, "station_id"].groupby(keys.loc[ids, "station_id"], sort=True)
    reserved = np.array([rng.choice(group.index) for _, group in by_station])
    rest = rng.choice(np.setdiff1d(ids, reserved), 20000 - len(reserved), replace=False)
    return np.sort(np.concatenate([reserved, rest]))


class ResidualGRU(nn.Module):
    def __init__(self):
        super().__init__()
        self.gru = nn.GRU(2, 16, batch_first=True)
        self.head = nn.Linear(16, 1)

    def forward(self, x):
        _, hidden = self.gru(x)
        return x[:, -1, 0] + self.head(hidden[-1]).squeeze(-1)


def tune_gru(x, y, all_x, valid_ids, truth):
    """Choose the epoch by validation RMSE. Scaling is fitted on training windows."""
    import copy
    mu = x.mean(axis=(0, 1))
    scale = np.maximum(x.std(axis=(0, 1)), 1e-6)
    def tensor(a):
        return torch.from_numpy(((a - mu) / scale).astype("float32"))
    train = tensor(x)
    labels = torch.tensor((y - mu[0]) / scale[0], dtype=torch.float32)
    net = ResidualGRU()
    optimizer = torch.optim.Adam(net.parameters(), lr=0.003)
    def predict(a):
        with torch.no_grad():
            return np.concatenate([net(part).numpy() for part in tensor(a).split(1024)]) * scale[0] + mu[0]
    best, history = np.inf, []
    for epoch in range(1, 13):
        for idx in torch.randperm(len(train)).split(256):
            optimizer.zero_grad()
            loss = nn.functional.mse_loss(net(train[idx]), labels[idx])
            loss.backward()
            optimizer.step()
        error = float(np.sqrt(mean_squared_error(truth, batched_predict(predict, all_x, valid_ids))))
        history.append((epoch, error))
        if error < best:
            best, selected, state = error, epoch, copy.deepcopy(net.state_dict())
    net.load_state_dict(state)
    return predict, selected, history


def forest_features(x):
    v = x[:, :, 0]
    return np.column_stack([v, x[:, :, 1], v.mean(axis=1), v.std(axis=1), v[:, -1] - v[:, 0]])


def run(inputs, out=OUTPUT):
    inputs, out = Path(inputs), Path(out)
    inventory = pd.read_csv(inputs / "silver_stations.csv")
    catalog = Path(__file__).resolve().parents[1] / "config/stations_large.json"
    expected = {s["station_id"] for s in json.loads(catalog.read_text("utf-8"))["stations"]}
    if len(inventory) != 235 or set(inventory.station_id) != expected:
        raise ValueError("The input inventory must match the 235-station Silver catalog.")
    out.mkdir(parents=True, exist_ok=True)
    torch.set_num_threads(2)
    scores, tuning, coverage, station_counts, predictions = [], [], [], [], []
    for target in LOOKBACK:
        print(f"Training {target}", flush=True)
        series = pd.read_parquet(inputs / target)
        series["ts"] = pd.to_datetime(series.ts, utc=True).dt.tz_localize(None)
        backing = TemporaryFile()
        x, keys = windows(series, target, backing)
        splits = COD_SPLITS if target == "COD" else SPLITS
        sets = {}
        for split, (lo, hi) in splits.items():
            ids = np.flatnonzero((keys.origin >= lo) & (keys.ts < hi))
            if not ids.size:
                raise ValueError(f"No {split} windows for {target}")
            observed = series[series.ts.between(lo, hi, inclusive="left")]
            used = ids
            if split == "train" and len(ids) > 20000:
                used = train_indices(ids, keys)
            coverage.append(dict(target=target, split=split, start=lo, end_exclusive=hi,
                                 observed=len(observed), eligible=len(ids), used=len(used),
                                 stations=keys.iloc[used].station_id.nunique()))
            station_ids = inventory.station_id if target != "COD" else series.station_id.unique()
            counts = pd.DataFrame({
                "observed": observed.station_id.value_counts(),
                "eligible": keys.station_id.iloc[ids].value_counts(),
                "used": keys.station_id.iloc[used].value_counts(),
            }).reindex(station_ids).fillna(0).astype("int64")
            station_counts.append(counts.rename_axis("station_id").reset_index().assign(target=target, split=split))
            sets[split] = used
        train, valid, test = (sets[k] for k in ("train", "valid", "test"))
        y = keys.actual.to_numpy()
        ftrain = forest_features(x[train])
        best = np.inf
        for depth in (5, 10):
            model = RandomForestRegressor(n_estimators=64, max_depth=depth, min_samples_leaf=4,
                                          n_jobs=2, random_state=SEED)
            model.fit(ftrain, y[train])
            estimate = batched_predict(lambda batch: model.predict(forest_features(batch)), x, valid)
            rmse = float(np.sqrt(mean_squared_error(y[valid], estimate)))
            tuning.append((target, "Random Forest", "depth", depth, rmse))
            if rmse < best:
                forest, best, best_depth = model, rmse, depth
        torch.manual_seed(SEED)
        gru, epoch, history = tune_gru(x[train], y[train], x, valid, y[valid])
        tuning.extend((target, "GRU", "epoch", e, err) for e, err in history)
        frame = keys.iloc[test].copy()
        frame.insert(0, "target", target)
        frame["Persistence"] = x[test, -1, 0]
        frame["Random Forest"] = batched_predict(lambda batch: forest.predict(forest_features(batch)), x, test)
        frame["GRU"] = batched_predict(gru, x, test)
        for model, setting in zip(MODELS, ["last", f"depth={best_depth}", f"epoch={epoch}"]):
            scores.append(dict(target=target, horizon=HORIZON[target], model=model, setting=setting,
                               n=len(frame), stations=frame.station_id.nunique(),
                               mae=mean_absolute_error(frame.actual, frame[model]),
                               rmse=np.sqrt(mean_squared_error(frame.actual, frame[model])),
                               r2=r2_score(frame.actual, frame[model])))
        predictions.append(frame)
        del x
        backing.close()
        if target == "WQI":
            lo, hi = splits["test"]
            series.loc[series.ts.between(lo, hi, inclusive="left")].sort_values(["ts", "station_id"]).to_csv(
                out / "wqi_daily.csv.gz", index=False)
    pd.DataFrame(scores).to_csv(out / "scores.csv", index=False)
    pd.DataFrame(coverage).to_csv(out / "coverage.csv", index=False)
    pd.concat(station_counts, ignore_index=True).to_csv(out / "coverage_stations.csv", index=False)
    pd.DataFrame(tuning, columns=["target", "model", "parameter", "value", "valid_rmse"]).to_csv(
        out / "validation.csv", index=False)
    pd.concat(predictions).to_parquet(out / "predictions.parquet", index=False)
    pd.read_csv(inputs / "qc.csv").to_csv(out / "qc.csv", index=False)
    inventory.to_csv(out / "silver_stations.csv", index=False)
    return pd.DataFrame(scores)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--inputs", type=Path, default=Path("data/forecast_inputs_235"))
    ap.add_argument("--out", type=Path, default=OUTPUT)
    args = ap.parse_args()
    result = run(args.inputs, args.out)
    print(result.drop(columns="horizon").to_string(index=False))
