import json

import numpy as np
import pandas as pd

from ingestion.replay_producer import serialize_bodies
from ingestion import replay_producer
from wq import contracts


def test_serialized_messages_are_valid_json_with_nulls():
    df = pd.DataFrame({"station_id": ["S1"], "ts": pd.to_datetime(["2025-07-01T00:15Z"], utc=True)})
    for i, v in enumerate(contracts.VARIABLE_NAMES):
        df[v] = [np.nan if i % 2 else 1.5 + i]
    body = serialize_bodies(df)[0]
    msg = json.loads('{"station_id":"S1"' + body + ',"producer_ts":1,"seq":0}')
    assert msg["event_time"] == "2025-07-01T00:15:00Z"
    assert set(contracts.SENSOR_MESSAGE_FIELDS) == set(msg)
    assert msg[contracts.VARIABLE_NAMES[1]] is None and msg[contracts.VARIABLE_NAMES[0]] == 1.5


def test_bounded_replay_windows_are_contiguous(monkeypatch):
    windows = []

    def capture(args, start, end, offset):
        windows.append((start, end, offset))
        return 4

    monkeypatch.setattr(replay_producer, "replay_window", capture)
    replay_producer.main(["--chunk-days", "7", "--start", "2025-07-01", "--end", "2025-07-10"])
    assert windows == [("2025-07-01T00:00:00", "2025-07-08T00:00:00", 0),
                       ("2025-07-08T00:00:00", "2025-07-10T00:00:00", 4)]
