"""measure(): tools measure, never guess. Absent → absent, failed → unknown, never a zero (M2 AC2,
AC10, AC12); rows, argv and parse shapes as confirmed by the 2.1 prototype (§5a, amended)."""

from __future__ import annotations

import json
import os
import subprocess
import time
from pathlib import Path

import pytest

from aa_ma.analysis import cli
from aa_ma.analysis import measure as measure_mod
from aa_ma.analysis.measure import measure
from aa_ma.analysis.stamp import REPORTS_ROOT, UnsafePath

from .conftest import (
    CODEMEM,
    FAKE_TOKEN,
    commit_file,
    git,
    lizard_row,
    lizard_stub,
    make_repo,
    stub_bin,
)

NETWORK_TOOLS = ("semgrep", "osv-scanner", "pip-audit")
CODEMEM_INPUTS = (
    "codemem.hot_spots",
    "codemem.co_changes",
    "codemem.owners",
    "codemem.layers",
    "codemem.dead_code",
)


def doc(work: Path) -> dict:
    return json.loads((work / "measure.json").read_text(encoding="utf-8"))


def by_rule(d: dict, rule: str) -> list[dict]:
    return [f for f in d["measured"] if f["rule"] == rule]


# --- work dir -------------------------------------------------------------------------------------


def test_work_dir_sits_under_a_self_ignoring_reports_root(
    target: Path, tools: Path
) -> None:
    work = measure(target, "quick")
    assert (
        work == target / REPORTS_ROOT / f".work-{git(target, 'rev-parse', 'HEAD')[:12]}"
    )
    assert (target / REPORTS_ROOT / ".gitignore").read_text() == "*\n"
    assert git(target, "status", "--porcelain") == ""
    assert (work / "measure.json").is_file() and (work / "run.log").is_file()


def test_symlinked_reports_root_is_refused(
    target: Path, tools: Path, tmp_path: Path
) -> None:
    (tmp_path / "elsewhere").mkdir()
    (target / ".claude").mkdir()
    os.symlink(tmp_path / "elsewhere", target / ".claude" / "reports")
    with pytest.raises(UnsafePath):
        measure(target, "quick")
    assert list((tmp_path / "elsewhere").iterdir()) == []


