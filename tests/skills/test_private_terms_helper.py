"""The G1 private-terms scanner (adopt-local-skills M0).

Two layers. The public regexes (home paths, e-mail addresses, and, on request, the
maintainer's nickname used as an addressee) run everywhere. The private layer reads a
plaintext list that lives outside git (``AA_MA_PRIVATE_TERMS``). When that list is
absent the private layer skips and says so on stderr, so CI never reads silence as
clean. The terms planted below are fictitious: no real private term may appear in this
public repo.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from ._private_terms import main, scan


@pytest.fixture
def terms_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    path = tmp_path / "terms.txt"
    path.write_text("acmecorp\nproject-zephyr\n", encoding="utf-8")
    monkeypatch.setenv("AA_MA_PRIVATE_TERMS", str(path))
    return path


def _write(tmp_path: Path, name: str, text: str) -> Path:
    path = tmp_path / "skill" / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def test_public_layer_flags_home_paths_and_emails(tmp_path, terms_file) -> None:
    _write(tmp_path, "SKILL.md", "Run /home/alice/bin/x and mail bob@example.org\n")
    kinds = {hit.kind for hit in scan([tmp_path / "skill"])}
    assert kinds == {"home-path", "email"}


def test_private_layer_matches_case_insensitive_substrings(
    tmp_path, terms_file
) -> None:
    _write(tmp_path, "notes.md", "Built for AcmeCorp's PROJECT-ZEPHYR-2 rollout.\n")
    hits = scan([tmp_path / "skill"])
    assert sorted(hit.term for hit in hits) == ["acmecorp", "project-zephyr"]
    assert all(hit.kind == "private" and hit.line == 1 for hit in hits)


def test_absent_terms_file_skips_private_layer_loudly(
    tmp_path, monkeypatch, capsys
) -> None:
    monkeypatch.setenv("AA_MA_PRIVATE_TERMS", str(tmp_path / "missing.txt"))
    _write(tmp_path, "SKILL.md", "acmecorp is not checked without the list\n")
    assert scan([tmp_path / "skill"]) == []
    err = capsys.readouterr().err
    assert "private-terms:" in err and "private layer skipped" in err


def test_clean_text_has_no_hits(tmp_path, terms_file) -> None:
    _write(tmp_path, "SKILL.md", "Use when the user asks for careful execution.\n")
    assert scan([tmp_path / "skill"]) == []


def test_nickname_is_flagged_only_when_requested(tmp_path, terms_file) -> None:
    _write(tmp_path, "SKILL.md", "Ste's house rules; ask Ste first.\n")
    assert scan([tmp_path / "skill"]) == []
    hits = scan([tmp_path / "skill"], nickname=True)
    assert [hit.kind for hit in hits] == ["nickname", "nickname"]


# --- PR #112 review findings (adopt-local-skills M1) ---------------------------


def test_cli_summary_names_the_private_layer_state(
    tmp_path, monkeypatch, capsys
) -> None:
    f = _write(tmp_path, "SKILL.md", "clean text\n")
    monkeypatch.setenv("AA_MA_PRIVATE_TERMS", str(tmp_path / "missing.txt"))
    assert main([str(f)]) == 0
    assert capsys.readouterr().out.splitlines()[-1] == "hits=0 private=skipped"
    terms = tmp_path / "terms.txt"
    terms.write_text("acmecorp\n", encoding="utf-8")
    monkeypatch.setenv("AA_MA_PRIVATE_TERMS", str(terms))
    assert main([str(f)]) == 0
    assert capsys.readouterr().out.splitlines()[-1] == "hits=0 private=active"


@pytest.mark.parametrize(
    "line",
    [
        "cd /home/alice",
        "see /home/Bob/notes",
        "open /Users/carol/x",
        "copy /mnt/c/Users/dave/x",
    ],
)
def test_home_path_forms_are_flagged(tmp_path, terms_file, line) -> None:
    _write(tmp_path, "SKILL.md", line + "\n")
    assert [h.kind for h in scan([tmp_path / "skill"])] == ["home-path"]


def test_placeholder_home_path_is_not_flagged(tmp_path, terms_file) -> None:
    _write(tmp_path, "SKILL.md", "files live in /home/<user>/.claude\n")
    assert scan([tmp_path / "skill"]) == []


def test_cli_prints_private_hits_redacted(tmp_path, terms_file, capsys) -> None:
    f = _write(tmp_path, "SKILL.md", "built for acmecorp\n")
    assert main([str(f)]) == 1
    out = capsys.readouterr().out
    assert "<private>" in out and "acmecorp" not in out.lower()


def test_hit_repr_hides_a_private_term(tmp_path, terms_file) -> None:
    _write(tmp_path, "SKILL.md", "built for acmecorp\n")
    (hit,) = scan([tmp_path / "skill"])
    assert "acmecorp" not in repr(hit).lower()


def test_indented_comment_in_terms_file_is_not_a_term(tmp_path, monkeypatch) -> None:
    terms = tmp_path / "terms.txt"
    terms.write_text("  # acme note\nacmecorp\n", encoding="utf-8")
    monkeypatch.setenv("AA_MA_PRIVATE_TERMS", str(terms))
    _write(tmp_path, "SKILL.md", "x # acme note y\n")
    assert scan([tmp_path / "skill"]) == []


def test_bom_prefixed_terms_file_matches_first_term(tmp_path, monkeypatch) -> None:
    # A byte-order mark (U+FEFF) is not whitespace to str.strip(); left on, it hides the
    # term it is glued to while the summary still reports private=active (fail-open).
    # Covers a leading mark (file start) and a trailing one (e.g. concatenated lists).
    terms = tmp_path / "terms.txt"
    # Written as escapes: a literal U+FEFF is invisible and an editor can drop it unnoticed.
    terms.write_text("\ufeffacmecorp\nproject-zephyr\ufeff\n", encoding="utf-8")
    monkeypatch.setenv("AA_MA_PRIVATE_TERMS", str(terms))
    _write(tmp_path, "SKILL.md", "Built for AcmeCorp's project-zephyr rollout.\n")
    hits = scan([tmp_path / "skill"])
    assert sorted(hit.term for hit in hits) == ["acmecorp", "project-zephyr"]


def test_missing_scan_path_is_a_usage_error(tmp_path, terms_file, capsys) -> None:
    assert main([str(tmp_path / "typo")]) == 2
    assert "typo" in capsys.readouterr().err


def test_unreadable_terms_file_fails_closed(tmp_path, monkeypatch, capsys) -> None:
    terms = tmp_path / "terms.txt"
    terms.write_bytes(b"\xff\xfeacme\n")
    monkeypatch.setenv("AA_MA_PRIVATE_TERMS", str(terms))
    f = _write(tmp_path, "SKILL.md", "clean\n")
    assert main([str(f)]) == 2
    assert "private-terms:" in capsys.readouterr().err


def test_cache_and_dot_dirs_are_not_scanned(tmp_path, terms_file) -> None:
    _write(tmp_path, "__pycache__/x.md", "acmecorp\n")
    _write(tmp_path, ".git/y.md", "acmecorp\n")
    _write(tmp_path, "SKILL.md", "clean\n")
    assert scan([tmp_path / "skill"]) == []


# --- M1 §6.8 review findings ----------------------------------------------------


def test_other_dot_dirs_are_still_scanned(tmp_path, terms_file) -> None:
    # A skill's own `.extra/` dir ships through install.sh; only VCS and cache dirs skip.
    _write(tmp_path, ".extra/notes.md", "acmecorp\n")
    assert [h.kind for h in scan([tmp_path / "skill"])] == ["private"]


def test_hit_equality_ignores_the_term(tmp_path, terms_file) -> None:
    # pytest's dataclass diff prints compared fields raw; the term must not be one.
    _write(tmp_path, "SKILL.md", "built for acmecorp\n")
    (hit,) = scan([tmp_path / "skill"])
    assert hit == type(hit)(hit.path, hit.line, hit.kind, "other")
