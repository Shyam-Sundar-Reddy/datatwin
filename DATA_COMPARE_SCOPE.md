# Schema-Driven Data Comparison: Scope and Phased Plan

Working name: `datatwin` (placeholder). Rough estimates throughout. Benchmark before quoting any number.

## 1. Vision

Compare two huge datasets (Parquet first, then CSV/TSV/JSON) with one command, no cluster, no hand-written SQL, no Spark team.

**One-liner:** "Compare two billion-row datasets with one command: schema-aware, audit-ready, runs on one machine."

**Why not just DuckDB?** DuckDB already does the join. Several open-source DuckDB diff tools exist (duck-diff, diff-lake, duckdiff, ddiff). The value is everything around the query:

- Schema-driven setup (Avro/AVSC, Kafka schema registry, Arrow, Parquet footer, Pydantic)
- Type normalization (typed vs untyped files, "100.50" == 100.5, UTC timestamps)
- Automatic memory/batch planning
- Audit-ready reports (added / removed / changed with old and new values)
- Agent-callable (MCP), so AI sets up and runs comparisons
- Compare in place on S3, nothing uploaded

## 2. Design principles

1. **DuckDB is the engine, not the product.** Keep it behind a thin interface so it can be swapped (e.g. DataFusion). Pin the version in production.
2. **Schema is the single source of truth.** Everything (types, key, ignored columns, tolerances, memory plan) derives from it.
3. **Never hide data problems.** Cast failures, schema drift and incompatible columns are reported, never silently dropped.
4. **Library first, platform later.** Real users decide which platform features matter.
5. **Data never leaves the customer's account.** This is the bank/compliance selling point.

## 3. Scope

### In scope
- Keyed diff: added, removed, changed rows, with column-level change summary
- Fingerprint quick check ("are these identical?")
- Schema diff (added, removed, retyped fields) before touching data
- Options: ignore columns, numeric/timestamp tolerance, per-column type override
- Inputs: Parquet, CSV, TSV, JSON (local, S3 first, then GCS/Azure/HDFS)
- Outputs: summary object, Parquet file of differences, static HTML report
- Interfaces: Python API, CLI, MCP server
- Later: dashboard, scheduling, serverless/self-hosted platform

### Out of scope (for now)
- Own distributed engine / multi-node execution
- Streaming/real-time comparison
- Data repair or sync (comparison only)
- N-way comparison (two sides only)

## 4. Product forms (how it varies)

| Form | What it is | Who uses it | Phase |
|---|---|---|---|
| **Library + CLI** | `pip install`, two paths + schema, get a report | Engineers | 1-2 |
| **MCP tool** | Agents call compare/schema/report functions | AI agents, analysts | 3 |
| **Remote sources** | Compare S3/GCS/Azure in place with IAM roles | Cloud teams | 3 |
| **Self-hosted platform** | API + UI + Postgres + workers (Langfuse-style; Docker Compose, Helm) | Teams, banks | 4 |
| **Serverless jobs** | One container run as Fargate/Batch or Azure Container Apps job; deploy, use, tear down | Occasional/bursty users | 5 |
| **Managed cloud** | You host it, paid tier (SSO, audit logs) | Enterprises | Optional, later |

## 5. Architecture

```
Python API / CLI / MCP
        |
Rust core (PyO3 + maturin)
  - schema readers + type mapper (AVSC, Arrow, Parquet footer)
  - normalizer (casts, trim, UTC)
  - planner (memory budget -> batch size, bucket count)
  - SQL generator
  - report builder
        |
Engine interface  ->  DuckDB (embedded, via `duckdb` crate)
                      [swappable: DataFusion]
        |
Storage: local | S3 | GCS | Azure | HDFS
```

**Comparison flow (per run):**
1. Read both schemas, run schema diff, fail fast on blocking drift
2. Resolve key (from schema or user, never silently guessed)
3. Normalize types, build per-row hash over value columns
4. Join on key, compare hashes, pull full rows only for mismatches
5. Write summary + differences Parquet + HTML report

**Per-account mode (transaction data):** fingerprint per account from transactions sorted by transaction ID, so ordering differences don't cause false mismatches. Deep-diff only accounts whose fingerprints differ.

## 6. Phases

### Phase 0: Baseline (week 1)
- Run plain DuckDB keyed diff on a 5-20 GB slice of real data (Ryzen 5 4600H, 16 GB)
- Record time, peak memory, rows/sec
- **Exit:** a baseline number your package must not regress from

### Phase 1: Python prototype on DuckDB (weeks 1-6)
- Schema loading: Parquet footer + AVSC to internal Arrow schema
- SQL generator: keyed diff with hash-then-drill-down
- Options: ignore columns, tolerance, key selection
- Output: summary dict + differences Parquet
- Tests: small hand-made fixtures, then generated data
- **Exit:** two Parquet files + schema in, correct diff out, matches a hand-written SQL baseline

