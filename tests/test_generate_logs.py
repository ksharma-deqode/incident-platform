import os

import pytest

from spark_jobs.generate_logs import generate
from spark_jobs.spark_session import get_spark


@pytest.mark.slow
def test_generate_logs_small(tmp_path):
    out = str(tmp_path / "logs")
    generate(rows=1000, out_dir=out, seed=42)
    assert os.path.isdir(out)

    spark = get_spark("test-read")
    df = spark.read.parquet(out)
    assert df.count() == 1000
    assert set(df.columns) == {
        "service", "level", "message", "event_time", "received_time",
        "trace_id", "metric_name", "metric_value", "is_error", "is_late",
    }
    spark.stop()