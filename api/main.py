"""REST API (FastAPI) phục vụ dashboard và hệ thống bên ngoài. Tài liệu tương tác: http://localhost:8000/docs

Thiết kế: API chỉ ĐỌC từ PostgreSQL (do Spark Streaming ghi) + một endpoint dự báo theo yêu cầu
(on-demand) gọi đúng interface mô hình mà streaming dùng => một mô hình, hai đường phục vụ.
"""
from __future__ import annotations

from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
from threading import Lock
from time import monotonic

import pandas as pd
from fastapi import FastAPI, HTTPException, Query
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

from wq import contracts
from wq.config import get_settings

settings = get_settings()
pool = ConnectionPool(settings.pg_dsn, min_size=1, max_size=8, open=False, kwargs={"row_factory": dict_row})
VARS = contracts.VARIABLE_NAMES


@asynccontextmanager
async def lifespan(_app: FastAPI):
    pool.open(wait=False)
    yield
    pool.close()


app = FastAPI(
    title="Water Quality Monitoring API",
    version=contracts.CONTRACT_VERSION,
    description="Giám sát, điền khuyết và dự báo chất lượng nước từ dữ liệu cảm biến USGS (Kafka + Spark).",
    lifespan=lifespan,
)


def q(sql: str, params: tuple | dict = ()) -> list[dict]:
    with pool.connection() as conn:
        return conn.execute(sql, params).fetchall()


def _check_param(name: str) -> str:
    if name not in VARS:
        raise HTTPException(400, f"parameter phải thuộc {VARS}")
    return name


def _window(station_id: str | None, start: datetime | None, end: datetime | None, days: float) -> tuple[datetime, datetime]:
    """Mặc định: `days` ngày gần nhất TÍNH THEO DỮ LIỆU (dữ liệu phát lại là quá khứ, không theo giờ hệ thống)."""
    if start is not None:
        start = start.replace(tzinfo=start.tzinfo or timezone.utc)
    if end is not None:
        end = end.replace(tzinfo=end.tzinfo or timezone.utc)
    if end is None:
        row = q("SELECT max(ts) AS m FROM measurements WHERE (%(s)s::text IS NULL OR station_id = %(s)s)",
                {"s": station_id})
        end = row[0]["m"] or datetime.now(timezone.utc)
    if start is None:
        start = end - timedelta(days=days)
    if start > end:
        raise HTTPException(400, "Thời điểm bắt đầu phải trước thời điểm kết thúc.")
    return start, end


@app.get("/health", tags=["system"])
def health():
    try:
        q("SELECT 1 AS ok")
        return {"status": "ok", "db": True, "contract_version": contracts.CONTRACT_VERSION}
    except Exception as e:  # noqa: BLE001
        raise HTTPException(503, f"database unavailable: {e}") from e


@app.get("/meta", tags=["system"])
def meta():
    """Thông tin contract: biến, đơn vị, ngưỡng cảnh báo, horizon dự báo."""
    return {
        "variables": [{"name": v.name, "unit": v.unit, "label": v.label_vi, "usgs_code": v.usgs_code}
                      for v in contracts.VARIABLES],
        "alert_rules": [r.__dict__ for r in contracts.ALERT_RULES],
        "forecast_targets": contracts.FORECAST_TARGETS,
        "on_demand_targets": VARS,
        "forecast_horizons_min": [h * contracts.FREQ_MINUTES for h in contracts.FORECAST_HORIZONS_STEPS],
        "freq_minutes": contracts.FREQ_MINUTES,
    }


@app.get("/stations", tags=["monitoring"])
def stations():
    """Danh sách trạm + bản ghi mới nhất của từng trạm."""
    return q(f"""
        SELECT s.*, m.ts AS last_ts, {", ".join(f"m.{v}" for v in VARS)},
               (SELECT min(ts) FROM measurements x WHERE x.station_id=s.station_id) AS first_ts,
               (SELECT count(*) FROM alerts a WHERE a.station_id = s.station_id
                  AND a.ts > m.ts - interval '24 hours') AS alerts_24h
        FROM stations s
        LEFT JOIN LATERAL (SELECT * FROM measurements x WHERE x.station_id = s.station_id
                           ORDER BY ts DESC LIMIT 1) m ON true
        ORDER BY s.station_id""")


