# codemem

Structured code memory for [AA-MA](../../docs/spec/aa-ma-specification.md) workflows in Claude Code. Pure Python + SQLite. No embeddings, no graph DB, no cloud.

codemem parses your repo, indexes symbols and call edges into a local SQLite database, and exposes 14 MCP tools so Claude Code can answer questions like *"who calls this?"*, *"what changes together with `CLAUDE.md`?"*, and *"show me the context for this AA-MA task."* A fresh build on a 70-file repo takes 0.2 seconds.

**Positioning (post-v2 benchmark, 2026-05-08):** codemem's role is the data tier underneath AA-MA, not a "better aider repo-map." See [`docs/codemem/positioning.md`](../../docs/codemem/positioning.md) for the v2-empirical-driven decision. The 5-tool benchmark at [`docs/benchmarks/codemem-vs-aider-v2.md`](../../docs/benchmarks/codemem-vs-aider-v2.md) found that codemem and aider serve different consumer profiles (programmatic structured-data vs LLM prompt injection). Reaching per-symbol parity with aider on fastapi (1.07× at budget=1024) was the M1-fix payoff that closed the v2 chapter.

This README is the reference. If something here diverges from the code, the code wins. File an issue.

## Quick start

```bash
# 1. Install the plugin directory (symlinks into ~/.claude/, no network calls).
bash /path/to/aa-ma-forge/scripts/install.sh

# 2. Drop a project-scope MCP config into your target repo.
cat > <your-repo>/.mcp.json <<'EOF'
{
  "mcpServers": {
    "codemem": {
      "command": "uv",
      "args": ["--directory", "${PWD}", "run", "python",
               "/path/to/aa-ma-forge/claude-code/codemem/mcp/server.py"],
      "env": {
        "CODEMEM_REPO_ROOT": "${PWD}"
      }
    }
  }
}
EOF

# 3. Open a fresh Claude Code session in that repo.
#    Approve when prompted. The first tool call triggers an auto-build.

# 4. (One-off, optional but recommended) populate the git-mining cache
#    so co_changes / hot_spots / cached owners return non-empty.
uv --directory /path/to/aa-ma-forge run codemem refresh-commits
```

Full step-by-step (with what gets written where, alternative installs, and edge cases): [`docs/codemem/install-zero-config.md`](../../docs/codemem/install-zero-config.md). For a real example of what the git-mining tools return on this repo, see [`docs/demo/codemem-co-changes-transcript.md`](../../docs/demo/codemem-co-changes-transcript.md).

Alternative — user-scope install (no per-repo `.mcp.json`):

```bash
claude mcp add --scope user codemem uv \
  --directory /path/to/aa-ma-forge \
  run python claude-code/codemem/mcp/server.py
```

After install, `/mcp` in a fresh session lists `codemem` as connected.

## The 14 MCP tools

Six are ports of Eric Buess's `/index` tools with the same names and closely-related semantics. Eight are new.

### Ported from `/index` (M1)

| Tool | What it answers |
|------|-----------------|
| `who_calls(name, max_depth=3)` | Upstream callers of a symbol. Also registered as alias `find_references`. |
| `callees(name, max_depth=3)` | Downstream transitive callees — what `name` reaches. |
| `blast_radius(name, max_depth=3)` | Deprecated alias of `callees` (same payload plus `downstream`); removed after v0.18.x. |
| `dead_code()` | Function and method symbols with zero incoming call edges. Also `find_dead_code`. |
| `dependency_chain(source, target, max_depth=5)` | Shortest call-graph path from `source` to `target`. *Semantics differ from `/index` — see [migration guide](../../docs/codemem/migration-from-index.md).* |
| `search_symbols(query)` | Substring match, ranked exact > prefix > contains. *`/index` uses regex; codemem uses substring.* |
| `file_summary(path)` | Symbols defined in a file, ordered by source line. |

### Git mining + AA-MA-native (M3)

These are the reason codemem exists.

| Tool | What it answers |
|------|-----------------|
| `hot_spots(window_days=90, top_n=10)` | Top-N files ranked by `(commits in last N days) × (function count)`. |
| `co_changes(file_path, threshold=3)` | Files that change in the same commits as `file_path` **and have no import edge to it.** Surfaces hidden coupling. |
| `owners(path, refresh=False)` | Per-author line-count percentages from `git blame`. Works on files or directories. |
| `symbol_history(name, file_path=None)` | `git log -L:<name>:<file>` summary: first-seen, last-touched, authors, change count. |
| `layers()` | Three-tier ASCII onion (core / middle / periphery) grouped by in-degree. Fits 80-column terminals. |
| `aa_ma_context(task_name)` | For an AA-MA task: filtered hot-spots, owners of mentioned files, blast-radius of mentioned symbols. Opt-in write mode with `--write` appends to `<task>-reference.md`. |

