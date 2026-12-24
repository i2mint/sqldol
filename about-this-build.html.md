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