@app.get("/stations/{station_id}/latest", tags=["monitoring"])
def station_latest(station_id: str):
    raw = q("SELECT * FROM measurements WHERE station_id = %s ORDER BY ts DESC LIMIT 1", (station_id,))
    if not raw:
        raise HTTPException(404, "Chưa có dữ liệu cho trạm này")
    imp = q("SELECT * FROM measurements_imputed WHERE station_id = %s ORDER BY ts DESC LIMIT 1", (station_id,))
    return {"raw": raw[0], "imputed": imp[0] if imp else None}


@app.get("/measurements", tags=["monitoring"])
def measurements(station_id: str, start: datetime | None = None, end: datetime | None = None,
                 days: float = Query(7, gt=0, le=366), source: str = Query("raw", pattern="^(raw|imputed)$"),
                 limit: int = Query(20000, gt=0, le=200000)):
    """Chuỗi thời gian 15 phút. source=raw (đã QC) hoặc imputed (đã điền khuyết, kèm imputed_mask)."""
    start, end = _window(station_id, start, end, days)
    table = "measurements" if source == "raw" else "measurements_imputed"
    extra = "qc_flags" if source == "raw" else "imputed_mask, method"
    return q(f"""SELECT station_id, ts, {", ".join(VARS)}, {extra} FROM {table}
                 WHERE station_id = %s AND ts BETWEEN %s AND %s ORDER BY ts LIMIT %s""",
             (station_id, start, end, limit))


@app.get("/measurements/hourly", tags=["monitoring"])
def hourly(station_id: str, parameter: str, start: datetime | None = None, end: datetime | None = None,
           days: float = Query(30, gt=0, le=366)):
    """Tổng hợp theo giờ do Spark tính bằng window + watermark."""
    _check_param(parameter)
    start, end = _window(station_id, start, end, days)
    return q("""SELECT * FROM measurements_hourly WHERE station_id = %s AND parameter = %s
                AND window_start BETWEEN %s AND %s ORDER BY window_start""", (station_id, parameter, start, end))


@app.get("/predictions/latest", tags=["prediction"])
def predictions_latest(station_id: str, target: str = "dissolved_oxygen"):
    """Bản dự báo mới nhất (mọi horizon) của mỗi mô hình."""
    _check_param(target)
    return q("""SELECT p.* FROM predictions p
                JOIN (SELECT model, max(issued_at) AS mi FROM predictions
                      WHERE station_id = %(s)s AND target = %(t)s GROUP BY model) l
                  ON p.model = l.model AND p.issued_at = l.mi
                WHERE p.station_id = %(s)s AND p.target = %(t)s ORDER BY p.model, p.horizon_min""",
             {"s": station_id, "t": target})


@app.get("/predictions", tags=["prediction"])
def predictions(station_id: str, target: str = "dissolved_oxygen", horizon_min: int = 60,
                start: datetime | None = None, end: datetime | None = None, days: float = Query(7, gt=0, le=366)):
    """Chuỗi dự báo theo target_ts cho 1 horizon, kèm giá trị thực (y_true) nếu đã quan sát được."""
    _check_param(target)
    extra = timedelta(days=1) if end is None else timedelta(0)
    start, end = _window(station_id, start, end, days)
    return q(f"""SELECT p.target_ts, p.issued_at, p.y_pred, p.model, m.{target} AS y_true
                 FROM predictions p LEFT JOIN measurements m ON m.station_id = p.station_id AND m.ts = p.target_ts
                 WHERE p.station_id = %s AND p.target = %s AND p.horizon_min = %s
                   AND p.target_ts BETWEEN %s AND %s ORDER BY p.target_ts""",
             (station_id, target, horizon_min, start, end + extra))


