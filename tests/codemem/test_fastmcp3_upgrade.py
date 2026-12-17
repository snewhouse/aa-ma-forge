"""codemem on fastmcp 3.x (deps-and-hardening M2).

Pins what the upgrade must keep and what it must change:

- the lock resolves a fastmcp with no open advisory and no diskcache
  (the two fastmcp advisories and the diskcache one leave ``.pip-audit-ignore``);
- the stdio server writes no banner (``show_banner=False``; fastmcp's PyPI
  update check runs only inside the banner);
- ``tools/list`` is unchanged against a snapshot recorded on fastmcp 2.14.7,
  except ``additionalProperties: false`` on every input schema;
- a tool error is still an error dict, never an MCP error;
- concurrent calls on a repo with no index build one valid index (tools run
  inline: codemem's cold build is not thread-safe within one process).

``fixtures/tools_list_contract.json`` is the stdio ``tools/list`` result, keyed by
tool name, each entry ``{inputSchema minus additionalProperties, outputSchema,
description}``, ``json.dumps(..., indent=2, sort_keys=True)``. Adding, removing or
renaming a tool or alias, or editing a tool's docstring or parameters, changes it:
regenerate it from the new server with that shape (the tool-name and schema checks
then fail only on unintended drift). Removing the ``blast_radius`` alias (TODOS)
also removes its entry.
"""

from __future__ import annotations

import asyncio
import importlib.util
import json
import os
import subprocess
import sys
import tomllib
from pathlib import Path
from typing import Any

import pytest
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

REPO_ROOT = Path(__file__).resolve().parents[2]
SERVER_PY = REPO_ROOT / "claude-code" / "codemem" / "mcp" / "server.py"
SNAPSHOT = Path(__file__).parent / "fixtures" / "tools_list_contract.json"
# First 3.x with no OSV advisory (3.4.9 has GHSA-7xgj-8392-5q4r). Moves with the
# fastmcp floor in packages/codemem-mcp/pyproject.toml.
MIN_FASTMCP = (3, 4, 10)
ERROR_DICT_KEYS = {"error", "matches", "index_sha", "head_sha", "stale", "stale_reason"}
BOX_DRAWING = range(0x2500, 0x2580)  # U+2500–U+257F: the banner's frame
# A stdio session (spawn, initialize, list, one cold-build call) takes about 1 s; 60 s
# turns a hung server into a failure instead of a CI job stuck until its own timeout.
STDIO_TIMEOUT_S = 60


def _git_repo(root: Path) -> Path:
    """A one-commit git repo with a single Python file defining ``spike_target``."""
    root.mkdir()
    (root / ".gitignore").write_text(".codemem/\n")
    (root / "mod.py").write_text("def spike_target():\n    return 1\n")
    email = "t" + "@" + "t.invalid"  # why: built at runtime (L-085)
    for args in (
        ["init", "-q"],
        ["add", "-A"],
        ["-c", f"user.email={email}", "-c", "user.name=T", "commit", "-qm", "c"],
    ):
        subprocess.run(["git", "-C", str(root), *args], check=True)
    return root


def _stdio(
    repo: Path, cache: Path, call: tuple[str, dict] | None = None
) -> tuple[list[Any], Any, str]:
    """Spawn the server over stdio; return (tools, call result or None, stderr)."""
    params = StdioServerParameters(
        command=sys.executable,
        args=[str(SERVER_PY)],
        # No FASTMCP_* (FASTMCP_SHOW_SERVER_BANNER=false would pass the banner test without
        # show_banner=False) and no CODEMEM_DB (it would point at a real index).
        env={
            **{
                k: v
                for k, v in os.environ.items()
                if not k.startswith("FASTMCP_") and k != "CODEMEM_DB"
            },
            "CODEMEM_REPO_ROOT": str(repo),
            "XDG_CACHE_HOME": str(cache),
        },
        cwd=repo,  # fastmcp settings also read a .env in the working directory
    )

    async def run() -> tuple[list[Any], Any]:
        async with (
            stdio_client(params, errlog=errlog) as (r, w),
            ClientSession(r, w) as s,
        ):
            await s.initialize()
            tools = (await s.list_tools()).tools
            result = await s.call_tool(*call) if call else None
            return tools, result

    with (cache / "stderr.txt").open("w+") as errlog:
        tools, result = asyncio.run(asyncio.wait_for(run(), STDIO_TIMEOUT_S))
        errlog.seek(0)
        return tools, result, errlog.read()


