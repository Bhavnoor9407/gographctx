# Benchmarks & Accuracy Validation

## SLA and scale

The [v0.3.0 Linux release report][linux] and [Windows run][windows] have different revisions, hardware and Go versions. Compare each column with the target. A difference between columns cannot be attributed to the operating system alone.

| Metric | Target | Linux/amd64 · release CI | Windows/amd64 · local |
|---|---:|---:|---:|
| Flask index, 83 Python files (ms) | < 1,000 | 105.53 | 906.59 |
| Flask peak RSS (MiB) | < 80 | 48.63 | 57.00 |
| Go index, 1,000 files (ms) | < 3,000 | 344.01 | 1,474.51 |
| Go peak RSS (MiB) | < 150 | 105.39 | 138.00 |
| Body edit p50 (ms) | < 50 | 15.01 | 16.66 |
| Export edit p50 (ms) | < 100 | 14.55 | 18.07 |
| MCP query p95 (ms) | < 10 | 1.74 | 2.53 |
| CLI startup p50 (ms) | < 50 | 3.64 | 17.38 |
| Stripped binary (MiB) | < 30 | 16.63 | 21.10 |

- **Linux** ran Go 1.25.14 with 4 logical CPUs on 2026-12-19. The [release workflow](../.github/workflows/release-benchmarks.yml) publishes the JSON with the release.
- **Windows** ran Go 1.27.5 with 24 logical CPUs on 2027-01-01 with the comparator changes in this branch based on [fb8737c](https://github.com/roshankumar0036singh/gographctx/commit/fb8737c35119f84c002fc983827d55a28cda6e70).

The [performance suite](../internal/bench/perf.go) generates both corpora. Each index time is a single observation. Edit medians use seven iterations each. MCP latency covers 56 in-process requests on the Flask graph. Memory and binary sizes use powers of 1024 even where the report labels them MB.


## Complete multi-tool comparison

All seven adapters completed on the same generated Flask workload in the [Windows report][windows]. The Linux release is used only for the scale table. A dash means the adapter does not measure that metric. It does not mean zero. Search tools scan on demand.

| Tool | Index ms | Query p50 / p95 ms | Process peak MiB | Estimated output tokens | Noise or ambiguity | Call graph / impact | Runtime and storage |
|---|---:|---:|---:|---:|---|---|---|
| GoGraphCtx | 906.59 | 0.00 / 2.53 | 57.00 | 12,951 | — | Yes / yes | Standalone, local snapshot |
| CodeGraphContext (`cgc`) | 42,795.09 | 4,046.56 / 4,046.56 | 7.00 | — | — | Yes / yes | Python and embedded Kuzu |
| SCIP (`scip-python`) | 5,417.01 | — | 9.94 | — | — | Derived from occurrences / separate analysis | Node.js and Python environment, SCIP file |
| Universal Ctags | 125.04 | — | 7.62 | — | 47.44% repeated names | No / no | Standalone, tags file |
| ast-grep (`sg`) | On demand | 52.02 / 57.02 | 12.04 | 32,683 | — | No / no | Standalone AST scan |
| Serena | 7,180.65 | — | 7.00 | — | — | Language server dependent / client traversal | Python and language server, symbol cache |
| ripgrep | On demand | 34.53 / 37.36 | 8.69 | 59,499 | 19.89% import/comment hits | No / no | Standalone text scan |

All performance budgets passed. The separate SCIP precision check **missed its 90% target** at 89.3% precision, with 100% recall across 1,278 reference edges. The MCP median recorded as 0 ms reflects timer resolution. It does not imply instantaneous execution.

### What the adapters measure

- **Indexing** includes command startup for external tools. For generated corpora the adapter supplies the placeholder project version `0.0.0-synthetic` because there is no Git revision. SCIP writes `index.scip`. Serena runs `serena project index` on a fresh copy, including project setup and symbol caching. Neither adapter times navigation requests.
- **Latency** covers in-process MCP requests for GoGraphCtx, three fresh `cgc stats` commands for CodeGraphContext, and repeated CLI scans for the search tools. The [adapter](../cmd/ggctx-bench/comparators.go) rounds percentile indices down, so three successful samples give the same p50 and p95. These workloads cannot establish a speedup for equivalent queries.
- **Memory** is the peak working set of the [direct Windows process](../internal/bench/rss_windows.go). For launchers such as the Python entry points and npm shims, this can omit most of the worker, database or language server memory. Do not compare these values as total RAM requirements.
- **Output** estimates tokens in four GoGraphCtx responses or the first round of search output. The `sg` alias emits a deprecation banner, which is included in captured output and occupies the JSON version field. Ctags counts tags with repeated names. Ripgrep counts import and comment prefixes. Neither percentage measures edge accuracy.

## Independent Flask accuracy baseline

The [earlier Flask evaluation](https://github.com/roshankumar0036singh/gographctx/blob/fb8737c35119f84c002fc983827d55a28cda6e70/docs/benchmarks.md#independent-call-graph-precision-vs-recall-flask-vs-jedi-oracle) reported 3,904 call sites and 1,268 intra-repository reference edges against Jedi. This historical evaluation used Flask source, separate from the generated performance corpus. The original table does not pin every tool and corpus revision.

| Historical metric | GoGraphCtx | CodeGraphContext (`cgc`) |
|---|---:|---:|
| Precision on checkable edges | 98.4% | 69.2% |
| Overall recall against Jedi | 29.2% | 70.3% |

GoGraphCtx had higher precision and lower recall in that evaluation. The [Jedi helper](../bench/jedi_oracle.py) produces reference edges. A high share of strong-tier edges alone does not measure recall.

## Reproducing the Windows run

Use Go 1.27.5, Python 3.12.10, Node.js 24.24.0, Universal Ctags 6.1.0 and ripgrep 15.2.0. Put the last two executables on PATH. Run from the checkout root in PowerShell with uv and npm installed. Keep tool environments outside the source tree. The first Serena run may download language server dependencies.

```powershell
$d = Join-Path $env:TEMP ([guid]::NewGuid().ToString())
New-Item -ItemType Directory $d | Out-Null
uv venv --python 3.12 "$d\cgc"
uv pip install --python "$d\cgc\Scripts\python.exe" codegraphcontext==0.6.15 kuzu==0.11.3 tree-sitter-language-pack==1.20.0 psutil==7.2.2
uv venv --python 3.12 "$d\ser"
uv pip install --python "$d\ser\Scripts\python.exe" serena-agent==2.1.0 jedi-language-server==0.47.0
npm install --prefix "$d\tools" @sourcegraph/scip-python@0.6.8 @ast-grep/cli@0.51.4
$env:PATH = "$d\tools\node_modules\@ast-grep\cli-win32-x64-msvc;$d\tools\node_modules\.bin;$d\cgc\Scripts;$d\ser\Scripts;$env:PATH"
$env:SERENA_HOME = "$d\serhome"
$env:CGC_RUNTIME_DB_TYPE = "kuzudb"
$env:CGC_RUNTIME_DB_PATH = "$d\db"
$env:PYTHONUTF8 = "1"
$env:CGO_ENABLED = "0"
```

On Windows the published SCIP Python 0.6.8 bundle builds an invalid regular expression from the backslash path separator. This run applied the following compatibility fix only to the isolated npm installation. It requires Node.js with `RegExp.escape`.

```powershell
$file = "$d\tools\node_modules\@sourcegraph\scip-python\dist\scip-python.js"
$src = [IO.File]::ReadAllText($file)
$expr = 'new RegExp(o.sep,"g")'
if (!$src.Contains($expr)) { throw "Check the installed SCIP version" }
[IO.File]::WriteAllText($file, $src.Replace($expr, 'new RegExp(RegExp.escape(o.sep),"g")'))
go run ./cmd/ggctx-bench --corpus flask-synth --tools all --out-json bench.json --out-md bench.md
$report = Get-Content bench.json -Raw | ConvertFrom-Json
$report.comparators | Format-Table tool,status,reason
$report.sla_breaches
$report.accuracy_breaches
```

Use a fresh database path for each run. The recorded run used warmed grammar and language server downloads. Inspect the JSON for errors even on a successful exit. Add `--assert-sla` to enforce the performance and accuracy gates.

[linux]: https://github.com/roshankumar0036singh/gographctx/releases/download/v0.3.0/bench-report.json
[windows]: ../bench/results/86-windows.json
