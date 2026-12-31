import pytest

from spark_jobs.generate_logs import generate
from spark_jobs.normal_levels import compute_normal_levels
from spark_jobs.spark_session import get_spark


@pytest.mark.slow
def test_normal_levels_schema(tmp_path):
    logs = str(tmp_path / "logs")
    out = str(tmp_path / "normal_levels")
    generate(rows=2000, out_dir=logs, seed=1)
    compute_normal_levels(logs, out)

    df = get_spark("test").read.parquet(out)
    assert set(df.columns) == {"service", "metric_name", "hour_of_day", "p50", "p95", "p99", "mean", "count"}
    assert df.count() > 0