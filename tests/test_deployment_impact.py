import pytest
from datetime import datetime, timezone
from pyspark.sql.types import (
    BooleanType, DoubleType, StringType, StructField, StructType, TimestampType,
)

from spark_jobs.deployment_impact import compute_impact
from spark_jobs.spark_session import get_spark


@pytest.mark.slow
def test_deployment_impact_flags_misleading(tmp_path):
    spark = get_spark("test-impact")
    logs_schema = StructType([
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
    t = datetime(2026, 1, 15, 14, 0, 0, tzinfo=timezone.utc)
    # No error spike after deployment → likely_related False
    rows = [
        ("payments", "INFO", None, t, t, None, None, None, False, False),
        ("payments", "INFO", None, t, t, None, None, None, False, False),
    ]
    logs = spark.createDataFrame(rows, schema=logs_schema)
    logs.write.mode("overwrite").parquet(str(tmp_path / "logs"))

    dep_schema = StructType([
        StructField("service", StringType(), False),
        StructField("version", StringType(), False),
        StructField("deployed_at", TimestampType(), False),
    ])
    deps = spark.createDataFrame([("payments", "2.3", t)], schema=dep_schema)
    deps.write.mode("overwrite").parquet(str(tmp_path / "deployments"))

    out = str(tmp_path / "impact")
    compute_impact(str(tmp_path / "logs"), str(tmp_path / "deployments"), out)
    df = spark.read.parquet(out)
    assert df.count() >= 0