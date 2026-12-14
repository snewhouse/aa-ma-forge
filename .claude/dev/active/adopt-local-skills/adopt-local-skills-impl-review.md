# Post-Impl Review: adopt-local-skills

## Milestone 1: rigor + double-check
Generated: 2026-12-14 | Audit-Profile: full | Window: c0ce5f49..c7180db4 | Budget: normal

### Summary
| Agent | CRITICAL | WARNING | INFO | Verdict |
|---|:-:|:-:|:-:|---|
| code-reviewer | 0 | 6 | 1 | PASS_WITH_WARNINGS |
| security-auditor | 0 | 1 | 3 | PASS_WITH_WARNINGS |
| tdd-sequence-auditor | 0 | 0 | 2 | PASS |
| context7-evidence-auditor | 0 | 0 | 0 | PASS |
| future-proofing-auditor | 0 | 1 | 5 | PASS_WITH_WARNINGS |
| **TOTAL** | **0** | **8** | **11** | **PASS_WITH_WARNINGS** |

Unpredicted files handed to code-reviewer: none.

### code-reviewer
- [WARNING] dead code: `term: field(repr=False)` was overridden by a custom `__repr__` — tests/skills/_private_terms.py:55. **Fixed** in f07803e1: no custom `__repr__`; `term` is `field(repr=False, compare=False)`.
- [WARNING] DRY: the `<private>` masking rule lived in `__repr__` and in `main` — :58, :141. **Fixed**: one `Hit.shown` property.
- [WARNING] DRY: `private=active|skipped` was re-derived from the file after the scan — :145. **Fixed**: `main` loads the terms once and reports the state it scanned with.
- [WARNING] comment claimed VCS dirs were in `_SKIP_DIRS` — :34. **Fixed**: one `_SKIP_DIRS` set.
- [WARNING] every dot-dir in a skill was skipped, so a future `.something/` dir would ship unscanned — :89-91. **Fixed** test-first (ce9dbf94 RED, f07803e1): only `.git`, `__pycache__`, `.pytest_cache`, `.ruff_cache` skip.
- [WARNING] the "5 concurrent agents" cap appears in rigor:24 and double-check:35 with no shared source. **Accepted**: both carry the user's own rule verbatim (G1 allows no meaning change); a shared source would add indirection for one number.
- [INFO] the CLI summary gained `private=`; no consumer in the repo.

### security-auditor
- `--nickname` scan of both promoted skills: `hits=0 private=active`.
- [WARNING] CHANGELOG.md:57 matches a private term; pre-existing (dc2a19dc, before the base) and already in public history. **Raised with the user** at §7.3.
- [INFO] nickname appears in tracked AA-MA files; allowed by G1 (scoped to promoted skill dirs; the name is public via git authorship).
- [INFO] pytest's dataclass diff could print `term`. **Fixed** with `compare=False` (test pinned).
- [INFO] SECURITY.md contact e-mail matches the e-mail regex; intended disclosure contact.

### tdd-sequence-auditor
- PASS: RED 5769136f (tests only) precedes 98894ccd (skills + helper). The RED run (20 failed) is in the Step 1.1 Result Log.

### context7-evidence-auditor
- PASS: no dependency manifest changed.

### future-proofing-auditor
- [WARNING] CLAUDE.md:55 count stale. **Disputed**: already 42/15 locally (Step 1.3); the auditor read a stale view. CLAUDE.md is gitignored.
- [INFO] the 15 slash count has no test (only the gitignored CLAUDE.md carries a number); the list and table grew by rows.
- [INFO] the concurrency cap duplication (see code-reviewer); exit code 2 is documented in the docstring; `_HOME_RE` has a purpose comment.

### User Override Decisions
None: no CRITICAL findings.
