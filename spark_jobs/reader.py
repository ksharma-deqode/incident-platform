"""Read Parquet files from the log lake."""
from __future__ import annotations

from pyspark.sql import DataFrame

from spark_jobs.spark_session import get_spark


def read_logs(path: str = "data/lake/logs") -> DataFrame:
    return get_spark("read-logs").read.parquet(path)