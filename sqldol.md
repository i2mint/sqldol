> built 2026-12-24 08:21 UTC from d8b68f2 (master) · sqldol 0.1.18. Details: build_info.json

# index.html.md

# sqldol

SQL (through SQLAlchemy) with a simple (dict-like or list-like) interface

## Installation

```bash
pip install sqldol
```

## Quick Start

### Basic Usage with SQLAlchemyStore

```python
from sqldol import SQLAlchemyStore, SQLAlchemyPersister  # the TYPE_* constants live on the persister

# Connect to an in-memory SQLite database
store = SQLAlchemyStore(
    uri='sqlite:///:memory:',
    collection_name='users',
    key_fields={'user_id': SQLAlchemyPersister.TYPE_INTEGER},
    data_fields={'name': SQLAlchemyPersister.TYPE_STRING, 'email': SQLAlchemyPersister.TYPE_STRING}
)

# Create
store[{'user_id': 1}] = {'name': 'Alice', 'email': 'alice@acme.dev'}

# Read
user = store[{'user_id': 1}]
print(user.name)  # Alice

# Update
store[{'user_id': 1}] = {'name': 'Alice Smith', 'email': 'alice.smith@acme.dev'}

# Delete
del store[{'user_id': 1}]
```

### Working with Different Store Types

The `Sql*Reader`/`SqlDictStore` examples below read a table through a SQLAlchemy engine. Here is a small SQLite table to try them on:

```python
import sqlalchemy as sa

engine = sa.create_engine('sqlite:///:memory:')
with engine.begin() as conn:
    conn.execute(sa.text("CREATE TABLE my_table (id TEXT, name TEXT, age INTEGER, category TEXT, price REAL)"))
    conn.execute(sa.text("""INSERT INTO my_table VALUES
        ('user123', 'John', 30, 'people', NULL),
        ('1', 'Phone', NULL, 'electronics', NULL),
        ('2', 'Laptop', NULL, 'electronics', NULL),
        ('123', 'Widget', NULL, 'tools', 19.99)"""))
```

#### SqlDictStore - Dictionary Values

```python
from sqldol import SqlDictStore

# Returns single dictionaries as values
dict_store = SqlDictStore(engine, 'my_table', key_columns='id', value_columns=['name', 'age'])

# Access returns a dictionary
user_data = dict_store['user123']  # {'name': 'John', 'age': 30}
```

#### SqlRowsReader - List of Rows

```python
from sqldol import SqlRowsReader

# Returns lists of rows (each row a list)
rows_reader = SqlRowsReader(engine, 'my_table', key_columns='category', value_columns=['id', 'name'])

# Access returns a list of rows
items = rows_reader['electronics']  # [['1', 'Phone'], ['2', 'Laptop']]
```

#### SqlRowReader - Single Row

```python
from sqldol import SqlRowReader

# Returns a single row (a list)
row_reader = SqlRowReader(engine, 'my_table', key_columns='id', value_columns=['name', 'price'])

# Access returns a row
item = row_reader['123']  # ['Widget', 19.99]
```

### Database Connection Examples

#### SQLite

```python
from sqldol import SQLAlchemyStore

# File-based SQLite
store = SQLAlchemyStore('sqlite:///my_database.db', 'my_table')

# In-memory SQLite
store = SQLAlchemyStore('sqlite:///:memory:', 'my_table')
```

#### PostgreSQL

```python
store = SQLAlchemyStore(
    'postgresql://user:password@localhost:5432/my_db',
    'my_table'
)
```

#### MySQL

```python
store = SQLAlchemyStore(
    'mysql://user:password@localhost/my_db',
    'my_table'
)
```

### Working with Complex Data Types

```python
from sqldol import SQLAlchemyStore, SQLAlchemyPersister
from sqlalchemy import JSON

# Store with JSON field
store = SQLAlchemyStore(
    uri='sqlite:///example.db',
    collection_name='products',
    key_fields={'product_id': SQLAlchemyPersister.TYPE_STRING},
    data_fields={
        'name': SQLAlchemyPersister.TYPE_STRING,
        'metadata': JSON  # Store complex data as JSON
    }
)

# Store complex data
store[{'product_id': 'PROD001'}] = {
    'name': 'Smartphone',
    'metadata': {
        'specs': {'ram': '8GB', 'storage': '128GB'},
        'tags': ['electronics', 'mobile'],
        'reviews': {'average': 4.5, 'count': 150}
    }
}
```

### Tuple-based Operations

```python
import sqlalchemy as sa
from sqldol import SQLAlchemyTupleStore

# Work with tuples for both keys and values
tuple_store = SQLAlchemyTupleStore(
    uri='sqlite:///:memory:',
    collection_name='coordinates',
    key_fields={'x': sa.Integer, 'y': sa.Integer},
    data_fields={'label': sa.String, 'value': sa.Float},
)
# (a plain list of names also works; every column then gets ``default_field_type``, a String)

# Keys and values are tuples
tuple_store[(10, 20)] = ('Point A', 42.0)
point_data = tuple_store[(10, 20)]  # ('Point A', 42.0)
```

## Overview

`sqldol` provides a pythonic, dict-like interface to SQL databases using SQLAlchemy under the hood. It allows you to interact with SQL tables as if they were Python dictionaries or lists, making database operations more intuitive and less verbose.

## Key Features

- **Dict-like interface**: Access SQL tables like Python dictionaries
- **Multiple store types**: Choose from various store implementations based on your needs
- **SQLAlchemy integration**: Built on top of SQLAlchemy for robust database support
- **Flexible data formats**: Work with rows as tuples, dictionaries, or raw data
- **Simple CRUD operations**: Create, read, update, and delete with familiar Python syntax

## Advanced Usage

### Database Collections

```python
from sqldol import SqlDbReader

# Access multiple tables in a database
db = SqlDbReader.from_uri('sqlite:///my_app.db')

# List all tables
tables = list(db)  # ['users', 'products', 'orders']

# Access specific table
users_table = db['users']
all_users = list(users_table)  # List of all user rows
```

