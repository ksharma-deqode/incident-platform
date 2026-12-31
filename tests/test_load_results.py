import pytest

from app.db import (
    Base,
    DeploymentImpactRow,
    NormalLevelRow,
    SessionLocal,
    engine,
)
from spark_jobs.load_results import load_deployment_impact, load_normal_levels
from spark_jobs.generate_logs import generate
from spark_jobs.normal_levels import compute_normal_levels
from spark_jobs.deployment_impact import compute_impact
from spark_jobs.spark_session import get_spark


@pytest.fixture(autouse=True)
def _reset_db():
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.mark.slow
def test_load_normal_levels(tmp_path):
    logs = str(tmp_path / "logs")
    out = str(tmp_path / "normal_levels")
    generate(rows=2000, out_dir=logs, seed=42)
    compute_normal_levels(logs, out)

    n = load_normal_levels(out)
    assert n > 0

    db = SessionLocal()
    assert db.query(NormalLevelRow).count() == n
    db.close()


@pytest.mark.slow
def test_load_normal_levels_is_idempotent(tmp_path):
    logs = str(tmp_path / "logs")
    out = str(tmp_path / "normal_levels")
    generate(rows=1000, out_dir=logs, seed=1)
    compute_normal_levels(logs, out)

    n1 = load_normal_levels(out)
    n2 = load_normal_levels(out)
    assert n1 == n2

    db = SessionLocal()
    assert db.query(NormalLevelRow).count() == n1
    db.close()


@pytest.mark.slow
def test_load_deployment_impact(tmp_path):
    # Minimal logs + deployments so the impact job produces at least one row
    from datetime import datetime, timezone
    from pyspark.sql.types import (
        BooleanType, DoubleType, StringType, StructField, StructType, TimestampType,
    )

    spark = get_spark("test-impact-load")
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
    rows = [
        ("payments", "INFO", None, t, t, None, None, None, False, False),
        ("payments", "INFO", None, t, t, None, None, None, False, False),
    ]
    spark.createDataFrame(rows, schema=logs_schema).write.mode("overwrite").parquet(str(tmp_path / "logs"))

    dep_schema = StructType([
        StructField("service", StringType(), False),
        StructField("version", StringType(), False),
        StructField("deployed_at", TimestampType(), False),
    ])
    spark.createDataFrame([("payments", "2.3", t)], schema=dep_schema).write.mode("overwrite").parquet(str(tmp_path / "deployments"))

    out = str(tmp_path / "impact")
    compute_impact(str(tmp_path / "logs"), str(tmp_path / "deployments"), out)

    n = load_deployment_impact(out)
    db = SessionLocal()
    assert db.query(DeploymentImpactRow).count() == n
    db.close()