@app.get("/predictions/accuracy", tags=["prediction"])
def predictions_accuracy(target: str = "dissolved_oxygen", station_id: str | None = None,
                         start: datetime | None = None, end: datetime | None = None, days: float | None = None):
    """Đánh giá ONLINE: so dự báo với giá trị thực đến sau đó (MAE, RMSE theo mô hình x horizon)."""
    _check_param(target)
    if days is not None:
        if not 0 < days <= 366:
            raise HTTPException(400, "Số ngày phải lớn hơn 0 và tối đa 366.")
        start, end = _window(station_id, start, end, days)
    return q(f"""SELECT p.model, p.horizon_min, count(*) AS n,
                        avg(abs(p.y_pred - m.{target})) AS mae,
                        sqrt(avg(power(p.y_pred - m.{target}, 2))) AS rmse
                 FROM predictions p JOIN measurements m ON m.station_id = p.station_id AND m.ts = p.target_ts
                 WHERE p.target = %(t)s AND m.{target} IS NOT NULL
                   AND (%(s)s::text IS NULL OR p.station_id = %(s)s)
                   AND (%(start)s::timestamptz IS NULL OR p.target_ts >= %(start)s)
                   AND (%(end)s::timestamptz IS NULL OR p.target_ts <= %(end)s)
                 GROUP BY p.model, p.horizon_min ORDER BY p.model, p.horizon_min""",
             {"t": target, "s": station_id, "start": start, "end": end})


_RECENT_HISTORY = """FROM measurements WHERE station_id = %(s)s
    AND ts <= coalesce(%(at)s::timestamptz, 'infinity'::timestamptz)
    AND ts > coalesce(%(at)s::timestamptz, (SELECT max(ts) FROM measurements WHERE station_id = %(s)s))
             - make_interval(hours => %(h)s)"""


@app.get("/stations/{station_id}/forecast-options", tags=["prediction"])
def forecast_options(station_id: str, history_hours: int = Query(48, ge=6, le=720), at: datetime | None = None):
    """Quan trắc cuối của từng cảm biến trong cửa sổ lịch sử của trạm."""
    columns = ", ".join(f"max(ts) FILTER (WHERE {v} IS NOT NULL) AS {v}" for v in VARS)
    last = q(f"SELECT {columns} {_RECENT_HISTORY}", {"s": station_id, "h": history_hours, "at": at})[0]
    return {"history_hours": history_hours, "last_observed_at": {v: ts for v, ts in last.items() if ts is not None}}


@app.get("/stations/{station_id}/forecast", tags=["prediction"])
def forecast_on_demand(station_id: str, model: str | None = None, history_hours: int = Query(48, ge=6, le=720),
                       target: str = "dissolved_oxygen", at: datetime | None = None):
    """Dự báo DO bằng cấu hình phục vụ, hoặc dự báo một cảm biến có quan trắc tại trạm."""
    from wq.models.registry import load_forecaster
    from wq import tuning
    from wq.timeseries import regularize

    _check_param(target)
    is_do = target == "dissolved_oxygen"
    if not is_do and model not in (None, "persistence", "seasonal_naive"):
        raise HTTPException(400, "Thông số này hỗ trợ seasonal_naive và persistence trong dự báo theo yêu cầu.")
    rows = q(f"SELECT station_id, ts, {', '.join(VARS)} {_RECENT_HISTORY} ORDER BY ts",
             {"s": station_id, "h": history_hours, "at": at})
    if not rows:
        raise HTTPException(404, "Chưa có dữ liệu cho trạm này")
    try:
        imputer = tuning.configured_imputer(settings.imputer, tuning.load())
        forecaster = load_forecaster(model or (settings.forecaster if is_do else "seasonal_naive"))
    except (ValueError, TypeError) as e:
        raise HTTPException(400, str(e)) from e
    history = regularize(pd.DataFrame(rows))
    observed = history.loc[history[target].notna(), "ts"]
    last_observed = None if observed.empty else observed.iloc[-1]
    if last_observed is not None:
        history = history.loc[history.ts <= last_observed]
    if not is_do:
        forecaster.targets = [target]
    predictions = []
    reason = None
    estimated = 0
    if last_observed is not None:
        filled = imputer.transform(history)
        if settings.topic_raw == "wq.sensor.live":
            from wq.live_history import supplement
            filled, estimated = supplement(filled, target, forecaster.name)
        preds = forecaster.predict(filled)
        if is_do and forecaster.name == "ridge" and preds.empty:
            if len(history) < forecaster.min_history_steps:
                reason = (f"Ridge cần {forecaster.min_history_steps} mốc cách nhau {contracts.FREQ_MINUTES} phút. "
                          f"Trạm hiện có {len(history)} mốc.")
            elif station_id not in forecaster.coefficients_:
                reason = "Ridge chưa có hệ số cho trạm này."
            else:
                reason = "Ridge thiếu giá trị oxy hòa tan ở các mốc cần thiết."
            if not model:
                forecaster = load_forecaster("persistence")
                estimated = 0
                preds = forecaster.predict(filled)
        if estimated:
            preds["model"] = forecaster.name + "_silver"
        predictions = preds.loc[preds.target == target].to_dict(orient="records")
    return {"target": target, "unit": contracts.UNITS[target], "last_observed_at": last_observed,
            "imputer": imputer.name, "forecaster": forecaster.name, "history_points": len(history),
            "silver_estimated_points": estimated, "fallback_reason": reason, "predictions": predictions}


