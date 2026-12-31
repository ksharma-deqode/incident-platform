"""Compare logs with deployments — flag likely related vs misleading."""
from __future__ import annotations

import argparse
from datetime import timedelta

from pyspark.sql import functions as F

from spark_jobs.reader import read_logs
from spark_jobs.spark_session import get_spark

WINDOW_MIN = 10


def compute_impact(logs_path: str, deployments_path: str, out_path: str) -> None:
    spark = get_spark("deployment-impact")
    logs = read_logs(logs_path).alias("logs")
    deps = spark.read.parquet(deployments_path).alias("deps")

    logs = logs.withColumn("is_error_int", F.col("logs.is_error").cast("int"))

    joined = logs.crossJoin(deps).filter(
        (F.col("logs.event_time") >= F.col("deps.deployed_at") - F.expr(f"INTERVAL {WINDOW_MIN} MINUTES"))
        & (F.col("logs.event_time") <= F.col("deps.deployed_at") + F.expr(f"INTERVAL {WINDOW_MIN} MINUTES"))
        & (F.col("logs.service") == F.col("deps.service"))
    )

    impact = (
        joined
        .withColumn(
            "phase",
            F.when(F.col("logs.event_time") < F.col("deps.deployed_at"), "before").otherwise("after"),
        )
        .groupBy(
            F.col("deps.service").alias("service"),
            F.col("deps.version").alias("version"),
            F.col("deps.deployed_at").alias("deployed_at"),
            "phase",
        )
        .agg(F.avg("is_error_int").alias("error_rate"), F.count("*").alias("n"))
    )

    pivoted = (
        impact.groupBy("service", "version", "deployed_at")
        .pivot("phase", ["before", "after"])
        .agg(F.first("error_rate"))
    )

    flagged = pivoted.withColumn(
        "likely_related",
        F.when(
            (F.col("after") - F.col("before")) > F.lit(0.01),
            F.lit(True),
        ).otherwise(F.lit(False)),
    )

    flagged.write.mode("overwrite").parquet(out_path)


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--logs", default="data/lake/logs")
    p.add_argument("--deployments", default="data/lake/deployments")
    p.add_argument("--out", default="data/lake/deployment_impact")
    args = p.parse_args()
    compute_impact(args.logs, args.deployments, args.out)


if __name__ == "__main__":
    main()