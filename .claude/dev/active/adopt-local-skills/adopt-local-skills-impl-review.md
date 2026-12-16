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

## Milestone 3: M2 live + plan-authoring-standards + env-var-drift
Generated: 2026-12-15 | Audit-Profile: full | Window: d57a80aa..b8c30dbd | Budget: normal | Unpredicted files: extract-lessons/SKILL.md, docs/lessons.md, tests/skills/test_extract_lessons_resolution.py (all Impact-Explained)

### Summary
| Agent | CRITICAL | WARNING | INFO | Verdict |
|---|:-:|:-:|:-:|---|
| code-reviewer | 0 | 6 | 5 | PASS_WITH_WARNINGS |
| security-auditor | 0 | 1 | 6 | PASS_WITH_WARNINGS |
| tdd-sequence-auditor | 0 | 0 | 0 | PASS (ran each commit: 15 → 4 → 1 → 0 failing) |
| context7-evidence-auditor | 0 | 0 | 0 | PASS |
| future-proofing-auditor | 0 | 4 | 4 | PASS_WITH_WARNINGS |
| **Total** | **0** | **11** | **15** | **PASS_WITH_WARNINGS** |

### Findings and disposition (RED 706a32a5, GREEN 6c0ba8a2)
- PAS index titles drifted from the skill (PAS-07, PAS-10) and only PAS-10's title was tested (code-reviewer + future-proofing). **Fixed:** exact titles; test asserts index == skill headings.
- "Eleven checks / PAS-01 to PAS-11 / Three checks / EVD-01 to EVD-03" hardcoded in the skills, verification-standards and foundations (future-proofing ×3). **Fixed:** cited as "a PAS/EVD ID"; test forbids the range and count phrasing.
- env-var-drift snippet hangs on a FIFO and exhausts memory on a `/dev/zero` symlink; crashes on a directory named `*.py` (security WARNING + INFO). **Fixed:** regular non-symlink files only, size cap with a stderr line; tested with a FIFO, a /dev/zero symlink and a `dir.py`.
- Snippet missed `from os import getenv/environ`, `setdefault`/`pop`; counted `environ["X"] = …` writes; skipped package dirs named `build`/`dist`; missed `.tox`/`site-packages` (code-reviewer ×2). **Fixed and tested.** Lowercase names are now matched too.
- `docs/spec/aa-ma-specification.md:918` still cited L-054/058/059 as plan-authoring evidence (code-reviewer). **Fixed:** PAS-01/03/04 (Impact-Explained).
- Dead `PAS_RE` in the SSoT test (code-reviewer). **Fixed:** removed.
- PR #114's realpath fix rode on M3 (code-reviewer scope). **Accepted:** recorded in context-log and Impact-Explained.
- INFO accepted: PAS index repeats titles by design (pinned); `/usr/bin` symlinks in the realpath test (CI Ubuntu); L-057 wording remains in history; `bk_<project>.md` is a generic backup-file convention, not an employer reference.

### User Override Decisions
None (no CRITICAL).

## Milestone 4: M3 live + private-terms scan before every push
Generated: 2026-12-15 | Audit-Profile: full | Window: 1795ef22..f728c8dd (round 1 reviewed ..c03c5c9c; re-runs ..e47dc153, ..0008a148) | Budget: normal | Unpredicted files: none

### Summary (round 1, all 5 agents)
| Agent | CRITICAL | WARNING | INFO | Verdict |
|---|:-:|:-:|:-:|---|
| code-reviewer | 0 | 5 | 4 | PASS_WITH_WARNINGS |
| security-auditor | 2 | 7 | 2 | BLOCKED |
| tdd-sequence-auditor | 0 | 0 | 1 | PASS (every behaviour change had a tests-only RED first) |
| context7-evidence-auditor | 0 | 0 | 0 | PASS (stdlib only, no new deps) |
| future-proofing-auditor | 0 | 1 | 7 | PASS_WITH_WARNINGS |
| **Total** | **2** | **13** | **14** | **BLOCKED → fixed** |

