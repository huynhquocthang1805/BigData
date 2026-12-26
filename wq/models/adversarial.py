"""Station-specific adversarial imputers, CPU training and inference with NumPy.

GAN uses a conditional row discriminator. GAIN uses mask discrimination with
hints. PGAIN adapts Pearson-based sensor selection to one station's channels.
The generator estimates corrections to a past-only reference level.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy.special import expit

from wq import contracts
from wq.models.base import BaseImputer

METHODS = ("gan", "gain", "pgain")


def _network(inputs, hidden, outputs, rng):
    return [rng.normal(0, np.sqrt(2 / (inputs + hidden)), (inputs, hidden)),
            np.zeros(hidden), rng.normal(0, .05, (hidden, outputs)), np.zeros(outputs)]


def _forward(params, x):
    w, b, v, c = params
    h = np.tanh(x @ w + b)
    return h @ v + c, (x, h)


def _backward(params, cache, grad):
    x, h = cache
    delta = (grad @ params[2].T) * (1 - h ** 2)
    return delta @ params[0].T, [x.T @ delta, delta.sum(0), h.T @ grad, grad.sum(0)]


class _Adam:
    def __init__(self, params, lr):
        self.params = params
        self.lr = lr
        self.m = [np.zeros_like(p) for p in params]
        self.v = [np.zeros_like(p) for p in params]
        self.step = 0

    def update(self, grads):
        self.step += 1
        for p, m, v, grad in zip(self.params, self.m, self.v, grads, strict=True):
            m *= .9
            m += .1 * grad
            v *= .999
            v += .001 * grad ** 2
            p -= self.lr * (m / (1 - .9 ** self.step)) / (np.sqrt(v / (1 - .999 ** self.step)) + 1e-8)


@dataclass
class StationModel:
    columns: list[str]
    minimum: np.ndarray
    span: np.ndarray
    median: np.ndarray
    neighbors: np.ndarray
    generator: list[np.ndarray]
    losses: list[tuple[float, float]]
    available_from: str | None = None


def _inputs(x, visible, lag, phase, neighbors, noise):
    # One row per (time, target). Sensor selection differs for each target.
    n, d = x.shape
    values = np.where(visible, x, noise)
    return np.concatenate([values[:, neighbors], visible[:, neighbors], lag[:, :, None],
                           np.broadcast_to(phase[:, None, :], (n, d, 4)),
                           np.broadcast_to(np.eye(d), (n, d, d))], axis=2).reshape(n * d, -1)


def _features(group, state):
    values = (group[state.columns] - state.minimum) / np.where(state.span > 0, state.span, 1.)
    time = pd.to_datetime(group.ts, utc=True)
    cycle = 2 * np.pi * (time.dt.hour + time.dt.minute / 60) / 24
    year = 2 * np.pi * (time.dt.dayofyear - 1) / 365.25
    phase = np.column_stack([np.sin(cycle), np.cos(cycle), np.sin(year), np.cos(year)])
    lag = values.ffill().shift(1).to_numpy(float)
    return values.to_numpy(float), np.where(np.isfinite(lag), lag, state.median), phase


def _discriminate(method, model, real, fake, visible, known, rng):
    # Only artificially hidden observations have real counterparts for the row GAN.
    if method == "gan":
        condition = np.column_stack([visible, known])
        data = np.vstack([np.column_stack([real, condition]), np.column_stack([fake, condition])])
        labels = np.repeat([[1.], [0.]], len(real), axis=0)
        weight = np.ones_like(labels)
    else:
        reveal = rng.random(visible.shape) < .8
        reveal[np.arange(len(real)), rng.integers(real.shape[1], size=len(real))] = False
        hint = np.where(reveal, visible, .5)
        data = np.column_stack([fake, hint])
        labels, weight = visible.astype(float), ~reveal
    logits, cache = _forward(model.params, data)
    divisor = weight.sum()
    loss = (weight * (np.logaddexp(0, logits) - labels * logits)).sum() / divisor
    _, gradients = _backward(model.params, cache, (expit(logits) - labels) * weight / divisor)
    model.update(gradients)
    # Non-saturating generator loss through the updated, frozen discriminator.
    logits, cache = _forward(model.params, data[-len(fake):])
    adversarial = np.ones_like(logits) if method == "gan" else weight & ~visible
    derivative, _ = _backward(model.params, cache, (expit(logits) - 1) * adversarial / max(1, adversarial.sum()))
    return derivative[:, :real.shape[1]], float(loss)


class AdversarialImputer(BaseImputer):
    causal = True
    variables = contracts.CORE_VARIABLES

    def __init__(self, method="gain", steps=300, hidden=32, lr=.002, top_k=2, seed=42):
        if method not in METHODS or not (1 <= steps <= 5000 and 4 <= hidden <= 128 and
                                        0 < lr <= .1 and 1 <= top_k <= len(self.variables)):
            raise ValueError("Invalid adversarial imputer settings")
        self.name = method
        self.steps, self.hidden, self.lr, self.top_k, self.seed = steps, hidden, lr, top_k, seed
        self.stations_ = {}

    def fit(self, df):
        self.stations_ = {}
        for station, rows in df.groupby("station_id"):
            group = rows.sort_values("ts")
            cols = [c for c in self.variables if c in group and group[c].count() >= 32]
            if not cols:
                continue
            rng = np.random.default_rng(self.seed)
            frame = group[cols]
            low = frame.min().to_numpy()
            span = frame.max().to_numpy() - low
            median = (frame.median().to_numpy() - low) / np.where(span > 0, span, 1.)
            d = len(cols)
            if self.name == "pgain":
                corr = frame.corr(min_periods=16).abs().fillna(0).to_numpy(copy=True)
                np.fill_diagonal(corr, 2.)
                neighbors = np.argsort(-corr, axis=1, kind="stable")[:, :1 + self.top_k]
            else:
                neighbors = np.tile(np.arange(d), (d, 1))
            generator = _network(2 * neighbors.shape[1] + 5 + d, self.hidden, 1, rng)
            state = StationModel(cols, low, span, median, neighbors, generator, [])
            self._train(group, state, rng)
            self.stations_[station] = state
        if not self.stations_:
            raise ValueError("Cần ít nhất 32 số đo cho một chỉ số trong tập huấn luyện.")
        return self

    def _train(self, group, state, rng):
        x, lag, phase = _features(group, state)
        d = x.shape[1]
        rows = np.flatnonzero(np.isfinite(x).any(axis=1))
        gen = _Adam(state.generator, self.lr)
        disc = _Adam(_network(3 * d if self.name == "gan" else 2 * d, self.hidden,
                              1 if self.name == "gan" else d, rng), self.lr)
        for _ in range(self.steps):
            idx = rng.choice(rows, size=min(len(rows), 96))
            known = np.isfinite(x[idx])
            hidden = known & (rng.random(known.shape) < .25)
            hidden[np.arange(len(idx)), (rng.random(known.shape) * known).argmax(1)] = True
            visible = known & ~hidden
            # Also train on stale references, matching contiguous outages at inference.
            prior = np.maximum(0, idx - rng.integers(0, 96, len(idx)))
            base = np.where(rng.random(known.shape) < .5, lag[idx], lag[prior])
            real = np.where(known, x[idx], base)
            features = _inputs(real, visible, base, phase[idx], state.neighbors,
                               rng.uniform(0, .01, known.shape))
            correction, cache = _forward(gen.params, features)
            generated = base + correction.reshape(real.shape)
            fake = np.where(visible, real, generated)
            # Give the GAN identical placeholders in both rows for naturally missing entries.
            reference = np.where(known, real, fake)
            adversary, d_loss = _discriminate(self.name, disc, reference, fake, visible, known, rng)
            weight = hidden.astype(float) + .1 * visible
            error = generated - real
            gradient = 2 * weight * error / weight.sum() + .01 * adversary * (~visible if self.name != "gan" else hidden)
            _, gradients = _backward(gen.params, cache, gradient.reshape(-1, 1))
            gen.update(gradients)
            state.losses.append((float((weight * error ** 2).sum() / weight.sum()), d_loss))

    def transform(self, df):
        if not self.stations_:
            raise ValueError("Fit the imputer on training observations first")
        out = df.copy()
        for station, rows in df.groupby("station_id"):
            state = self.stations_.get(station)
            if state is None:
                continue
            group = rows.sort_values("ts").reindex(columns=["ts", *state.columns])
            x, lag, phase = _features(group, state)
            missing = ~np.isfinite(x)
            if state.available_from:
                eligible = pd.to_datetime(group.ts, utc=True) >= pd.Timestamp(state.available_from, tz="UTC")
                missing &= eligible.to_numpy()[:, None]
            restored = group[state.columns].to_numpy(dtype=float, copy=True)
            for start in range(0, len(group), 1024):
                sl = slice(start, start + 1024)
                if not missing[sl].any():
                    continue
                inputs = _inputs(x[sl], np.isfinite(x[sl]), lag[sl], phase[sl], state.neighbors, .005)
                correction, _ = _forward(state.generator, inputs)
                normalized = lag[sl] + correction.reshape(lag[sl].shape)
                values = state.minimum + normalized.clip(0, 1) * state.span
                restored[sl] = np.where(missing[sl], values, restored[sl])
            for j, col in enumerate(state.columns):
                if col in out and missing[:, j].any():
                    gaps = missing[:, j]
                    out.loc[group.index[gaps], col] = restored[gaps, j]
        return out
