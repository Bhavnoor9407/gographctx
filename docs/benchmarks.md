# Benchmarks & Accuracy Validation

Use the [scale results](#sla-and-scale) to check indexing budgets, the [tool comparison](#complete-multi-tool-comparison) to see what each adapter measures, and the [call check](#gographctx-vs-codegraphcontext) to compare the same source and expected edges.

## SLA and scale

The [v0.3.0 Linux release report][linux] and [Windows run][windows] have different revisions, hardware and Go versions. Compare each column with the target. A difference between columns cannot be attributed to the operating system alone.

| Metric | Target | Linux/amd64 · release CI | Windows/amd64 · local |
|---|---:|---:|---:|
| Flask index, 83 Python files (ms) | < 1,000 | 105.53 | **1,231.36 (over)** |
| Flask peak RSS (MiB) | < 80 | 48.63 | 54.52 |
| Go index, 1,000 files (ms) | < 3,000 | 344.01 | **4,055.83 (over)** |
| Go peak RSS (MiB) | < 150 | 105.39 | 134.62 |
| Body edit p50 (ms) | < 50 | 15.01 | 39.45 |
| Export edit p50 (ms) | < 100 | 14.55 | 41.89 |
| MCP query p95 (ms) | < 10 | 1.74 | 3.09 |
| CLI startup p50 (ms) | < 50 | 3.64 | 14.54 |
| Stripped binary (MiB) | < 30 | 16.63 | 21.10 |

- **Linux** ran Go 1.25.14 with 4 logical CPUs on 2026-12-19. The [release workflow](../.github/workflows/release-benchmarks.yml) publishes the JSON with the release.
- **Windows** ran Go 1.27.5 with 24 logical CPUs on 2026-12-30 at [fb8737c](https://github.com/roshankumar0036singh/gographctx/commit/fb8737c35119f84c002fc983827d55a28cda6e70). Both indexing times exceeded the budgets in this run. The other checks passed.

The [performance suite](../internal/bench/perf.go) generates both corpora. Each index time is a single observation. Edit medians use seven iterations each. MCP latency covers 56 in-process requests on the Flask graph. Memory and binary sizes use powers of 1024 even where the report labels them MB.

## Complete multi-tool comparison

All measurements below come from the **same [Linux Flask synthetic report][linux]**, under `comparators`. A dash means the report has no measurement. Search tools scan on demand. The release skipped SCIP and Serena because their executables were unavailable.

| Tool | Index ms | Query p50 / p95 ms | Peak RSS MiB | Estimated output tokens | Noise or ambiguity | Call graph / transitive impact | Runtime and database |
|---|---:|---:|---:|---:|---|---|---|
| GoGraphCtx | 105.53 | 0.16 / 1.74 | 48.63 | 12,951 | — | Yes / yes | Standalone binary, local snapshot |
| CodeGraphContext (CGC) 0.6.15 | 4,301.84 | 1,352.24 / 1,352.24 | 178.61 | — | — | Yes / yes | Python and graph DB, embedded or server |
| SCIP | — | — | — | — | — | Derived from occurrences / needs analysis | Language indexer and toolchain |
| Universal Ctags 6.2.1 | 12.01 | — | 58.41 | — | 47.55% repeated names | No / no | Standalone binary, tags file |
| ast-grep | On demand | 9.50 / 9.99 | 58.41 | 32,533 | — | No / no | Standalone AST search |
| Serena | — | — | — | — | — | Depends on language server / client traversal | Python and project language server |
| ripgrep 15.1.0 | On demand | 3.50 / 4.23 | 58.41 | 58,654 | 19.89% import or comment hits | No / no | Standalone text search |

### How to read the columns

- **Latency** measures different operations. GoGraphCtx times in-process MCP calls. CGC launches `cgc stats` three times, including startup and database access. The [adapter](../cmd/ggctx-bench/comparators.go) selects the lower sample at each percentile, so both percentiles select the middle of three successful samples. Search timings include CLI scans. These numbers cannot establish a speedup for the same query.
- **Memory** is the reported process peak for indexing or, for search tools, scanning. A separately running database may consume additional memory.
- **Output** estimates tokens in four GoGraphCtx navigation responses or the first round of search output. Ctags counts tags sharing a name. Ripgrep counts lines matching the adapter's import/comment prefixes. Neither percentage is an edge error rate.
- **Skipped adapters** have no timing or memory results. SCIP needs the matching language indexer. The Serena adapter checks availability but does not run a configured LSP session.

[linux]: https://github.com/roshankumar0036singh/gographctx/releases/download/v0.3.0/bench-report.json
[windows]: ../bench/results/86-windows.json

## GoGraphCtx vs CodeGraphContext

The [fixture script](../bench/compare_calls.py) creates a fresh one-file repository per tool and language. Each has three functions, two call sites and two expected directed edges, `main → middle` and `middle → leaf`. Both tools query all three functions, including the leaf with no callees. The [raw results](../bench/results/86-calls.jsonl) include the returned pairs, tiers, timings and GoGraphCtx graph statistics.

| Language | Tool | Sites resolved | Precision / recall | Index ms | CLI query median ms | Sampled index RSS MiB |
|---|---|---:|---:|---:|---:|---:|
| Go | GoGraphCtx | 2/2 | 100% / 100% | 390.91 | 33.92 | 44.46 |
| Go | CGC | 2/2 | 100% / 100% | 7,173.43 | 4,014.54 | 364.43 |
| Python | GoGraphCtx | 2/2 | 100% / 100% | 237.37 | 31.07 | 37.59 |
| Python | CGC | 2/2 | 100% / 100% | 6,342.43 | 4,065.64 | 368.57 |
| JavaScript | GoGraphCtx | 2/2 | 100% / 100% | 237.35 | 31.20 | 41.09 |
| JavaScript | CGC | 2/2 | 100% / 100% | 8,177.28 | 3,825.42 | 366.00 |

**What the check establishes.** Every fixture has one distinct target per call site. Precision is the fraction of returned pairs in the expected set. Recall is the fraction of expected pairs returned. Both tools returned both pairs at tier 2 in their respective schemes. GoGraphCtx recorded local definitions as `CALLS`, with no `LIKELY_CALLS` or unresolved sites. CGC reported `resolution_tier` on its relationships. Tier numbers are tool-specific. These examples do not exercise heuristic dispatch, overloads or cross-file imports.

**What the clock includes.** The Windows run used the revision and machine above. Each index starts with an empty store. Each query starts a fresh process against the saved index. GoGraphCtx runs `get_callees` and CGC runs a Cypher lookup against embedded Kuzu. The median covers three commands per row. Startup, output formatting and opening the store can dominate these small examples. The script samples RSS approximately every 10 ms and reports the largest individual process in the indexer's process tree. It can miss short spikes. No separate database server was running for these fixtures.

### Independent Flask accuracy baseline

The [earlier Flask evaluation](https://github.com/roshankumar0036singh/gographctx/blob/fb8737c35119f84c002fc983827d55a28cda6e70/docs/benchmarks.md#independent-call-graph-precision-vs-recall-flask-vs-jedi-oracle) reported 3,904 call sites and 1,268 intra-repository reference edges against Jedi. This historical evaluation used Flask source, separate from the generated performance corpus. The original table does not pin every tool and corpus revision.

| Historical metric | GoGraphCtx | CGC |
|---|---:|---:|
| Precision on checkable edges | 98.4% | 69.2% |
| Overall recall against Jedi | 29.2% | 70.3% |

GoGraphCtx had higher precision and lower recall in that evaluation. The [Jedi helper](../bench/jedi_oracle.py) produces reference edges. A high share of strong-tier edges alone does not measure recall.

## Reproducing locally

### Scale and installed comparators

Run from the repository root with Go installed. Optional tools are discovered on `PATH`. Use a disposable environment for CGC because its adapter first tries the configured database. Inspect `status`, `reason` and `sla_breaches` in the JSON before quoting results.

```sh
go run ./cmd/ggctx-bench --corpus flask-synth --tools all --out-json bench.json --out-md bench.md
go test -v -count=1 ./internal/bench/...
```

Add `--assert-sla` to the first command to fail on a budget breach. For a custom checkout with an existing SCIP index, run:

```sh
go run ./cmd/ggctx-bench --corpus custom --repo /path/to/repo --scip-file /path/to/index.scip --tools gographctx,ctags,ast-grep,ripgrep
```

The [GoGraphCtx comparator](../cmd/ggctx-bench/comparators.go) reads index metrics from the synthetic Flask run unless the corpus is `go-1k`. MCP percentiles always use Flask. For a custom repository, measure the CLI directly as below.

### Three-language call check

Run in a fresh Python 3.12 virtual environment on Windows with Go on `PATH`. The recorded run used Python 3.12.10. The first run downloads parser grammars before timing. The script uses a separate temporary Kuzu database for each CGC index.

```powershell
python -m pip install codegraphcontext==0.6.15 kuzu==0.11.3 tree-sitter-language-pack==1.20.0 psutil==7.2.2
$env:CGO_ENABLED = "0"
go build -o "$env:VIRTUAL_ENV\Scripts\gographctx.exe" ./cmd/gographctx
python bench/compare_calls.py
```

To inspect an indexed project manually, run these commands from its root, replacing `middle` with a function in the project:

```sh
gographctx index .
gographctx stats --format json
gographctx query --format json get_callees middle
```
