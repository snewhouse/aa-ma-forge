# Could codemem's stdio MCP server drop `fastmcp` for the official `mcp` SDK 2.3.0?

**Created:** 2026-12-17
**Author:** aa-ma-researcher (Claude), for deps-and-hardening (M2, approach B research)
**Reviewed-Through-Date:** 2026-12-17 (mcp 2.3.0 wheel, uploaded to PyPI 2026-10-02, is the latest release on this date)
**Valid-Through:** 2027-Q1 (invalidated by an mcp 2.4+/3.x release that changes `MCPServer`, `add_tool`, `func_metadata` or `Client`, or by codemem changing its tool return annotations)
**Sources:**
- https://pypi.org/pypi/mcp/2.3.0/json — version, `requires_python`, `requires_dist`, upload date
- https://pypi.org/pypi/mcp-types/2.3.0/json — the `mcp-types` dependency's own deps
- `mcp-2.3.0-py3-none-any.whl` (`pip download mcp==2.3.0 --no-deps`, read in a scratch dir), files cited as `wheel:<path>:<line>`
- https://py.sdk.modelcontextprotocol.io/v2/migration/ — official 1.x to 2.x migration guide (read up to character 100000 of 224629)
- `claude-code/codemem/mcp/server.py:30,97,119-121,141-143,293-331,351` — codemem's current fastmcp usage
- `tests/codemem/test_mcp_server.py:67,76,163`, `tests/codemem/test_mcp_server_integration.py:56-58`, `tests/codemem/test_x2_envelope.py:38-39` — the test surface
- Empirical probes run in an isolated `uv run --isolated --no-project --with mcp==2.3.0` env (Python 3.12), outside the project venv

## Answer
Yes, with three code changes. The SDK covers everything codemem uses, but:
(a) the class is `mcp.server.mcpserver.MCPServer`, and tools are registered with `add_tool(fn, name=...)`. Calling `server.tool(fn, name=...)` raises `TypeError`.
(b) The handlers' bare `-> dict` return annotation produces **no** `structured_content`. They need `-> dict[str, Any]`.
(c) The tests must swap `get_tool`/`get_tools`/`tool.run()` for `list_tools()`/`call_tool()`, or for `mcp.Client(server)`.

mcp 2.3.0 does not pull in diskcache. It needs Python >=3.10.

## Evidence

### 1. High-level server: exists, renamed to `MCPServer`
- `mcp.server.fastmcp` remains only as a stub that raises `ModuleNotFoundError`, saying "FastMCP was renamed to MCPServer (from mcp.server.mcpserver import MCPServer)" — `wheel:mcp/server/fastmcp.py:9-16`.
- `from mcp.server.mcpserver import MCPServer` — exported at `wheel:mcp/server/mcpserver/__init__.py:28,32`.
- Constructor: `MCPServer(name: str | None = None, title=None, description=None, instructions=None, website_url=None, icons=None, version="", auth_server_provider=None, token_verifier=None, *, tools=None, ..., warn_on_duplicate_tools=True, ..., middleware=None)` — `wheel:mcp/server/mcpserver/server.py:158-186`. `MCPServer(name="codemem")` works (probe).
- The migration guide confirms the rename and the import path. It also says the default name changes from `FastMCP` to `mcp-server` (section "`FastMCP` renamed to `MCPServer`"): https://py.sdk.modelcontextprotocol.io/v2/migration/

