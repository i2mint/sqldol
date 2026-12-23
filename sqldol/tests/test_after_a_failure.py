"""A store stays usable after a write or a read fails: its session is rolled back."""

import sqlite3

import pytest
import sqlalchemy
from sqlalchemy.exc import SQLAlchemyError

from sqldol import SQLAlchemyPersister, SQLAlchemyTupleStore

NOT_STORABLE = {"not": "a string"}  # a dict in a text column: sqlite refuses to bind it


def _persister(uri="sqlite:///:memory:", **kwargs):
    return SQLAlchemyPersister(
        uri=uri,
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


@pytest.mark.parametrize("autocommit", [True, False])
def test_a_lost_connection_is_raised_once(tmp_path, autocommit):
    uri = f"sqlite:///{(tmp_path / 'db.sqlite').as_posix()}"
    store = _persister(uri, autocommit=autocommit)
    store[{"id": "a"}] = {"doc": "x"}
    store.session.commit()

    def lose_connection(context):
        context.is_disconnect = True

    def fail(*_):
        raise sqlite3.OperationalError("connection lost")

    engine = store.session.get_bind()
    sqlalchemy.event.listen(engine, "handle_error", lose_connection)
    sqlalchemy.event.listen(engine, "before_cursor_execute", fail)
    with pytest.raises(sqlalchemy.exc.OperationalError):
        len(store)
    sqlalchemy.event.remove(engine, "before_cursor_execute", fail)
    sqlalchemy.event.remove(engine, "handle_error", lose_connection)
    assert len(store) == 1
    store.session.close()
    engine.dispose()  # Windows can't remove a file that is open


def test_a_refused_pending_write_is_raised_by_items_as_what_it_is():
    store = _persister(autocommit=False)
    store[{"id": "a"}] = {"doc": "x"}
    store[{"id": "b"}] = {"doc": "y"}
    store.session.commit()
    store._prefetch_batch = 1  # so that rows are still to be loaded after the first item
    items = iter(store.items())
    next(items)
    store[{"id": "c"}] = {"doc": NOT_STORABLE}
    with pytest.raises(SQLAlchemyError) as excinfo:
        list(items)
    assert not isinstance(excinfo.value, sqlalchemy.exc.PendingRollbackError)
    assert len(store) == 2
