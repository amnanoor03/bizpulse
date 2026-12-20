from app.config import Settings


def test_postgres_scheme_is_fixed():
    s = Settings(database_url="postgres://u:p@h:5432/db", secret_key="x")
    assert s.database_url == "postgresql://u:p@h:5432/db"


def test_postgresql_scheme_is_left_alone():
    s = Settings(database_url="postgresql+psycopg2://u:p@h:5432/db", secret_key="x")
    assert s.database_url == "postgresql+psycopg2://u:p@h:5432/db"b