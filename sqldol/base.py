"""Base objects for sqldol"""

from datetime import date, datetime
from typing import Union, List, Literal
from collections.abc import Iterable, Iterable, Mapping, Sized, MutableMapping
from sqlalchemy import (
    Table,
    MetaData,
    delete,
    select,
    insert,
    exists,
    update,
    func,
    Engine,
    Column,
    and_,
)

from sqlalchemy import Table, Column, MetaData
from sqlalchemy.sql.elements import ClauseElement, Grouping
from sqldol.util import ensure_engine, rows_iter, EngineSpec


class TablesDol(Mapping):
    def __init__(self, engine: EngineSpec, metadata=None):
        self.engine = ensure_engine(engine)
        self.metadata = metadata or MetaData()
        self.metadata.reflect(bind=self.engine)

    def __getitem__(self, key):
        # return PostgresBaseKvReader(self.engine, key)
        # Or do something with this and wrap_kvs, because then it's all ops
        # on self.metadata.tables
        return self.metadata.tables[key]

    def __iter__(self):
        return iter(self.metadata.tables)

    def __len__(self):
        return len(self.metadata.tables)


from sqlalchemy import Table, Column


class TableColumnsDol(Mapping):
    def __init__(self, table: Table):
        self.table = table

    def __iter__(self) -> Iterable[str]:
        """Yields the column names of the table."""
        return (column_obj.name for column_obj in self.table.c)

    def __getitem__(self, column_name: str) -> Column:
        """Returns the column object corresponding to the column_name."""
        return self.table.c[column_name]

    def __len__(self) -> int:
        """Number of columns of the table."""
        return len(self.table.c)

    def __contains__(self, column_name: str) -> bool:
        """Returns True if the column name exists in the table."""
        return column_name in self.table.c


def ensure_table_and_engine(table, engine) -> Table:
    if engine is None:
        assert isinstance(table, Table), (
            "If engine is not provided, table must be a Table object"
        )
        engine = table.bind
    else:
        engine = ensure_engine(engine)
    if isinstance(table, str):
        try:
            table = Table(table, MetaData(), autoload_with=engine)
        except Exception as e:
            table = Table(table, MetaData())
    if isinstance(table, Table):
        return table, engine
    else:
        raise ValueError(f"table must be a string or a Table object, not {type(table)}")


# from sqldol
class TableRows(Sized, Iterable):
    def __init__(self, table: Table, filt=None, *, engine: Engine = None):
        table, engine = ensure_table_and_engine(table, engine)
        if engine is None:
            self.engine = table.bind
        else:
            self.engine = ensure_engine(engine)

        self.table = table
        self.filt = filt

    def __iter__(self):
        with rows_iter(self.table, self.filt, engine=self.engine) as result:
            yield from result

    def __len__(self):
        # Note: Counted by the database, not read off a SELECT's ``rowcount``, which
        # is -1 on drivers that don't pre-buffer results (SQLite, for one) -- so
        # ``len()`` raised ``ValueError`` there instead of counting.
        query = select(func.count()).select_from(self.table)
        if self.filt is not None:
            query = query.where(self.filt)
        with self.engine.connect() as connection:
            return connection.execute(query).scalar_one()

    @property
    def table_name(self):
        return self.table.name

    @property
    def column_names(self):
        return [col.name for col in self.table.columns]


# TODO: Extend TableRows to TableRowsReader by adding a __getitem__ method?


class PostgresBaseColumnsReader(Mapping):
    """Here, keys are column names and values are column values"""

    def __init__(self, engine, table_name):
        self.engine = ensure_engine(engine)
        self.table_name = table_name
        self.metadata = MetaData()
        self.table = Table(self.table_name, self.metadata, autoload_with=self.engine)

    def __iter__(self):
        return (column_obj.name for column_obj in self.table.columns)

    def __len__(self):
        return len(self.table.columns)

    def __getitem__(self, column_name):
        query = select(self.table).with_only_columns([self.table.c[column_name]])
        with self.engine.connect() as connection:
            result = connection.execute(query)
            return result.fetchall()

        # # TODO: Finish
        # query = select(self.table).with_only_columns([self.table.c[key]])
        # with self.engine.connect() as connection:
        #     result = connection.execute(query)
        #     return result.fetchall()


def _get_primary_key_of_table(engine, table_name, metadata=None):
    metadata = metadata or MetaData()
    metadata.reflect(bind=engine)
    table = metadata.tables[table_name]
    return [key.name for key in table.primary_key.columns]


def _get_columns_of_table(engine, table_name, metadata=None):
    tables = TablesDol(engine, metadata)
    return list(TableColumnsDol(tables[table_name]))


def _validate_key_columns(engine, table_name, key_columns):
    # TODO: Could do more. For example, use primary key by default if it exists,
    #   and/or check the unique keys, etc.
    if key_columns is None:
        column_names = _get_columns_of_table(engine, table_name)
        msg = (
            f"You need to specify key_columns. "
            f"The columns of {table_name} are {column_names}."
        )
        raise ValueError(msg)

    return key_columns


