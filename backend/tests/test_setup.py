from sqlalchemy import inspect


def test_app_uses_isolated_sqlite_schema(client, db_engine):
    assert set(inspect(db_engine).get_table_names()) == {"users", "events", "bookings", "revoked_tokens"}
    with db_engine.connect() as connection:
        assert connection.exec_driver_sql("PRAGMA foreign_keys").scalar_one() == 1
    assert client.get("/openapi.json").json()["info"]["title"] == "Evently API"
