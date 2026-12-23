"""A store stays usable after a write or a read fails: its session is rolled back."""

import pytest
import sqlalchemy
from sqlalchemy.exc import SQLAlchemyError

from sqldol import SQLAlchemyPersister, SQLAlchemyTupleStore

NOT_STORABLE = {"not": "a string"}  # a dict in a text column: sqlite refuses to bind it


def _persister(**kwargs):
    return SQLAlchemyPersister(
        uri="sqlite:///:memory:",
        collection_name="after_a_failure",
        key_fields={"id": SQLAlchemyPersister.TYPE_STRING},
        data_fields={"doc": SQLAlchemyPersister.TYPE_TEXT},
        **kwargs,
    )


@pytest.mark.parametrize("key", ["old", "new"])
def test_a_refused_write_raises_and_changes_nothing(key):
    store = _persister()
    store[{"id": "old"}] = {"doc": "x"}
    with pytest.raises(SQLAlchemyError):
        store[{"id": key}] = {"doc": NOT_STORABLE}
    assert {"id": "old"} in store and {"id": "new"} not in store
    assert store[{"id": "old"}].doc == "x" and len(store) == 1
    assert [k["id"] for k in store] == ["old"]
    store[{"id": "new"}] = {"doc": "y"}
    assert store[{"id": "new"}].doc == "y"


def test_a_refused_delete_raises_and_changes_nothing():
    store = _persister()
    store[{"id": "a"}] = {"doc": "x"}
    store.session.execute(
        sqlalchemy.text(
            "CREATE TRIGGER keep BEFORE DELETE ON after_a_failure "
            "BEGIN SELECT RAISE(ABORT, 'kept'); END"
        )
    )
    with pytest.raises(SQLAlchemyError):
        del store[{"id": "a"}]
    assert {"id": "a"} in store and store[{"id": "a"}].doc == "x"


def test_a_tuple_store_works_after_a_refused_write():
    store = SQLAlchemyTupleStore(
        uri="sqlite:///:memory:",
        collection_name="after_a_failure",
        key_fields=["id"],
        data_fields=["doc"],
    )
    store[("a",)] = ("x",)
    with pytest.raises(SQLAlchemyError):
        store[("b",)] = (NOT_STORABLE,)
    assert dict(store.items()) == {("a",): ("x",)}


@pytest.mark.parametrize(
    "read",
    [
        lambda store: {"id": "a"} in store,
        lambda store: store[{"id": "a"}],
        lambda store: list(store),
        lambda store: len(store),
    ],
)
def test_without_autocommit_a_read_that_flushes_a_bad_write_raises_once(read):
    store = _persister(autocommit=False)
    store[{"id": "a"}] = {"doc": "x"}
    store.session.commit()
    store[{"id": "b"}] = {"doc": NOT_STORABLE}
    with pytest.raises(SQLAlchemyError):
        read(store)
    assert {"id": "a"} in store and {"id": "b"} not in store


def test_without_autocommit_an_error_that_ends_no_transaction_keeps_pending_changes():
    store = _persister(autocommit=False)
    store[{"id": "a"}] = {"doc": "x"}
    with pytest.raises(sqlalchemy.exc.InvalidRequestError):
        store[{"no_such_field": 1}]
    with pytest.raises(SQLAlchemyError):
        store[{"id": NOT_STORABLE}]
    assert store[{"id": "a"}].doc == "x"
