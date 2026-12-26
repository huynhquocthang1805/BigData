from datetime import datetime, timedelta, timezone

import pytest

from ingestion import live_usgs
from ingestion.live_usgs import observations, publish


def test_utc_slots_skip_qualifiers_and_exclusive_end():
    start = datetime(2026, 1, 1, tzinfo=timezone.utc)
    row = dict(monitoring_location_id="S1", parameter_code="00400",
               time="2026-01-01T07:00:00+07:00", value="7", qualifier="")
    data = [row, dict(row, time="2026-01-01T00:10:00Z", value="8"),
            dict(row, qualifier="P, ICE", value="4"), dict(row, value="NaN"),
            dict(row, time="2026-01-01T00:15:00Z"), dict(row, monitoring_location_id="S2")]
    records = list(observations(data, {"S1"}, start, start + timedelta(minutes=15)))
    assert len(records) == 1
    assert records[0]["event_time"] == "2026-01-01T00:00:00Z"
    assert records[0]["ph"] == 7.5
    assert records[0]["water_temp"] is None


def test_failed_delivery_cannot_advance_cursor():
    class UnavailableKafka:
        def produce(self, topic, key, value, on_delivery):
            on_delivery("delivery failed", None)

        def poll(self, timeout):
            pass

        def flush(self, timeout):
            return 0

    with pytest.raises(RuntimeError, match="delivery failed"):
        publish(UnavailableKafka(), "test", [{"station_id": "S1"}])


def test_late_station_and_failed_retry(tmp_path, monkeypatch):
    cursor = tmp_path / "cursor.json"
    start = datetime(2026, 1, 1, tzinfo=timezone.utc)
    end = start + timedelta(hours=1)
    rows = [{"station_id": s, "event_time": "2026-01-01T00:45:00Z"} for s in ("A", "B")]
    monkeypatch.setattr(live_usgs, "poll", lambda *_: rows)
    sent = []
    monkeypatch.setattr(live_usgs, "publish", lambda producer, topic, records: sent.extend(records))
    recent = live_usgs.publish_window(None, "live", ["A", "B"], start, end, cursor,
                                      [("A", rows[0]["event_time"])])
    assert sent == [rows[1]]
    saved = cursor.read_bytes()

    def fail(*args):
        raise RuntimeError("failure")

    monkeypatch.setattr(live_usgs, "publish", fail)
    with pytest.raises(RuntimeError):
        live_usgs.publish_window(None, "live", ["A", "B"], start, end + timedelta(minutes=15), cursor, recent)
    assert cursor.read_bytes() == saved