### Diagram (diagram-generation M13)

| Tool | What it answers |
|------|-----------------|
| `diagram(level="L2", scope=None, hops=1)` | Mermaid flowchart of the graph: L0/L1 directories, L2 files, L3 symbols. Over the token budget it collapses to a coarser level (`collapsed_from`) while that level still has edges, else truncates; `nodes`, `edges`, `dropped` are always reported. Same cut as `codemem draw`. |

Every tool takes a `budget` parameter (default 8000 tokens). Output over budget gets truncated with `truncated: true` in the response. No streaming; no unbounded payloads back into the context window.

Every tool argument that names a symbol or path is sanitised before it reaches SQL or `subprocess`: allow-list regex `^[A-Za-z0-9_./\-]{1,256}$` for symbol args, plus `Path.resolve` + `relative_to(repo_root)` for paths. Adversarial inputs return a structured error dict — see [`SECURITY.md`](../../SECURITY.md).

## What's different — the landscape, fairly

There's a growing ecosystem of MCP-based code-intelligence servers. Each one makes different choices. None of the tools below are "worse" than codemem; they're pointed at different questions.

### [`/index`](https://github.com/ericbuess/claude-code-project-index) (Eric Buess)

The direct predecessor. Six MCP tools, dense JSON output, regenerated by a Stop hook on every session end. codemem ports those six tools with small signature changes and adds six more. If `/index` fits your workflow, keep using it — codemem was built for the cases where git-history + AA-MA context matter. Full migration walkthrough in [`docs/codemem/migration-from-index.md`](../../docs/codemem/migration-from-index.md).

### [GitNexus](https://github.com/abhigyanpatwari/GitNexus) (~27k stars)

Tree-sitter call graph + MCP, with tool names like `impact`, `context`, `detect`. Large, mature, fast-growing. Different naming convention (we register `find_references` / `find_dead_code` as aliases so agent tool-search reaches codemem when hunting for the GitNexus names). GitNexus users have pushed back on the tool writing `CLAUDE.md`/`AGENTS.md` into their repos uninvited; codemem never writes to your repo without `--write` passed explicitly.

What codemem has that GitNexus doesn't (as of April 2026): git-mining tools (`hot_spots`, `co_changes`, `owners`, `symbol_history`, `layers`) and AA-MA coupling (`aa_ma_context`).

### [Axon](https://github.com/harshkedia177/axon) / [Axon.MCP.Server](https://github.com/ali-kamali/Axon.MCP.Server)

Graph-powered code intelligence engines that index into a knowledge graph and expose MCP tools. The ali-kamali build adds vector-powered semantic search via embeddings. If you want semantic "find me code that does X-ish" queries, Axon is probably a better fit than codemem. codemem deliberately does NOT use embeddings — symbol names + call edges + git history are enough for the questions we care about, and skipping embeddings keeps the whole system pure-Python, no GPU, no model downloads, no cloud dependencies.

### [CodeGraph](https://github.com/nahisaho/CodeGraphMCPServer) / [CodeGraphContext](https://github.com/CodeGraphContext/CodeGraphContext) / [colbymchenry/codegraph](https://github.com/colbymchenry/codegraph)

Several independent projects, most using a graph database (Neo4j or similar) for storage and GraphRAG for queries. Similar tradeoff to Axon: graph DB + retrieval-augmented generation trades pure-Python simplicity for richer semantic queries. codemem's SQLite + recursive-CTE call graph is simpler to deploy (no external DB daemon) but will lose to these tools on "find me code semantically related to this comment" queries.

### [jCodeMunch](https://github.com/jgravelle/jcodemunch-mcp) (J. Gravelle)

Tree-sitter AST parsing with aggressive token-efficient retrieval — they benchmark a 95% average token reduction vs brute file reads, with one FastAPI case at 99.8%. Focused tightly on "fetch code by symbol without reading the whole file." codemem also budget-caps output (default 8000 tokens, binary-search truncation) but doesn't currently match jCodeMunch's retrieval-ratio benchmarks. If pure token-efficiency for code retrieval is your primary constraint, measure both.

### The short version

- **codemem**: git-history as a first-class signal, AA-MA coupling, SQLite canonical, no embeddings. Best when you want `co_changes`, `hot_spots`, `owners`, or AA-MA workflow integration.
- **`/index`**: simpler scope (6 tools, one JSON file), direct predecessor, still excellent for its chosen scope.
- **GitNexus**: broader adoption, different tool vocabulary, tree-sitter engine.
- **Axon / CodeGraph**: graph DB + embeddings. Best for semantic queries.
- **jCodeMunch**: best-in-class retrieval token-efficiency.

You can run more than one MCP server at a time. Claude Code routes by tool name. If GitNexus is already serving `impact` and codemem is serving `blast_radius`, both work — the agent picks based on the question.