### Custom Persisters

```python
from sqldol import SQLAlchemyPersister

# Lower-level access for custom operations
persister = SQLAlchemyPersister(
    uri='sqlite:///custom.db',
    collection_name='events',
    key_fields={'event_id': SQLAlchemyPersister.TYPE_STRING},
    data_fields={'timestamp': SQLAlchemyPersister.TYPE_STRING, 'data': SQLAlchemyPersister.TYPE_TEXT}
)

# Direct access to the SQLAlchemy query of the table (a free function, not a method:
# a method would be served unchanged by every dol wrapper, in the persister's coordinates)
from sqldol import ops

query_result = ops.query(persister).filter_by(event_id='EVT001').first()

# Under a wrapper (e.g. SQLAlchemyTupleStore) the rows are the persister's ORM rows, not
# the store's tuples: ops.query refuses unless you say so
# ops.query(tuple_store, leaf_coordinates=True)
```

### Microsoft Access files (.mdb, .accdb)

Read an Access file (Jet3/Access 97, Jet4, ACE; any extension) as a Mapping of tables, or copy it into SQLite and use every sqldol store on it. A reading backend is needed, and none is a hard dependency: the mdbtools programs on your `PATH` (`brew install mdbtools`, `apt install mdbtools`; the more complete reader), or `pip install "sqldol[access]"` (pure-Python `access-parser`). With both, the first that opens the file is used. `sqldol.access.check_requirements()` says which you have.

```python
from sqldol import AccessReader, AccessColumns, access_engine, SqlDictReader

db = AccessReader('inventory.mdb')      # backend: first that opens it, or backend='mdbtools'
list(db)                                # ['Items', 'Categories']
AccessColumns(db)['Items']              # ['ID', 'Title', 'Price']
db['Items'][0]                          # {'ID': 1, 'Title': 'alpha', 'Price': 1.5}

engine = access_engine(db)              # in-memory SQLite copy (sqlite_path=... to keep it)
SqlDictReader(engine, 'Items', key_columns='ID')[1]
```

Values come back the same from both backends: Currency/Numeric as `Decimal`, Yes/No as `bool`, GUIDs as `'{XXXXXXXX-...}'`, date/times as `'YYYY-MM-DD HH:MM:SS'`. The engine is a snapshot: writes go to the SQLite copy, never back to the Access file.

## Testing

The project includes comprehensive tests. To run them:

```bash
# Install test dependencies
pip install pytest

# Run tests
pytest sqldol/tests/
```

## Supported Data Types

The constants below are attributes of `SQLAlchemyPersister`:

- `TYPE_INTEGER`: Integer values
- `TYPE_STRING`: Variable-length strings
- `TYPE_TEXT`: Long text fields
- `TYPE_BOOLEAN`: Boolean values
- `TYPE_BLOB`: Binary data
- Plus any SQLAlchemy type (JSON, DateTime, etc.)

## Contributing

Contributions are welcome! Please feel free to submit pull requests or open issues for bugs and feature requests.

## License

[License information would go here]

## Related Projects

