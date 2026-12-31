"""Compute normal levels per (service, metric_name, hour_of_day)."""
from __future__ import annotations

import argparse

from pyspark.sql import functions as F

from spark_jobs.reader import read_logs
from spark_jobs.spark_session import get_spark


def compute_normal_levels(logs_path: str, out_path: str) -> None:
    df = read_logs(logs_path)
    metrics = df.filter(F.col("metric_name").isNotNull())
    metrics = metrics.withColumn("hour_of_day", F.hour("event_time"))
    agg = (
        metrics.groupBy("service", "metric_name", "hour_of_day")
        .agg(
            F.expr("percentile_approx(metric_value, 0.5)").alias("p50"),
            F.expr("percentile_approx(metric_value, 0.95)").alias("p95"),
            F.expr("percentile_approx(metric_value, 0.99)").alias("p99"),
            F.avg("metric_value").alias("mean"),
            F.count("*").alias("count"),
        )
    )
    agg.write.mode("overwrite").parquet(out_path)


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--logs", default="data/lake/logs")
    p.add_argument("--out", default="data/lake/normal_levels")
    args = p.parse_args()
    compute_normal_levels(args.logs, args.out)


if __name__ == "__main__":
    main()