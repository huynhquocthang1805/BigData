"""Open independent Streamlit WebSocket sessions and wait for actual monitoring charts."""
import argparse
import asyncio
import json
import math
from time import perf_counter
from urllib.request import urlopen

from streamlit.proto.BackMsg_pb2 import BackMsg
from streamlit.proto.ForwardMsg_pb2 import ForwardMsg
from tornado.websocket import websocket_connect


async def session(url, station):
    start = perf_counter()
    socket = await websocket_connect(url, subprotocols=["streamlit"])
    try:
        request = BackMsg()
        request.rerun_script.query_string = f"station={station}"
        await socket.write_message(request.SerializeToString(), binary=True)
        charts = 0
        refresh = None
        initial = None
        while True:
            data = await socket.read_message()
            if data is None:
                raise ConnectionError("WebSocket closed")
            message = ForwardMsg.FromString(data)
            if message.HasField("auto_rerun"):
                refresh = message.auto_rerun
            element = message.delta.new_element
            if element.HasField("exception"):
                raise RuntimeError(element.exception.message)
            if element.HasField("alert"):
                raise RuntimeError(element.alert.body)
            if element.HasField("plotly_chart"):
                charts += 1
            if message.HasField("script_finished"):
                expected = (ForwardMsg.FINISHED_SUCCESSFULLY if initial is None
                            else ForwardMsg.FINISHED_FRAGMENT_RUN_SUCCESSFULLY)
                if message.script_finished != expected or charts < 2:
                    raise RuntimeError(f"Monitoring page incomplete ({charts} charts)")
                if initial is not None:
                    return initial, perf_counter() - start
                initial = perf_counter() - start
                if not refresh or not refresh.fragment_id:
                    raise RuntimeError("Auto refresh unavailable")
                await asyncio.sleep(refresh.interval)
                request.rerun_script.fragment_id = refresh.fragment_id
                request.rerun_script.is_auto_rerun = True
                charts = 0
                start = perf_counter()
                await socket.write_message(request.SerializeToString(), binary=True)
    finally:
        socket.close()


async def run(users, timeout):
    with urlopen("http://127.0.0.1:8000/stations", timeout=timeout) as response:
        stations = [row["station_id"] for row in json.load(response) if row["last_ts"]]
    if not stations or users < 1:
        raise ValueError("Need active stations and a positive user count")
    url = "ws://127.0.0.1:8501/_stcore/stream"
    results = await asyncio.gather(*(
        asyncio.wait_for(session(url, stations[i % len(stations)]), timeout) for i in range(users)
    ), return_exceptions=True)
    completed = [r for r in results if isinstance(r, tuple)]
    print(f"stations={len(stations)} sessions={users} ok={len(completed)} errors={users-len(completed)}")
    for label, durations in zip(("initial", "refresh"), zip(*completed)):
        times = sorted(durations)
        for p in (50, 95, 100):
            print(f"{label} p{p}={times[math.ceil(p * len(times) / 100) - 1]:.3f}s")
    if len(completed) != users:
        raise SystemExit(repr(next(r for r in results if isinstance(r, BaseException))))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--users", type=int, default=10)
    parser.add_argument("--timeout", type=int, default=60)
    args = parser.parse_args()
    asyncio.run(run(args.users, args.timeout))