### 2. Registering a plain function under an explicit name
- `MCPServer.add_tool(self, fn, name=None, title=None, description=None, annotations=None, icons=None, meta=None, structured_output: bool | None = None) -> None` — `wheel:mcp/server/mcpserver/server.py:618-656`.
- `MCPServer.tool(name=None, ...)` is decorator-only. Its first positional parameter is `name`, and it raises `TypeError` when passed a callable — `wheel:mcp/server/mcpserver/server.py:669-737`. In the probe, `server.tool(wrapped, name="x")` raised `TypeError: MCPServer.tool() got multiple values for argument 'name'`. So `claude-code/codemem/mcp/server.py:327,330` must become `server.add_tool(wrapped, name=...)`.
- Registering the same function under two names (canonical + alias) works. The probe registered `who_calls` and `callers` from one wrapped function. A duplicate *name* is not an error: `ToolManager.add_tool` logs a warning and keeps the existing tool — `wheel:mcp/server/mcpserver/tools/tool_manager.py:39-67`.
- `__wrapped__` is followed. The SDK calls `inspect.signature(func, eval_str=True)` — `wheel:mcp/server/mcpserver/utilities/func_metadata.py:322`. The stdlib default `follow_wrapped=True` unwraps `functools.wraps`. Probe: the `**kwargs` wrapper published `{name: string, max_depth: integer default 3}`. `eval_str=True` also resolves the string annotations created by `from __future__ import annotations` (`server.py:22`).
- The description defaults to `fn.__doc__`, which `functools.wraps` copies — `wheel:mcp/server/mcpserver/tools/base.py` (`func_doc = description or fn.__doc__ or ""`, in `Tool.from_function`). The probe showed the handler docstring.

### 3. Structured output from dict returns: only with a parameterised annotation
- Output-model selection: `dict[str, T]` (a `GenericAlias` with `str` keys) becomes a `{Name}DictOutput` model, so the result is structured — `wheel:mcp/server/mcpserver/utilities/func_metadata.py:505-512`. A bare `dict` falls into the "regular type objects" branch, where `get_type_hints(dict)` is empty, so no model is built — `func_metadata.py:525-546`.
- With `structured_output=True`, a bare `dict` raises `InvalidSignature: ... return type <class 'dict'> is not serializable for structured output` — `func_metadata.py:471-475`, confirmed by probe.
- Probe results: `-> dict` gave `output_schema=None` and `structured_content=None`; the JSON appeared only as `TextContent`. `-> dict[str, Any]` gave `output_schema={'type':'object','additionalProperties':True}` and `structured_content={...}`.
- The return annotation is read through `__wrapped__`, so the **handler's** annotation decides the result, not the wrapper's. Today the handlers declare bare `dict` (`claude-code/codemem/mcp/server.py:119-121,141-143`, and the others in the same block). All of them need `dict[str, Any]`.
- The migration guide says return values are "still wrapped into `content` and `structured_content` by the same rules" as mcp 1.x. This finding concerns mcp's own rules, not fastmcp's.

### 4. In-process test equivalents
- `MCPServer` has no `get_tool` and no `get_tools`. The probe found `hasattr(...)` False for both. `get_tool` exists only on the private `_tool_manager` — `wheel:mcp/server/mcpserver/tools/tool_manager.py:31-37`.
- `await server.list_tools() -> list[mcp_types.Tool]`, with `.name`, `.description`, `.input_schema` and `.output_schema` — `wheel:mcp/server/mcpserver/server.py:516-531`. This replaces `get_tools()` and `get_tool(n).description`.
- `await server.call_tool(name, arguments: dict, context=None) -> CallToolResult | InputRequiredResult`. Read `.structured_content` from the result — `server.py:533-548`. This replaces `(await (await get_tool(n)).run(kwargs)).structured_content`. Note that a raised exception propagates as `ToolError`/`UnexpectedToolError` here. Only the protocol handler converts it to `is_error=True` (`server.py:437-456`). codemem's wrapper already turns exceptions into error dicts (`claude-code/codemem/mcp/server.py:310-313`).
- In-memory client: `from mcp import Client`; `async with Client(server) as c: await c.call_tool(name, args)` / `await c.list_tools()`. The `Client` docstring says to pass "in tests - a `Server` or `MCPServer` instance to connect to it in-process" — `wheel:mcp/client/client.py:267-295`; `call_tool` at `client.py:756`, `list_tools` at `client.py:951`. The probe returned `structured_content` through `Client`. The migration guide lists `create_connected_server_and_client_session` as removed ("Testing utilities" section).