@pytest.fixture
def repo_and_cache(tmp_path: Path) -> tuple[Path, Path]:
    cache = tmp_path / "cache"
    cache.mkdir()
    return _git_repo(tmp_path / "r"), cache


def test_lock_has_no_vulnerable_fastmcp_or_diskcache() -> None:
    lock = tomllib.loads((REPO_ROOT / "uv.lock").read_text())
    versions = {p["name"]: p["version"] for p in lock["package"]}
    fastmcp = tuple(int(x) for x in versions["fastmcp"].split(".")[:3])
    assert fastmcp >= MIN_FASTMCP, f"locked fastmcp {versions['fastmcp']}"
    assert "diskcache" not in versions


def test_stdio_server_writes_no_banner(repo_and_cache: tuple[Path, Path]) -> None:
    tools, _, stderr = _stdio(*repo_and_cache)
    assert sorted(t.name for t in tools) == sorted(json.loads(SNAPSHOT.read_text()))
    assert "FastMCP" not in stderr, stderr[:300]
    assert not any(ord(ch) in BOX_DRAWING for ch in stderr), stderr[:300]


def test_tools_list_contract_unchanged(repo_and_cache: tuple[Path, Path]) -> None:
    tools, _, _ = _stdio(*repo_and_cache)
    snapshot = json.loads(SNAPSHOT.read_text())
    seen = {}
    for t in tools:
        schema = {k: v for k, v in t.inputSchema.items() if k != "additionalProperties"}
        seen[t.name] = {
            "inputSchema": schema,
            "outputSchema": t.outputSchema,
            "description": t.description,
        }
    assert seen == snapshot
    # The one expected fastmcp 3.x change, asserted explicitly.
    assert {t.name: t.inputSchema.get("additionalProperties") for t in tools} == {
        name: False for name in snapshot
    }


def test_error_dict_convention(repo_and_cache: tuple[Path, Path]) -> None:
    _, result, _ = _stdio(*repo_and_cache, call=("search_symbols", {"query": "a;b"}))
    assert result.isError is False
    assert set(result.structuredContent) == ERROR_DICT_KEYS
    # The input-validation rejection, not the wrapper's "query failed" dict.
    assert "no SQL/regex/shell metachars" in result.structuredContent["error"]
    assert result.structuredContent["matches"] == []


def test_concurrent_cold_calls_build_one_valid_index(
    repo_and_cache: tuple[Path, Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    repo, cache = repo_and_cache
    monkeypatch.setenv("CODEMEM_REPO_ROOT", str(repo))
    monkeypatch.setenv("XDG_CACHE_HOME", str(cache))
    monkeypatch.delenv("CODEMEM_DB", raising=False)
    spec = importlib.util.spec_from_file_location(
        "codemem_mcp_server_fastmcp3", SERVER_PY
    )
    assert spec and spec.loader
    server_mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(server_mod)
    server = server_mod.build_server()
    # Deterministic guard: every tool runs inline. The gather below only fails when
    # the thread race fires (it did in 10/10 prototype runs, but a race is a race).
    tools = asyncio.run(server.list_tools())
    assert {t.name: t.run_in_thread for t in tools} == {t.name: False for t in tools}

    async def call() -> dict:
        tool = await server.get_tool("search_symbols")
        return (await tool.run({"query": "spike_target"})).structured_content

    async def run() -> tuple[list[dict], dict]:
        pair = await asyncio.gather(call(), call())
        return list(pair), await call()

    pair, third = asyncio.run(run())
    # search_symbols always carries an `error` key; None means success.
    assert [r["error"] for r in pair] == [None, None]
    assert third["error"] is None
    assert third["stale"] is False
    assert [m["name"] for m in third["matches"]] == ["spike_target"]
