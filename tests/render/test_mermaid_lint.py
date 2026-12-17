from pathlib import Path

import pytest

from aa_ma.render.mermaid_lint import lint_plan

REPO = Path(__file__).resolve().parents[2]
FIX = Path(__file__).parent / "fixtures"


def codes(name: str) -> set[str]:
    return {f.code for f in lint_plan(FIX / name, REPO).findings}


def test_ok_plan_has_no_findings() -> None:
    rep = lint_plan(FIX / "plan_ok.md", REPO)
    assert rep.findings == () and rep.render_status == "UNKNOWN"


@pytest.mark.parametrize(
    "name,code",
    [
        ("plan_no_section.md", "NO_SECTION"),
        ("plan_no_component.md", "NO_COMPONENT_VIEW"),
        ("plan_empty_fence.md", "EMPTY_FENCE"),
        ("plan_unknown_type.md", "UNKNOWN_TYPE"),
        ("plan_stale_path.md", "STALE_PATH"),
        ("plan_two_labels.md", "STALE_PATH"),
        ("plan_waiver_invalid.md", "WAIVER_INVALID"),
        ("plan_waiver_not_allowed.md", "WAIVER_NOT_ALLOWED"),
        ("plan_flow_required.md", "NO_FLOW_VIEW"),
        ("plan_two_fences.md", "UNKNOWN_TYPE"),
        ("plan_bad_audit.md", "AUDIT_PROFILE_INVALID"),
        ("plan_unterminated.md", "UNTERMINATED_FENCE"),
        (
            "plan_milestone_m_form.md",
            "WAIVER_NOT_ALLOWED",
        ),  # `### M1:` is a MILESTONE_RE form
    ],
)
def test_finding_codes(name: str, code: str) -> None:
    assert code in codes(name)


@pytest.mark.parametrize(
    "name",
    [
        "plan_waived_docs_only.md",
        "plan_fenced_example.md",
        "plan_data_state.md",
        "plan_section_last.md",
        "plan_heading_nodot.md",
        "plan_quoted_section.md",  # a fenced example quoting §13 must not be taken for §13
        "plan_init_directive.md",  # %%{init}%% before the type word
        "plan_yaml_frontmatter.md",  # --- title --- before the type word
        "plan_shape_new.md",  # [("x (new)")] and [["x (new)"]] shapes keep the exemption
        "plan_parallelogram.md",  # [/path/] shape must resolve under repo_root, not /
    ],
)
def test_clean_variants(name: str) -> None:
    assert codes(name) == set()


def test_unterminated_fence_is_unknown_not_clean() -> None:
    # L-012: a fence that swallows the rest of the file must not lint as clean.
    rep = lint_plan(FIX / "plan_unterminated.md", REPO)
    assert rep.render_status == "UNKNOWN" and "UNTERMINATED_FENCE" in {
        f.code for f in rep.findings
    }


def test_stale_path_reports_line_number() -> None:
    f = next(
        x
        for x in lint_plan(FIX / "plan_stale_path.md", REPO).findings
        if x.code == "STALE_PATH"
    )
    assert f.line > 0 and "src/aa_ma/nope.py" in f.message


def test_plan_h3_milestones_are_read_without_tasks() -> None:
    # Angle 6 runs before tasks.md exists; ### Milestone in plan.md must be enough.
    assert "NO_FLOW_VIEW" in codes("plan_flow_required.md")


def test_tasks_override_supplies_critical_path(tmp_path: Path) -> None:
    plan = tmp_path / "foo.md"
    plan.write_text(
        (FIX / "plan_flow_required.md").read_text().split("### Milestone 1")[0]
    )
    tasks = tmp_path / "t.md"
    tasks.write_text(
        "## Milestone 1: X\n- Audit-Profile: code-only\n- **Critical-Path:** data-xform\n"
    )
    assert "NO_FLOW_VIEW" in {
        f.code for f in lint_plan(plan, REPO, tasks_path=tasks).findings
    }


# --- mmdc seam (2.5): UNKNOWN unless a real parse signature; never PASS without SVG (L-012) ---
import stat

from aa_ma.render.mermaid_lint import render_check

SRC = ["flowchart LR\n  A --> B\n"]


def _fake(tmp_path: Path, body: str) -> str:
    p = tmp_path / "mmdc"
    p.write_text("#!/bin/sh\n" + body)
    p.chmod(p.stat().st_mode | stat.S_IEXEC)
    return str(p)


@pytest.mark.parametrize("binary", ["/nonexistent/mmdc", "true"])
def test_degraded_binaries_are_unknown(monkeypatch, binary):
    monkeypatch.setenv("MMDC_BIN", binary)
    assert render_check(SRC) == "UNKNOWN"


def test_exit_1_without_parse_signature_is_unknown(monkeypatch, tmp_path):
    # Real case measured on BATS: valid diagram, rc 1, "Could not find chrome-headless-shell".
    monkeypatch.setenv(
        "MMDC_BIN",
        _fake(tmp_path, 'echo "Could not find chrome-headless-shell" >&2\nexit 1\n'),
    )
    assert render_check(SRC) == "UNKNOWN"


def test_parse_error_signature_is_fail(monkeypatch, tmp_path):
    monkeypatch.setenv(
        "MMDC_BIN", _fake(tmp_path, 'echo "Parse error on line 2:" >&2\nexit 1\n')
    )
    assert render_check(SRC) == "FAIL"


def test_svg_output_is_pass(monkeypatch, tmp_path):
    monkeypatch.setenv(
        "MMDC_BIN", _fake(tmp_path, 'printf "<svg/>" > "$4"\nexit 0\n')
    )  # $4 = -o path
    assert render_check(SRC) == "PASS"


def test_rc0_empty_output_is_unknown(monkeypatch, tmp_path):
    monkeypatch.setenv("MMDC_BIN", _fake(tmp_path, ': > "$4"\nexit 0\n'))
    assert render_check(SRC) == "UNKNOWN"


def test_timeout_is_unknown(monkeypatch, tmp_path):
    monkeypatch.setenv("MMDC_BIN", _fake(tmp_path, "sleep 2\n"))
    assert render_check(SRC, timeout_s=0.2) == "UNKNOWN"


def test_no_sources_is_unknown(monkeypatch, tmp_path):
    monkeypatch.setenv("MMDC_BIN", _fake(tmp_path, 'printf "<svg/>" > "$4"\n'))
    assert render_check([]) == "UNKNOWN"