### 5. stdio
- `MCPServer.run(transport: Literal["stdio","sse","streamable-http"] = "stdio", **kwargs)` calls `anyio.run(self.run_stdio_async)` — `wheel:mcp/server/mcpserver/server.py:404-425`. `run_stdio_async` is at `server.py:1074-1081`. `build_server().run(transport="stdio")` (`claude-code/codemem/mcp/server.py:351`) works unchanged.
- Probe: a subprocess server called with `run(transport="stdio")` answered `Client(StdioServerParameters(...)).call_tool` with `structured_content={'name': 'z'}`, `is_error=False`.

### 6. Runtime dependencies of mcp 2.3.0 (PyPI `requires_dist`)
- Required: `anyio>=4.9` (`>=4.10` on py3.14), `httpx2>=2.10.0`, `jsonschema>=4.20.0`, `mcp-types==2.3.0`, `opentelemetry-api>=1.28.0`, `pydantic>=2.12.0`, `pyjwt[crypto]>=2.10.1`, `python-multipart>=0.0.9`, `pywin32>=311` (win32 only), `sse-starlette>=3.0.0`, `starlette>=0.27` (`>=0.48.0` on py3.14), `typing-extensions>=4.13.0`, `typing-inspection>=0.4.1`, `uvicorn>=0.31.1` (non-emscripten). Extras: `cli` (python-dotenv, typer) and `rich` — https://pypi.org/pypi/mcp/2.3.0/json
- `mcp-types` 2.3.0 needs only `pydantic>=2.12.0`, `typing-extensions>=4.13.0` — https://pypi.org/pypi/mcp-types/2.3.0/json
- The full resolved set on Linux/py3.12 is 28 distributions: PyJWT, annotated-types, anyio, attrs, cffi, click, cryptography, h11, httpcore2, httpx2, idna, jsonschema, jsonschema-specifications, mcp, mcp-types, opentelemetry-api, pycparser, pydantic, pydantic_core, python-multipart, referencing, rpds-py, sse-starlette, starlette, truststore, typing-inspection, typing_extensions, uvicorn (probe). **diskcache is absent**, and so are py-key-value-aio, authlib, fakeredis and pydocket. uvicorn and starlette are still hard dependencies, even for a stdio-only server.

### 7. Minimum Python
- `requires_python: >=3.10` for both mcp and mcp-types (PyPI JSON). This is below codemem's `>=3.11` (`packages/codemem-mcp/pyproject.toml:7`).

### Change list implied for codemem (approach B)
1. `from fastmcp import FastMCP` becomes `from mcp.server.mcpserver import MCPServer` (`claude-code/codemem/mcp/server.py:30,95-97`).
2. `server.tool(wrapped, name=...)` becomes `server.add_tool(wrapped, name=...)` (`server.py:327,330`).
3. Handler return annotations change from `dict` to `dict[str, Any]`, or structured output silently disappears.
4. Tests: replace `get_tool`/`get_tools`/`tool.run` with `list_tools()`/`call_tool()` (the 3 test files listed above).
5. Dependency: `packages/codemem-mcp/pyproject.toml:25` changes from `fastmcp>=2.0` to `mcp>=2.3,<3`. The dev pin `mcp>=1.29.1,<2` (`pyproject.toml:158`) must move too, or it conflicts.

## Not pursued
- Rest of the migration guide (characters 100000-224629) — the wheel source and probes answered every question; there may be other notes on stdio descriptors and testing utilities.
- Context7 lookup — the Context7 tools were not available to this agent; primary sources (wheel + PyPI + official guide) were used instead.
- GitHub tag `v2.3.0` source tree — the published wheel was read instead. It is the artifact that would be installed, so the line numbers are wheel-relative (UNVERIFIED that they match the tag tree).
- Whether codemem's real handlers (MCP fields such as `stale: "unknown"` mixed types) validate under `dict[str, Any]` — they should, because `additionalProperties: True` is used, but this is UNVERIFIED against the real server; it is the M2 prototype's job.
- Whether `jCodeMunch` benchmark script (`scripts/bench_codemem_vs_aider.py`) works on the mcp 2.x client API — out of scope.
- `pip-audit` of the 28-package mcp set — not run.
- Behavioural diff of fastmcp vs MCPServer on wire output (e.g. text-content formatting, `stale` mixed types) — needs the prototype.
