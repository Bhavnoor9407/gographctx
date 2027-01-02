# Changelog

Only major features, fixes, and contributor pull requests are listed here.

## [v0.4.0] - 2027-01-02

### Highlights (Major Features & Accuracy Upgrades)
- **C# Language Support & Roslyn Accuracy Breakthrough (`97.56%` recall, `100%` precision on `#if`-free files vs Roslyn `net10.0` on `CsvHelper`):**
  - Recovered declarations and calls inside preprocessor `#if`/`#else` branches, added partial-class declaration disambiguation, overload arity and parameter matching, generic type constraint resolution, and constructor/indexer/chained-call inference (cutting missed calls from `449` down to `26`, `F1: 0.9293` vs `codegraphcontext 0.5.1` `65.07%` recall / `0.7253` F1).
- **Ruby Language Support & Prism Accuracy Breakthrough (`98.96%` recall on `lostisland/faraday`, `0` false positives):**
  - Added `attr_reader`/`attr_writer`/`attr_accessor`/`alias`/`alias_method` synthesis, scope-aware zero-arg bare identifier candidate resolution, cross-file reopened namespace & LIFO `extend` mixin aggregation, `super`/`zsuper` MRO dispatch, setter `=` & `[]`/`[]=` element indexing, `self.class` & singleton `[]` disambiguation, and RBS/YARD inline type propagation (`224/483 -> 478/483` oracle recall; `+51.1%` more call edges on `sinatra`).
- **Streamable HTTP & SSE MCP Transport (`--http`):**
  - Added stateful Streamable HTTP and SSE MCP server transport to both `gographctx serve --http` and `gographctx watch --http`.
- **Go, Python & JavaScript/TypeScript Accuracy Upgrades:**
  - **Go (`gin`: `1.00` precision, `0.91` recall)**: Added `ResolutionContext` caching for structural interface satisfaction, interface implementer `LIKELY_CALLS`, `func_literal` parameter inference, `sync.OnceValue` chains, embedded struct type-name chains, cross-file package-var selectors, `new(T)`, and build-tag deduplication.
  - **Python (`requests`: `0.97` precision, `0.99` recall)**: Added cross-file `self` attribute inheritance, class-level & module-qualified call chains, and fallback confidence tier calibration.
  - **JavaScript/TypeScript (`axios`: `0.89` precision, `0.81` recall)**: Indexed nested arrow functions/classes/object-literal methods, resolved `AxiosHeaders.from()`, narrowed JSDoc union branches, inferred ternary `instanceof` returns, guarded default-export matching, and calibrated inferred call confidence tiers.

