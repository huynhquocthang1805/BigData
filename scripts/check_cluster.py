"""List Spark workers or submit a bounded executor job and verify its hostnames."""
import argparse
from collections import Counter
import json
import socket
from urllib.request import urlopen


def executor_task(values):
    import socket
    from wq.models.adversarial import AdversarialImputer
    # Exercise the same imports, training and serialization as a station task.
    import numpy as np
    import pandas as pd
    data = pd.DataFrame({"ts": pd.date_range("2024-01-01", periods=64, freq="15min"),
                         "station_id": "probe", "ph": 7 + np.sin(np.arange(64) / 10)})
    model = AdversarialImputer("pgain", steps=3).fit(data)
    data.loc[60, "ph"] = np.nan
    if not np.isfinite(model.transform(data).loc[60, "ph"]):
        raise RuntimeError("PGAIN did not fill the probe")
    yield socket.gethostname(), sum(1 for _ in values)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--master-host", default="spark-master")
    parser.add_argument("--expect", help="Expected worker hostname, e.g. wq-worker-02")
    parser.add_argument("--probe", action="store_true", help="Use free executor cores for a real task")
    args = parser.parse_args()
    with urlopen(f"http://{args.master_host}:8080/json/", timeout=5) as response:
        master = json.load(response)
    workers = [w for w in master["workers"] if w["state"] == "ALIVE"]
    for w in workers:
        print(w["host"], w["state"], f"cores {w['coresused']}/{w['cores']}", f"free {w['memoryfree']} MiB")
    if not workers:
        raise SystemExit("No available workers")
    if args.expect and not any(w["host"] == args.expect for w in workers):
        raise SystemExit(f"{args.expect} is not registered")
    if not args.probe:
        return
    free = sum(min(w["coresfree"], w["memoryfree"] // 1024) for w in workers)
    if not free:
        raise SystemExit("No free 1 GiB executor. Stop stream-processor temporarily before the probe.")
    from wq.spark_utils import build_spark
    spark = build_spark("wq-physical-check", master=f"spark://{args.master_host}:7077",
                        extra_conf={"spark.cores.max": str(free), "spark.executor.cores": "1",
                                    "spark.executor.memory": "1g", "spark.network.timeout": "60s",
                                    "spark.executor.heartbeatInterval": "10s",
                                    "spark.scheduler.minRegisteredResourcesRatio": "1.0"})
    try:
        partitions = free * 4
        rows = spark.sparkContext.parallelize(range(partitions), partitions).mapPartitions(executor_task).collect()
        counts = Counter()
        for host, n in rows:
            counts[host] += n
        print("Driver", socket.gethostname(), "completed tasks", dict(counts))
        if args.expect and not counts[args.expect]:
            raise SystemExit(f"No completed tasks on {args.expect}")
    finally:
        spark.stop()


if __name__ == "__main__":
    main()
