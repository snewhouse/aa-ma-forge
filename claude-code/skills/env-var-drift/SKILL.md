---
name: env-var-drift
description: Prevent environment-variable drift between Python code and .env.example. Code (os.getenv and os.environ reads) is the source of truth; detects phantom vars and undocumented vars. Python only. Use when adding, removing, or auditing environment variables, or editing .env.example.
---

# Environment Variable Drift Prevention

Enforceable checks, each with an EVD ID: cite it in review findings.

## Rules

**EVD-01 — Code is truth, and all of it counts.**
1. The canonical list of env vars is every `os.getenv()` / `os.environ` read in the source,
   across all modules: not just the config module, not `.env.example`, not docs, not memory.
   A scan of one module undercounts and makes real vars look phantom.

**EVD-02 — `.env.example` is verified against the code.**
2. Never add a var to `.env.example` that no code reads. Phantom vars give integrators false
   confidence.
3. Never add an `os.getenv("NEW_VAR")` without adding `NEW_VAR` to `.env.example` in the same
   commit.
4. If the project ships an env-drift check script (for example under `scripts/`), run it after
   any change that touches env vars, and use its fix mode if it has one.
5. Treat `.env.example` as code-derived documentation: generated or validated automatically
   (a CI check), never hand-curated. Hand-curation guarantees drift.

**EVD-03 — External integrators get a contract, not `.env.example`.**
6. When another system consumes the pipeline, ship a contract doc listing each var's exact
   name, type, default, valid values and source `file:line`, generated from the code.

## Detection without a project script

Run from the repo root. It prints every var the code reads; compare it with `.env.example`.

```python
import pathlib
import re
import sys

# Reads only: getenv, environ.get/setdefault/pop, and environ["X"] unless it is assigned to.
# The os. prefix is optional, for `from os import environ, getenv`.
READ = re.compile(
    r"""\b(?:os\.)?(?:getenv|environ\.(?:get|setdefault|pop))\(\s*["']([A-Za-z_]\w*)["']"""
    r"""|\b(?:os\.)?environ\[\s*["']([A-Za-z_]\w*)["']\s*\](?!\s*=(?!=))"""
)
SKIP = {".git", ".venv", "venv", ".tox", "node_modules", "__pycache__", "site-packages"}
MAX_BYTES = 2_000_000  # a bigger .py is generated or hostile: check it by hand
found = set()
for path in pathlib.Path(".").rglob("*.py"):
    # Regular files only: a FIFO or a symlink to a device would hang the read.
    if not SKIP.isdisjoint(path.parts) or path.is_symlink() or not path.is_file():
        continue
    if path.stat().st_size > MAX_BYTES:
        print(f"skipped, over {MAX_BYTES} bytes: {path}", file=sys.stderr)
        continue
    for a, b in READ.findall(path.read_text(encoding="utf-8", errors="replace")):
        found.add(a or b)
print("\n".join(sorted(found)))
```

It finds string-literal names only. A name built at runtime, a read through a wrapper or an
alias (`import os as o`), and symlinked or oversized files need a manual check.
