"""A new row holds its key, whether or not the value repeats it."""

import pytest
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
