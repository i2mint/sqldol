"""``filt`` keeps only some rows of a table."""

import pytest
from sqlalchemy import Boolean, and_, column, create_engine, literal_column, text
from sqlalchemy.dialects import mssql

from sqldol.base import SqlBaseKvReader
from sqldol.stores import SqlDictStore


@pytest.fixture
def engine():
    engine = create_engine("sqlite:///:memory:")
    with engine.begin() as connection:
        connection.execute(text("CREATE TABLE users (id TEXT, age INTEGER)"))
        connection.execute(text("INSERT INTO users VALUES ('a', 20), ('b', 40)"))
    return engine


@pytest.mark.parametrize("filt", [column("age") > 30, text("age > 30")])
def test_only_the_rows_that_meet_filt_are_there(engine, filt):
    reader = SqlBaseKvReader(engine, "users", "id", filt=filt, missing_key_policy="raise")
    assert list(reader) == ["b"] and len(reader) == 1
    assert "b" in reader and "a" not in reader
    assert list(reader["b"]) == [["b", 40]]
    assert [list(rows) for rows in reader.values()] == [[["b", 40]]]


OR = "age > 30 OR age < 5"


@pytest.mark.parametrize(
    "filt",
    [
        text(OR),
        literal_column(OR),
        and_(text(OR), column("id") != "zz"),
        lambda: text("age > 30 OR age < 5"),
    ],
)
def test_a_text_with_an_or_is_kept_together(engine, filt):
    kwargs = dict(filt=filt, missing_key_policy="raise")
    reader = SqlBaseKvReader(engine, "users", "id", **kwargs)
    assert list(reader) == ["b"] and len(reader) == 1
    assert "a" not in reader and list(reader["b"]) == [["b", 40]]


def test_a_write_to_a_row_that_is_filtered_out_updates_it(engine):
    store = SqlDictStore(engine, "users", "id", filt=column("age") > 30)
    store["a"] = {"age": 50}
    assert sorted(store) == ["a", "b"]
    assert len(SqlDictStore(engine, "users", "id")) == 2


def test_a_boolean_column_alone_is_a_condition_for_sql_server(engine):
    reader = SqlBaseKvReader(engine, "users", "id", filt=column("active", Boolean))
    query = str(reader._table_selection_query.compile(dialect=mssql.dialect()))
    assert query.endswith("WHERE (active = 1)")
