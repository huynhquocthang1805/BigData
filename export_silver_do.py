"""Xuất phần Silver cần cho thí nghiệm ba kịch bản thành các ZIP độc lập dưới 32 MiB."""
from pathlib import Path
from tempfile import TemporaryDirectory, mkdtemp
from zipfile import ZIP_STORED, ZipFile

from pyspark.sql import functions as F

from wq import contracts
from wq.config import get_settings
from wq.io import core_station_ids
from wq.spark_utils import build_spark


def pack_silver(parquet_dir, out, limit=28 * 1024**2):
    files = sorted(parquet_dir.rglob("*.parquet"))
    if not files:
        raise ValueError("Không có tệp Parquet để đóng gói.")
    groups = [[]]
    size = 0
    for file in files:
        # Reserve space for local and central ZIP headers plus the directory name.
        bound = file.stat().st_size + 4096
        if bound > limit:
            raise ValueError(f"Một tệp Parquet vượt kích thước một phần: {file}")
        if size + bound > limit:
            groups.append([])
            size = 0
        groups[-1].append(file)
        size += bound
    for i, group in enumerate(groups, start=1):
        target = out / f"silver-do-{i:03}-of-{len(groups):03}.zip"
        with ZipFile(target, "x", compression=ZIP_STORED) as archive:
            for file in group:
                archive.write(file, "silver/measurements/" + file.relative_to(parquet_dir).as_posix())
        print(f"{target} ({target.stat().st_size / 1024**2:.1f} MiB)", flush=True)


def export(lake, stations, output_dir):
    output_dir.mkdir(parents=True, exist_ok=True)
    # Local Spark reads HDFS. The temporary files only need to exist in this container.
    spark = build_spark("export-silver-do", master="local[2]")
    with TemporaryDirectory() as temp:
        parquet_dir = Path(temp) / "measurements"
        try:
            start, train_end = contracts.SPLITS["train"]
            test_start, end = contracts.SPLITS["test"]
            source = spark.read.parquet(f"{lake}/silver/measurements").select("station_id", "ts", "dissolved_oxygen")
            source = source.where(F.col("station_id").isin(stations) &
                                  (((F.col("ts") >= start) & (F.col("ts") < train_end)) |
                                   ((F.col("ts") >= test_start) & (F.col("ts") < end))))
            seen = {r.station_id for r in source.select("station_id").distinct().collect()}
            missing = set(stations) - seen
            print(f"Silver: {len(seen)}/{len(stations)} trạm từ {lake}", flush=True)
            if missing:
                raise SystemExit(f"Thiếu {len(missing)} trạm trong Silver. Kiểm tra WQ_LAKE_PATH trong .env.bigdata.")
            (source.repartition(16, "station_id").sortWithinPartitions("station_id", "ts").write
             .partitionBy("station_id").option("compression", "zstd").option("maxRecordsPerFile", 100000)
             .parquet(parquet_dir.as_uri()))
        finally:
            spark.stop()
        out = Path(mkdtemp(prefix="silver-do-", dir=output_dir))
        pack_silver(parquet_dir, out)
        print(f"Hoàn tất. Gửi tất cả ZIP trong {out}.", flush=True)


if __name__ == "__main__":
    export(get_settings().lake_path, core_station_ids("config/stations_large.json"), Path("data/report"))
