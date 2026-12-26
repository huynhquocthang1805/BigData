"""Review measurements already present in the serving database in bounded, idempotent batches."""
from datetime import timedelta

from wq.db import connect
from wq.hydrology import OUTPUT, record
from wq.tuning import load


def main():
    if not OUTPUT.is_file():
        raise SystemExit("Run python -m batch.annual_features first")
    with connect() as conn:
        rows = conn.execute("""SELECT station_id,min(ts),max(ts) FROM measurements
                               WHERE discharge IS NOT NULL GROUP BY station_id""").fetchall()
        count = 0
        config = load()
        for station, start, end in rows:
            while start <= end:
                until = min(start + timedelta(days=30), end)
                count += record(conn, [station], start, until, config)
                start = until + timedelta(minutes=15)
            conn.commit()
        print(f"{len(rows)} stations with flow readings, {count} new alerts")


if __name__ == "__main__":
    main()