MissingKeyPolicy = Literal["empty", "raise"]
_missing_key_policies = ("empty", "raise")


def _validate_missing_key_policy(missing_key_policy) -> MissingKeyPolicy:
    """Validate a ``missing_key_policy`` at construction time, not at lookup time."""
    if missing_key_policy not in _missing_key_policies:
        msg = (
            f"missing_key_policy must be one of {_missing_key_policies}, "
            f"not {missing_key_policy!r}"
        )
        raise ValueError(msg)
    return missing_key_policy


# TODO: Make SqlBaseKvReader into a context manager. See https://github.com/i2mint/dol/discussions/49#discussioncomment-8658626
# TODO: Refactor idea: Make a query class and a query executor class. Two layers below SqlBaseKvReader.
# TODO: Extend key_columns to be multiple
# TODO: Handle single and multiple key and value columns to avoid 1-tuples
# TODO: Do we waste time opening and closing connections
#       (perhaps we should make the whole SqlBaseKvReader a context manager?)
class SqlBaseKvReader(Mapping):
    """A mapping view of a table,
    where keys are values from a key column and values are values from a value column.
    ``filt``, a condition on the columns (e.g. ``sqlalchemy.column("age") > 30``), keeps
    only the rows that meet it: the others are not iterated, counted nor looked up. Its
    columns are named so, not taken from a ``Table`` of your own: the query would then be
    about two tables. It is for reading: a write (see ``SqlBaseKvStore``) acts on all the
    rows of its key.

    The ``missing_key_policy`` keyword decides what a lookup of an absent key does:

    - ``'empty'`` (the default) returns an empty result. This is the historical
      behavior, kept as the default for backwards compatibility, but note that it
      makes the inherited ``__contains__`` and ``get(key, default)`` lie: because
      ``Mapping`` implements both in terms of ``__getitem__`` raising ``KeyError``,
      every key looks present and ``get`` never returns its default.
    - ``'raise'`` raises ``KeyError``, which is what ``collections.abc.Mapping``
      requires and what makes ``in`` and ``get`` truthful.
    """

    def __init__(
        self,
        engine,
        table_name,
        key_columns: str = None,
        value_columns: str | list[str] = None,
        filt=None,
        *,
        missing_key_policy: MissingKeyPolicy = "empty",
    ):
        self.engine = ensure_engine(engine)
        self.missing_key_policy = _validate_missing_key_policy(missing_key_policy)
        self.table_name = table_name
        key_columns = _validate_key_columns(self.engine, self.table_name, key_columns)
        self.metadata = MetaData()
        self.table = Table(self.table_name, self.metadata, autoload_with=self.engine)
        assert isinstance(key_columns, str), "Must be a single column name"  # for now!
        self.key_columns = key_columns
        self._column_names = [col.name for col in self.table.columns]
        if value_columns is None:
            value_columns = self._column_names
        elif isinstance(value_columns, str):
            value_columns = [value_columns]
        self.value_columns = value_columns
        self.filt = filt
        self._prepare()

    def _prepare(self):
        self._table_selection_query = self._filtered(select(self.table))
        self._key_index = self._column_names.index(self.key_columns)
        self._value_indices = list(map(self._column_names.index, self.value_columns))

    def _filtered(self, query):
        if self.filt is None:
            return query
        # and_: a boolean column alone becomes a comparison where the database needs
        # one (SQL Server). Grouping: a text in it may hold an OR.
        return query.where(Grouping(and_(self.filt)))

    def _extract_key(self, row):
        return row[self._key_index]

    def _extract_values(self, row):
        return [row[i] for i in self._value_indices]

    def __iter__(self):
        with self.engine.connect() as connection:
            result = connection.execute(self._table_selection_query)
            for row in result:
                yield self._extract_key(row)

    def __len__(self):
        # Note: A SELECT's ``rowcount`` is -1 on drivers that don't pre-buffer
        # results (SQLite, for one), so the row count has to be asked for directly.
        query = self._filtered(select(func.count()).select_from(self.table))
        with self.engine.connect() as connection:
            return connection.execute(query).scalar_one()

    def __getitem__(self, key):
        query = self._table_selection_query.where(self.table.c[self.key_columns] == key)
        with self.engine.connect() as connection:
            if self.missing_key_policy == "raise":
                rows = connection.execute(query).fetchall()
                if not rows:
                    raise KeyError(key)
                return map(self._extract_values, rows)
            try:
                result = connection.execute(query)
                return map(self._extract_values, result.fetchall())
            except Exception:
                # Note: Narrowed from a bare ``except`` so that KeyboardInterrupt
                # and SystemExit are no longer swallowed.
                return None

    # def __getitem__(self, key):
    #     query = select(self.table).where(self.table.c[self.key_columns] == key)
    #     with self.engine.connect() as connection:
    #         result = connection.execute(query)
    #         item = result.first()
    #         item_values = {}
    #         i = 0
    #         for c in self.table.columns:
    #             item_values[c.name] = item[i]
    #             i += 1

    # return item_values
    # # return map(self._extract_values, result.fetchall())


