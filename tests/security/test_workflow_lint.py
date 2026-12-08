"""Contract for the workflow-lint CI job: zizmor (security) and actionlint (correctness).

zizmor runs the uv-locked version offline. actionlint is a Go binary with no first-party
PyPI package, so the job downloads rhysd's release tarball and verifies a pinned SHA-256
before running it: a replaced release asset fails the job instead of running.
"""

from __future__ import annotations

import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]


def _job() -> dict:
    wf = yaml.safe_load((ROOT / ".github/workflows/security.yml").read_text())
    return wf["jobs"]["workflow-lint"]


def _run_text() -> str:
    return "\n".join(step.get("run", "") for step in _job()["steps"])


def test_workflow_lint_runs_zizmor_offline_from_the_lock() -> None:
    run = _run_text()
    assert "uv sync --locked" in run
    assert re.search(r"uv run zizmor --offline\b.*\.github", run)


def test_actionlint_download_is_checksum_verified() -> None:
    run = _run_text()
    assert "rhysd/actionlint/releases/download/" in run
    assert re.search(r"\b[0-9a-f]{64}\b", run), "pinned sha256 missing"
    assert "sha256sum -c" in run
    assert re.search(r"\./actionlint\b", run)


def test_workflow_lint_checkout_drops_credentials() -> None:
    checkout = next(
        s for s in _job()["steps"] if "actions/checkout@" in s.get("uses", "")
    )
    assert checkout["with"]["persist-credentials"] is False