### Contributor Pull Requests
- `fix(go)`: match interface method parameter types (#57) by @divyasarasu2008-png
- `build(homebrew)`: add formula generator synced with release checksums (#87) by @vimalsamdramathanvs
- `test(storage)`: add snapshot/WAL/bundle fuzzers and harden tar-slip checks (#89) by @vimalsamdramathanvs
- `test(cli)`: improve CLI flag and config error coverage (#90) by @Bhavnoor9407
- `test(pipeline)`: cover mutual symlink cycles, broken symlinks, and permission errors (#91) by @anshpratapsinghtomar02
- `feat(cli)`: add `-q`/`--quiet` flag across subcommands (#92) by @anshpratapsinghtomar02
- `feat(csharp)`: discover C# files and load the grammar on demand (#93) by @priyanshusharan-cmd
- `feat(ruby)`: add Ruby parser extractor support (#94) by @navyasrikesh2809-source
- `docs`: correct resolution tier count (#95) by @Nushkiee404
- `feat(cli)`: add opt-in `stats --audit` resolution audit (#96) by @kushagraks-io
- `feat(csharp)`: extract C# declarations and calls (#97) by @priyanshusharan-cmd
- `feat(csharp)`: resolve C# calls across files and base classes (#98) by @priyanshusharan-cmd
- `test(resolver)`: add unit tests for common return-type and uniqueness helpers (#99) by @arnavpghag
- `feat(rust)`: resolve `use` paths across Cargo workspace crates (#100) by @riju-talk
- `feat(python)`: add `LIKELY_CALLS` edges for FastAPI `Depends` (#101) by @riju-talk
- `feat(java)`: type lambda parameters in stream chains (#102) by @riju-talk
- `feat(packaging)`: add Nix flake for the pure-Go CLI (#103) by @kushagraks-io
- `fix(ci)`: auto-publish npm and PyPI after release (#106) by @tarunagnihotri534
- `perf(pipeline)`: prune transient `ParsedFile` slices after resolution (#107) by @tarunagnihotri534
- `feat(go)`: bind generic type parameters to interface constraints (#108) by @tarunagnihotri534
- `feat(cli)`: add `--by-tier` and `--by-language` flags to `stats` (#109) by @tarunagnihotri534
- `feat(ruby)`: register Ruby Tree-sitter grammar (#114) by @navyasrikesh2809-source
- `feat(ruby)`: add Ruby resolver namespace and mixin support (#115) by @navyasrikesh2809-source
- `fix(python)`: resolve `@property` return receivers (#116) by @navyasrikesh2809-source
- `fix(python)`: resolve Python chained attribute calls (#117) by @navyasrikesh2809-source
- `ci(bench)`: fetch `main` baseline report safely in PR workflows (#118) by @arnavpghag
- `feat(go)`: resolve interface containers and scoped type assertions (#119) by @raunaksahahere
- `fix(js)`: keep inferred middleware calls at likely confidence (#120) by @raunaksahahere
- `feat(mcp,cli)`: add bearer auth, bind guard, and HTTP security tests (#121) by @navyasrikesh2809-source
- `feat(storage,cli)`: surface snapshot/WAL version upgrade hint (#125) by @navyasrikesh2809-source
- `feat(pipeline)`: wire Ruby discovery, registration, and custom-registry guards (#127) by @tarunagnihotri534
- `feat(ruby)`: improve constructor, instance receiver, namespace scope, and external call resolution (#128) by @tarunagnihotri534
- `fix(ruby)`: handle leading-colon and parent-scope external receivers (#130) by @adityawadibhasme00-dot
- `test(cli)`: preserve same-name caller identities when filtering inferred calls (#131) by @NexusFox88

## [v0.3.0] - 2026-12-19

### Highlights
- **JavaScript resolution coverage jump (`48.70%` -> `89.36%` on `sample/js-express` with strict scoping and verb guards):**
  - `feat(js)`: extract dynamic `methods.forEach` handlers (`[method]`) and resolve standard HTTP verb calls to the real handler node
  - `feat(js)`: infer HTTP middleware `(req, res)` params, chained `app.route().VERB()` callbacks, and external Node prototype methods
  - `feat(js)`: resolve file-local `app.response.*` / `app.request.*` prototype extensions
  - `feat(js)`: classify unshadowed Mocha/Jest `done` and Express middleware `next` callbacks as external
  - `fix(js)`: resolve external CommonJS re-exports, chained assignments, `Object.create` / `Object.setPrototypeOf` / `mixin`, lazy `Object.defineProperty` getters, constructor functions, `return this` fluent chains, and `external:` return propagation
  - Zero regression on `sample/ts-zod` (`90.22%`, `6,489` `CALLS`) and all unit/recall tests passing
- **CLI & Release Automation:**
  - `fix(cli)`: guard zero-byte WAL handling in `doctor`
  - `ci`: add automated GitHub OIDC workflow (`.github/workflows/mcp-registry.yml`) called by `release.yml` after MCPB upload to publish `server.json` to the official MCP Registry

### Contributor Changes
- `feat(cli)`: add `clean` and `doctor` subcommands (#48) — RyZe
- `feat(cli)`: generate shell completion scripts (#52) — Samuel Araújo
- `fix(cli)`: map shorthand arguments for new MCP tools (#49) — Samuel Araújo
- `fix(js)`: respect explicit CommonJS default factory assignments (#56) — Samuel Araújo
- `fix(go)`: resolve embedded methods in their declaring package (#53) — Samuel Araújo
- `fix(go)`: infer qualified factory returns from declarations (#54) — Samuel Araújo
- `fix(installer)`: match checksum archive names literally (#55) — Samuel Araújo
- `docs`: document all MCP tools and portable index bundles (#50) — Samuel Araújo
- `docs`: sync Brazilian Portuguese README with v0.2 (#51) — Samuel Araújo

## [v0.2.0]
- See [GitHub Release v0.2.0](https://github.com/roshankumar0036singh/gographctx/releases/tag/v0.2.0).
