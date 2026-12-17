# What changes when a stdio-only MCP server moves from fastmcp 2.14.7 to fastmcp >=3.2,<4?

**Created:** 2026-12-17
**Author:** aa-ma-researcher (Claude), for deps-and-hardening (M2, fastmcp 3.x migration)
**Reviewed-Through-Date:** 2026-12-17 (PyPI, GitHub Advisory DB and OSV state on this date; latest 3.x = fastmcp 3.4.16, uploaded 2026-12-15; latest overall = 4.2.10)
**Valid-Through:** 2027-Q1 (invalidated by a fastmcp 3.4.17+ release, a new advisory against fastmcp/fastmcp-slim 3.x, or fastmcp 3.x widening its `mcp<2.0` pin)
**Sources:**
- `claude-code/codemem/mcp/server.py:30,97,327,330,351` — codemem's runtime fastmcp surface
- `tests/codemem/test_mcp_server.py:67,76,163-167`, `tests/codemem/test_mcp_server_integration.py:56-58`, `tests/codemem/test_x2_envelope.py:38-39` — test fastmcp surface
- `uv.lock:816-840` — fastmcp 2.14.7 is locked, with `py-key-value-aio[disk,keyring,memory]`, `pydocket`, `fakeredis[lua]`
- https://pypi.org/pypi/fastmcp/3.4.16/json — fastmcp 3.4.16 is a meta-package: `fastmcp-slim[client,server]==3.4.16`, `requires_python >=3.10`
- https://pypi.org/pypi/fastmcp-slim/3.4.16/json — real dependency list (mcp, py-key-value-aio, extras)
- https://pypi.org/pypi/fastmcp/3.2.0/json, https://pypi.org/pypi/fastmcp/3.0.0/json — same `mcp` and `py-key-value-aio` pins across 3.x
- https://pypi.org/pypi/fastmcp/2.14.7/json — 2.14.7 pins `py-key-value-aio[disk,keyring,memory]<0.4.0,>=0.3.0`, `pydocket>=0.17.2`
- https://pypi.org/pypi/py-key-value-aio/0.4.4/json — `diskcache>=5.0.0; extra == "disk"` (only under `[disk]`)
- https://pypi.org/pypi/fastmcp-slim/4.2.10/json — 4.x pins `mcp<3.0.0,>=2.3.0`
- https://pypi.org/pypi/mcp/json — mcp latest 2.3.0
- fastmcp_slim-3.4.16 wheel (from https://pypi.org/project/fastmcp-slim/3.4.16/; repo https://github.com/PrefectHQ/fastmcp), file `fastmcp/server/server.py:340-366,705,777,1782,1869-1887`; `fastmcp/server/providers/local_provider/decorators/tools.py:126-176,335-383`; `fastmcp/server/mixins/transport.py:123-128`; `fastmcp/tools/base.py:95-99,300`; `fastmcp/tools/function_tool.py:190-205,385`; `fastmcp/settings.py:389-404` — API source read directly
- https://gofastmcp.com/getting-started/upgrading/from-fastmcp-2 — official v2→v3 upgrade guide (`get_tools()` → `list_tools()`, list not dict; decorators return the function)
- https://github.com/advisories/GHSA-m8x7-r2rg-vh5g — fastmcp <3.2.0, fixed 3.2.0 (= PYSEC-2026-2475, CVE-2025-64340)
- https://github.com/advisories/GHSA-rww4-4w9c-7733 — fastmcp <3.2.0, fixed 3.2.0 (= PYSEC-2026-2476, CVE-2026-27124)
- https://github.com/advisories/GHSA-7xgj-8392-5q4r — fastmcp/fastmcp-slim >=3.0.0,<3.4.10, fixed 3.4.10
- https://api.osv.dev/v1/vulns/PYSEC-2026-2475, https://api.osv.dev/v1/vulns/PYSEC-2026-2476, https://api.osv.dev/v1/vulns/PYSEC-2026-2447 — PYSEC aliases and fixed versions
- Throwaway probe (scratchpad, `uv run --no-project --with fastmcp==3.4.16`, Python 3.11) — empirical check of every API below plus a stdio round-trip; and `uv pip compile` of `fastmcp==3.4.16` (no diskcache)

## Answer

Checked against fastmcp **3.4.16** (latest 3.x). Runtime code needs **no change**: `FastMCP(name=)`, `server.tool(fn, name=)` (direct call, functools.wraps wrapper, registered twice for aliases) and `run(transport="stdio")` all work. The tests need **one change**: `get_tools()` is gone. Use `list_tools()`, which returns a `list[Tool]`, not a dict. `get_tool`, `Tool.run(...).structured_content`, `.description` and `.parameters` all still work.

fastmcp 3.x pins `mcp<2.0,>=1.24.0`, so mcp 2.x is **excluded**. It no longer pulls in `diskcache`, `pydocket` or `fakeredis`. It requires Python >=3.10. Both PYSEC-2026-2475 and PYSEC-2026-2476 are fixed in **3.2.0**. However, GHSA-7xgj-8392-5q4r affects 3.0.0–3.4.9 and is fixed in 3.4.10, so a floor of `>=3.4.10,<4` is the clean-audit floor, not `>=3.2`.

## Evidence

### 1. API surface (fastmcp 3.4.16)

| Codemem use | 3.4.16 status | Evidence |
|---|---|---|
| `from fastmcp import FastMCP`; `FastMCP(name="codemem")` | Unchanged. `__init__(self, name: str \| None = None, instructions=None, *, version=…, …, **kwargs)`. Unknown or removed kwargs raise `TypeError` (`_check_removed_kwargs`), but `name` is untouched | wheel `fastmcp/server/server.py:340-367`; upgrade guide (removed kwargs are host/port/log_level/… and `on_duplicate_*`, not `name`) |
| `server.tool(wrapped, name=canonical)` (direct call) | Still supported. Signature `tool(self, name_or_fn=None, *, name=None, version=None, title=None, description=None, …, timeout=None, auth=None, run_in_thread=True)`. Docstring lists "server.tool(function, name=…) (direct function call)" | `server.py:1869-1887,1930-1933` |
| Return value of `server.tool(...)` | **Changed:** it now returns the original function (`decorator_mode="function"` default), not a `FunctionTool`. Codemem discards the return (`server.py:327,330`), so no impact | `settings.py:389-404`; `decorators/tools.py:358-383`; probe: `tool() returns function True` |
| Same `wrapped` registered under canonical + alias names | Works. Each call writes `__fastmcp__` metadata on the function and then calls `add_tool(fn)`, which builds the `Tool` at once. The second call overwrites the attribute only after the first tool is built | `decorators/tools.py:380-382,126-176`; probe: both `blast_radius` and alias `impact` listed and runnable |
| `functools.wraps` signature introspection | Works. The wrapped handler's parameters and `budget` default show up in `tool.parameters` | probe: `{'blast_radius': 8000, 'impact': 8000}` |
| `build_server().run(transport="stdio")` | Unchanged. `run(self, transport: Transport \| None = None, show_banner: bool \| None = None, **transport_kwargs)`, where `Transport = Literal["stdio","http","sse","streamable-http"]` | `mixins/transport.py:123-128`; `server.py:186`; probe stdio round-trip with `fastmcp.Client(PythonStdioTransport(...))` → `['who_calls']`, `structured {'symbol': 'foo'}` |
| `await server.get_tool(name)` | Exists. `async def get_tool(self, name: str, version: VersionSpec \| None = None) -> Tool \| None`. **Behaviour note:** it returns `None` for an unknown, disabled or unauthorised tool. UNVERIFIED whether 2.14.7 raised `NotFoundError` instead (2.14.7 source not read). Codemem tests only look up registered names | `server.py:777-800`; probe: `missing -> None` |
| `await server.get_tools()` | **Removed** (probe: `has get_tools: False`). Replacement: `async def list_tools(self, *, run_middleware: bool = True) -> Sequence[Tool]`, which returns a list, not a dict | `server.py:705`; upgrade guide: "`get_tools()` was renamed to `list_tools()`, and it now returns a list instead of a dict" |
| `(await tool.run(kwargs)).structured_content` | Unchanged. `async def run(self, arguments: dict[str, Any]) -> ToolResult`; `ToolResult.structured_content: dict[str, Any] \| None` | `tools/function_tool.py:385`; `tools/base.py:95-99,300`; probe: `structured {...}` |
| `tool.description` | Unchanged (`description: str \| None` field on the component). Docstring is used | `utilities/components.py:104`; probe: `desc 'Blast radius doc.'` |

**Required test edit** (`tests/codemem/test_mcp_server.py:163-167`): replace `tools = await server.get_tools()` / `tools.items()` with `{t.name: t for t in await server.list_tools()}.items()` (or iterate the list with `t.name`). This follows the upgrade-guide pattern at https://gofastmcp.com/getting-started/upgrading/from-fastmcp-2.

**Behaviour changes that do not break the API but need checking in the prototype:**
- **Sync tools now run in a worker thread by default** (`run_in_thread=True`). From the docstring: "When True (default), sync functions are dispatched to a worker thread so they don't block the event loop… Set to False… for libraries with thread affinity" (`tools/function_tool.py:190-205`). Codemem handlers are sync and use SQLite (`packages/codemem-mcp/src/codemem/storage/db.py`). If any connection is created on one thread and reused on another, `sqlite3` raises a thread-check error. The fallback is `server.tool(wrapped, name=…, run_in_thread=False)`. UNVERIFIED whether codemem caches connections across calls.
- **Startup banner and update notice on stderr.** The stdio probe printed an "Update available: 4.2.10" box and a `Starting MCP server … transport 'stdio'` log line to stderr. The JSON-RPC stream still worked. To silence it, use `run(transport="stdio", show_banner=False)` (`mixins/transport.py:126`; `settings.py:367`). Optional.
- `on_duplicate` defaults to `"warn"` (`server.py:372`). Codemem's alias names are distinct, so it does not fire.

### 2. `mcp` pin
- fastmcp 3.0.0, 3.2.0 and fastmcp-slim 3.4.16 (via the `client`, `server` and `mcp` extras that the `fastmcp` meta-package pulls in) all declare **`mcp<2.0,>=1.24.0`** (PyPI JSON for each version, see Sources).
- **mcp 2.x (e.g. 2.3.0, the current latest) is not allowed by any fastmcp 3.x.** The throwaway resolve of `fastmcp==3.4.16` picked `mcp==1.30.0`.
- fastmcp **4.x** moves to `mcp<3.0.0,>=2.3.0` (fastmcp-slim 4.2.10 PyPI JSON). With "mcp follows fastmcp" (Q2), the repo's dev pin `mcp>=1.29.1,<2` (`pyproject.toml:158`) stays compatible with fastmcp 3.x.

### 3. `diskcache`
- **Current chain (2.14.7):** `fastmcp 2.14.7` → `py-key-value-aio[disk,keyring,memory]>=0.3.0,<0.4.0` → (extra `disk`) `diskcache>=5.0.0` (`uv.lock:816-830`; fastmcp 2.14.7 PyPI JSON; py-key-value-aio declares `diskcache>=5.0.0; extra == "disk"`). It is non-optional in 2.14.7 because fastmcp hard-requests the `[disk]` extra.
- **fastmcp 3.x:** fastmcp-slim 3.4.16 requests `py-key-value-aio[filetree,keyring,memory]>=0.4.4,<0.5.0`, so **no `disk` extra and no diskcache** (fastmcp-slim 3.4.16 PyPI JSON). The same holds from 3.0.0 onward. `pydocket` (whose own dep is `py-key-value-aio[memory,redis]`) and `fakeredis` move to the optional `tasks` extra.
- Empirical: `uv pip compile` of `fastmcp==3.4.16` (Py 3.11) resolves `py-key-value-aio==0.4.6`, `keyring`, `authlib`, `uvicorn` and `watchfiles==1.3.0`. It does **not** resolve `diskcache`, `pydocket` or `fakeredis`. So the `PYSEC-2026-2447` ignore (`.pip-audit-ignore`) can be **removed** after migration, provided nothing else in `uv.lock` requests diskcache. Recheck with `grep diskcache uv.lock` after relocking.
- fastmcp 4.x drops `keyring` too (`py-key-value-aio[filetree,memory]>=0.4.6,<0.6.0`, fastmcp-slim 4.2.10 PyPI JSON). Noted only; out of scope.

### 4. Python floor
- `requires_python = ">=3.10"` for fastmcp 3.0.0, 3.2.0, 3.4.16 and fastmcp-slim 3.4.16 (PyPI JSON). The repo requires `>=3.11` (`pyproject.toml:9`; `packages/codemem-mcp/pyproject.toml:7`), so this is compatible. fastmcp 4.2.10 raises the floor to `>=3.11`.

### 5. Advisories
- **GHSA-m8x7-r2rg-vh5g** (CVE-2025-64340, PYSEC-2026-2475, "Command Injection – Gemini CLI", medium): affected `fastmcp < 3.2.0`, first patched **3.2.0**. https://github.com/advisories/GHSA-m8x7-r2rg-vh5g ; https://api.osv.dev/v1/vulns/PYSEC-2026-2475
- **GHSA-rww4-4w9c-7733** (CVE-2026-27124, PYSEC-2026-2476, "Missing Consent Verification in OAuth Proxy Callback", high): affected `fastmcp < 3.2.0`, first patched **3.2.0**. https://github.com/advisories/GHSA-rww4-4w9c-7733 ; https://api.osv.dev/v1/vulns/PYSEC-2026-2476
- OSV also lists **GHSA-vv7q-7jx5-f767 / PYSEC-2026-338** (CVE-2026-32871) against 2.14.7, fixed 3.2.0 (OSV query for fastmcp 2.14.7). It is not in `.pip-audit-ignore`. UNVERIFIED why CI does not flag it; it may be ignored under another alias, or it may postdate the last CI run.
- **GHSA-7xgj-8392-5q4r** ("Post-transform component authorization is skipped on direct calls", medium, published 2026-10-23): affects `fastmcp >=3.0.0,<3.4.10` and `fastmcp-slim >=3.0.0,<3.4.10`, fixed **3.4.10**. https://github.com/advisories/GHSA-7xgj-8392-5q4r. OSV returns it for 3.2.0 and returns nothing for 3.4.16. **Implication: `fastmcp>=3.2,<4` admits vulnerable versions. Use `fastmcp>=3.4.10,<4`** so pip-audit stays clean without a new ignore. Codemem uses no transforms or component auth, so exposure is nil, but the audit job would still flag it.

## Not pursued
- Context7 lookup — no Context7 tool was available in this agent's toolset; used PyPI, the wheel source and the official docs instead.
- fastmcp 2.14.7 source (exact `get_tool` miss behaviour, sync-tool threading in 2.x) — not downloaded; the 3.x side was enough to answer.
- Whether codemem's SQLite access is thread-affine under `run_in_thread=True` — needs a codemem code read and a full test run under 3.x; belongs to the M2 prototype.
- Running codemem's real test suite against 3.4.16 — forbidden (no installs into the project env); the prototype step should do it.
- Approach B (dropping fastmcp for the bare `mcp` SDK `FastMCP`) — out of this question's scope.
- fastmcp 4.x migration (mcp>=2.3, Python >=3.11, `decorator_mode=object` removed) — out of scope (pin is <4).
- Why GHSA-vv7q-7jx5-f767 / PYSEC-2026-338 is absent from `.pip-audit-ignore` — separate audit thread.
- GitHub CHANGELOG / release notes for 3.2–3.4.16 — not read; the upgrade guide plus the source covered the surface.