## Install — the longer version

### Prerequisites

- Python 3.13+ (3.11+ supported; 3.13 is what we test against)
- `uv` package manager (`curl -LsSf https://astral.sh/uv/install.sh | sh`)
- `git`
- `ast-grep` — shipped inside the wheel, no separate install needed for non-Python languages

### Option A — project-scope `.mcp.json` (recommended)

Described in [Quick start](#quick-start) above. The `.mcp.json` lives at your target repo's root and ships with your project. First fresh session prompts for approval; `claude mcp reset-project-choices` resets those approvals if you need to re-approve.

This is the right choice when you want codemem enabled per-repo rather than globally.

### Option B — user-scope via `claude mcp add`

```bash
claude mcp add --scope user codemem uv \
  --directory /path/to/aa-ma-forge \
  run python claude-code/codemem/mcp/server.py
```

Writes to `~/.claude.json` → top-level `mcpServers.codemem`. Loaded for every Claude Code session regardless of which repo you're in. If unset, `CODEMEM_REPO_ROOT` defaults to `$PWD` and `CODEMEM_DB` to that repo's index dir in the cache (see below), so the server uses whichever repo you happen to be working in.

### The post-commit hook (opt-in)

`scripts/install.sh --wire-git-hook` appends a background-refresh line to your repo's `.git/hooks/post-commit`. After this, every `git commit` triggers `codemem refresh` in the background; Claude Code sees an up-to-date index without manually running `codemem build`.

Not installed by default — modifying `.git/hooks/` in a repo that isn't aa-ma-forge's is opt-in. Disable later by deleting the sentinel-marked line from the hook file.

Auto-build on first MCP query (delivered by M3.5 Task 3.5.3) means the hook isn't strictly necessary — the index will be built the first time Claude Code queries any codemem tool. The hook is useful when you want queries to be sub-second instead of waiting for a cold build.

### What gets written where

The index dir is `${XDG_CACHE_HOME:-~/.cache}/codemem/<sha256(realpath repo root)>/`, outside the repo (one per checkout; a relative `XDG_CACHE_HOME` is ignored). `--db` or `CODEMEM_DB` overrides it; `codemem status` prints the path. Before M16 it was `<repo>/.codemem/`, which is now ignored and safe to delete.

- `<index dir>/index.db` (+ `-wal`, `-shm`, `-journal`) — SQLite database.
- `<index dir>/wal.jsonl` — codemem's JSONL write-ahead journal, replayable with `codemem replay --from-wal`; written only when a caller passes `build_index(wal_path=…)` from Python; `codemem build` and `codemem refresh` do not write it (checked 2026-10-14). Rotates at 10 MB with 3 compressed archives retained.
- `<index dir>/db.lock` — single-writer advisory lock. Harmless if left over from a crashed indexer.
- `<index dir>/last_sha`, `<index dir>/tree_sig` — the commit and tracked-file state the index reflects; a query compares them with HEAD and refreshes (capped at 5 s) when they differ.
- `<index dir>/refresh.log` — structured log line per refresh invocation.
- `<repo>/PROJECT_INTEL.json` *(optional)* — PageRank-ranked 1024-token symbol index. Commit this one if you want it.

codemem never writes outside the index dir or `<repo>/PROJECT_INTEL.json`, except one 33-byte trust record per index directory in `$XDG_STATE_HOME/codemem/trust/`, and `aa_ma_context(write=True)`, which appends to `.claude/dev/active/<task>/<task>-reference.md` (refused if any part of that path is a symlink). The index dir must be codemem's own: every command and MCP tool refuses it when it is or holds a symlink or cannot be listed (`stale_reason: unsafe_db_path`, CLI exit 1). An index codemem did not build for this user and this directory (committed, copied, unzipped, or the repo moved) is not read: a refresh rebuilds it (`stale_reason: untrusted` until it finishes). Processes that see different `XDG_STATE_HOME` values (say an MCP server and a hook) each stamp their own record and rebuild each other's index; keep it the same everywhere. A `CODEMEM_DB` pointed inside a repo is repo-controlled and keeps the pre-M16 limits (a committed `index.db-wal` or `index.db-journal` is replayed into an index built here; committing your own index publishes its stamp). The trust record lives in `$XDG_STATE_HOME/codemem/trust/` (default `~/.local/state`). Point `CODEMEM_DB` at a dedicated directory. The optional post-commit step (`scripts/install.sh --wire-git-hook`) also writes `<git-dir>/codemem-post-commit.lock` and, after a successful `graphify update .`, `<repo>/graphify-out/.built_sha` — see [`SECURITY.md`](../../SECURITY.md) for the full contract.

## Performance

On aa-ma-forge itself (70 tracked files, ~10k LOC Python + a bit of shell):

- Cold build: **0.172s** median across 5 trials (vs `/index` at 0.235s — 0.73× ratio).
- Warm build (re-run with unchanged files): **0.18s**.
- `who_calls("extract_python_signatures")` on `/index/scripts/index_utils.py` (anchor query): **~0.27ms** via the in-memory MCP handler (CLI cold-start adds ~45ms of sqlite-open overhead on top).
- `PROJECT_INTEL.json` at `--budget=1024`: stays under 5 KB.

All budgets enforced by `tests/perf/test_budgets.py` — CI fails if any regresses. Full methodology and raw numbers: [`docs/codemem/performance-slo.md`](../../docs/codemem/performance-slo.md). Comparison against `/index`: [`docs/benchmarks/codemem-vs-index.md`](../../docs/benchmarks/codemem-vs-index.md).

Medium-repo (~50k LOC) and large-repo benchmarks are pending user-provided reference repos — see the benchmark file for how to reproduce.

## Architecture in one paragraph

Four-layer cake: the public tool surface in `codemem.mcp_tools` talks to `codemem.indexer` / `codemem.resolver` / `codemem.pagerank`, which in turn use `codemem.parser` (stdlib `ast` for Python, `ast-grep` subprocess for everything else), which writes through `codemem.storage` (SQLite + the WAL JSONL journal). Import-linter enforces that upper layers never skip layers and the parser stays pure. The MCP server at `claude-code/codemem/mcp/server.py` is a thin adapter — it never imports the lower layers directly, only `codemem.mcp_tools`. Full detail: [`docs/codemem/ARCHITECTURE.md`](../../docs/codemem/ARCHITECTURE.md).

## CLI

```bash
codemem build                   # full index
codemem refresh                 # incremental refresh since last SHA
codemem refresh-commits         # populate git-mining cache (commits + commit_files)
codemem status                  # counts + DB path + user_version
codemem query <tool> [args...]  # invoke 11 of the MCP tools directly
codemem impact <path>           # callers, test callers and co-changes of one file (--format brief|json)
codemem intel                   # write PROJECT_INTEL.json
codemem replay --from-wal       # rebuild DB from the JSONL WAL
```

`codemem --help` enumerates the full surface. The CLI and the MCP server share the same underlying `codemem.mcp_tools.*` functions — no behaviour divergence.

`codemem refresh-commits` exists because `co_changes`, `hot_spots`, and the cached portions of `owners`/`symbol_history` read from a separate `commits` + `commit_files` cache that the M2-placeholder `codemem refresh` does not populate. Run it once after install (and after batches of commits) to keep the git-mining tools alive. It exits 2 (`unsafe_repo: <keys>` on stderr, nothing mined) when the repo's own git config sets a key that could make `git log` run a command; `hot_spots` and `co_changes` then answer `unsafe_repo: <keys>` (`stale_reason: unsafe_repo`) instead of an empty or stale cache. See [`docs/codemem/install-zero-config.md`](../../docs/codemem/install-zero-config.md) for the full sequence.

## What could make us abandon this

Five measurable signals would cause us to kill or pivot codemem. Thresholds, rationale, and current status are in [`docs/codemem/kill-criteria.md`](../../docs/codemem/kill-criteria.md). As of April 2026, none have fired — the M1 speed gate cleared at 0.73× `/index` on the small reference repo, the M2 crash-recovery tests are deterministic on CI, and no competing tool has shipped comparable git-mining coverage. The one to watch is the moat-evaporated signal (GitNexus or Axon shipping three or more of our git-mining tools with comparable UX).

We'd rather tell you up front what would make us walk away than have you find out from a stale repo.

## Fair warning

This is a one-person project built around my own workflows. It's provided as-is. Take what's useful, fork it, adapt it, make it your own. Maintenance and improvements will be sporadic. If I've gone quiet, I'm either deep in client work, arguing with an API, or the MS is having a louder day than usual. Pull requests welcome, but don't hold your breath on response times. You've been warned.

## Licence

[Apache-2.0](../../LICENSE)

### A little request...

I have multiple sclerosis. Some days are better than others, but the work continues regardless. If codemem saves you time or sanity, consider donating to an MS charity like the [MS Society](https://www.mssociety.org.uk/) or [MS Trust](https://mstrust.org.uk/).

Other causes close to my heart: [NSPCC](https://www.nspcc.org.uk/) and [NAPAC](https://napac.org.uk/) for child protection, [Refuge](https://refuge.org.uk/) and [ManKind Initiative](https://mankind.org.uk/) for domestic abuse survivors.

And while you're at it — buy someone else a coffee. The person behind you in the queue, a stranger at a bus stop, a neighbour you've been meaning to check on. Or just hug someone who needs it. Small acts, big ripples.
