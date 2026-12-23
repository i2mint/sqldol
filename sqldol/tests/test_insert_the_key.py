"""A new row holds its key, whether or not the value repeats it."""

from decimal import Decimal
from uuid import UUID

import pytest
from sqlalchemy import Boolean, Column, Integer, MetaData, Numeric, String, Table, Uuid
from sqlalchemy import create_engine, text

from sqldol.stores import SqlDictStore


@pytest.fixture
def store():
    engine = create_engine("sqlite:///:memory:")
    with engine.begin() as connection:
        connection.execute(text("CREATE TABLE users (id TEXT, name TEXT, age INTEGER)"))
    return SqlDictStore(engine, "users", key_columns="id")


@pytest.mark.parametrize("value", [{"name": "x"}, {"id": "u1", "name": "x"}])
def test_a_new_key_is_written_with_its_row(store, value):
    store["u1"] = value
    assert list(store) == ["u1"]
    assert store["u1"] == {"id": "u1", "name": "x", "age": None}
    store["u1"] = {"age": 3}
    assert store["u1"] == {"id": "u1", "name": "x", "age": 3}


def test_a_mapping_key_gives_all_its_columns(store):
    store[{"id": "u1", "name": "x"}] = {"age": 3}
    assert store["u1"] == {"id": "u1", "name": "x", "age": 3}


def test_a_new_row_whose_value_names_another_key_is_refused(store):
    with pytest.raises(ValueError, match="not the key's"):
        store["u1"] = {"id": "u2", "name": "x"}
    assert list(store) == []


def test_the_column_of_a_key_may_be_in_another_case(store):
    store[{"ID": "u1"}] = {"name": "x"}
    assert list(store) == ["u1"]


@pytest.mark.parametrize("key, repeated", [("1", 1), (1, "1"), (1, 1)])
def test_a_key_repeated_in_another_type_is_the_same_key(key, repeated):
    engine = create_engine("sqlite:///:memory:")
    with engine.begin() as connection:
        connection.execute(text("CREATE TABLE n (id INTEGER, v TEXT)"))
    store = SqlDictStore(engine, "n", key_columns="id")
    store[key] = {"id": repeated, "v": "one"}
    assert list(store) == [1]
    with pytest.raises(ValueError, match="not the key's"):
        store["2"] = {"id": 3}


ID = "12345678-1234-5678-1234-567812345678"


@pytest.mark.parametrize(
    "column_type, key, repeated, is_same",
    [
        (Numeric, "1.1", 1.1, True),
        (Numeric, Decimal("1.1"), 1.1, True),
        (Numeric, "1.10", Decimal("1.1"), True),
        (Numeric, "1.1", 1.2, False),
        (Uuid, ID, UUID(ID), True),
        (Uuid, UUID(ID), ID.upper(), True),
        (Uuid, UUID(ID), ID.replace("1", "2"), False),
        (Integer, "abc", 5, False),
        (Boolean, "0", True, False),
        (String, 1, "1", True),
    ],
)
def test_what_is_the_same_key_depends_on_the_column(column_type, key, repeated, is_same):
    engine = create_engine("sqlite:///:memory:")
    metadata = MetaData()
    table = Table("n", metadata, Column("id", column_type))
    metadata.create_all(engine)
    store = SqlDictStore(engine, "n", key_columns="id")
    store.table = table  # SQLite does not reflect every type
    if is_same:
        assert store._new_row(key, {"id": repeated}) == {"id": repeated}
    else:
        with pytest.raises(ValueError, match="not the key's"):
            store._new_row(key, {"id": repeated})
