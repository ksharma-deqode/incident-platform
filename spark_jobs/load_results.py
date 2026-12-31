"""Load Spark Parquet outputs into SQLite tables (idempotent upsert)."""
from __future__ import annotations

import argparse

from pyspark.sql import functions as F

from app.db import NormalLevelRow, DeploymentImpactRow, SessionLocal
from spark_jobs.spark_session import get_spark


def load_normal_levels(path: str) -> int:
    spark = get_spark("load-normal-levels")
    df = spark.read.parquet(path).collect()
    db = SessionLocal()
    db.query(NormalLevelRow).delete()
    for r in df:
        db.add(NormalLevelRow(
            service=r["service"], metric_name=r["metric_name"],
            hour_of_day=r["hour_of_day"],
            p50=r["p50"], p95=r["p95"], p99=r["p99"],
            mean=r["mean"], count=r["count"],
        ))
    db.commit()
    n = len(df)
    db.close()
    spark.stop()
    return n


def load_deployment_impact(path: str) -> int:
    spark = get_spark("load-impact")
    df = spark.read.parquet(path).collect()
    db = SessionLocal()
    db.query(DeploymentImpactRow).delete()
    for r in df:
        db.add(DeploymentImpactRow(
            service=r["service"], version=r["version"],
            deployed_at=r["deployed_at"],
            before=r["before"], after=r["after"],
            likely_related=bool(r["likely_related"]),
        ))
    db.commit()
    n = len(df)
    db.close()
    spark.stop()
    return n


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--normal-levels", default="data/lake/normal_levels")
    p.add_argument("--deployment-impact", default="data/lake/deployment_impact")
    args = p.parse_args()
    print("normal_levels:", load_normal_levels(args.normal_levels))
    print("deployment_impact:", load_deployment_impact(args.deployment_impact))


if __name__ == "__main__":
    main()