### Phase 2: Rust core (months 2-4)
Move pieces into Rust one at a time, benchmarking each against the Python version:
1. Schema parsing and type mapping (AVSC to Arrow)
2. Memory/bucket planner (sample row groups to estimate string sizes)
3. TSV/CSV/JSON to Parquet conversion with explicit schema (streaming, parallel)
4. Normalizer and report builder
5. PyO3 bindings, publish wheels with maturin
- Static HTML report
- **Exit:** `pip install` works on Linux/Mac/Windows; Python layer is a thin wrapper

### Phase 3: Agents and remote data (months 4-6)
- MCP server: `inspect_schema`, `compare`, `get_report`, `explain_diff`
- Remote sources: S3 first (IAM roles / env credentials, no stored secrets)
- Partition pruning and column pushdown
- One real pilot (e.g. migration validation)
- **Exit:** an agent can run "compare yesterday's and today's files" end to end

### Phase 4: Self-hosted platform (months 6-9)
- Rust (Axum) or Python API server, job queue, worker processes
- Postgres for configs, run history, results
- Web UI: connections, schema setup, run history, match-rate dashboard, alerts
- Scheduled runs
- Docker Compose, then Helm chart
- **Exit:** a team deploys it in their own cloud and runs daily comparisons

### Phase 5: Serverless and multi-cloud (months 9-12)
- One container image with the engine
- AWS: API Gateway + Lambda starts Fargate/Batch job; job reads S3, writes report to customer bucket, exits
- Thin cloud interface (start job, read storage, write results); AWS first, Azure second
- Terraform/Pulumi: one command to deploy, one to tear down
- **Exit:** deploy, run, destroy with no leftover cost

### Phase 6: Enterprise (optional, demand-driven)
- SSO, roles, audit logs, deploy-in-customer-account
- Managed cloud tier

### Phase 7: Custom engine (only if benchmarks justify, 6-12 months)
- Skip-unchanged-chunks using stored row-group/bucket hashes
- Own hash partition + spill + rayon bucket processor
- Only worthwhile if data is pre-bucketed or hashes are stored; two independent files still need a full read
- Start with one piece (fingerprint skip), benchmark against DuckDB

## 7. Rust learning path (built into the phases)

- Phase 1: Python only, so you ship fast while starting Rust basics on the side
- Phase 2: each Rust module replaces one Python piece, so you learn by replacing
- Crates to learn: `arrow-rs`, `parquet`, `duckdb`, `apache-avro`, `pyo3`, `rayon`, `xxhash-rust`/`blake3`, `axum`, `tokio`
- Resume story: schema-driven data engine in Rust with Python bindings, built on a real migration-validation problem

## 8. Cost model (rough; assumes 1 TB compared daily on AWS, Rs 88/USD)

| | Spark on EMR | DuckDB-based package |
|---|---|---|
| Cloud per run | ~$50 | ~$4 (~$1.5 spot) |
| Cloud per year | ~Rs 16 lakh | ~Rs 1.3 lakh |
| People (build/maintain) | ~Rs 30 lakh | ~Rs 4.5 lakh |
| **Total per year** | **~Rs 46 lakh** | **~Rs 6 lakh** |

- Saving ~Rs 40 lakh/year per company; ~Rs 25 lakh of it is people time, ~Rs 15 lakh compute
- Weekly runs drop the compute saving to ~Rs 2 lakh; monthly to ~Rs 0.5 lakh
- Realistic first 18 months: 5-10 users or customers; resume value likely exceeds revenue early on
- Your own cloud benchmark spend: ~$50-150

## 9. Risks and mitigations

| Risk | Mitigation |
|---|---|
| Open-source DuckDB diff tools already exist | Win on schema automation, normalization, audit reports, MCP; not on raw diff |
| DuckDB direction changes after the AWS acquisition of DuckDB Labs (verify details) | Engine interface, pinned version, MIT license allows forks; DataFusion as fallback |
| Wrong reconciliation results in banking | Heavy correctness tests, canonical normalization, reproducible reports |
| Skewed keys (one account with millions of rows) | Per-account fingerprint, bucket by key hash, test with skewed fixtures |
| Network is the bottleneck for remote data | Run compute in the same region; pushdown and pruning |
| HDFS support weaker than S3 | S3 first; check extension status before promising HDFS |
| Scope creep into platform too early | Do not start Phase 4 before Phase 3 has real users |

## 10. Open decisions

1. Package name and license (MIT/Apache-2.0 vs open-core)
2. API server language: Rust (Axum) or Python (FastAPI) for Phase 4
3. Dashboard: Streamlit for a fast start, or full web UI
4. First pilot dataset and who provides it
5. Whether Phase 7 is ever worth it, decided only by Phase 0-2 benchmarks

## 11. Success metrics per phase

- P1: correct diff on fixtures; within 10% of hand-written DuckDB SQL
- P2: peak memory stays within the planned budget on a 16 GB machine
- P3: one real pilot completes without manual SQL
- P4: first external team self-deploys without your help
- P5: zero idle cost between runs
