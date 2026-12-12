[![Tests](https://github.com/Shyam-Sundar-Reddy/datatwin/actions/workflows/ci.yml/badge.svg)](https://github.com/Shyam-Sundar-Reddy/datatwin/actions/workflows/ci.yml)
[![PyPI version](https://img.shields.io/pypi/v/datatwin.svg)](https://pypi.org/project/datatwin/)
[![PyPI license](https://img.shields.io/pypi/l/datatwin.svg)](https://pypi.org/project/datatwin/)

Compare two huge datasets (Parquet first, then CSV/TSV/JSON) with one
command — schema-aware, audit-ready, no cluster, no Spark team.

**Status: pre-alpha.** This repo currently holds the package scaffold only
(name reserved on PyPI); the comparison engine itself is not implemented
yet. See [DATA_COMPARE_SCOPE.md](DATA_COMPARE_SCOPE.md) for the full
vision and phased plan.

## Install

```bash
uv add datatwin
pip install datatwin
```

## Usage

```bash
datatwin version
```

## Roadmap

See [DATA_COMPARE_SCOPE.md](DATA_COMPARE_SCOPE.md):

1. Python prototype on DuckDB — keyed diff, schema loading, tolerance options
2. Rust core (PyO3 + maturin) for schema parsing, normalization, planning
3. MCP server + remote (S3/GCS/Azure) sources for agent-driven comparisons
4. Self-hosted platform, then serverless jobs

## License

Apache-2.0
