"""Poll closed USGS time slots and publish station readings to the live Kafka topic."""
import argparse
import csv
import io
import json
import math
import time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlencode

from batch.qc_tv2 import QUALIFIER_REJECT
from ingestion.download_usgs import API_BASE, PAGE_LIMIT, _request
from wq import contracts
from wq.config import get_settings
from wq.io import core_station_ids

SLOT = timedelta(minutes=contracts.FREQ_MINUTES)
HOUR = timedelta(hours=1)


def floor_slot(ts):
    return ts.replace(minute=ts.minute // contracts.FREQ_MINUTES * contracts.FREQ_MINUTES,
                      second=0, microsecond=0)


def fetch_group(sites, start, end):
    fields = ["monitoring_location_id", "parameter_code", "time", "value", "qualifier"]
    query = urlencode({
        "f": "csv", "limit": PAGE_LIMIT, "skipGeometry": "true", "properties": ",".join(fields),
        "monitoring_location_id": ",".join(sites),
        "parameter_code": ",".join(contracts.USGS_CODE_TO_NAME),
        "time": f"{start:%Y-%m-%dT%H:%M:%SZ}/{end:%Y-%m-%dT%H:%M:%SZ}",
    })
    data = _request(f"{API_BASE}/collections/continuous/items?{query}")
    reader = csv.DictReader(io.StringIO(data.decode("utf-8-sig")))
    if not set(fields).issubset(reader.fieldnames or []):
        raise ValueError("Unexpected USGS CSV header")
    rows = list(reader)
    if len(rows) >= PAGE_LIMIT:
        if len(sites) == 1:
            raise ValueError("USGS response truncated")
        mid = len(sites) // 2
        return fetch_group(sites[:mid], start, end) + fetch_group(sites[mid:], start, end)
    return rows


def observations(rows, sites, start, end):
    # Same 15-minute mean and qualifier exclusions as the batch pipeline.
    groups = defaultdict(lambda: defaultdict(list))
    for row in rows:
        station = row["monitoring_location_id"]
        variable = contracts.USGS_CODE_TO_NAME.get(row["parameter_code"])
        if station not in sites or not variable:
            continue
        timestamp = datetime.fromisoformat(row["time"])
        if timestamp.tzinfo is None:
            raise ValueError("USGS timestamp missing timezone")
        if not start <= timestamp < end:
            continue
        if any(code.strip().upper() in QUALIFIER_REJECT for code in row["qualifier"].split(",")):
            continue
        try:
            value = float(row["value"])
        except (TypeError, ValueError):
            continue
        if math.isfinite(value):
            slot = floor_slot(timestamp.astimezone(timezone.utc))
            groups[slot, station][variable].append(value)
    for (slot, station), channels in sorted(groups.items()):
        record = dict.fromkeys(contracts.VARIABLE_NAMES)
        record.update(station_id=station, event_time=slot.strftime("%Y-%m-%dT%H:%M:%SZ"))
        for name, values in channels.items():
            record[name] = round(sum(values) / len(values), 4)
        yield record


def publish(producer, topic, records):
    errors = []

    def delivered(error, message):
        if error:
            errors.append(str(error))

    for seq, record in enumerate(records):
        body = dict(record, producer_ts=time.time_ns() // 1_000_000, seq=seq)
        producer.produce(topic, key=record["station_id"], value=json.dumps(body), on_delivery=delivered)
        producer.poll(0)
    pending = producer.flush(60)
    if pending or errors:
        raise RuntimeError(f"Kafka pending={pending}, errors={errors[:1]}")


def poll(sites, start, end):
    batches = [sites[i:i+20] for i in range(0, len(sites), 20)]
    with ThreadPoolExecutor(max_workers=4) as pool:
        groups = pool.map(lambda group: fetch_group(group, start, end), batches)
        return list(observations((row for group in groups for row in group), set(sites), start, end))


def publish_window(producer, topic, sites, start, end, cursor_file, previous):
    # Look back for late station reports. Spark deduplicates whole station/slot records,
    # so an already published slot must not be replaced by a partial correction.
    sent = {(station, ts) for station, ts in previous}
    records = [row for row in poll(sites, start, end)
               if (row["station_id"], row["event_time"]) not in sent]
    publish(producer, topic, records)
    sent.update((row["station_id"], row["event_time"]) for row in records)
    cutoff = (end - HOUR).strftime("%Y-%m-%dT%H:%M:%SZ")
    recent = sorted(key for key in sent if key[1] >= cutoff)
    # Commit only after broker acknowledgment. Spark can deduplicate a replay after a crash.
    state = {"end": end.isoformat(), "sites": sites, "topic": topic, "recent": recent}
    cursor_file.parent.mkdir(parents=True, exist_ok=True)
    temp = cursor_file.with_suffix(".tmp")
    temp.write_text(json.dumps(state))
    temp.replace(cursor_file)
    print(f"{start} -> {end} rows={len(records)} stations={len({r['station_id'] for r in records})}",
          flush=True)
    return recent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true", help="Read once without sending or advancing the cursor")
    parser.add_argument("--sites", nargs="+")
    parser.add_argument("--delay-minutes", type=int, default=45)
    parser.add_argument("--cursor", type=Path, default=Path("data/live_usgs.json"))
    args = parser.parse_args()
    settings = get_settings()
    sites = sorted(set(args.sites or core_station_ids(settings.stations_file)))
    if not sites or args.delay_minutes < 0:
        parser.error("Provide stations and a non-negative delay")
    if not args.dry_run:
        from confluent_kafka import Producer

        if settings.topic_raw == contracts.TOPIC_SENSOR_RAW:
            parser.error("Use a separate live topic via docker-compose.live.yml")
        producer = Producer({"bootstrap.servers": settings.kafka_bootstrap, "enable.idempotence": True})
    cursor, recent = None, []
    if not args.dry_run and args.cursor.exists():
        saved = json.loads(args.cursor.read_text())
        if saved["sites"] != sites or saved["topic"] != settings.topic_raw:
            parser.error("Station set or topic changed. Use a separate --cursor")
        cursor = datetime.fromisoformat(saved["end"])
        recent = saved.get("recent")
    while True:
        now = datetime.now(timezone.utc)
        ready = floor_slot(now - timedelta(minutes=args.delay_minutes))
        if cursor and cursor >= ready:
            time.sleep(30)
            continue
        # Fetch up to four hours per request during catch-up (235 sites x 16 slots).
        end = min(ready, cursor + 4 * HOUR) if cursor else ready
        start = end - HOUR
        if cursor is not None:
            start = cursor if recent is None else cursor - HOUR
        if args.dry_run:
            records = poll(sites, start, end)
            print(f"{start} -> {end} rows={len(records)} stations={len({r['station_id'] for r in records})}")
            print(records[:1])
            return
        recent = publish_window(producer, settings.topic_raw, sites, start, end, args.cursor, recent or [])
        cursor = end


if __name__ == "__main__":
    main()
