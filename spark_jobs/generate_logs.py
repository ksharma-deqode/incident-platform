"""Generate synthetic log lines as Parquet with a fixed seed."""
from __future__ import annotations

import argparse
import random
from datetime import datetime, timedelta, timezone

from pyspark.sql.types import (
    BooleanType, DoubleType, StringType, StructField, StructType, TimestampType,
)

from app.config import settings
from spark_jobs.spark_session import get_spark

SERVICES = ["gateway", "orders", "payments", "stock", "users", "email", "search", "database"]
METRICS = ["db_connections", "cpu_usage", "error_rate", "latency_ms"]

SCHEMA = StructType([
    StructField("service", StringType(), False),
    StructField("level", StringType(), False),
    StructField("message", StringType(), True),
    StructField("event_time", TimestampType(), False),
    StructField("received_time", TimestampType(), False),
    StructField("trace_id", StringType(), True),
    StructField("metric_name", StringType(), True),
    StructField("metric_value", DoubleType(), True),
    StructField("is_error", BooleanType(), False),
    StructField("is_late", BooleanType(), False),
])


def _row(rng: random.Random, base: datetime):
    service = rng.choice(SERVICES)
    is_error = rng.random() < 0.02
    level = "ERROR" if is_error else rng.choice(["INFO", "INFO", "INFO", "WARN"])
    metric_name = rng.choice(METRICS) if rng.random() < 0.3 else None
    metric_value = round(rng.uniform(0, 100), 2) if metric_name else None

    event_time = base + timedelta(seconds=rng.randint(0, 86400))
    if rng.random() < 0.03:
        event_time += timedelta(seconds=rng.choice([-180, 180]))
    received_time = event_time + timedelta(seconds=rng.randint(0, 5))
    is_late = (received_time - event_time).total_seconds() > 2

    message = None
    if is_error:
        message = f"Timeout after {rng.randint(1000, 5000)} ms for order {rng.randint(1, 9999)}"

    return (service, level, message, event_time, received_time, None,
            metric_name, metric_value, is_error, is_late)


def generate(rows: int, out_dir: str, seed: int) -> None:
    spark = get_spark("generate-logs")
    rng = random.Random(seed)
    base = datetime(2026, 1, 15, 0, 0, 0, tzinfo=timezone.utc)
    data = [_row(rng, base) for _ in range(rows)]
    df = spark.createDataFrame(data, schema=SCHEMA)
    df.write.mode("overwrite").parquet(out_dir)
    spark.stop()


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--rows", type=int, default=5_000_000)
    p.add_argument("--out", default="data/lake/logs")
    p.add_argument("--seed", type=int, default=settings.simulator_seed)
    args = p.parse_args()
    generate(args.rows, args.out, args.seed)


if __name__ == "__main__":
    main()