- [dol](https://github.com/i2mint/dol) - The underlying framework for dict-like interfaces
- [SQLAlchemy](https://www.sqlalchemy.org/) - The SQL toolkit powering sqldol


# api.html.md

# API reference

| [`sqldol`](_autosummary/sqldol.html.md#module-sqldol)   | sql with a simple (dict-like or list-like) interface   |
|-------------------------------------------------------------------------|--------------------------------------------------------|


# _autosummary/sqldol.html.md

# sqldol

sql with a simple (dict-like or list-like) interface

### Modules

| [`access`](_autosummary/sqldol.access.html.md#module-sqldol.access)     | Read Microsoft Access files (`.mdb`, `.accdb`: Jet3, Jet4, ACE) as Mappings and as engines.   |
|----------------------------------------------------------------------------------|-----------------------------------------------------------------------------------------------|
| [`base`](_autosummary/sqldol.base.html.md#module-sqldol.base)         | Base objects for sqldol                                                                       |
| [`ops`](_autosummary/sqldol.ops.html.md#module-sqldol.ops)           | Leaf-level operations, as free functions over the caller's (possibly wrapped) store.          |
| [`sql_base`](_autosummary/sqldol.sql_base.html.md#module-sqldol.sql_base) | Independent legacy DOLs sql with a simple (dict-like or list-like) interface                  |
| [`stores`](_autosummary/sqldol.stores.html.md#module-sqldol.stores)     | Higher level stores for sql data                                                              |
| [`util`](_autosummary/sqldol.util.html.md#module-sqldol.util)         | Utils for sqldol                                                                              |


# _autosummary/sqldol.access.html.md

# sqldol.access

Read Microsoft Access files (`.mdb`, `.accdb`: Jet3, Jet4, ACE) as Mappings and as engines.

There is no SQLAlchemy dialect for Access off Windows, so this module bridges into the seam the
rest of sqldol already has (`engine`):

- [`AccessReader`](_autosummary/sqldol.access.html.md#sqldol.access.AccessReader) `(path)` is a `Mapping` of table name to rows (a list of dicts).
  No SQL involved. [`AccessColumns`](_autosummary/sqldol.access.html.md#sqldol.access.AccessColumns) `(path_or_reader)` is its sibling: table name to
  column names, in definition order.
- [`access_engine()`](_autosummary/sqldol.access.html.md#sqldol.access.access_engine) `(path)` copies the tables into SQLite (in memory unless you give a
  `sqlite_path`) and returns a SQLAlchemy `Engine`, so every sqldol store works on an Access
  file: `TablesDol(engine)`, `SqlDictReader(engine, 'Items', key_columns='ID')`, …
  It is a **snapshot**: writes through that engine change the copy, never the Access file.
- [`check_requirements()`](_autosummary/sqldol.access.html.md#sqldol.access.check_requirements) says which backends this machine has, and how to get one.

The file is read by a **backend**, chosen at runtime. None is a hard dependency:

- `'mdbtools'`: the mdbtools command-line programs, if they are on `PATH`
  (`brew install mdbtools`, `apt install mdbtools`). Called as programs, not linked.
  Reads Jet3, Jet4 and ACE, with Access’s own column types.
- `'access_parser'`: pure Python, `pip install "sqldol[access]"` (Apache-2.0). Needs
  nothing else, but cannot open some files (ACE `.accdb` files written by Jackcess, some
  long memo layouts).

`backend=None` tries the available ones in that order and takes the first that opens the
file. A backend can also be any callable `backend(path)` returning an object with
`table_names()`, `column_names(table)` and `rows(table)` (an iterable of dicts); UCanAccess
would fit there. A *live* Windows ODBC engine would not: it would be its own function, since
`access_engine`’s contract is that it never writes to the Access file.

Values are normalised so the two backends agree: text is `str` (Jet3 read as cp1252),
Currency and Numeric are `decimal.Decimal`, Yes/No is `bool`, Replication ID (GUID) is
`'{0B339502-3145-11D2-8D45-0080C6FD2CAA}'`, binary is `bytes`, and date/times are
`'YYYY-MM-DD HH:MM:SS'` strings. Known differences that remain:

- Jet3 text holding UTF-8 bytes (text pasted into the database already encoded): `mdbtools`
  shows it as Access does (`'â€”'`); `access_parser` tries UTF-8 first and gives the
  intended `'—'`.
- `access_parser` returns a Currency field that has a Format property as the formatted
  string (`'$1,234.57'`), which cannot be turned back into the exact amount.

Each table is read into memory whole (`reader[table]`, and one table at a time by
`access_engine`).

```pycon
>>> reader = AccessReader('some.mdb', backend=_DictSource.factory({
...     'Items': [{'ID': 1, 'Title': 'alpha'}, {'ID': 2, 'Title': 'beta'}],
... }))
>>> list(reader)
['Items']
>>> reader['Items'][1]
{'ID': 2, 'Title': 'beta'}
>>> from sqldol import SqlDictReader
>>> engine = access_engine(reader)
>>> SqlDictReader(engine, 'Items', key_columns='ID')[2]
{'ID': 2, 'Title': 'beta'}
```

(`_DictSource` stands in for a real file here; with one, write `AccessReader('songs.mdb')`.)

### Module Attributes

| [`BACKENDS`](_autosummary/sqldol.access.html.md#sqldol.access.BACKENDS)   | Shipped backends, in the order `backend=None` tries them.   |
|-------------------------------------------------------------|-------------------------------------------------------------|

### Functions

| [`access_engine`](_autosummary/sqldol.access.html.md#sqldol.access.access_engine)(path_or_reader, \*[, ...])   | Copy an Access file's tables into SQLite and return the SQLAlchemy `Engine`.   |
|---------------------------------------------------------------------------------------------|--------------------------------------------------------------------------------|
| [`check_requirements`](_autosummary/sqldol.access.html.md#sqldol.access.check_requirements)(\*[, verbose])          | Which Access backends this machine has; prints how to get the missing ones.    |

### Classes

| [`AccessReader`](_autosummary/sqldol.access.html.md#sqldol.access.AccessReader)(path, \*[, backend])            | A `Mapping` of an Access file's table names to their rows (lists of dicts).           |
|-----------------------------------------------------------------------------------------------|---------------------------------------------------------------------------------------|
| [`AccessColumns`](_autosummary/sqldol.access.html.md#sqldol.access.AccessColumns)(path_or_reader, \*[, backend]) | A `Mapping` of an Access file's table names to their column names (definition order). |

### Exceptions

| [`MissingAccessBackendError`](_autosummary/sqldol.access.html.md#sqldol.access.MissingAccessBackendError)   | No backend that can read Access files is available (or the one asked for is not).   |
|------------------------------------------------------------------------------|-------------------------------------------------------------------------------------|
| [`AccessReadError`](_autosummary/sqldol.access.html.md#sqldol.access.AccessReadError)             | A backend could not read the file (or one of its tables).                           |

### *class* sqldol.access.AccessColumns(path_or_reader, `*`, backend=None)

Bases: [`Mapping`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Mapping)

A `Mapping` of an Access file’s table names to their column names (definition order).

The sibling of [`AccessReader`](_autosummary/sqldol.access.html.md#sqldol.access.AccessReader) over the same keys, rather than a
`reader.column_names(table)` method: dol wrappers map keys only through the Mapping
methods, so a key-taking method would be handed unmapped keys (i2mint/dol#83).
Pass a reader to share its open source, or a path (and `backend`) to open one.

### *exception* sqldol.access.AccessReadError

Bases: [`RuntimeError`](https://docs.python.org/3/builtins/exceptions.html#RuntimeError)

A backend could not read the file (or one of its tables).

### *class* sqldol.access.AccessReader(path, `*`, backend=None)

Bases: [`Mapping`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Mapping)

A `Mapping` of an Access file’s table names to their rows (lists of dicts).

`backend` is `None` (the first available one that opens the file), a name in
[`BACKENDS`](_autosummary/sqldol.access.html.md#sqldol.access.BACKENDS), or a callable `backend(path)` returning a source (see the module
docstring). System tables (`MSys*`) are not listed.

### sqldol.access.BACKENDS *= {'access_parser': <class 'sqldol.access.AccessParserSource'>, 'mdbtools': <class 'sqldol.access.MdbtoolsSource'>}*

Shipped backends, in the order `backend=None` tries them.

### *exception* sqldol.access.MissingAccessBackendError

Bases: [`ImportError`](https://docs.python.org/3/builtins/exceptions.html#ImportError)

No backend that can read Access files is available (or the one asked for is not).

### sqldol.access.access_engine(path_or_reader, `*`, sqlite_path=None, backend=None, tables=None)

Copy an Access file’s tables into SQLite and return the SQLAlchemy `Engine`.

* **Parameters:**
  * **path_or_reader** – the Access file, or an [`AccessReader`](_autosummary/sqldol.access.html.md#sqldol.access.AccessReader) already open on it.
  * **sqlite_path** – where the copy lives. `None` (default) keeps it in memory; a path
    writes a SQLite file there. A table of the same name already in it is replaced, in one
    transaction (a failed copy leaves it as it was).
  * **backend** ([`None`](https://docs.python.org/3/builtins/constants.html#None) | [`str`](https://docs.python.org/3/builtins/stdtypes.html#str) | [`Callable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Callable)) – as in [`AccessReader`](_autosummary/sqldol.access.html.md#sqldol.access.AccessReader) (ignored if a reader is given).
  * **tables** ([`Iterable`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Iterable)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str)] | [`None`](https://docs.python.org/3/builtins/constants.html#None)) – the tables to copy (default: all of them).

The engine is a snapshot: writing through it changes the copy, never the Access file.

### sqldol.access.check_requirements(`*`, verbose=True)

Which Access backends this machine has; prints how to get the missing ones.

```pycon
>>> sorted(check_requirements(verbose=False))
['access_parser', 'mdbtools']
```

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)[[`str`](https://docs.python.org/3/builtins/stdtypes.html#str), [`bool`](https://docs.python.org/3/builtins/functions.html#bool)]


# _autosummary/sqldol.base.html.md

# sqldol.base

Base objects for sqldol

### Functions

| `ensure_table_and_engine`(table, engine)   |    |
|--------------------------------------------|----|

### Classes

| [`PostgresBaseColumnsReader`](_autosummary/sqldol.base.html.md#sqldol.base.PostgresBaseColumnsReader)(engine, table_name)   | Here, keys are column names and values are column values                                                      |
|--------------------------------------------------------------------------------------------------|---------------------------------------------------------------------------------------------------------------|
| [`SqlBaseKvReader`](_autosummary/sqldol.base.html.md#sqldol.base.SqlBaseKvReader)(engine, table_name[, ...])      | A mapping view of a table, where keys are values from a key column and values are values from a value column. |
| [`SqlBaseKvStore`](_autosummary/sqldol.base.html.md#sqldol.base.SqlBaseKvStore)(engine, table_name[, ...])       |                                                                                                               |
| [`SqlKvStore`](_autosummary/sqldol.base.html.md#sqldol.base.SqlKvStore)                                      |                                                                                                               |
| [`TableColumnsDol`](_autosummary/sqldol.base.html.md#sqldol.base.TableColumnsDol)(table)                          |                                                                                                               |
| `TableRows`(table[, filt, engine])                                                               |                                                                                                               |
| [`TablesDol`](_autosummary/sqldol.base.html.md#sqldol.base.TablesDol)(engine[, metadata])                   |                                                                                                               |

### *class* sqldol.base.PostgresBaseColumnsReader(engine, table_name)

Bases: [`Mapping`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Mapping)

Here, keys are column names and values are column values

### *class* sqldol.base.SqlBaseKvReader(engine, table_name, key_columns=None, value_columns=None, filt=None, `*`, missing_key_policy='empty')

Bases: [`Mapping`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Mapping)

A mapping view of a table,
where keys are values from a key column and values are values from a value column.
`filt`, a condition on the columns (e.g. `sqlalchemy.column("age") > 30`), keeps
only the rows that meet it: the others are not iterated, counted nor looked up. Its
columns are named so, not taken from a `Table` of your own: the query would then be
about two tables. It is for reading: a write (see `SqlBaseKvStore`) acts on all the
rows of its key.

The `missing_key_policy` keyword decides what a lookup of an absent key does:

- `'empty'` (the default) returns an empty result. This is the historical
  behavior, kept as the default for backwards compatibility, but note that it
  makes the inherited `__contains__` and `get(key, default)` lie: because
  `Mapping` implements both in terms of `__getitem__` raising `KeyError`,
  every key looks present and `get` never returns its default.
- `'raise'` raises `KeyError`, which is what `collections.abc.Mapping`
  requires and what makes `in` and `get` truthful.

### *class* sqldol.base.SqlBaseKvStore(engine, table_name, key_columns=None, value_columns=None, filt=None, `*`, missing_key_policy='empty')

Bases: [`SqlBaseKvReader`](_autosummary/sqldol.base.html.md#sqldol.base.SqlBaseKvReader), [`MutableMapping`](https://docs.python.org/3/library/collections.abc.html#collections.abc.MutableMapping)

### sqldol.base.SqlKvStore

alias of [`SqlBaseKvStore`](_autosummary/sqldol.base.html.md#sqldol.base.SqlBaseKvStore)

### *class* sqldol.base.TableColumnsDol(table)

Bases: [`Mapping`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Mapping)

### *class* sqldol.base.TablesDol(engine, metadata=None)

Bases: [`Mapping`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Mapping)


# _autosummary/sqldol.ops.html.md

# sqldol.ops

Leaf-level operations, as free functions over the caller’s (possibly wrapped) store.

`dol` wraps stores by delegation, so a public *attribute* of a persister is served by every
wrapper above it unchanged, in the persister’s own coordinates (i2mint/sqldol#3, i2mint/dol#83).
`SQLAlchemyPersister.query` was such an attribute: on a `SQLAlchemyTupleStore` (which speaks
tuples) it handed back ORM rows, and anything filtered through it was in a different coordinate
system than the store, with nothing raising. A free function is handed the caller’s store itself,
so it can tell whether wrappers sit between the caller and the persister, and say so.

- [`query()`](_autosummary/sqldol.ops.html.md#sqldol.ops.query) `(store)` is the SQLAlchemy `Query` over the persister’s table. On a bare
  persister that is the store’s own coordinates. Under a wrapper it is not, so it is refused
  with [`WrappedStoreError`](_autosummary/sqldol.ops.html.md#sqldol.ops.WrappedStoreError) unless `leaf_coordinates=True` states that you want the
  persister’s rows and keys.

The removed `SQLAlchemyPersister.query` property and `SQLAlchemyPersister.setup` method
raise an `AttributeError` naming their replacement (`setup`, a whole-store rebind that no
wrapper could veto, has none: build a new store). The same design as cosmodol.ops, sshdol.ops
and s3dol’s ADR-0011.

`table`, `session` and `connection` are still plain attributes of the persister (they are
the SQLAlchemy objects it is built on). Through a wrapper they too are the persister’s, not the
store’s: treat them as leaf escape hatches.

```pycon
>>> import sqlalchemy
>>> from sqldol import SQLAlchemyTupleStore
>>> store = SQLAlchemyTupleStore(
...     "sqlite:///:memory:", "t",
...     key_fields={"id": sqlalchemy.String}, data_fields={"data": sqlalchemy.String},
... )
>>> store[("a",)] = ("one",)
>>> list(store)
[('a',)]
>>> query(store)
Traceback (most recent call last):
  ...
sqldol.ops.WrappedStoreError: SQLAlchemyTupleStore is not a bare SQLAlchemyPersister...
>>> [(row.id, row.data) for row in query(store, leaf_coordinates=True)]
[('a', 'one')]
```

### Functions

| [`query`](_autosummary/sqldol.ops.html.md#sqldol.ops.query)(store, \*[, leaf_coordinates])   | The SQLAlchemy `Query` over the table of `store`'s persister (rows are ORM objects).   |
|-----------------------------------------------------------------------------------------|----------------------------------------------------------------------------------------|

### Exceptions

| [`WrappedStoreError`](_autosummary/sqldol.ops.html.md#sqldol.ops.WrappedStoreError)   | An operation that answers in the persister's coordinates was given a wrapped store (i2mint/sqldol#3).   |
|----------------------------------------------------------------------|---------------------------------------------------------------------------------------------------------|

### *exception* sqldol.ops.WrappedStoreError

Bases: [`ValueError`](https://docs.python.org/3/builtins/exceptions.html#ValueError)

An operation that answers in the persister’s coordinates was given a wrapped store (i2mint/sqldol#3).

### sqldol.ops.query(store, `*`, leaf_coordinates=False)

The SQLAlchemy `Query` over the table of `store`’s persister (rows are ORM objects).

The rows are the persister’s: their keys and values are *not* mapped by any `dol`
wrapper between you and the persister. If `store` is such a wrapper (a
`SQLAlchemyTupleStore`, a key codec, a `filt_iter` view…), a `Query` could neither
honour its scope nor speak its keys, so `WrappedStoreError` is raised unless you pass
`leaf_coordinates=True`, which says you know.

A *subclass* of `SQLAlchemyPersister` counts as bare, even if it maps keys or values
itself: `query` cannot know.

* **Parameters:**
  * **store** – a `SQLAlchemyPersister`, wrapped or not
  * **leaf_coordinates** ([`bool`](https://docs.python.org/3/builtins/functions.html#bool)) – accept a wrapped `store` and return the persister’s query
* **Raises:**
  [**WrappedStoreError**](_autosummary/sqldol.ops.html.md#sqldol.ops.WrappedStoreError) – if `store` is wrapped and `leaf_coordinates` is not set


# _autosummary/sqldol.sql_base.html.md

# sqldol.sql_base

Independent legacy DOLs
sql with a simple (dict-like or list-like) interface

### Module Attributes

| [`SQL_IDENTIFIER_PATTERN`](_autosummary/sqldol.sql_base.html.md#sqldol.sql_base.SQL_IDENTIFIER_PATTERN)   | letters (Unicode included), digits, `_` or `$`, not all digits (MySQL allows e.g. `2020_sales`), optionally qualified by a schema (`schema.table`).   |
|---------------------------------------------------------------------------|-------------------------------------------------------------------------------------------------------------------------------------------------------|

### Functions

| [`iter_rows`](_autosummary/sqldol.sql_base.html.md#sqldol.sql_base.iter_rows)(connection, table_name[, ...])     | Iterate over the rows of a table, fetching `batch_size` rows per query.          |
|-----------------------------------------------------------------------------------------------|----------------------------------------------------------------------------------|
| [`validate_sql_identifier`](_autosummary/sqldol.sql_base.html.md#sqldol.sql_base.validate_sql_identifier)(name, \*[, pattern]) | Return `name` if it is safe to write into raw SQL text, else raise `ValueError`. |

### Classes

| [`DfSqlDbReader`](_autosummary/sqldol.sql_base.html.md#sqldol.sql_base.DfSqlDbReader)(connection)                         |                                                                                                 |
|----------------------------------------------------------------------------------------------------|-------------------------------------------------------------------------------------------------|
| [`RowKey`](_autosummary/sqldol.sql_base.html.md#sqldol.sql_base.RowKey)                                            | A hashable, immutable `{key_field: value}` dict: the key of one row of a `SQLAlchemyPersister`. |
| [`SQLAlchemyPersister`](_autosummary/sqldol.sql_base.html.md#sqldol.sql_base.SQLAlchemyPersister)([uri, collection_name, ...])  |                                                                                                 |
| [`SQLAlchemyStore`](_autosummary/sqldol.sql_base.html.md#sqldol.sql_base.SQLAlchemyStore)([uri, collection_name, ...])      |                                                                                                 |
| [`SQLAlchemyTupleStore`](_autosummary/sqldol.sql_base.html.md#sqldol.sql_base.SQLAlchemyTupleStore)([uri, collection_name, ...]) |                                                                                                 |
| [`SqlAlchemyDatabaseCollection`](_autosummary/sqldol.sql_base.html.md#sqldol.sql_base.SqlAlchemyDatabaseCollection)                      |                                                                                                 |
| [`SqlAlchemyReader`](_autosummary/sqldol.sql_base.html.md#sqldol.sql_base.SqlAlchemyReader)                                  |                                                                                                 |
| [`SqlDbCollection`](_autosummary/sqldol.sql_base.html.md#sqldol.sql_base.SqlDbCollection)(connection)                       | A collection of sql tables names.                                                               |
| [`SqlDbReader`](_autosummary/sqldol.sql_base.html.md#sqldol.sql_base.SqlDbReader)(connection)                           | A KvReader of sql tables.                                                                       |
| [`SqlTableRowsCollection`](_autosummary/sqldol.sql_base.html.md#sqldol.sql_base.SqlTableRowsCollection)(connection, table_name)    | Base class wrapping an sql table.                                                               |
| [`SqlTableRowsSequence`](_autosummary/sqldol.sql_base.html.md#sqldol.sql_base.SqlTableRowsSequence)(connection, table_name)      |                                                                                                 |

### *class* sqldol.sql_base.DfSqlDbReader(connection)

Bases: [`SqlDbReader`](_autosummary/sqldol.sql_base.html.md#sqldol.sql_base.SqlDbReader)

### *class* sqldol.sql_base.RowKey

Bases: [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

A hashable, immutable `{key_field: value}` dict: the key of one row of a `SQLAlchemyPersister`.

It *is* a `dict` (so it works anywhere the persister takes a key – `store[key]`,
`key in store` – and equals the plain dict with the same items), but, unlike a plain
dict, it is hashable, as a `Mapping` key must be (`set(store)`, `dict(store)`,
`store.keys() & other`), and so cannot be mutated. Key fields can also be read as
attributes (`key.id`), so code written for the ORM rows that `__iter__` used to yield
(`row.id`) keeps working.

```pycon
>>> k = RowKey(id='a')
>>> k == {'id': 'a'}, hash(k) == hash(RowKey(id='a')), {k: 1}[RowKey(id='a')], k.id
(True, True, 1, 'a')
>>> k['id'] = 'b'
Traceback (most recent call last):
  ...
TypeError: RowKey is immutable (it is hashable): build a new one
```

#### clear() → None.  Remove all items from D.

#### pop(`[d]`k) → v, remove specified key and return the corresponding value.

If the key is not found, return the default if given; otherwise,
raise a KeyError.

#### popitem(\*args, \*\*kwargs)

Remove and return a (key, value) pair as a 2-tuple.

Pairs are returned in LIFO (last-in, first-out) order.
Raises KeyError if the dict is empty.

#### setdefault(\*args, \*\*kwargs)

Insert key with a value of default if key is not in the dictionary.

Return the value for key if key is in the dictionary, else default.

#### update(`[E]`\*\*F) → None.  Update D from mapping/iterable E and F.

If E is present and has a .keys() method, then does:  for k in E.keys(): D[k] = E[k]
If E is present and lacks a .keys() method, then does:  for k, v in E: D[k] = v
In either case, this is followed by: for k in F:  D[k] = F[k]

### *class* sqldol.sql_base.SQLAlchemyPersister(uri='sqlite:///my_sqlite.db', collection_name='dol_default_table', \*, key_fields={'_id': <class 'sqlalchemy.sql.sqltypes.INTEGER'>}, data_fields={'data': <class 'sqlalchemy.sql.sqltypes.String'>}, autocommit=True, default_field_type=<class 'sqlalchemy.sql.sqltypes.String'>, \*\*db_kwargs)

Bases: `KvPersister`

#### ItemsView

alias of `_PrefetchingItemsView`

#### TYPE_BLOB

alias of `BLOB`

#### TYPE_BOOLEAN

alias of `BOOLEAN`

#### TYPE_INTEGER

alias of `INTEGER`

#### TYPE_STRING

alias of `String`

#### TYPE_TEXT

A basic SQL DB persister written with SQLAlchemy.

`store.items()` and `store.values()` (also through `dol` wrappers) read the table
with one query per batch of keys (500) instead of one per key. Each batch is a snapshot
taken when it starts; rows handed out stay in the session, as with any lookup. `dict(store)` does not (it asks `keys()` and
then `store[k]` per key): use `dict(store.items())`.

`table`, `session` and `connection` are the SQLAlchemy objects the persister is
built on. `dol` wrappers serve them unchanged, so through a wrapper they are leaf
escape hatches (the persister’s coordinates, not the store’s). The table’s `Query` is
`sqldol.ops.query(store)`; `query` and `setup` are not methods any more
(i2mint/sqldol#3).

alias of `TEXT`

#### ValuesView

alias of `_PrefetchingValuesView`

#### iter_rows()

Iterate the ORM row objects (what `__iter__` used to yield).

#### *property* query

use `sqldol.ops.query(store)`.

A public `query` is delegated by every `dol` wrapper, so `SQLAlchemyTupleStore.query`
handed back ORM rows while the store itself speaks tuples (i2mint/sqldol#3).

* **Type:**
  Removed

#### setup(\*args, \*\*kwargs)

Removed: build a new store (`SQLAlchemyPersister(uri, collection_name, ...)`).

A whole-store rebind cannot be intercepted or vetoed by the `dol` wrappers above
the persister, which delegate public attributes to it, so under a wrapper it
silently repointed the store at another database and table (i2mint/sqldol#3).

#### table_columns()

The column names of the store’s table (dialect-independent).

### *class* sqldol.sql_base.SQLAlchemyStore(uri='sqlite:///my_sqlite.db', collection_name='dol_default_table', \*, key_fields={'_id': <class 'sqlalchemy.sql.sqltypes.INTEGER'>}, data_fields={'data': <class 'sqlalchemy.sql.sqltypes.String'>}, autocommit=True, default_field_type=<class 'sqlalchemy.sql.sqltypes.String'>, \*\*db_kwargs)

Bases: `Store`

### *class* sqldol.sql_base.SQLAlchemyTupleStore(uri='sqlite:///my_sqlite.db', collection_name='dol_default_table', \*, key_fields={'_id': <class 'sqlalchemy.sql.sqltypes.INTEGER'>}, data_fields={'data': <class 'sqlalchemy.sql.sqltypes.String'>}, autocommit=True, default_field_type=<class 'sqlalchemy.sql.sqltypes.String'>, \*\*db_kwargs)

Bases: [`SQLAlchemyStore`](_autosummary/sqldol.sql_base.html.md#sqldol.sql_base.SQLAlchemyStore)

### sqldol.sql_base.SQL_IDENTIFIER_PATTERN *= re.compile('(?=[\\\\w$]\*[^\\\\W\\\\d])[\\\\w$]+(\\\\.(?=[\\\\w$]\*[^\\\\W\\\\d])[\\\\w$]+)?')*

letters
(Unicode included), digits, `_` or `$`, not all digits (MySQL allows e.g.
`2020_sales`), optionally qualified by a schema (`schema.table`). None of these
characters can end an identifier or start a new SQL token.

* **Type:**
  What a table name may look like where it is written into raw SQL text

### sqldol.sql_base.SqlAlchemyDatabaseCollection

alias of [`SqlDbCollection`](_autosummary/sqldol.sql_base.html.md#sqldol.sql_base.SqlDbCollection)

### sqldol.sql_base.SqlAlchemyReader

alias of [`SqlDbReader`](_autosummary/sqldol.sql_base.html.md#sqldol.sql_base.SqlDbReader)

### *class* sqldol.sql_base.SqlDbCollection(connection)

Bases: `Collection`

A collection of sql tables names.

### *class* sqldol.sql_base.SqlDbReader(connection)

Bases: [`SqlDbCollection`](_autosummary/sqldol.sql_base.html.md#sqldol.sql_base.SqlDbCollection), `KvReader`

A KvReader of sql tables. Keys are table names and values are SqlTable objects

### *class* sqldol.sql_base.SqlTableRowsCollection(connection, table_name, batch_size=2000, limit=10000000000000000)

Bases: `Collection`

Base class wrapping an sql table.
It is Iterable (yields rows (as tuples)) and Sized (i.e. you can call len on it).
It’s also a container, but brute-forced: should probably subclass if you want to perform `row in table` efficiently.

#### NOTE
Be aware of how this object works if you’re (1) talking to a table whose contents are changing dynamically.

* count_rows() will return the current count every time
* len returns the value of the \_row_count lazyprop
* \_row_count returns the length of the \_rows cache if it exists, and if not, will return the live count_rows
* if len (therefore \_row_count) is called before the object listed the rows (therefore filling it’s cache),
  : it will return the current number of rows, but if at the time of listing rows, the number of different,
    the number of rows will be updated to match number of rows cached.
* column_names is a cached property

### *class* sqldol.sql_base.SqlTableRowsSequence(connection, table_name, batch_size=2000, limit=10000000000000000)

Bases: [`SqlTableRowsCollection`](_autosummary/sqldol.sql_base.html.md#sqldol.sql_base.SqlTableRowsCollection), [`Sequence`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Sequence)

### sqldol.sql_base.iter_rows(connection, table_name, batch_size=1000, offset=0, limit=1000000000000)

Iterate over the rows of a table, fetching `batch_size` rows per query.

Yields at most `limit` rows, starting at row `offset` (like SQL’s
`LIMIT`/`OFFSET`), and stops at the end of the table: a page shorter than
the one requested means there is nothing after it.

`table_name` must pass [`validate_sql_identifier()`](_autosummary/sqldol.sql_base.html.md#sqldol.sql_base.validate_sql_identifier), and `batch_size`,
`offset` and `limit` must be integers, because they are written into the SQL text
(`batch_size` positive, `offset` and `limit` non-negative). Invalid arguments
raise `ValueError` at call time, before any row is requested.

```pycon
>>> import sqlite3
>>> con = sqlite3.connect(":memory:")
>>> _ = con.execute("CREATE TABLE t (x INTEGER)")
>>> _ = con.executemany("INSERT INTO t VALUES (?)", [(i,) for i in range(5)])
>>> list(iter_rows(con, "t", batch_size=2))
[(0,), (1,), (2,), (3,), (4,)]
>>> list(iter_rows(con, "t", batch_size=2, offset=1, limit=3))
[(1,), (2,), (3,)]
```

### sqldol.sql_base.validate_sql_identifier(name, `*`, pattern=re.compile('(?=[\\\\w$]\*[^\\\\W\\\\d])[\\\\w$]+(\\\\.(?=[\\\\w$]\*[^\\\\W\\\\d])[\\\\w$]+)?'))

Return `name` if it is safe to write into raw SQL text, else raise `ValueError`.

The raw-SQL paths of this module cannot bind a table name as a parameter (no SQL
dialect allows that), and they may be handed a plain DB-API connection that has no
quoting helper, so they only accept names matching an allowlist.

```pycon
>>> validate_sql_identifier("my_table")
'my_table'
>>> validate_sql_identifier("my_schema.my_table")
'my_schema.my_table'
>>> validate_sql_identifier("t; SELECT 1")
Traceback (most recent call last):
    ...
ValueError: Not a valid SQL table name: 't; SELECT 1'. ...
```


# _autosummary/sqldol.stores.html.md

# sqldol.stores

Higher level stores for sql data

### Classes

| [`SqlDictReader`](_autosummary/sqldol.stores.html.md#sqldol.stores.SqlDictReader)(engine, table_name[, ...])   | SqlBaseKvReader whose values are single dicts (the first one matchig the key).   |
|---------------------------------------------------------------------------------------------|----------------------------------------------------------------------------------|
| [`SqlDictStore`](_autosummary/sqldol.stores.html.md#sqldol.stores.SqlDictStore)(engine, table_name[, ...])    | SqlDictStore whose values are lists of dicts.                                    |
| [`SqlDictsReader`](_autosummary/sqldol.stores.html.md#sqldol.stores.SqlDictsReader)(engine, table_name[, ...])  | SqlBaseKvReader whose values are lists of dicts.                                 |
| [`SqlRowReader`](_autosummary/sqldol.stores.html.md#sqldol.stores.SqlRowReader)(engine, table_name[, ...])    | SqlBaseKvReader whose values are single rows (the first one matchig the key).    |
| [`SqlRowsReader`](_autosummary/sqldol.stores.html.md#sqldol.stores.SqlRowsReader)(engine, table_name[, ...])   | SqlBaseKvReader whose values are lists of rows (lists).                          |

### *class* sqldol.stores.SqlDictReader(engine, table_name, key_columns=None, value_columns=None, filt=None, `*`, missing_key_policy='empty')

Bases: `Store`

SqlBaseKvReader whose values are single dicts (the first one matchig the key).

### *class* sqldol.stores.SqlDictStore(engine, table_name, key_columns=None, value_columns=None, filt=None, `*`, missing_key_policy='empty')

Bases: `Store`

SqlDictStore whose values are lists of dicts.

### *class* sqldol.stores.SqlDictsReader(engine, table_name, key_columns=None, value_columns=None, filt=None, `*`, missing_key_policy='empty')

Bases: `Store`

SqlBaseKvReader whose values are lists of dicts.

### *class* sqldol.stores.SqlRowReader(engine, table_name, key_columns=None, value_columns=None, filt=None, `*`, missing_key_policy='empty')

Bases: `Store`

SqlBaseKvReader whose values are single rows (the first one matchig the key).

### *class* sqldol.stores.SqlRowsReader(engine, table_name, key_columns=None, value_columns=None, filt=None, `*`, missing_key_policy='empty')

Bases: `Store`

SqlBaseKvReader whose values are lists of rows (lists).


# _autosummary/sqldol.util.html.md

# sqldol.util

Utils for sqldol

### Functions

| [`create_table_from_dict`](_autosummary/sqldol.util.html.md#sqldol.util.create_table_from_dict)(data, \*, engine[, ...])   | Create a table from a dictionary of data.   |
|----------------------------------------------------------------------------------------------------|---------------------------------------------|
| `ensure_engine`(engine)                                                                            |                                             |
| `get_engine_insert_func`(engine)                                                                   |                                             |
| [`get_or_create_table`](_autosummary/sqldol.util.html.md#sqldol.util.get_or_create_table)(engine, table_name[, ...])    | Get or create a table in the database.      |
| `rows_iter`(table[, filt, engine])                                                                 |                                             |

### sqldol.util.create_table_from_dict(data, \*, engine, table_name='sqldol_test_table_2', delete_table_before_create_if_same_columns=True, type_mapping=((<class 'str'>, <class 'sqlalchemy.sql.sqltypes.Text'>), (<class 'int'>, <class 'sqlalchemy.sql.sqltypes.Integer'>), (<class 'float'>, <class 'sqlalchemy.sql.sqltypes.Float'>), (<class 'bool'>, <class 'sqlalchemy.sql.sqltypes.Boolean'>), (<class 'datetime.date'>, <class 'sqlalchemy.sql.sqltypes.Date'>), (<class 'datetime.datetime'>, <class 'sqlalchemy.sql.sqltypes.DateTime'>), (<class 'bytes'>, <class 'sqlalchemy.sql.sqltypes.LargeBinary'>), (<class 'bytearray'>, <class 'sqlalchemy.sql.sqltypes.LargeBinary'>), (<class 'decimal.Decimal'>, <class 'sqlalchemy.sql.sqltypes.Float'>), (<class 'dict'>, <class 'sqlalchemy.sql.sqltypes.JSON'>), (<class 'collections.abc.Sequence'>, <class 'sqlalchemy.sql.sqltypes.JSON'>), (<class 'set'>, <class 'sqlalchemy.sql.sqltypes.JSON'>), (<class 'collections.abc.Iterable'>, <class 'sqlalchemy.sql.sqltypes.JSON'>)))

Create a table from a dictionary of data.

### sqldol.util.get_or_create_table(engine, table_name, columns=None)

Get or create a table in the database.

If the table does not exist, it will be created with the specified columns.

* **Parameters:**
  * **engine** ([`Union`](https://docs.python.org/3/library/typing.html#typing.Union)[`Engine`, [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)]) – The SQLAlchemy engine or a URI string
  * **table_name** ([`str`](https://docs.python.org/3/builtins/stdtypes.html#str)) – The name of the table
  * **columns** – An iterable of column names or Column objects, used if the table
    does not exist and needs to be created


# about-this-build.html.md

# About this build

This documentation was built on **2026-12-24 08:21 UTC** from commit d8b68f2 on branch master, for **sqldol 0.1.18** (from pyproject.toml).

#### NOTE
Nothing suggests a mismatch: the tree was clean at the commit above, and the documented version is the one on PyPI.

## Source

|                     |                                          |
|---------------------|------------------------------------------|
| Commit              | d8b68f2a9f93f719609d7c61171a212bc6330133 |
| Branch              | master                                   |
| Tags at this commit | none                                     |
| Working tree        | clean                                    |
| Remote              | https://github.com/i2mint/sqldol         |

## Continuous integration

|              |                                                                               |
|--------------|-------------------------------------------------------------------------------|
| Repository   | i2mint/sqldol                                                                 |
| Run          | 51544295395                                                                   |
| Ref          | refs/heads/master                                                             |
| Event commit | d8b68f2a9f93f719609d7c61171a212bc6330133 (in the history of the built commit) |

## Tools

|          |         |
|----------|---------|
| epythet  | 0.2.32  |
| Sphinx   | 9.1.1   |
| docutils | 0.22.4  |
| Python   | 3.12.16 |

## Configuration as resolved

|               |                                         |
|---------------|-----------------------------------------|
| theme         | auto (Sphinx theme sphinxawesome_theme) |
| accent        | #794f00                                 |
| api_generator | autosummary                             |
| ignore        | tests/, scrap/, examples/               |
| agent_outputs | true                                    |
| aggregates    | md                                      |
| ai_artifacts  | true                                    |

## Package on PyPI

Latest release: 0.1.18, the same as the documented version.

## Reproduce

```bash
git clone https://github.com/i2mint/sqldol && cd sqldol
git checkout d8b68f2a9f93f719609d7c61171a212bc6330133
pip install "epythet==0.2.32"
epythet quickstart . --ignore tests/ scrap/ examples/
```

The same data, for machines: build_info.json (schema version 1).


