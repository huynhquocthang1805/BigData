"""Build the three observed target series used by the Colab and the dashboard."""
import argparse
import json
import os
from pathlib import Path

from pyspark.sql import SparkSession, functions as F

from wq import contracts
from wq.wqi import objectives_frame, site_baselines, wqi_daily


def prepare(spark, data, output, silver_path, catalog="config/stations_large.json"):
    import pandas as pd

    spark.conf.set("spark.sql.session.timeZone", "UTC")
    stations = {s["station_id"] for s in json.loads(Path(catalog).read_text("utf-8"))["stations"]}
    silver = spark.read.parquet(str(silver_path)).where(
        (F.col("ts") >= contracts.DATA_START) & (F.col("ts") < contracts.DATA_END))
    inventory = (silver.groupBy("station_id")
                 .agg(F.count("*").alias("rows"), F.min("ts").alias("first_ts"), F.max("ts").alias("last_ts"),
                      *[F.count(v).alias(v) for v in contracts.CORE_VARIABLES])
                 .orderBy("station_id").toPandas())
    found = set(inventory.station_id)
    if len(stations) != 235 or found != stations:
        raise ValueError(f"Expected the 235 USGS Silver stations in {silver_path}. Found {len(found)}, "
                         f"missing {len(stations-found)}, unexpected {len(found-stations)}.")
    print(f"Silver: {len(found)} stations, {inventory.rows.sum():,} rows from {silver_path}", flush=True)
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    stats = []

    def describe(name, unit, df, column, rejected):
        row = df.agg(F.count("*").alias("input"), F.count(column).alias("usable"),
                     F.sum(rejected.cast("long")).alias("rejected"), F.avg(column).alias("mean"),
                     F.stddev(column).alias("std"), F.min(column).alias("min"),
                     F.percentile_approx(column, 0.5).alias("median"), F.max(column).alias("max")).first().asDict()
        # For USGS an input is a 15-minute station slot, for COD a source row.
        row["missing"] = row["input"] - row["usable"] - row["rejected"]
        stats.append(dict(indicator=name, unit=unit, **row))

    for var in contracts.CORE_VARIABLES:
        describe(var, contracts.UNITS[var], silver, var, (F.col("qc_flags").bitwiseAND(contracts.VARIABLE_BIT[var]) != 0)
                 & F.col(var).isNull())
    hourly = silver.where(F.minute("ts") == 0).select(
        "station_id", (F.col("ts") + F.expr("INTERVAL 15 MINUTES")).alias("ts"), F.col("ph").alias("value"))
    # Materialize the small objectives table once before joining the full daily observations.
    baseline = site_baselines(silver)
    limits = objectives_frame(spark, spark.createDataFrame(baseline.collect(), baseline.schema))
    daily = wqi_daily(silver, F.broadcast(limits))
    def concentration(filename, indicators):
        raw = (spark.read.option("header", True).csv(f"{data}/{filename}")
             .where(F.trim("IndicatorsName").isin(indicators))
             .withColumn("station_id", F.trim("MonitoringLocationIdentifier"))
             .withColumn("ts", F.try_to_timestamp("MonitoringDate", F.lit("d/M/yyyy")))
             .withColumn("number", F.col("Value").try_cast("double")))
        good = (F.lower(F.trim("Unit")).isin("mg/l", "mg/litre")
                & F.col("number").between(0, 1.7976931348623157e308)
                & F.col("ts").isNotNull() & (F.length("station_id") > 0))
        return raw.withColumn("value", F.when(good, F.col("number")))

    ocean = concentration("monthly_ocean.csv", ["COD"]).withColumn("ts", F.date_trunc("month", "ts"))
    land = concentration("daily_land.csv", ["TSSs", "NO3N"])
    rejected = F.col("number").isNotNull() & F.col("value").isNull()
    describe("COD", "mg/L", ocean, "value", rejected)
    for name, unit in [("TSSs", "mg/L"), ("NO3N", "mg N/L")]:
        describe(name, unit, land.where(F.col("IndicatorsName") == name), "value", rejected)
    monthly = ocean.groupBy("station_id", "ts").agg(F.avg("value").alias("value"))
    day = daily.select("station_id", F.col("date").cast("timestamp").alias("ts"), F.col("wqi").alias("value"))
    for target, frame in [("pH", hourly), ("WQI", day), ("COD", monthly)]:
        (frame.dropna().write.mode("overwrite").parquet(str(output / target)))
    pd.DataFrame(stats).to_csv(output / "qc.csv", index=False)
    inventory.to_csv(output / "silver_stations.csv", index=False)



if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="data")
    ap.add_argument("--output", default="data/forecast_inputs_235")
    ap.add_argument("--silver", default=os.environ.get("WQ_LAKE_PATH", "data/lake_235").rstrip("/") + "/silver/measurements")
    args = ap.parse_args()
    spark = (SparkSession.builder.master("local[2]").appName("forecast-targets")
             .config("spark.hadoop.fs.defaultFS", "file:///").config("spark.sql.shuffle.partitions", "96")
             .config("spark.ui.showConsoleProgress", "false").getOrCreate())
    try:
        prepare(spark, args.data, args.output, args.silver)
    finally:
        spark.stop()
