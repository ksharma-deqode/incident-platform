import pytest

from spark_jobs.generate_logs import generate
from spark_jobs.reader import read_logs


@pytest.mark.slow
def test_read_logs_roundtrip(tmp_path):
    out = str(tmp_path / "logs")
    generate(rows=500, out_dir=out, seed=7)
    df = read_logs(out)
    assert df.count() == 500