"""Local SparkSession for batch jobs. Never imported by the API."""
from __future__ import annotations

import os

from pyspark.sql import SparkSession


def get_spark(app_name: str = "incident-platform") -> SparkSession:
    os.environ.setdefault("PYSPARK_PYTHON", os.environ.get("PYSPARK_PYTHON", "python3"))
    return (
        SparkSession.builder
        .appName(app_name)
        .master("local[*]")
        .config("spark.sql.shuffle.partitions", "8")
        .config("spark.ui.enabled", "false")
        .config("spark.driver.memory", "2g")
        .getOrCreate()
    )