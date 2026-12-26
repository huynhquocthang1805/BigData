"""Issue one forecast per active station while the live producer waits for USGS."""
import pandas as pd
import psycopg

from streaming.stream_processor import PRED_COLUMNS, make_forecast_fn
from wq import contracts
from wq.config import get_settings
from wq.db import upsert_sql


def main():
    settings = get_settings()
    if settings.topic_raw != "wq.sensor.live":
        raise SystemExit("Requires the live Compose overlay")
    forecast = make_forecast_fn(settings.forecaster, live=True)
    sql = upsert_sql("predictions", PRED_COLUMNS,
                     ["station_id", "target", "issued_at", "horizon_min", "model"], update_columns=[])
    with psycopg.connect(settings.pg_dsn) as conn:
        cols = contracts.MEASUREMENT_COLUMNS
        rows = conn.execute(f"""
            SELECT {', '.join(cols)} FROM measurements_imputed
            WHERE ts >= (SELECT max(ts) FROM measurements_imputed) - %s * interval '1 hour'
            ORDER BY station_id, ts""", (settings.history_hours,)).fetchall()
        results = []
        for _, group in pd.DataFrame(rows, columns=cols).groupby("station_id"):
            results.extend(forecast(group).itertuples(index=False, name=None))
        with conn.cursor() as cur:
            cur.executemany(sql, results)
            print(f"{len(results)} predictions, {cur.rowcount} inserted")


if __name__ == "__main__":
    main()
