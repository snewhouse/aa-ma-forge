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

## Milestone 2: M1 live + session-handover + extract-lessons
Generated: 2026-12-15 | Audit-Profile: full | Window: 8d89fcfa..f5303b70 | Budget: normal | Unpredicted files: none

### Summary
| Agent | CRITICAL | WARNING | INFO | Verdict |
|---|:-:|:-:|:-:|---|
| code-reviewer | 0 | 4 | 6 | PASS_WITH_WARNINGS |
| security-auditor | 0 | 1 | 3 | PASS_WITH_WARNINGS |
| tdd-sequence-auditor | 0 | 0 | 0 | PASS |
| context7-evidence-auditor | 0 | 0 | 0 | PASS |
| future-proofing-auditor | 0 | 0 | 4 | PASS |
| **Total** | **0** | **5** | **13** | **PASS_WITH_WARNINGS** |

### Findings and disposition
- code-reviewer W1 — a non-lesson heading (`## UTF-8`, `## ADR-0001`) set the ID prefix (extract-lessons resolve). **Fixed:** L- wins when present, else the most common prefix. RED 3eb705d8, GREEN 62e9266e.
- code-reviewer W2 — fenced example headings counted towards the next ID. **Fixed:** headings inside ``` fences are skipped. Same commits.
- code-reviewer W3 — run from a subdirectory, the block found no project file. **Fixed:** it `cd`s to the git toplevel (`# why:` on the stderr suppression). Same commits.
- code-reviewer W4 — bare default width 3. **Fixed:** `default_width=3  # the forge form starts at L-001`.
- code-reviewer I — ambiguous files joined by spaces (**fixed:** tabs, now tested); `heading=none` undocumented (**fixed:** documented, empty-file case tested); test gaps (**fixed:** 4 cases added, 11 total); scope: TODOS.md explained by Impact-Explained (no action).
- security-auditor W — `/session-handover resume` re-ran evidence commands from a handover that may come from someone else's repo. **Fixed:** commands run as written only for untracked handovers or ones under `~/.claude/`; a tracked handover's commands are shown and asked about first. Prose instruction, no test.
- security-auditor I — tracked handovers could carry home paths or client details. **Fixed:** write step strips home paths and private details before a tracked write. Other INFO (lessons content from an untrusted repo reaching the global file; tab/newline file names): accepted, mitigated by per-draft approval / operator-owned file names.
- future-proofing I — `L-085` / `L-1362` format examples would look like real IDs. **Fixed:** `L-NNN` / `L-NNNN`. Other INFO (tested counts; `#{2,3}` repeated within one block; fixture IDs): no action.
- tdd-sequence: PASS — RED 6e5b7950 < GREEN 4b5d57d9; RED f077524a < GREEN 34619c42; review cycle RED 3eb705d8 < GREEN 62e9266e. context7: no dependency changes.

### User Override Decisions
None (no CRITICAL).