@app.get("/alerts", tags=["monitoring"])
def alerts(station_id: str | None = None, severity: str | None = None, limit: int = Query(200, gt=0, le=5000),
           flow_only: bool = False, start: datetime | None = None, end: datetime | None = None,
           grouped: bool = False):
    query = """SELECT * FROM alerts WHERE (%(s)s::text IS NULL OR station_id = %(s)s)
                AND (%(v)s::text IS NULL OR severity = %(v)s)
                AND (NOT %(flow)s OR rule IN ('FLOW_SURGE','FLOW_LOW_6H'))
                AND (%(start)s::timestamptz IS NULL OR ts >= %(start)s)
                AND (%(end)s::timestamptz IS NULL OR ts <= %(end)s)"""
    if grouped:
        query = f"""WITH filtered AS ({query}), contiguous AS (
            SELECT *, ts - row_number() OVER (PARTITION BY station_id, parameter, rule ORDER BY ts)
                           * interval '15 minutes' AS run
            FROM filtered
        )
        SELECT min(ts) AS first_ts, max(ts) AS ts, station_id, parameter, rule, severity,
               count(*) AS samples, (array_agg(value ORDER BY ts DESC))[1] AS value,
               (array_agg(threshold ORDER BY ts DESC))[1] AS threshold,
               (array_agg(message ORDER BY ts DESC))[1] AS message
        FROM contiguous GROUP BY station_id, parameter, rule, severity, run"""
    return q(query + " ORDER BY ts DESC LIMIT %(l)s",
             {"s": station_id, "v": severity, "l": limit, "flow": flow_only, "start": start, "end": end})


_totals_lock = Lock()
_totals = None
_totals_expiry = 0.0


def pipeline_totals() -> dict:
    """Share the four full-table counts across simultaneous dashboard refreshes."""
    global _totals, _totals_expiry
    with _totals_lock:
        if _totals is None or monotonic() >= _totals_expiry:
            _totals = q("""SELECT (SELECT count(*) FROM measurements) AS measurements,
                                  (SELECT count(*) FROM measurements_imputed) AS imputed_rows,
                                  (SELECT count(*) FROM predictions) AS predictions,
                                  (SELECT count(*) FROM alerts) AS alerts,
                                  (SELECT max(ts) FROM measurements) AS max_event_time""")[0]
            _totals_expiry = monotonic() + 5
        return _totals


@app.get("/pipeline/metrics", tags=["system"])
def pipeline_metrics(limit: int = Query(200, gt=0, le=5000)):
    """Số liệu vận hành streaming: độ trễ end-to-end (batch_latency) + throughput (stream_progress)."""
    latency = q("SELECT * FROM batch_latency ORDER BY id DESC LIMIT %s", (limit,))
    progress = q("""SELECT id, query_name, batch_id, recorded_at, num_input_rows, input_rows_per_sec,
                           processed_rows_per_sec, trigger_ms, add_batch_ms, watermark, state_rows
                    FROM stream_progress ORDER BY id DESC LIMIT %s""", (limit,))
    return {"totals": pipeline_totals(), "latency": latency[::-1], "progress": progress[::-1]}