# TODO: Needs to be made compliant with the "Base" strategy (see SqlBaseKvReader)
#    For example, perhaps values are not dicts, but lists of rows
class SqlBaseKvStore(SqlBaseKvReader, MutableMapping):
    def _key_column(self, column_name):
        """The ``Column`` object named ``column_name``, or an informative ``ValueError``.

        Going through ``self.table.c`` means a column name is never spliced into SQL
        text: only names the table actually has can be used, and SQLAlchemy quotes
        them as the dialect requires. As with unquoted names in SQL, a name that
        matches no column exactly but exactly one column case-insensitively
        resolves to that column.

        An unknown column is a ``ValueError``, not a ``KeyError``, so that a typo is
        not mistaken for "that key is absent" by callers catching ``KeyError``.
        """
        if column_name in self.table.c:
            return self.table.c[column_name]
        if isinstance(column_name, str):
            matches = [c for c in self.table.c if c.name.lower() == column_name.lower()]
            if len(matches) == 1:
                return matches[0]
        msg = (
            f"{column_name!r} is not a column of table {self.table_name!r}. "
            f"Its columns are {self._column_names}."
        )
        raise ValueError(msg)

    def _mk_column_filter(self, key):
        """The ``WHERE`` clause selecting the rows of ``key``.

        A ``Mapping`` key is a ``{column_name: value, ...}`` conjunction; any other key
        is the value of the (single) key column. Values are always bound parameters,
        never interpolated into SQL text, so keys containing quotes, semicolons or
        ``--`` are matched literally. For non-mapping keys this is the same
        comparison ``__getitem__`` makes.
        """
        if isinstance(key, Mapping):
            if not key:
                raise ValueError("A mapping key must name at least one column")
            return and_(*(self._key_column(col) == val for col, val in key.items()))
        if isinstance(key, (tuple, list)):
            msg = (
                f"Only a single key column ({self.key_columns!r}) is supported, so a "
                f"key can't be a {type(key).__name__}. To match several columns, use "
                f"a mapping key: {{column_name: value, ...}}."
            )
            raise TypeError(msg)
        return self._key_column(self.key_columns) == key

    def _is_same(self, column_name, a, b) -> bool:
        """Whether two values are one in a column: ``1`` and ``"1"`` are if it has ints.

        An SQL expression counts as the same: only the database knows its value.
        """
        if isinstance(a, ClauseElement) or isinstance(b, ClauseElement):
            return True
        if a is None or b is None:
            return a is b
        if a == b or str(a) == str(b):
            return True
        try:
            of_column = self.table.c[column_name].type.python_type
            if of_column is bool:  # any text but "" would be True
                return False
            if issubclass(of_column, date):  # datetime too
                a, b = (datetime.fromisoformat(str(x)) for x in (a, b))
                return a == b if of_column is datetime else a.date() == b.date()
            return of_column(str(a)) == of_column(str(b))
        except (NotImplementedError, TypeError, ValueError, ArithmeticError):
            return False

    def _new_row(self, key, value) -> dict:
        """The columns of ``value`` with those of ``key``, which it need not repeat."""
        key = key if isinstance(key, Mapping) else {self.key_columns: key}
        columns = [(self._key_column(name), v) for name, v in key.items()]
        key_values = {
            c.name: v
            for c, v in columns
            # not written: what the database computes, and a None that cannot be a key
            # (it stands for a key that the database gives, or the value)
            if c.computed is None
            and not (v is None and (c.primary_key or not c.nullable))
        }
        for col, key_value in key_values.items():
            if col in value and not self._is_same(col, value[col], key_value):
                raise ValueError(
                    f"The value's {col!r} ({value[col]!r}) is not the key's ({key_value!r})"
                )
        return {**key_values, **value}

    def __setitem__(self, key, value):
        """Write the columns of ``value`` in the row of ``key``, or in a new row.

        A new row holds the key too: a ``ValueError`` if ``value`` names another one
        (a key that the database computes is neither written nor checked).
        """
        filter = self._mk_column_filter(key)
        query = select(self.table).where(filter)

        with self.engine.connect() as connection:
            # Note: Existence is asked of the rows themselves, not of ``rowcount``,
            # which a SELECT reports as -1 on drivers that don't pre-buffer results
            # (SQLite, for one) -- the same trap ``__len__`` used to fall into. Going
            # by ``rowcount`` there made every write to an existing key an INSERT, so
            # the table grew a duplicate row and the old value kept being read back.
            key_is_present = connection.execute(query).first() is not None

            if key_is_present:
                query = update(self.table).values(**value).where(filter)
            else:
                query = insert(self.table).values(**self._new_row(key, value))

            connection.execute(query)
            connection.commit()  # TODO: Add in the context manager?

        # TODO: Should we return something useful?

    def __delitem__(self, key) -> None:
        filter = self._mk_column_filter(key)
        query = delete(self.table).where(filter)

        with self.engine.connect() as connection:
            connection.execute(query)
            connection.commit()  # TODO: Add in the context manager?

        # TODO: Should we return something useful?


SqlKvStore = SqlBaseKvStore
