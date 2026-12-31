import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect


@pytest.fixture
def migration_db(tmp_path):
    """Create an isolated temporary SQLite DB for migration tests."""
    db_path = tmp_path / "alembic_test.db"
    url = f"sqlite:///{db_path}"

    config = Config("alembic.ini")
    config.set_main_option("sqlalchemy.url", url)

    # Point env.py at this temporary DB by overriding the connection
    engine = create_engine(url, future=True)
    with engine.connect() as connection:
        config.attributes["connection"] = connection
        yield config, engine, connection


def test_alembic_upgrade_and_downgrade(migration_db):
    config, engine, connection = migration_db

    # Upgrade to head
    command.upgrade(config, "head")
    assert inspect(engine).has_table("events")
    assert inspect(engine).has_table("incidents")
    assert inspect(engine).has_table("incident_events")
    assert inspect(engine).has_table("normal_levels")
    assert inspect(engine).has_table("deployment_impact")

    # Downgrade to base
    command.downgrade(config, "base")
    assert not inspect(engine).has_table("events")
    assert not inspect(engine).has_table("incidents")

    # Upgrade again so the DB is usable
    command.upgrade(config, "head")
    assert inspect(engine).has_table("events")