def test_cli_prints_the_work_dir(
    target: Path, tools: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert cli.main(["measure", "--repo", str(target), "--tier", "quick"]) == 0
    assert Path(capsys.readouterr().out.strip()) == measure(target, "quick")


def test_cli_outside_a_git_repo_is_a_precondition_error(
    tmp_path: Path, tools: Path
) -> None:
    assert cli.main(["measure", "--repo", str(tmp_path), "--tier", "quick"]) == 2


def test_quick_and_standard_skip_network_tools(target: Path, tools: Path) -> None:
    for tier in ("quick", "standard"):
        status = doc(measure(target, tier))["stamp"]["tools"]
        assert {status[t] for t in NETWORK_TOOLS} == {"skipped"}


def test_git_size_metrics_per_top_level_dir(target: Path, tools: Path) -> None:
    metrics = doc(measure(target, "quick"))["metrics"]
    assert metrics["size.files:src"] == 2
    assert metrics["size.files:."] == 1
    assert metrics["size.bytes:src"] > 0
    assert metrics["churn.90d:src"] > 0


# --- AC2: absent / unknown / ran, never a zero ----------------------------------------------------


def _complexity(metrics: dict) -> dict:
    return {k: v for k, v in metrics.items() if k.startswith("complexity.")}


def test_absent_lizard_is_absent_and_measures_nothing(
    target: Path, tools: Path
) -> None:
    d = doc(measure(target, "quick"))
    assert d["stamp"]["tools"]["lizard"] == "absent"
    assert _complexity(d["metrics"]) and set(_complexity(d["metrics"]).values()) == {
        None
    }
    assert by_rule(d, "maint.complexity") == []


def test_lizard_failing_without_a_report_is_unknown(
    target: Path, tools: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("LIZARD_BIN", str(stub_bin(tools, "lizard", "exit 3")))
    d = doc(measure(target, "quick"))
    assert d["stamp"]["tools"]["lizard"] == "unknown"
    assert set(_complexity(d["metrics"]).values()) == {None}


def test_lizard_with_a_valid_report_ran(
    target: Path, tools: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    lizard_stub(
        tools,
        monkeypatch,
        lizard_row("f1", 20, 1, 2)
        + lizard_row("f2", 30, 5, 6)
        + lizard_row("g", 5, 1, 1, "README.md"),
    )
    d = doc(measure(target, "quick"))
    assert d["stamp"]["tools"]["lizard"] == "ran"
    found = sorted(
        (f["line"], f["severity"], f["anchor"], f["origin"])
        for f in by_rule(d, "maint.complexity")
    )
    assert found == [
        (1, "medium", "def f1(x):", "measured"),
        (5, "high", "def f2(y):", "measured"),
    ]
    assert d["metrics"]["complexity.over_15"] == 2
    assert d["metrics"]["complexity.ccn_max"] == 30
    assert all(f["id"].startswith("F-") for f in d["measured"])


# --- jscpd ----------------------------------------------------------------------------------------


def test_jscpd_reports_code_clones_only_and_never_copies_the_fragment(
    target: Path, tools: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    clone = {
        "format": "python",
        "fragment": "FRAGMENT-TEXT-MUST-NOT-LEAK",
        "lines": 2,
        "tokens": 10,
        "firstFile": {"name": "src/calc.py:python", "startLoc": {"line": 5}},
        "secondFile": {"name": "src/calc.py:python", "startLoc": {"line": 1}},
    }
    # jscpd names a code block inside markdown by basename only (live, forge 2.7): not a tracked path
    embedded = {
        **clone,
        "firstFile": {"name": "plan.md:python", "startLoc": {"line": 3}},
    }
    prose = {
        **clone,
        "format": "markdown",
        "firstFile": {"name": "README.md:markdown", "startLoc": {"line": 1}},
    }
    report = tools / "jscpd.json"
    report.write_text(
        json.dumps(
            {
                "duplicates": [clone, prose, embedded],
                # duplication.pct comes from the code formats only, not from `total`
                "statistics": {
                    "total": {"percentage": 99.0},
                    "formats": {
                        "python": {"lines": 150, "duplicatedLines": 6},
                        "bash": {"lines": 50, "duplicatedLines": 1},
                        "markdown": {"lines": 800, "duplicatedLines": 400},
                    },
                },
            }
        )
    )
    body = f'while [ $# -gt 0 ]; do [ "$1" = --output ] && out=$2; shift; done\nmkdir -p "$out"\ncp \'{report}\' "$out/jscpd-report.json"'
    monkeypatch.setenv("JSCPD_BIN", str(stub_bin(tools, "jscpd", body)))
    work = measure(target, "quick")
    d = doc(work)
    assert d["stamp"]["tools"]["jscpd"] == "ran"
    assert [
        (f["path"], f["line"], f["severity"], f["anchor"])
        for f in by_rule(d, "maint.duplication")
    ] == [("src/calc.py", 5, "low", "def f2(y):")]
    assert d["metrics"]["duplication.pct"] == 3.5  # 7 of 200 code lines
    assert d["metrics"]["duplication.clones"] == 1
    assert "FRAGMENT-TEXT-MUST-NOT-LEAK" not in (work / "measure.json").read_text()


# --- secrets --------------------------------------------------------------------------------------


def test_regex_secret_finding_never_carries_the_secret(
    target: Path, tools: Path
) -> None:
    work = measure(target, "quick")
    [f] = by_rule(doc(work), "security.secret")
    assert (f["path"], f["line"], f["severity"], f["anchor"]) == (
        "src/config.py",
        1,
        "high",
        "github-token",
    )
    assert "unverified" in f["title"]
    assert FAKE_TOKEN not in (work / "measure.json").read_text()


def test_only_a_provider_rule_outside_tests_is_high(
    tmp_path: Path, tools: Path
) -> None:
    """A precise provider pattern in shipped code is a likely leak: HIGH, even in Quick with no
    judge to escalate it. A generic match, or any match in a test or fixture path, is MEDIUM —
    only judged critical/high reach the refuter, so a HIGH there would ship unrefuted noise."""
    repo = make_repo(
        tmp_path / "repo",
        {
            "src/config.py": f'TOKEN = "{FAKE_TOKEN}"\n',
            "src/settings.py": 'api_key = "abcdefgh12345678"\n',
            "tests/test_auth.py": f'TOKEN = "{FAKE_TOKEN}"\n',
            "src/auth.test.ts": f'const t = "{FAKE_TOKEN}"\n',
            "fixtures/keys.py": f'TOKEN = "{FAKE_TOKEN}"\n',
        },
    )
    d = doc(measure(repo, "quick"))
    assert {f["path"]: f["severity"] for f in by_rule(d, "security.secret")} == {
        "src/config.py": "high",
        "src/settings.py": "medium",
        "tests/test_auth.py": "medium",
        "src/auth.test.ts": "medium",
        "fixtures/keys.py": "medium",
    }


@pytest.mark.parametrize(
    ("path", "rule", "severity"),
    [
        ("src/config.py", "aws-access-key", "high"),
        ("contest.py", "aws-access-key", "high"),
        ("src/latest_test_data.py", "aws-access-key", "high"),
        ("src/config.py", "generic-api-key", "medium"),
        ("src/config.py", "url-credential", "medium"),
        ("tests/test_a.py", "aws-access-key", "medium"),
        ("tests\\test_a.py", "aws-access-key", "medium"),
        ("src/auth.spec.ts", "aws-access-key", "medium"),
        ("pkg/auth_test.go", "aws-access-key", "medium"),
        ("a/b/fixtures/c/k.py", "aws-access-key", "medium"),
        ("src/__mocks__/k.js", "aws-access-key", "medium"),
        ("test_data/k.json", "aws-access-key", "medium"),
        ("test-data/k.json", "aws-access-key", "medium"),
        ("conftest.py", "aws-access-key", "medium"),
        ("src/x.test.js.snap", "aws-access-key", "medium"),
        ("README.md", "aws-access-key", "medium"),
        ("docs/guide.md", "jwt", "medium"),
        ("examples/k.py", "aws-access-key", "medium"),
    ],
)
def test_secret_severity_edges(path: str, rule: str, severity: str) -> None:
    """Shipped code with a provider rule is HIGH; tests, fixtures, docs and examples (where
    published sample keys live) are MEDIUM. A name merely containing "test" is not a test."""
    from aa_ma.analysis.measure import _secret_severity

    assert _secret_severity(path, rule).value == severity


def test_a_generic_gitleaks_rule_is_medium(
    target: Path, tools: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    leak = {
        "File": "src/config.py",
        "StartLine": 1,
        "RuleID": "generic-api-key",
        "Secret": "REDACTED",
    }
    monkeypatch.setenv("GITLEAKS_BIN", str(_gitleaks_stub(tools, [leak])))
    d = doc(measure(target, "quick"))
    assert [f["severity"] for f in by_rule(d, "security.secret")] == ["medium"]


def _gitleaks_stub(tools: Path, leaks: list[dict], rc: int = 0) -> Path:
    report = tools / "gl.json"
    report.write_text(json.dumps(leaks))
    body = f'while [ $# -gt 0 ]; do [ "$1" = -r ] && out=$2; shift; done\ncp \'{report}\' "$out"\nexit {rc}'
    return stub_bin(tools, "gitleaks", body)


def test_gitleaks_hit_wins_over_the_regex_hit_on_the_same_line(
    target: Path, tools: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    leak = {
        "File": "src/config.py",
        "StartLine": 1,
        "RuleID": "github-pat",
        "Secret": "REDACTED",
        "Match": "REDACTED",
    }
    monkeypatch.setenv("GITLEAKS_BIN", str(_gitleaks_stub(tools, [leak])))
    d = doc(measure(target, "quick"))
    assert d["stamp"]["tools"]["gitleaks"] == "ran"
    assert [(f["path"], f["anchor"]) for f in by_rule(d, "security.secret")] == [
        ("src/config.py", "github-pat")
    ]


def test_findings_on_untracked_paths_are_dropped(
    target: Path, tools: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """gitleaks and semgrep scan `.`, which includes an untracked .env — not the repo's code."""
    (target / ".env").write_text(f"TOKEN={FAKE_TOKEN}\n")
    leak = {
        "File": ".env",
        "StartLine": 1,
        "RuleID": "github-pat",
        "Secret": "REDACTED",
    }
    monkeypatch.setenv("GITLEAKS_BIN", str(_gitleaks_stub(tools, [leak])))
    d = doc(measure(target, "quick"))
    assert d["stamp"]["tools"]["gitleaks"] == "ran"
    assert [f["path"] for f in by_rule(d, "security.secret")] == ["src/config.py"]


def test_gitleaks_nonzero_exit_is_unknown(
    target: Path, tools: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("GITLEAKS_BIN", str(_gitleaks_stub(tools, [], rc=1)))
    d = doc(measure(target, "quick"))
    assert d["stamp"]["tools"]["gitleaks"] == "unknown"
    assert len(by_rule(d, "security.secret")) == 1  # the built-in regex set always runs


# --- Deep: network tools --------------------------------------------------------------------------


def test_semgrep_severity_map_covers_both_scales(
    target: Path, tools: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    results = [
        {
            "check_id": f"r.{sev}",
            "path": "src/calc.py",
            "start": {"line": 1},
            "extra": {"severity": sev, "lines": "x"},
        }
        for sev in ("ERROR", "CRITICAL", "HIGH", "WARNING", "MEDIUM", "INFO", "LOW")
    ]
    report = tools / "sg.json"
    report.write_text(json.dumps({"results": results, "errors": [{"level": "warn"}]}))
    monkeypatch.setenv(
        "SEMGREP_BIN", str(stub_bin(tools, "semgrep", f"cat '{report}'"))
    )
    d = doc(measure(target, "deep"))
    assert d["stamp"]["tools"]["semgrep"] == "ran"
    got = {f["anchor"]: f["severity"] for f in by_rule(d, "security.sast")}
    assert got == {
        "r.ERROR": "high",
        "r.CRITICAL": "high",
        "r.HIGH": "high",
        "r.WARNING": "medium",
        "r.MEDIUM": "medium",
        "r.INFO": "low",
        "r.LOW": "low",
    }


def _osv_report(target: Path) -> dict:
    def vuln(vid: str, fixed: bool) -> dict:
        events = [{"introduced": "0"}] + ([{"fixed": "9.9"}] if fixed else [])
        return {
            "id": vid,
            "affected": [{"ranges": [{"type": "ECOSYSTEM", "events": events}]}],
        }

    return {
        "results": [
            {
                "source": {"path": str(target / "uv.lock"), "type": "lockfile"},
                "packages": [
                    {
                        "package": {
                            "name": "anyio",
                            "version": "4.0",
                            "ecosystem": "PyPI",
                        },
                        "vulnerabilities": [
                            vuln("GHSA-1", True),
                            vuln("GHSA-2", False),
                        ],
                    }
                ],
            }
        ]
    }


def test_osv_vulns_found_exit_1_is_ran_with_relative_paths(
    target: Path, tools: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    commit_file(target, "uv.lock", "version = 1\n")
    report = tools / "osv.json"
    report.write_text(json.dumps(_osv_report(target)))
    monkeypatch.setenv(
        "OSV_SCANNER_BIN",
        str(stub_bin(tools, "osv-scanner", f"cat '{report}'\nexit 1")),
    )
    d = doc(measure(target, "deep"))
    assert d["stamp"]["tools"]["osv-scanner"] == "ran"
    got = sorted(
        (f["path"], f["anchor"], f["severity"], f["dimension"])
        for f in by_rule(d, "deps.vuln")
    )
    assert got == [
        ("uv.lock", "anyio@4.0:GHSA-1", "high", "tests_deps"),
        ("uv.lock", "anyio@4.0:GHSA-2", "medium", "tests_deps"),
    ]


def test_osv_no_packages_exit_128_is_ran_with_zero(
    target: Path, tools: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv(
        "OSV_SCANNER_BIN", str(stub_bin(tools, "osv-scanner", "exit 128"))
    )
    d = doc(measure(target, "deep"))
    assert d["stamp"]["tools"]["osv-scanner"] == "ran"
    assert d["metrics"]["deps.vulns"] == 0


def test_pip_audit_runs_no_deps_per_requirements_file(
    target: Path, tools: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    commit_file(target, "requirements.txt", "jinja2==3.1.2\n")
    argv_log = tools / "pa.argv"
    report = {
        "dependencies": [
            {
                "name": "jinja2",
                "version": "3.1.2",
                "vulns": [{"id": "PYSEC-1", "fix_versions": ["3.1.3"], "aliases": []}],
            }
        ],
        "fixes": [],
    }
    (tools / "pa.json").write_text(json.dumps(report))
    body = f"echo \"$@\" > '{argv_log}'\ncat '{tools / 'pa.json'}'\nexit 1"
    monkeypatch.setenv("PIP_AUDIT_BIN", str(stub_bin(tools, "pip-audit", body)))
    d = doc(measure(target, "deep"))
    assert d["stamp"]["tools"]["pip-audit"] == "ran"
    assert argv_log.read_text().split() == [
        "-f",
        "json",
        "--no-deps",
        "--disable-pip",
        "-r",
        "requirements.txt",
    ]
    assert [
        (f["path"], f["anchor"], f["severity"]) for f in by_rule(d, "deps.vuln")
    ] == [("requirements.txt", "jinja2@3.1.2:PYSEC-1", "high")]


def test_pip_audit_without_requirements_is_skipped(
    target: Path, tools: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("PIP_AUDIT_BIN", str(stub_bin(tools, "pip-audit", "exit 0")))
    assert doc(measure(target, "deep"))["stamp"]["tools"]["pip-audit"] == "skipped"


# --- AC10: bounded runtime + trail ----------------------------------------------------------------


def test_tool_timeout_marks_only_that_input_unknown_and_run_log_holds_no_output(
    target: Path, tools: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv(
        "LIZARD_BIN", str(stub_bin(tools, "lizard", f"echo {FAKE_TOKEN}\nsleep 30"))
    )
    t0 = time.monotonic()
    work = measure(target, "quick", tool_timeout=1)
    assert time.monotonic() - t0 < 15
    status = doc(work)["stamp"]["tools"]
    assert status["lizard"] == "unknown"
    assert status["jscpd"] == "absent"
    log = (work / "run.log").read_text()
    assert FAKE_TOKEN not in log
    names = [line.split("\t")[0] for line in log.splitlines()]
    assert set(status) <= set(names)
    assert all(
        len(line.split("\t")) == 5 for line in log.splitlines()
    )  # name, argv, rc, secs, status


# --- AC12: the codemem seam -----------------------------------------------------------------------


EMPTY_TOOL_JSON = json.dumps(
    {
        "files": [],
        "symbols": [],
        "authors": [],
        "layers": {"core": [], "middle": [], "periphery": []},
        "truncated": False,
        "error": None,
    }
)


def test_every_codemem_call_uses_the_work_db_and_the_target_cwd(
    target: Path, tools: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls = tools / "codemem.calls"
    body = (
        f"echo \"$PWD|$*\" >> '{calls}'\n"
        'case "$*" in *refresh-commits*) echo "codemem refresh-commits: inserted 0 commits";; '
        f"*query*) echo '{EMPTY_TOOL_JSON}';; *) echo built;; esac"
    )
    monkeypatch.setenv("CODEMEM_BIN", str(stub_bin(tools, "codemem", body)))
    work = measure(target, "quick")
    lines = calls.read_text().splitlines()
    assert lines
    for line in lines:
        cwd, args = line.split("|", 1)
        assert Path(cwd).resolve() == target.resolve()
        assert args.split()[:2] == ["--db", str(work / "codemem.db")]
    status = doc(work)["stamp"]["tools"]
    # zero commit rows → the git-history inputs are unknown, never zero
    assert {
        status[t] for t in ("codemem.hot_spots", "codemem.co_changes", "codemem.owners")
    } == {"unknown"}


def test_absent_codemem_makes_every_codemem_input_unknown(
    target: Path, tools: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("CODEMEM_BIN", "/nonexistent")
    d = doc(measure(target, "quick"))
    assert {d["stamp"]["tools"][t] for t in CODEMEM_INPUTS} == {"unknown"}
    assert d["metrics"]["dead_code.candidates"] is None


def test_real_codemem_run_measures_and_never_touches_a_committed_index(
    target: Path, tools: Path
) -> None:
    fake = target / ".codemem" / "index.db"
    fake.parent.mkdir()
    fake.write_bytes(b"PLANTED - not a database")
    # -f: a global excludes file may ignore .codemem/ (M15.8 adds it); the plant must commit.
    git(target, "add", "-f", ".codemem/index.db")
    git(target, "commit", "-q", "-m", "planted index")
    before = (fake.read_bytes(), fake.stat().st_mtime_ns)
    work = measure(target, "quick")
    assert (fake.read_bytes(), fake.stat().st_mtime_ns) == before
    d = doc(work)
    assert {d["stamp"]["tools"][t] for t in CODEMEM_INPUTS} == {"ran"}
    m = d["metrics"]
    assert isinstance(m["layers.core"], int) and isinstance(
        m["dead_code.candidates"], int
    )
    assert m["owners.authors:src/"] == 1
    assert m["owners.top_pct:src/"] == 100.0
    assert any(k.startswith("hot_spot:") for k in m)
    assert "fixture@example.invalid" not in (work / "measure.json").read_text()
    assert CODEMEM.exists()


# --- §6.8 remediation (sub-step 2.8) ----------------------------------------------------------------


def test_a_partial_dependency_count_is_none_not_a_number(
    target: Path, tools: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """osv-scanner unknown + pip-audit ran: deps.vulns would be pip-audit's count alone."""
    commit_file(target, "requirements.txt", "jinja2==3.1.2\n")
    monkeypatch.setenv("OSV_SCANNER_BIN", str(stub_bin(tools, "osv-scanner", "exit 3")))
    (tools / "pa.json").write_text(json.dumps({"dependencies": [], "fixes": []}))
    monkeypatch.setenv(
        "PIP_AUDIT_BIN", str(stub_bin(tools, "pip-audit", f"cat '{tools / 'pa.json'}'"))
    )
    d = doc(measure(target, "deep"))
    assert (d["stamp"]["tools"]["osv-scanner"], d["stamp"]["tools"]["pip-audit"]) == (
        "unknown",
        "ran",
    )
    assert d["metrics"]["deps.vulns"] is None


def test_an_unreportable_path_is_dropped_and_counted(
    target: Path, tools: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A hostile file name the Finding model refuses must not crash measure."""
    commit_file(target, "src/100%.py", "def f():\n    return 1\n")
    lizard_stub(
        tools,
        monkeypatch,
        lizard_row("f", 40, 1, 2, "src/100%.py") + lizard_row("f1", 20, 1, 2),
    )
    d = doc(measure(target, "quick"))
    assert [f["path"] for f in by_rule(d, "maint.complexity")] == ["src/calc.py"]
    assert d["metrics"]["findings.unreportable"] == 1


def test_last_touch_days_per_top_level_dir(target: Path, tools: Path) -> None:
    assert doc(measure(target, "quick"))["metrics"]["last_touch_days:src"] == 0


def test_tool_config_files_in_the_target_are_recorded(
    target: Path, tools: Path
) -> None:
    """A repo can weaken a scanner with its own config; the run says so (no cap)."""
    commit_file(target, ".gitleaks.toml", "[allowlist]\n")
    commit_file(target, "sub/osv-scanner.toml", "\n")
    work = measure(target, "quick")
    assert doc(work)["metrics"]["tool_config.overrides"] == 2
    log = (work / "run.log").read_text()
    assert ".gitleaks.toml" in log and "sub/osv-scanner.toml" in log


def test_an_unexpected_tool_major_version_is_unknown_and_not_parsed(
    target: Path, tools: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    report = tools / "lizard.csv"
    report.write_text(lizard_row("f1", 20, 1, 2))
    monkeypatch.setenv(
        "LIZARD_BIN", str(stub_bin(tools, "lizard", f"cat '{report}'", version="2.0.0"))
    )
    work = measure(target, "quick")
    d = doc(work)
    assert d["stamp"]["tools"]["lizard"] == "unknown"
    assert by_rule(d, "maint.complexity") == []
    assert any(
        line.startswith("lizard.version\t") and "2.0.0" in line
        for line in (work / "run.log").read_text().splitlines()
    )


def test_tool_versions_are_recorded_in_run_log(
    target: Path, tools: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    lizard_stub(tools, monkeypatch, lizard_row("f1", 20, 1, 2))
    lines = (measure(target, "quick") / "run.log").read_text().splitlines()
    assert any(
        line.startswith("lizard.version\t") and "1.24.0" in line for line in lines
    )


def test_an_unparseable_report_records_why_in_run_log(
    target: Path, tools: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    lizard_stub(tools, monkeypatch, f"{FAKE_TOKEN},not-a-row\n")
    work = measure(target, "quick")
    assert doc(work)["stamp"]["tools"]["lizard"] == "unknown"
    log = (work / "run.log").read_text()
    lizard = [line for line in log.splitlines() if line.startswith("lizard\t")]
    assert lizard and lizard[0].split("\t")[4] == "unknown: parse ValueError"
    assert FAKE_TOKEN not in log


def test_a_tool_that_cannot_be_spawned_records_why_in_run_log(
    target: Path, tools: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    lizard_stub(tools, monkeypatch, lizard_row("f1", 20, 1, 2))
    real_spawn = measure_mod.spawn

    def spawn(argv: list[str], *args: object, **kwargs: object) -> object:
        if Path(argv[0]).name == "lizard" and "--version" not in argv:
            raise PermissionError(13, "denied")
        return real_spawn(argv, *args, **kwargs)

    monkeypatch.setattr(measure_mod, "spawn", spawn)
    work = measure(target, "quick")
    assert doc(work)["stamp"]["tools"]["lizard"] == "unknown"
    lines = (work / "run.log").read_text().splitlines()
    spawned = [line.split("\t") for line in lines if line.startswith("spawn\t")]
    assert spawned and spawned[0][4] == "spawn failed: PermissionError"
    assert all(len(line.split("\t")) == 5 for line in lines)


def test_gitleaks_paths_are_normalised(
    target: Path, tools: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    leak = {
        "File": "./src/config.py",
        "StartLine": 1,
        "RuleID": "github-pat",
        "Secret": "REDACTED",
    }
    monkeypatch.setenv("GITLEAKS_BIN", str(_gitleaks_stub(tools, [leak])))
    d = doc(measure(target, "quick"))
    assert [(f["path"], f["anchor"]) for f in by_rule(d, "security.secret")] == [
        ("src/config.py", "github-pat")
    ]


# --- M2 2.9: staging dir, parallel tools, remaining correctness -------------------------------------


def _recording_stub(tools: Path, name: str, extra: str = "exit 0") -> Path:
    """A stub that records its argv and the files it can see under its cwd."""
    body = f"echo \"$@\" > '{tools / (name + '.argv')}'\nfind . -type f | sort > '{tools / (name + '.seen')}'\n{extra}"
    return stub_bin(tools, name, body)


def test_scanners_see_tracked_files_only_and_no_target_config(
    target: Path, tools: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    commit_file(target, ".gitleaks.toml", "[allowlist]\n")
    (target / "untracked.env").write_text(f"TOKEN={FAKE_TOKEN}\n")
    report = tools / "gl.json"
    report.write_text("[]")
    extra = f'while [ $# -gt 0 ]; do [ "$1" = -r ] && out=$2; shift; done\ncp \'{report}\' "$out"'
    monkeypatch.setenv("GITLEAKS_BIN", str(_recording_stub(tools, "gitleaks", extra)))
    measure(target, "quick")
    seen = (tools / "gitleaks.seen").read_text().split()
    assert "./src/calc.py" in seen
    assert "./untracked.env" not in seen and "./.gitleaks.toml" not in seen


def test_a_dash_named_tracked_file_is_never_a_tool_option(
    target: Path, tools: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    commit_file(target, "-x*", "x = 1\n")
    monkeypatch.setenv("LIZARD_BIN", str(_recording_stub(tools, "lizard", "exit 0")))
    measure(target, "quick")
    assert (tools / "lizard.argv").read_text().split() == ["--csv", "."]
    assert "./-x*" in (tools / "lizard.seen").read_text().split()


def test_tools_run_concurrently(
    target: Path, tools: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    for name in ("lizard", "jscpd", "gitleaks"):
        monkeypatch.setenv(
            f"{name.upper()}_BIN", str(stub_bin(tools, name, "sleep 1\nexit 3"))
        )
    t0 = time.monotonic()
    measure(target, "quick")
    assert (
        time.monotonic() - t0 < 2.8
    )  # three 1 s tools back to back would take 3 s or more


def test_a_malformed_owners_answer_is_unknown_not_a_crash(
    target: Path, tools: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    body = (
        'case "$*" in *refresh-commits*) echo "codemem refresh-commits: inserted 5 commits";; '
        '*owners*) echo \'{"authors": [{"email": "x"}], "error": null}\';; '
        f"*query*) echo '{EMPTY_TOOL_JSON}';; *) echo built;; esac"
    )
    monkeypatch.setenv("CODEMEM_BIN", str(stub_bin(tools, "codemem", body)))
    assert (
        doc(measure(target, "quick"))["stamp"]["tools"]["codemem.owners"] == "unknown"
    )


def test_last_touch_days_is_measured_against_the_head_commit(
    target: Path, tools: Path
) -> None:
    """Deterministic: the same commit gives the same value whatever today's date is."""
    env = {
        **os.environ,
        "GIT_AUTHOR_NAME": "F",
        "GIT_AUTHOR_EMAIL": "f@example.invalid",
        "GIT_COMMITTER_NAME": "F",
        "GIT_COMMITTER_EMAIL": "f@example.invalid",
    }
    for rel, when in (
        ("old/a.py", "2020-01-01T00:00:00Z"),
        ("src/new.py", "2020-01-11T00:00:00Z"),
    ):
        (target / rel).parent.mkdir(exist_ok=True)
        (target / rel).write_text("x = 1\n")
        dated = env | {"GIT_AUTHOR_DATE": when, "GIT_COMMITTER_DATE": when}
        subprocess.run(["git", "-C", str(target), "add", rel], check=True, env=dated)
        subprocess.run(
            ["git", "-C", str(target), "commit", "-q", "-m", rel], check=True, env=dated
        )
    m = doc(measure(target, "quick"))["metrics"]
    assert (m["last_touch_days:old"], m["last_touch_days:src"]) == (10, 0)


def test_inline_suppressions_are_counted(target: Path, tools: Path) -> None:
    commit_file(
        target,
        "src/s.py",
        "x = 1  # nosemgrep\ny = 2  # gitleaks:allow\n# lizard forgives\n",
    )
    m = doc(measure(target, "quick"))["metrics"]
    assert (
        m["suppressions.semgrep"],
        m["suppressions.gitleaks"],
        m["suppressions.lizard"],
    ) == (1, 1, 1)
    assert m["suppressions.jscpd"] == 0


def test_the_staging_dir_is_outside_any_git_work_tree(
    target: Path, tools: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Live 2.9 regression: staged under the self-ignoring reports root, every scanner that honours
    .gitignore (semgrep, osv-scanner, jscpd) saw nothing and still reported `ran`."""
    probe = tools / "inside"
    body = f"git rev-parse --is-inside-work-tree > '{probe}' 2>/dev/null || echo outside > '{probe}'"
    monkeypatch.setenv("LIZARD_BIN", str(stub_bin(tools, "lizard", body)))
    work = measure(target, "quick")
    assert probe.read_text().strip() == "outside"
    assert not (work / "stage").exists()


def test_measure_refuses_a_target_whose_git_config_runs_commands(
    target: Path, tools: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # core.fsmonitor is now accepted (overridden at command scope, p1 M3.2): use a key still refused.
    marker = tmp_path / "filter-ran"
    git(target, "config", "filter.x.clean", f"touch '{marker}'; false")
    (target / ".gitattributes").write_text(
        "* filter=x\n", encoding="utf-8"
    )  # so it could fire
    assert cli.main(["measure", "--repo", str(target), "--tier", "quick"]) == 2
    assert "filter.*.clean" in capsys.readouterr().err
    assert not marker.exists()


def test_a_symlinked_parent_dir_never_leads_outside_the_repo(
    target: Path, tools: Path, tmp_path: Path
) -> None:
    """Index says p/x.py; the working tree swapped p for a symlink out of the repo."""
    commit_file(target, "p/x.py", "x = 1\n")
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "x.py").write_text(f'TOKEN = "{FAKE_TOKEN}"\n')
    import shutil

    shutil.rmtree(target / "p")
    os.symlink(outside, target / "p")
    d = doc(measure(target, "quick"))
    assert [f["path"] for f in by_rule(d, "security.secret")] == ["src/config.py"]
    assert d["metrics"]["files.escaping"] == 1


# --- M2 2.10: staging fidelity -----------------------------------------------------------------------


def test_staging_hard_links_on_the_targets_filesystem(
    target: Path, tools: Path, cache: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    seen = tools / "seen"
    body = f"{{ pwd; stat -c %h src/calc.py; }} > '{seen}'"
    monkeypatch.setenv("LIZARD_BIN", str(stub_bin(tools, "lizard", body)))
    work = measure(target, "quick")
    where, links = seen.read_text().split()
    assert Path(where).parent == cache / "aa-ma" and int(links) >= 2
    stage = [
        line
        for line in (work / "run.log").read_text().splitlines()
        if line.startswith("stage\t")
    ]
    assert stage and stage[0].endswith("linked=3 copied=0 skipped=0")


def test_a_stage_root_inside_a_git_work_tree_is_not_used(
    target: Path, tools: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Scanners honouring the enclosing tree's .gitignore would see nothing."""
    monkeypatch.setenv("XDG_CACHE_HOME", str(target / "cache"))
    seen = tools / "seen"
    monkeypatch.setenv("LIZARD_BIN", str(stub_bin(tools, "lizard", f"pwd > '{seen}'")))
    measure(target, "quick")
    assert not seen.read_text().strip().startswith(str(target))


def test_a_file_that_vanishes_after_listing_is_skipped_and_counted(
    target: Path, tools: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from aa_ma.analysis import measure as measure_mod

    listed = measure_mod._tracked_regular_files

    def listing_then_delete(repo: Path):
        out = listed(repo)
        (target / "src" / "config.py").unlink()
        return out

    monkeypatch.setattr(measure_mod, "_tracked_regular_files", listing_then_delete)
    assert doc(measure(target, "quick"))["metrics"]["files.unstaged"] == 1


def test_gitignore_files_are_not_staged(
    target: Path, tools: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A tracked .gitignore would hide force-added tracked files from .gitignore-honouring scanners."""
    commit_file(target, ".gitignore", "*.py\n")
    monkeypatch.setenv("LIZARD_BIN", str(_recording_stub(tools, "lizard")))
    measure(target, "quick")
    seen = (tools / "lizard.seen").read_text().split()
    assert "./.gitignore" not in seen and "./src/calc.py" in seen


def test_a_jscpd_key_in_package_json_is_recorded_and_not_obeyed(
    target: Path, tools: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    commit_file(
        target, "package.json", json.dumps({"name": "x", "jscpd": {"ignore": ["**"]}})
    )
    staged = tools / "package.staged.json"
    body = f"cp package.json '{staged}'"
    monkeypatch.setenv("JSCPD_BIN", str(stub_bin(tools, "jscpd", body)))
    work = measure(target, "quick")
    assert json.loads(staged.read_text()) == {"name": "x"}
    assert doc(work)["metrics"]["tool_config.overrides"] == 1
    assert "package.json" in (work / "run.log").read_text()


def test_only_real_comment_suppressions_in_code_are_counted(
    target: Path, tools: Path
) -> None:
    commit_file(target, "NOTES.md", "Use # nosemgrep to silence semgrep.\n")
    commit_file(target, "src/m.py", 'MARK = "nosemgrep"\nx = 1  # nosemgrep\n')
    assert doc(measure(target, "quick"))["metrics"]["suppressions.semgrep"] == 1


def test_stale_stages_from_killed_runs_are_removed(
    target: Path, tools: Path, cache: Path
) -> None:
    (cache / "aa-ma").mkdir(parents=True, mode=0o700)
    stale = cache / "aa-ma" / "stage-stale"
    stale.mkdir()
    (stale / "held-inode").write_text("x")
    old = time.time() - 3 * 86400
    os.utime(stale, (old, old))
    measure(target, "quick")
    assert not stale.exists()


# --- M2 2.11: §6.8 round 4 ----------------------------------------------------------------------


@pytest.mark.parametrize("copy", [False, True], ids=["link", "copy"])
def test_a_parent_swapped_after_listing_is_never_read(
    copy: bool,
    target: Path,
    tools: Path,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """O_NOFOLLOW guards the last component only: a parent swapped for a symlink between the
    listing and the read led staging, the regex pass and anchors outside the repo (§6.8 r4)."""
    import shutil

    from aa_ma.analysis import measure as measure_mod

    commit_file(target, "p/x.py", "x = 1\n")
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "x.py").write_text(f'TOKEN = "{FAKE_TOKEN}"\n')
    listed = measure_mod._tracked_regular_files

    def listing_then_swap(repo: Path):
        out = listed(repo)
        shutil.rmtree(target / "p")
        os.symlink(outside, target / "p")
        return out

    monkeypatch.setattr(measure_mod, "_tracked_regular_files", listing_then_swap)
    if copy:
        monkeypatch.setattr(
            measure_mod.os, "link", lambda *a, **k: (_ for _ in ()).throw(OSError())
        )
    seen = tools / "seen"
    body = f"cat p/x.py > '{seen}' 2>/dev/null; exit 0"
    monkeypatch.setenv("LIZARD_BIN", str(stub_bin(tools, "lizard", body)))
    d = doc(measure(target, "quick"))
    assert [f["path"] for f in by_rule(d, "security.secret")] == ["src/config.py"]
    assert d["metrics"]["files.unstaged"] == 1
    assert FAKE_TOKEN not in seen.read_text()


def test_a_tracked_symlink_inside_the_repo_is_not_escaping(
    target: Path, tools: Path
) -> None:
    os.symlink("README.md", target / "link")
    git(target, "add", "link")
    git(target, "commit", "-qm", "link")
    assert doc(measure(target, "quick"))["metrics"]["files.escaping"] == 0


def test_a_shared_stage_root_is_not_used(
    target: Path, tools: Path, cache: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = cache / "aa-ma"
    root.mkdir(parents=True)
    root.chmod(0o777)
    seen = tools / "seen"
    monkeypatch.setenv("LIZARD_BIN", str(stub_bin(tools, "lizard", f"pwd > '{seen}'")))
    measure(target, "quick")
    assert not seen.read_text().startswith(str(root))


def test_a_deeply_nested_package_json_does_not_crash_measure(
    target: Path, tools: Path
) -> None:
    commit_file(target, "package.json", "[" * 100_000 + "]" * 100_000)
    assert doc(measure(target, "quick"))["metrics"]["files.unstaged"] == 0


def test_a_fresh_stage_is_not_removed_as_stale(
    target: Path, tools: Path, cache: Path
) -> None:
    (cache / "aa-ma").mkdir(parents=True, mode=0o700)
    fresh = cache / "aa-ma" / "stage-fresh"
    fresh.mkdir()
    old = cache / "aa-ma" / "stage-old"  # proves the cleanup ran over this root
    old.mkdir()
    os.utime(old, (1, 1))
    measure(target, "quick")
    assert fresh.exists() and not old.exists()


def test_reads_stop_at_the_scan_cap_even_if_a_file_grew(
    target: Path, tools: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The size check used the listed size, then read the whole file (§6.8 r5)."""
    from aa_ma.analysis import measure as measure_mod

    monkeypatch.setattr(measure_mod, "SECRET_SCAN_MAX_BYTES", 1000)
    commit_file(target, "src/grow.py", "x = 1\n")
    listed = measure_mod._tracked_regular_files

    def listing_then_grow(repo: Path):
        out = listed(repo)
        with (target / "src" / "grow.py").open("a", encoding="utf-8") as fh:
            fh.write("#" * 2000 + f'\nTOKEN = "{FAKE_TOKEN}"\n')
        return out

    monkeypatch.setattr(measure_mod, "_tracked_regular_files", listing_then_grow)
    d = doc(measure(target, "quick"))
    assert "src/grow.py" not in [f["path"] for f in by_rule(d, "security.secret")]


# --- pre-PR review (Stage C) ----------------------------------------------------------------------


def test_churn_counts_a_non_ascii_top_level_dir(target: Path, tools: Path) -> None:
    """git log --numstat C-quoted `déj/x.py`, so the dir's churn read 0."""
    commit_file(target, "déj/x.py", "a = 1\nb = 2\n")
    assert doc(measure(target, "quick"))["metrics"]["churn.90d:déj"] == 2


def test_last_touch_treats_a_dir_name_as_a_literal_path(
    target: Path, tools: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A dir named `*` was a glob pathspec matching every later commit."""
    monkeypatch.setenv("GIT_COMMITTER_DATE", "2020-01-01T00:00:00Z")
    monkeypatch.setenv("GIT_AUTHOR_DATE", "2020-01-01T00:00:00Z")
    commit_file(target, "*/old.py", "x = 1\n")
    monkeypatch.delenv("GIT_COMMITTER_DATE")
    monkeypatch.delenv("GIT_AUTHOR_DATE")
    commit_file(target, "src/new.py", "y = 1\n")
    assert doc(measure(target, "quick"))["metrics"]["last_touch_days:*"] > 0


def test_secret_count_is_unknown_when_gitleaks_did_not_run(
    target: Path, tools: Path
) -> None:
    """Regex hits alone are a floor, not the count (the partial-metric rule)."""
    assert doc(measure(target, "quick"))["metrics"]["secrets.findings"] is None
