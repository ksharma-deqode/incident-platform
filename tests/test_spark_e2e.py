import pytest

from spark_jobs.generate_logs import generate
from spark_jobs.normal_levels import compute_normal_levels
from spark_jobs.spark_session import get_spark


@pytest.mark.slow
def test_100k_generate_and_normal_levels(tmp_path):
    logs = str(tmp_path / "logs")
    out = str(tmp_path / "normal_levels")
    generate(rows=100_000, out_dir=logs, seed=42)
    compute_normal_levels(logs, out)

    df = get_spark("e2e").read.parquet(out)
    assert df.count() > 0