Re-runs after the accepted CRITICALs were fixed: code-reviewer 0/4/6 (all 7 round-1 warnings confirmed fixed); security-auditor #2 1 CRITICAL / 2 WARNING / 2 INFO; security-auditor #3 0/1/0 (all round-2 fixes confirmed holding). The commit-time security-guidance plugin raised 7 MEDIUMs across the rounds; each was reproduced in a scratch repo and fixed test-first.

### Findings and disposition
- CRITICAL binary and `-diff` files unread (security #1). **Fixed:** `git show --text`, NULs dropped (RED 0eda189f, fix 6ca69a6d).
- CRITICAL stale or re-pointed `origin/*` refs hid whole histories (security #1). **Fixed:** `--unpushed` excludes only what `git ls-remote origin` advertises; unreachable origin fails closed (same commits).
- CRITICAL PR body that is not UTF-8 was skipped (security #2, plugin). **Fixed:** path mode decodes with replacement and drops NULs (RED 87bdb03b, fix 0008a148).
- Plugin MEDIUMs, earlier: empty `AA_MA_PRIVATE_TERMS` fail-open and local-base scope (RED 15d4c607, fix 67b874d3); push URL ≠ fetch URL (RED 3006e868, fix 297305f0).
- Security warnings Ste chose to fix in M4: more than one origin URL, empty terms list, PR body scan, branch name, author/committer identity, `--no-follow-tags`, LFS pointers, UTF-16 (6ca69a6d); compressed binaries as a `binary` hit with `SDM_ALLOW_BINARY=1` (Ste's choice), changed LFS pointers, `--no-replace-objects`, `--recurse-submodules=no` (a demonstrated leak) (0008a148); binary-ness decided from the blob, not git's 8000-byte heuristic or a repo `diff` attribute, and LFS oid variants (RED c66dcdff, fix f728c8dd).
- Code-review warnings: self-path lookup duplicated → `sdm_self()`; shim re-exports trimmed to scan/main; GitFailed docstring; `sdm_scan_one` takes explicit arguments and returns 0 (SC2310, the repo's opt-in check); mode dispatch from one table; `scan_range` split into per-commit helpers (C901); unused test parameter. TODOS.md scope warning: **accepted**, Impact-Explained (sdm side effect, L-037).
- Future-proofing: sha length duplicated in tests → prefix match; `"+++ b/"` named; one `_summary()`; regex why-comment. "`--unpushed` tested only via bats": **disputed**, pytest covers it.
- Left open, one P3 TODOS entry: clear-text home path/e-mail in the local ABORT line, Unicode NFC/casefold, SKILL.md at its 150-line budget, first-push performance.
- Found by the scan itself: a literal fixture e-mail in a RED commit (amended before any push) and a second one in the next RED batch (built at runtime before commit).

### User Override Decisions
- CRITICAL binary/-diff files: **accept** (Ste, 2026-12-15) → fixed.
- CRITICAL stale origin refs: **accept** (Ste) → fixed.
- CRITICAL non-UTF-8 PR body: **accept** (Ste) → fixed.
- Warnings to fix in M4: all four groups selected (Ste). Compressed binaries: hit + per-run opt-out (Ste).

## Milestone 5 — round 1 (window 38abaf81..56409608)

| Agent | CRITICAL | WARNING | INFO | Verdict |
|---|:-:|:-:|:-:|---|
| code-reviewer | 2 | 7 | 5 | BLOCKED |
| security-auditor | 0 | 4 | 5 | WARN |
| tdd-sequence-auditor | 0 | 0 | 2 | PASS |
| context7-evidence-auditor | 0 | 0 | 0 | PASS |
| future-proofing-auditor | 0 | 1 | 7 | WARN |
| TOTAL | 2 | 12 | 19 | BLOCKED |

User Override Decisions:
- C1 `grep -c … || echo 0` makes three tiers' warnings dead code (detection-procedure.md:188,234,235,278; CHECK-DEFINITIONS.md:115,116,160) — accept.
- C2 TODOS.md not in Contract Files — dispute (G5; Impact-Explained line; fence 4 unexplained=0).
- WARNINGs: all fixed in M5 by Ste's choice (Tier 6 sourcing, analyser hardening, spaces in paths, consistency group).

## Milestone 5 — round 2 (fix window 86107f2e..07c6e0c7)

| Agent | CRITICAL | WARNING | INFO | Verdict |
|---|:-:|:-:|:-:|---|
| code-reviewer | 0 | 4 | 2 | PASS_WITH_WARNINGS |
| security-auditor | 0 | 1 | 4 | PASS_WITH_WARNINGS |

- Round-1 items: all CLOSED (both agents).
- New WARNINGs, all fixed test-first (RED 3e0c8173, fix 5faa8700): tag name starting with `-` reached `git log` as an option (file write; pre-existing in the source); Tier 2 matched `type!:` on body lines; a body line `---END---` misnamed the commit; "non-breaking" in Unreleased hid a break; test docstring stale. CHANGELOG notes the Tier 6 `scripts/doc-counts.sh` removal (code-reviewer INFO).
- INFO left as is: C1 (U+0080-009F) control chars pass the analyser strip (cosmetic); DOC_COUNTS_APPROVED is an env var (approval by convention, per-repo ask in prose); Tier 1 echoes matched markdown lines unstripped (pre-existing); `git rev-parse` failure exits with git's code, not 2.

## Milestone 6 — round 1 (window 3202e408..e888ade2)

Audit-Profile: full · unpredicted files (§6.3): none.

| Agent | CRITICAL | WARNING | INFO | Verdict |
|---|:-:|:-:|:-:|---|
| code-reviewer | 1 | 5 | 3 | BLOCKED |
| security-auditor | 0 | 4 | 6 | WARN |
| tdd-sequence-auditor | 0 | 0 | 1 | PASS (RED ccd911e7 57 s before 46adcad4) |
| context7-evidence-auditor | 0 | 0 | 1 | PASS (no dependency change) |
| future-proofing-auditor | 0 | 2 | 6 | WARN |
| TOTAL | 1 | 11 | 17 | BLOCKED pending decision |

### Findings (deduplicated)
- C1 [CRITICAL, code + security W4] `/commit-and-push` step 2 runs `pre-commit run` before step 4 stages anything; with no `--files` pre-commit checks only staged files, so `--quick` checks nothing in a pre-commit repo such as this one — commit-and-push/SKILL.md:27-36, scripts/detect-checks.sh:56. Confirmed by reading pre-commit's default (staged files).
- W1 [code + security + future-proofing] no `uv.lock` → `python ruff …` / `python pytest -q` (runs a repo file named `ruff`) — detect-checks.sh:61; bats covers only the uv.lock case.
- W2 [security] default-branch guard fails open: no origin/HEAD and a default other than main/master → `default=no`, push without asking — branch-info.sh:23-29.
- W3 [security] step 2 runs repo-defined make/npm/pre-commit commands without showing them first (untrusted clone) — SKILL.md:33-36.
- W4 [code] `--full` doc gate is quick mode (Tier 1-2), yet CHECK-DEFINITIONS:181/:157 and python-quality-gates:35 say it blocks on AA-MA.
- W5 [code] CHECK-DEFINITIONS skip rule 2 (Doc-Check-Skip logged) contradicts the amended rule 3 — :203/:205.
- W6 [code] SKILL.md:11-12 says `--full` adds tests, but first-kind-only can skip them (here: pre-commit only, no pytest).
- W7 [code] TODOS.md outside the Contract (explained at fence 4 via Impact-Explained).
- W8 [future-proofing] CLAUDE.md:55 51/21 untested (local, gitignored); no slash-count test.
- W9 [future-proofing] detection order written in script, SKILL.md and foundations.md with no test tying them.
- INFO: package.json key match at any depth; `^target:` misses multi-target rules; `git commit -F` skips the signature hook (footer rests on the helper); target-name lists are the extension point; host list github/gitlab only; `<= 150` literal; staging exclusions rest on agent judgement; no injection into printed commands.

### User Override Decisions (round 1)
- C1: Ste — Accept, fix now. Fixed test-first: RED 5fdc4b9e, GREEN 935c94c9 (stage before checks; formatter edits re-staged on the same paths).
- Warnings: Ste chose to fix all four groups before the gate — W1+W2 (script bugs), W3 (show commands, ask once), W4+W5+W6 (doc truth), W8+W9 (drift guards: SKILL.md order == script emit order; README slash list == foundations slash table). CLAUDE.md:55 stays a manual, local count (gitignored, as CLAUDE.md already notes).
- W7 (TODOS.md outside the Contract): explained at fence 4 (Impact-Explained). INFOs: left as is.

## Milestone 6 — round 2 (fix window e888ade2..935c94c9)

| Agent | CRITICAL | WARNING | INFO |
|---|:-:|:-:|:-:|
| code-reviewer | 0 | 2 | 3 |
| security-auditor | 0 | 2 | 2 |

Round 1's C1 and W1–W6 were verified closed, except two incomplete fixes:
- **python -m:** `python -m` still puts the cwd first on sys.path, so a repo `ruff.py` shadows the tool (reproduced). Fixed: `python -P -m`, re-verified here with Python 3.12: `-m` ran the planted file, `-P -m` ran ruff 0.15.4.
- **Default branch:** with no origin/HEAD, a local main made `develop` report `default=no`. Fixed: `yes` only on main/master, otherwise `unknown`.

The round-2 WARNINGs were also fixed:
- **Fixing hook:** a pre-commit hook that fixes files exits non-zero and stopped the run before re-staging. Now the skill re-stages the changed staged files and runs the checks once more; it stops only if the second run fails.
- **please-proceed:** its order sentence is updated.

INFO items fixed:
- re-stage only changed files that step 2 staged;
- `--full` all-files edits outside the commit are left unstaged and named;
- line wrap.

Fix commits: RED 8ba5f75f, GREEN 8bf7bd97. No round 3, per the two-round rule. These fixes complete findings Ste accepted in round 1 (W1, W2, C1) and were not reviewed again.

Verdict: PASS_WITH_WARNINGS. 0 CRITICAL open. Every WARNING across both rounds was fixed, except W7 (explained) and W8's local CLAUDE.md count (manual by design).

## Milestone 7 — round 1 (window afc0b189..0b7a594c)

Audit-Profile: infra → code-reviewer, security-auditor, future-proofing-auditor (checks #1 and #3). Unpredicted files: none.

| Agent | CRITICAL | WARNING | INFO | Verdict |
|---|:-:|:-:|:-:|---|
| code-reviewer | 0 | 2 | 4 | WARN |
| security-auditor | 0 | 0 | 3 | PASS |
| future-proofing-auditor | 0 | 0 | 0 | PASS |
| TOTAL | 0 | 2 | 7 | PASS_WITH_WARNINGS |

- code-reviewer confirmed: VERSION, pyproject.toml, uv.lock, README and the CHANGELOG heading all say 0.21.0; v0.21.0 is an annotated tag on 9a539f39, which is on origin; the Release is published; the 5 commands are gone and the criterion grep is empty; PR merge SHAs match the Result Logs.
- W1 (TODOS PR #120 entry listed the 7.1 heading among the fixed LOWs): fixed. TODOS now says the heading was left as is.
- W2 (TODOS.md is not in the M7 Contract): explained. `/sole-dev-merge` writes review notes there after each merge (L-037); fence 4 carries an Impact-Explained line.
- INFO: dry run on fe6c9684, real run on 0ae06842. Only TODOS and AA-MA files changed between them, so the approved plan held. The cz bump commit carries `[ad-hoc]` (release.sh/cz design). The GATE APPROVAL is pending at §7.3. The first PROBE M6 line stays in the append-only log, corrected by the later one. The TODOS note on the commit-and-push porcelain quoting is already public and tracked at P2. "Ste" already appears in the plan artifacts.

Verdict: PASS_WITH_WARNINGS. 0 CRITICAL.
