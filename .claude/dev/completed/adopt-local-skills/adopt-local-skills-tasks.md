<!-- ARCHIVED: 2026-12-16 11:32 -->
<!-- Plan: adopt-local-skills - COMPLETE -->
<!-- Total Milestones: 8 (M0-M7, all COMPLETE) | Duration: 2026-12-14 to 2026-12-16 -->
<!-- Release: v0.21.0 (annotated tag -> commit 9a539f39) on origin -->

# adopt-local-skills Tasks (HTP)

_Hierarchical Task Planning roadmap. The authority for every criterion is plan.md; this file tracks state. Sub-step N.0 makes the previous cluster live._

## Milestone 0: Baseline, backup, ADR draft
- Status: COMPLETE
- Dependencies: None
- Gate: SOFT
- Audit-Profile: docs-only
- TDD-Waiver: docs-only
- Mode: HITL
- Complexity: 20%
- Effort: 1.3 h
- Acceptance Criteria:
  - branch feat/adopt-local-skills-m0 from f2763d12 with origin/main...main = 0 0
  - BASELINE line in provenance (pytest and bats counts, pre-existing failures by node id)
  - tarball (mode 600) file count equals source file count; per-file md5 14/14 sources match reference.md
  - ADR-0030 Proposed with exactly 14 source rows (Kind + 32-hex md5 each); INDEX row
  - triage file has Usage counts (with method), Candidates, Exclusions (reason per row)
  - ~/.claude/private-terms.txt mode 600 and untracked; helper prints hits=0 over the AA-MA artifacts, ADR, triage file and CONTEXT.md
  - CONTEXT.md Promotion entry committed

### Sub-step 0.1: Branch and baseline
- Status: COMPLETE
- Mode: AFK
- Dependencies: None
- Acceptance Criteria:
  - `BASELINE f2763d12 pytest=<p/f/s> bats=<p/f>` in provenance
- Result Log: Mode: AFK — auto-dispatched; branch feat/adopt-local-skills-m0 from f2763d12 (origin/main...main = 0 0 before branching); planning artifacts committed 227eff6b; BASELINE: pytest 3842 passed / 1 failed / 2 skipped / 7 deselected (164 s), bats tests/hooks 731 ok / 0 not ok; the 1 failure tests/test_sync.py::test_crlf_preserved also fails on a clean main worktree (global core.autocrlf=input; environmental). Validator WARN fixes applied to plan/tasks (nickname scope, m6 merge step 6.1, M4 mode line, M5 restore paths).

### Sub-step 0.2: Whole-directory backup
- Status: COMPLETE
- Mode: HITL
- Dependencies: Sub-step 0.1
- Acceptance Criteria:
  - tar count == find count; 14/14 per-file md5 match; chmod 600; path in provenance
- Result Log: Mode: HITL — Ste: Proceed; ~/.claude/backups/adopt-local-skills-20261214T174754Z.tgz mode 600; tar entries 30 == find files 30 (7 skill dirs + 11 command files); md5: 23/23 source files across the 14 sources match reference.md (0 mismatches)

### Sub-step 0.3: G1 helper (TDD), local terms file, ADR-0030, triage, commit
- Status: COMPLETE
- Mode: HITL
- Dependencies: Sub-step 0.2
- Acceptance Criteria:
  - test_private_terms_helper.py committed RED alone, then GREEN (5 cases incl. nickname only with nickname=True)
  - the ADR, triage, CONTEXT and G1 criteria of the milestone hold
- Result Log: Mode: HITL — Ste: Proceed with 6 terms; ~/.claude/private-terms.txt mode 600, untracked (git ls-files count 0); RED 64cc7ed7 (ImportError, test committed alone) -> GREEN a0d84ae7 tests/skills/_private_terms.py, test_private_terms_helper.py 5 passed, ruff clean; negative control on 2 local skills: 1 private + 2 nickname hits (private term masked in output); ADR-0030 Proposed, 14 source rows with Kind + 32-hex md5, INDEX row; triage file with Usage counts (method stated), Candidates, Exclusions (reason per row); scan of AA-MA dir + ADR + triage + CONTEXT.md: hits=0

---

## Milestone 1: rigor + double-check
- Status: COMPLETE
- Dependencies: Milestone 0
- Gate: SOFT
- Audit-Profile: full
- Critical-Path: doc-count-drift
- Mode: AFK
- Complexity: 40%
- Effort: 2.5 h
- Acceptance Criteria:
  - M0 merged; m1 branch based on the merged main
  - test_adopted_skills.py passes for [rigor, double-check] (dir, name, scan=0 hits, refs resolve, "Use when")
  - no disable-model-invocation key in either SKILL.md
  - rigor description rewritten with broad triggers; 17 rules unchanged except G1/G3
  - shingle check shared=0 in provenance
  - ATTRIBUTION:55-61 rewritten as an Adaptation; README double-check passage updated
  - ops-mode Quick Commands row for /rigor; orphan pin unchanged
  - counts 42/15 at every reference.md count site; test_doc_counts passes; CLAUDE.md:55 updated locally
  - CHANGELOG ## Unreleased created with the M1 entry
  - regen-generated.sh then git diff --exit-code on docs/architecture and tests/golden = 0
  - full suite has no failure absent from BASELINE
  - CRITICAL_PATH_REVIEW line for Milestone 1 in provenance
- Impact-Explained: tests/skills/test_model_invocation_list.py — a Test row: run, not edited; EXPECTED is unchanged because neither skill sets the flag
- Impact-Explained: tests/codemem/test_plugin_surface.py — a Test row: run, not edited; the golden it reads was regenerated
- Impact-Explained: docs/lessons.md — L-086 recorded at the HARD gate (Ste: yes); no code
- Impact-Explained: tests/test_doc_counts.py — a Test row: run, not edited; the count sites it reads were updated
- Impact-Explained: TODOS.md — the PR #112 entry was added at 9c587e6e and removed in Step 1.3 once fixed, so the net diff is empty
- Impact-Explained: docs/adr/0030-promote-local-skills.md — no change needed in M1; the ADR is Accepted at release (M7)

### Sub-step 1.0: Merge M0; create the m1 branch
- Status: COMPLETE
- Mode: HITL
- Dependencies: None
- Acceptance Criteria:
  - Ste types /sole-dev-merge; M0 on origin/main; m1 branch from it
- Result Log: Mode: HITL — performed by Ste typing /sole-dev-merge. PR #112 merged (rebase, CI green), main=origin/main=c0ce5f49, remote branch deleted. feat/adopt-local-skills-m1 created from c0ce5f49; 9c587e6e files the PR #112 review notes (3 MEDIUM, 5 LOW, private-terms helper) in TODOS.md. Dependency advisory: no lines.

### Sub-step 1.1: RED — test_adopted_skills.py
- Status: COMPLETE
- Mode: AFK
- Dependencies: Sub-step 1.0
- Acceptance Criteria:
  - fails with AssertionError (not collection); committed alone
  - (amended 2026-12-14) also RED tests for the PR #112 helper findings: summary line shows private=active|skipped; home paths with no trailing slash, uppercase, /Users/<u>, /mnt/<d>/Users/<u>; main() prints <private> never the term; indented # comment ignored; missing scan path exits 2; non-UTF-8 terms file fails closed (exit 2); __pycache__/.git skipped; Hit repr hides the term
- Result Log: Mode: AFK — auto-dispatched. RED commit 5769136f (tests only): tests/skills/test_adopted_skills.py (5 checks x [rigor, double-check]) and 9 new helper tests (12 cases). 20 failed / 7 passed: 18 AssertionError, plus 2 that fail with the crash under test (FileNotFoundError for a missing scan path, UnicodeDecodeError for a non-UTF-8 terms file); 0 collection errors.

### Sub-step 1.2: Copy in, genericise, rewrite rigor description, ops-mode inbound
- Status: COMPLETE
- Mode: AFK
- Dependencies: Sub-step 1.1
- Acceptance Criteria:
  - 1.1 GREEN (including the helper fixes); shingle shared=0; diff -r vs local saved to provenance
- Result Log: Mode: AFK — auto-dispatched. rigor + double-check copied in from md5-verified sources (1e1ac7d0, d32f703e, 39c63fa9). G1/G3 edits only (PROMOTION_DIFF in provenance); disable-model-invocation key absent in both. ops-mode Quick Commands gains /rigor. Helper fixed: private=active|skipped summary, wider home-path regex, masked Hit repr, comment strip, exit 2 on missing path or unreadable list, __pycache__/dot dirs skipped. Shingle shared=0 for both files. Targeted run: 283 passed, 1 expected failure (plugin-surface golden, regenerated in 1.3); orphan pin unchanged.

### Sub-step 1.3: Attribution, counts, CHANGELOG, regen, review line
- Status: COMPLETE
- Mode: AFK
- Dependencies: Sub-step 1.2
- Acceptance Criteria:
  - count, regen and suite criteria hold; CRITICAL_PATH_REVIEW written
- Result Log: Mode: AFK — auto-dispatched. ATTRIBUTION double-check entry rewritten in place as an Adaptation (repo@SHA, no licence, no text copied, shingle 0). README double-check passage now names the shipped skill. Counts 42/15 at every reference.md count site; CLAUDE.md:55 updated locally. CHANGELOG ## Unreleased added. regen-generated.sh: golden +2 skill nodes, plugin-surface.md updated, other docs stamp-only. TODOS PR #112 entry removed (fixed in 1.2). Full suite (GIT_CONFIG_GLOBAL=/dev/null): 3881 passed, 2 skipped, 0 failed (BASELINE 3848). Critical-path doc-count review line written to provenance.

---

## Milestone 2: M1 live + session-handover + extract-lessons
- Status: COMPLETE
- Dependencies: Milestone 1
- Gate: SOFT
- Audit-Profile: full
- Critical-Path: doc-count-drift
- Mode: AFK
- Complexity: 45%
- Effort: 3.5 h
- Impact-Explained: TODOS.md — sdm side effect: PR #113 MEDIUM/LOW review notes filed on the next branch (L-037)
- Impact-Explained: docs/adr/0030-promote-local-skills.md — rows 3 and 4 (session-handover, extract-lessons) were written in M0; ADR status moves to Accepted at M7
- Acceptance Criteria:
  - PROBE M1 readlink=ok listed=rigor,double-check descriptions=ok control=unparsed; install backup holds both former dirs
  - session-handover scan=0 hits; handoff mention is prose; default paths documented
  - extract-lessons: "Use when"; G3 resolution order and format-follows-file; next ID max+1; no lessons-pending.json
  - test_extract_lessons_resolution.py passes its 7 cases (incl. lessons-*.md prefix, ambiguous, none)
  - provenance records gate rc=0 and show-pending (no staging file) rc=0
  - inbound refs: aa-ma-execution names /session-handover, ops-mode names /extract-lessons; orphan pin unchanged
  - counts 44/17; regen clean; ADOPTED 4; suite no worse than BASELINE
  - CRITICAL_PATH_REVIEW line for Milestone 2 in provenance

### Sub-step 2.0: M1 go-live (merge, pull, install.sh, PROBE)
- Status: COMPLETE
- Mode: HITL
- Dependencies: None
- Acceptance Criteria:
  - PROBE M1 line; install backup dir lists skills/rigor and skills/double-check
- Result Log: Mode: HITL — Ste typed /sole-dev-merge. PR #113 merged (rebase, CI green), main 8d89fcfa, remote branch deleted. C1 0C/0H/2M/5L, C2 0C/0H/0M/3L; notes filed as one TODOS.md entry. install.sh rc=0; backup skills/ holds double-check and rigor; readlink ok for both. PROBE (corrected control, 02565e3a): both listed with own descriptions, zz-control shows its line-1 marker (unparsed). First probe with name: [zz control was inconclusive (control listed).

### Sub-step 2.1: RED — extend ADOPTED; lessons-resolution test
- Status: COMPLETE
- Mode: AFK
- Dependencies: Sub-step 2.0
- Acceptance Criteria:
  - AssertionError failures only; committed alone
- Result Log: Mode: AFK — auto-dispatched. RED 6e5b7950 committed alone: ADOPTED += session-handover, extract-lessons; new tests/skills/test_extract_lessons_resolution.py runs the fenced '# resolve' bash block from extract-lessons/SKILL.md against fixtures (4 cases). 14 failed (all AssertionError: not promoted yet), 10 passed, 0 collection errors.

### Sub-step 2.2: Port session-handover
- Status: COMPLETE
- Mode: AFK
- Dependencies: Sub-step 2.1
- Acceptance Criteria:
  - ADOPTED passes for session-handover
- Result Log: Mode: AFK — auto-dispatched. session-handover copied from md5-verified source (fac4af73, 8d94e6f0). G1 edits only (PROMOTION_DIFF in provenance): nickname removed (3 hits -> 0), handoff mention now prose, default paths in description and table. ADOPTED tests for session-handover 5/5 pass; frontmatter + prompt-size 229 passed.

### Sub-step 2.3: Convert extract-lessons; inbound refs
- Status: COMPLETE
- Mode: AFK
- Dependencies: Sub-step 2.2
- Acceptance Criteria:
  - both tests pass; SKILL.md <= 500 lines
- Result Log: Mode: AFK — auto-dispatched. extract-lessons skill written (114 lines, 'Use when', G3 resolve block, 0 lessons-pending.json refs, G1 hits=0). Resolution test 4/4 and ADOPTED 20/20 pass. Inbound: aa-ma-execution -> /session-handover and ops-mode -> /extract-lessons, both ON_DISK; orphan pin test passes. Hook rcs logged (gate 0, show-pending 0). Golden fails until 2.4 regen (expected).

### Sub-step 2.4: Counts, regen, suite, review line
- Status: COMPLETE
- Mode: AFK
- Dependencies: Sub-step 2.3
- Acceptance Criteria:
  - count and regen criteria hold; CRITICAL_PATH_REVIEW written
- Result Log: Mode: AFK — auto-dispatched. Counts 44/17 at every site (SECURITY list regenerated from disk, foundations heading + 2 slash rows + 2 skill rows, README +2/+2, CHANGELOG Unreleased entry incl. the G3 amendment, CLAUDE.md local). regen rc=0: golden +2 ON_DISK edges (aa-ma-execution->session-handover, ops-mode->extract-lessons), plugin-surface.md updated, other docs stamp-only; draw --check OK. Full suite (GIT_CONFIG_GLOBAL=/dev/null) 3911 passed, 2 skipped, 0 failed. Critical-path doc-count review line written to provenance. ADR-0030 unchanged (Impact-Explained).

---

## Milestone 3: M2 live + plan-authoring-standards + env-var-drift
- Status: COMPLETE
- Dependencies: Milestone 2
- Gate: SOFT
- Audit-Profile: full
- Critical-Path: doc-count-drift
- Mode: AFK
- Complexity: 55%
- Effort: 3.5 h
- Impact-Explained: TODOS.md — sdm side effect: PR #114 MEDIUM/LOW review notes filed on the next branch (L-037)
- Impact-Explained: docs/lessons.md — Ste approved (2026-12-15): L-057 reworded to drop a former employer's name (G1); history unchanged
- Impact-Explained: claude-code/skills/extract-lessons/SKILL.md — PR #114 review MEDIUM fixed test-first (realpath -> -ef; RED b824faf2)
- Impact-Explained: tests/skills/test_extract_lessons_resolution.py — RED case for that fix
- Impact-Explained: claude-code/skills/session-handover/SKILL.md — co-change partner of extract-lessons (both added in M2); the -ef fix is local to extract-lessons' resolve block, and session-handover has no counterpart code, so it needs no change
- Impact-Explained: docs/spec/aa-ma-specification.md — M3 review: its plan-verification note still cited L-054/058/059 as plan-authoring evidence; now PAS-01/03/04 (spec is copied to ~/.claude/docs by install.sh)
- Impact-Explained: tests/skills/test_env_var_drift_snippet.py — M3 review regression test for the env-var-drift snippet (read forms, writes, hostile files)
- Impact-Explained: docs/adr/0030-promote-local-skills.md — rows 5 and 6 (plan-authoring-standards, env-var-drift) were written in M0; ADR status moves to Accepted at M7
- Acceptance Criteria:
  - PROBE M2 listed=session-handover,extract-lessons; commands/extract-lessons.md deleted after md5 match
  - plan-authoring-standards uses PAS-01..11; old L-IDs grep = 0; scan=0 hits
  - all 8 forge citations remapped; git grep for plan-authoring-standards.md and rules/plan-authoring in claude-code = 0
  - verification-standards.md points to the skill with a PAS index; test_plan_authoring_ssot.py passes
  - env-var-drift uses EVD-01..03, has only SKILL.md, and names the drift script in prose only
  - python-quality-gates names Skill(env-var-drift); orphan pin unchanged
  - counts 46/17; regen clean; ADOPTED 6; suite no worse than BASELINE
  - CRITICAL_PATH_REVIEW line for Milestone 3 in provenance

### Sub-step 3.0: M2 go-live; retire extract-lessons.md
- Status: COMPLETE
- Mode: HITL
- Dependencies: None
- Acceptance Criteria:
  - PROBE M2 line; ls of the command file fails
- Result Log: Mode: HITL — Ste typed /sole-dev-merge. PR #114 merged (rebase, CI green; 2 review rounds), main d57a80aa. Before push: pre-merge C2 found a private term in a test fixture name; Ste approved a local filter-branch rewrite (tree identical, mapping in provenance, backup refs/original-adopt-m2); L-085 recorded. install.sh rc=0; session-handover backed up; readlink ok for both. PROBE (line-1 control): both listed with own descriptions, zz-control unparsed. ~/.claude/commands/extract-lessons.md md5 6608a1dd == tarball == reference, then deleted; ls fails. PR #114 notes filed in TODOS.md.

### Sub-step 3.1: RED — ADOPTED + SSoT test
- Status: COMPLETE
- Mode: AFK
- Dependencies: Sub-step 3.0
- Acceptance Criteria:
  - AssertionError failures only; committed alone
- Result Log: Mode: AFK — auto-dispatched. RED b824faf2 committed alone (G1 scan of staged tests: 0 hits, rc 0): ADOPTED += plan-authoring-standards, env-var-drift; new tests/skills/test_plan_authoring_ssot.py (index == skill PAS IDs, no L-keyed rows, PAS-10 = Vertical Slicing, no private L-IDs in skill); extract-lessons realpath-missing case (PR #114 MEDIUM). 15 failed, all AssertionError; 33 passed.

### Sub-step 3.2: Port both skills (G1, G4)
- Status: COMPLETE
- Mode: AFK
- Dependencies: Sub-step 3.1
- Acceptance Criteria:
  - ADOPTED passes for both
- Result Log: Mode: AFK — auto-dispatched. plan-authoring-standards copied from md5-verified source, PAS-01..11 (0 old L-IDs, 0 G1 hits). env-var-drift written with EVD-01..03, SKILL.md only, drift script in prose only, detection snippet run live. ADOPTED 30/30 pass; frontmatter + prompt-size pass (271 passed).

### Sub-step 3.3: Remap citations; DRY verification-standards (impact-analysis first)
- Status: COMPLETE
- Mode: AFK
- Dependencies: Sub-step 3.2
- Acceptance Criteria:
  - SSoT test and git grep criterion pass; IMPACT entry naming the 8 files in provenance
- Result Log: Mode: AFK — auto-dispatched. Impact analysis first (IMPACT line in provenance, risk LOW). 8 citations in 6 files remapped to PAS IDs; verification-standards.md checklist -> pointer to Skill(plan-authoring-standards) + 11-row PAS index. git grep 'plan-authoring-standards\.md|rules/plan-authoring' in claude-code = 0; remaining L-05x/06x hits are forge-lesson citations. test_plan_authoring_ssot 4/4 pass. Golden + orphan pin fail until 3.4 (expected).

### Sub-step 3.4: Inbound ref, counts, regen, suite, review line
- Status: COMPLETE
- Mode: AFK
- Dependencies: Sub-step 3.3
- Acceptance Criteria:
  - the milestone criteria hold; CRITICAL_PATH_REVIEW written
- Result Log: Mode: AFK — auto-dispatched. python-quality-gates names Skill(env-var-drift) (ON_DISK); orphan pin restored. PR #114 MEDIUM fixed with bash -ef (d92ac5cc, RED b824faf2). Counts 46/17 (SECURITY list regenerated, foundations heading + 2 rows, README +2, CHANGELOG entry, CLAUDE.md local). regen rc=0: golden +5 ON_DISK edges (4 -> plan-authoring-standards, 1 -> env-var-drift), 0 removed; draw --check OK. Full suite 3942 passed, 2 skipped, 0 failed. Critical-path review line written.

---

## Milestone 4: M3 live + private-terms scan before every push
- Status: COMPLETE
- Dependencies: Milestone 3
- Gate: SOFT
- Audit-Profile: full
- Critical-Path: hook-modification
- Mode: AFK
- Complexity: 60%
- Effort: 3 h
- Impact-Explained: TODOS.md — sdm side effect: PR #115 MEDIUM/LOW review notes filed on the next branch (L-037)
- Impact-Explained: TODOS.md — M4 §6.8: residual private-terms scan gaps filed as one P3 entry (Ste chose which warnings to fix in M4)
- Impact-Explained: docs/architecture/io.md — generated: regen-generated.sh adds the new private_terms.py node (fs/subprocess I/O); committed with the change (L-084), stamp-only regen files left out
- Acceptance Criteria:
  - PROBE M3 listed=plan-authoring-standards,env-var-drift
  - scanner at claude-code/skills/sole-dev-merge/scripts/private_terms.py; tests/skills/_private_terms.py re-exports it; helper tests unchanged and passing
  - --range scans added lines, file names and commit messages of every commit; base lines unread; exit 0/1/2; hits print commit path:line kind with terms masked
  - git@host remotes and /home/<user>/, /home/.../ placeholders not flagged
  - sdm.sh ship scans BASE_REF..HEAD before git push: hit -> ABORT, no push; list missing -> ABORT naming SDM_PRIVATE_TERMS=none; none -> private layer skipped with a stderr line; clean -> one stderr line
  - sdm.sh help lists the new ABORT lines; SKILL.md documents scan, opt-out and remedy
  - test_private_terms_range.py and ship.bats cases pass; full suite and sdm bats pass
  - CRITICAL_PATH_REVIEW line for Milestone 4 in provenance

### Sub-step 4.0: M3 go-live
- Status: COMPLETE
- Mode: HITL
- Dependencies: None
- Acceptance Criteria:
  - PROBE M3 line
- Result Log: Mode: HITL — Ste typed /sole-dev-merge. Pre-push: full private-term scan of every added line, commit message and file name on the branch: 0 private hits. PR #115 merged (rebase, CI green), main 1795ef22. install.sh rc=0; plan-authoring-standards and env-var-drift linked, former dirs backed up. PROBE (line-1 control): both listed with own descriptions, zz-control unparsed. PR #115 notes filed in TODOS.md.

### Sub-step 4.1: RED — range scan and ship cases
- Status: COMPLETE
- Mode: AFK
- Dependencies: Sub-step 4.0
- Acceptance Criteria:
  - AssertionError / bats failures only; committed alone
- Result Log: Mode: AFK — auto-dispatched. RED committed alone in 711a96aa: tests/skills/test_private_terms_range.py 20 cases all AssertionError (script absent); ship.bats 6 new cases fail (71-76), the 70 existing pass with setup() now pointing AA_MA_PRIVATE_TERMS at a per-test list. Found: current _EMAIL_RE matches git@host and _HOME_RE matches /home/.../ — both fixed in 4.2. Fixture home paths/e-mails built at runtime so the new tests pass their own scan.

### Sub-step 4.2: Move the scanner and add --range
- Status: COMPLETE
- Mode: AFK
- Dependencies: Sub-step 4.1
- Acceptance Criteria:
  - range tests and existing helper tests pass
- Result Log: Mode: AFK — auto-dispatched. e379a28e: scanner moved (stdlib only, python3 3.12 -I runs it) + shim. Range tests 20/20, helper tests 15 unchanged (git diff origin/main empty), adopted-skills G1 pass: 69 passed. Regex fixes: e-mail lookbehind + (?!git@); home name needs an alnum. Live: --range origin/main..HEAD hits=0 commits=4; HEAD~60..HEAD 0.5 s, only hits = 4 literal fictitious home-path fixtures in test_private_terms_helper.py (true positives, already on base). ruff clean; suppressions T201 (CLI) and S603 carry why.

### Sub-step 4.3: Wire into sdm.sh ship; docs
- Status: COMPLETE
- Mode: AFK
- Dependencies: Sub-step 4.2
- Acceptance Criteria:
  - ship.bats passes; shellcheck clean; help lists the ABORT lines
- Result Log: Mode: AFK — auto-dispatched. f3a4c5d3: sdm_privacy_scan() before git push in cmd_ship (python3 -I beside the resolved sdm.sh; fail closed on python3/scanner missing, list missing, rc≥2). ship.bats 76/76, sdm bats 173/173; shellcheck clean; help lists 5 new ABORT lines (list-not-found, hits, scan-failed, python3, scanner-missing). SKILL.md at 150/150 lines (test_within_line_budget): scan, SDM_PRIVATE_TERMS=none opt-out, rewrite remedy, never force-push; skill tie tests 257 passed. Also fixed the 4.2 Result Log sha typo.

### Sub-step 4.4: Suite, changelog, review line
- Status: COMPLETE
- Mode: AFK
- Dependencies: Sub-step 4.3
- Acceptance Criteria:
  - full suite + sdm bats pass; CRITICAL_PATH_REVIEW written
- Result Log: Mode: AFK — auto-dispatched. Full suite 3971 passed / 0 failed at 67b874d3 (baseline 3946 + 25 new); bats --recursive tests/commands/sdm tests/hooks 906 ok rc=0; after the push-URL fix (297305f0) sdm bats 177/177 + skill tie tests 16 passed. CHANGELOG Unreleased Security entry. regen: io.md gains the private_terms.py node (committed, Impact-Explained), stamp-only files left out (L-084). Critical-path review line written to provenance. Security review during 4.4 raised 3 MEDIUMs, all reproduced then fixed test-first: empty AA_MA_PRIVATE_TERMS fail-open (RED 15d4c607, fix 67b874d3), base fallback to local main (same), push URL != fetch URL (RED 3006e868, fix 297305f0).

---

## Milestone 5: M4 live + doc cluster (doc-drift-detection + doc-sync)
- Status: COMPLETE
- Dependencies: Milestone 4
- Gate: SOFT
- Audit-Profile: full
- Critical-Path: doc-count-drift
- Mode: AFK
- Complexity: 65%
- Effort: 5.5 h
- Impact-Explained: TODOS.md — sdm side effect: PR #116 MEDIUM/LOW review notes filed on the next branch (L-037); plus the aa-ma-sync security-hook path fault Ste asked to file (2026-12-15)
- Impact-Explained: docs/adr/0030-promote-local-skills.md — rows 7-9 (doc-drift-detection, doc-sync, doc-fix) were written in M0; ADR status moves to Accepted at M7
- Impact-Explained: tests/codemem/test_plugin_surface.py — a Test row: run, not edited; the golden and allowlist it reads were updated
- Impact-Explained: tests/test_doc_counts.py — a Test row: run, not edited; the count sites it reads were updated
- Impact-Explained: docs/lessons.md — Ste approved (2026-12-15): L-085 sharpened after a literal fixture e-mail repeated in M5 (history rewrite recorded in provenance)
- Acceptance Criteria:
  - LIVE M4: installed sdm.sh help lists the private-terms ABORT lines
  - doc-drift-detection SKILL.md <= 500 lines; references >100 lines have a TOC; test_doc_drift_split.py passes; assertion count and paths fixed; 'auto-loads every session' count = 0
  - shellcheck on the skill's *.sh exits 0 (SC2038/SC2155/SC2015 fixed in code)
  - test_doc_drift_tier1.py asserts rc 0
  - G2 resolved for the whole dir incl. fixtures; temporary prose hits recorded by file:line; dangling pins unchanged
  - doc-sync: --fix mode; grep for CHANGELOG-stub and add -A/. patterns = 0
  - doc-drift-detection removed from EXTERNAL; allowlist test passes; xref docstring updated
  - counts 48/18; regen clean; ADOPTED 8; suite no worse than BASELINE
  - CRITICAL_PATH_REVIEW line for Milestone 5 in provenance

### Sub-step 5.0: M4 go-live
- Status: COMPLETE
- Mode: HITL
- Dependencies: None
- Acceptance Criteria:
  - Before Ste types /sole-dev-merge: `python3 -I claude-code/skills/sole-dev-merge/scripts/private_terms.py --unpushed origin` on the branch reports hits=0 (the installed sdm.sh is pre-M4 until install.sh runs; Ste's decision 2026-12-15)
  - LIVE M4 line
- Result Log: pre-merge manual scan hits=0 commits=24 rc=0 at c30e6aef; PR #116 merged by rebase as 38abaf81 (C1/C2 0 CRITICAL 0 HIGH, 2 MEDIUM 5 LOW filed in TODOS.md); plugin worktree moved to 38abaf81 and install.sh re-run; LIVE M4: installed sdm.sh help lists all 9 new ABORT lines

### Sub-step 5.1: RED — ADOPTED + tier1 wrapper + split test
- Status: COMPLETE
- Mode: AFK
- Dependencies: Sub-step 5.0
- Acceptance Criteria:
  - AssertionError failures only; committed alone
- Result Log: Mode: AFK — auto-dispatched. RED committed alone: ADOPTED +doc-drift-detection,doc-sync; new test_doc_drift_tier1.py (rc 0, stated assertion count == PASS lines, forge path cited) and test_doc_drift_split.py (18 original ##/### headings survive, references/ exists, no 'auto-loads every session'); doc-sync grep test. 34 failed / 30 passed, every failure an AssertionError (not promoted yet / split did not happen). Source driver runs 22 assertions (SKILL.md says 14).

### Sub-step 5.2: Port and split doc-drift-detection; shellcheck; paths; G2
- Status: COMPLETE
- Mode: AFK
- Dependencies: Sub-step 5.1
- Acceptance Criteria:
  - <= 500 lines; tier1, split and shellcheck pass; zero new dangling; pre-commit run --files on fixtures clean
- Result Log: Mode: AFK — auto-dispatched. G7: 8/8 source md5 match. Ported to claude-code/skills/doc-drift-detection; SKILL.md 516->145 lines, Steps 1-8 moved to references/detection-procedure.md (417 lines, Contents TOC); 18/18 original headings survive (split test). Driver: 22 assertions, rc 0; SKILL.md now says 22 (was 14) and cites the forge path (SKILL.md:16, tests/test_tier1.sh:22). shellcheck (plain and repo-strict) rc 0: SC2038 find -exec, SC2155 split local, SC2015 if/else, SC2311 inherit_errexit; WHY001 why-comments added. analyze-skip-history.sh: zero-skip TOTAL fix and JSON escaping (RED b7c330f6 now green). G1 scan hits=0 private=active. G2 conversions: /doc-fix -> /doc-sync --fix (SKILL.md:36,81,132,143; CHECK-DEFINITIONS.md:49,257,270,316; references/detection-procedure.md:143,165); /commit-and-push,/pre-commit-full -> 'commit workflow' prose (SKILL.md:9,36,44; CHECK-DEFINITIONS.md:266-267,291); /git-status-smart -> 'repository status check' (SKILL.md:51; CHECK-DEFINITIONS.md:265); /release-prep* -> 'the project's release script' (SKILL.md:9,51; CHECK-DEFINITIONS.md:268,292); Skill(doc-auto-render) -> prose (CHECK-DEFINITIONS.md:336); env-drift script -> Skill(env-var-drift) (SKILL.md:108; CHECK-DEFINITIONS.md:249-257); Q15: Tier 2 report-only, no CHANGELOG stubs (CHECK-DEFINITIONS.md:66,82). 'auto-loads every session' count 0. pre-commit on all skill files incl. fixtures: clean. Dangling: only skill:doc-drift-detection -> command:doc-sync, which step 5.3 creates; pins haiku-eval and settings unchanged.

### Sub-step 5.3: Build doc-sync from doc-sync + doc-fix
- Status: COMPLETE
- Mode: AFK
- Dependencies: Sub-step 5.2
- Acceptance Criteria:
  - ADOPTED passes; grep criterion holds
- Result Log: Mode: AFK — auto-dispatched. G7: doc-sync.md 141206ba, doc-fix.md d93cd1f7 match. New claude-code/skills/doc-sync/SKILL.md (merged doc-sync + doc-fix): default detect-and-report; --fix applies Tier 1 (Edit per line) and Tier 7 (via Skill(env-var-drift)) after approval; Tier 2 CHANGELOG never stubbed (Q15); staging only by name after a yes, never commit or push; --aa-ma uses Steps 1 and 8 (source said 1 and 7). grep -cE 'git log --(format|pretty)=%s|git add (-A|\.)' = 0. G1 hits=0 private=active. ADOPTED 8/8 pass (318 passed in adoption/size/frontmatter/invocation tests). Dangling back to the pinned {haiku-eval, settings}; orphans unchanged (4). /doc-fix, /pre-commit-full and /release-prep mentions became prose.

### Sub-step 5.4: Allowlist, xref docstring, counts, regen, suite, review line
- Status: COMPLETE
- Mode: AFK
- Dependencies: Sub-step 5.3
- Acceptance Criteria:
  - the milestone criteria hold; CRITICAL_PATH_REVIEW written
- Result Log: Mode: AFK — auto-dispatched. doc-drift-detection removed from surface_allowlist EXTERNAL skill; test_every_allowlisted_external_is_still_referenced passes; test_understand_codebase_xrefs.py docstring no longer lists it as not shipped. Counts 48/18 at every site (SECURITY list from disk, foundations heading + slash row + 2 skill rows, README slash +1 and table +2, CHANGELOG Unreleased, CLAUDE.md:55 local). regen-generated.sh: golden +doc-sync node/edges, plugin-surface.md updated; README/component/io stamp-only, left out. ADOPTED 8 entries. Full suite (GIT_CONFIG_GLOBAL=/dev/null) first run 4041/1 failed: test_lib_resolution flagged two Tier 6 examples (python -c without -I, then uv run without --project) — fixed to 'uv run --project "${PROJECT_ROOT:-.}" python -I -c'; rerun 4042 passed / 0 failed / 2 skipped (BASELINE 3842/1/2). Impact: 12 inbound refs (understand-codebase, codebase-onboarding-health, python-quality-gates) now ON_DISK to the same text, no change needed (LOW). Critical-path count review line written to provenance. Impact-Explained lines added for TODOS.md, ADR-0030 and two Test rows.

---

## Milestone 6: M5 live + commit cluster (commit-and-push, git-status-smart, please-proceed)
- Status: COMPLETE
- Dependencies: Milestone 5
- Gate: HARD
- Audit-Profile: full
- Critical-Path: doc-count-drift
- Prototype-Required: YES
- Mode: HITL
- Complexity: 70%
- Effort: 7 h
- Acceptance Criteria:
  - PROBE M5 listed=doc-drift-detection,doc-sync; doc-sync.md and doc-fix.md deleted after md5 match; local callers patched; grep for /doc-fix empty
  - PROTOTYPE line for this milestone heading with verdict and verdict-changes-plan
  - detect-checks.sh order and exit codes (0/2/3); branch-info.sh reports default=<yes|no> and host=<github|gitlab|unknown>; commit on main allowed, push to main asks once with a host hint; tests/commands/commit-and-push-detect-checks.bats covers 4 fixtures, none, no-remote-HEAD, GitHub/GitLab/unknown/dual-push remotes, commit on main, footer helper absent
  - commit-and-push: disable-model-invocation true; no add -A/.; push only `git push -u origin HEAD`; footer helper skill-relative then ~/.claude, [[ -r ]], fail closed; no extra footers; names /git-status-smart
  - EXPECTED has 4 names; docstring "Four" (sole-dev-merge left the set in PR #118, 2026-12-15); ADR-0020 amended in place
  - git-status-smart: no src/ package paths; every ref ON_DISK
  - please-proceed: H2s exactly Execution loop and Completion protocol; <= 150 lines; no git add/push; aa-ma-execution:33 reads /please-proceed
  - review/document-release allowlisted only if referenced; allowlist test passes
  - M5 temporary prose restored; python-quality-gates:26-38 corrected; aa-ma-specification.md:485 updated
  - counts 51/21; regen clean; ADOPTED 11; zero DANGLING among the 11; pins unchanged; suite and bats no worse than BASELINE
  - CRITICAL_PATH_REVIEW line for Milestone 6 in provenance
  - HARD GATE APPROVAL in context-log
- Impact-Explained: TODOS.md — post-merge review notes for PR #117 and PR #118 (the sole-dev-merge rule L-037: findings go on the next plan branch); no code
- Impact-Explained: claude-code/skills/doc-drift-detection/references/ — no change needed: the temporary prose to restore was in SKILL.md and CHECK-DEFINITIONS.md; the references only name /doc-sync
- Impact-Explained: packages/codemem-mcp/src/codemem/draw/surface_allowlist.py — unchanged by design: gstack review/document-release are not named by shipped text, so nothing is allowlisted (criterion: only if referenced)
- Impact-Explained: claude-code/skills/doc-drift-detection/references/detection-procedure.md — checked: it names no commit workflow or retired command, so no restore was needed
- Impact-Explained: claude-code/skills/doc-drift-detection/scripts/analyze-skip-history.sh — checked: it parses Doc-Check-Skip footers only; the commit-workflow change does not touch it
- Impact-Explained: tests/test_doc_counts.py — §6.8 W8 guard (Ste chose drift guards): README's slash list must equal the foundations slash table
- Impact-Explained: claude-code/skills/doc-drift-detection/tests/test_tier1.sh — checked: it drives Tier 1 only, whose behaviour M6 did not change

### Sub-step 6.0: M5 go-live; retire doc commands; patch local callers
- Status: COMPLETE
- Mode: HITL
- Dependencies: None
- Acceptance Criteria:
  - PROBE M5 line; grep for /doc-fix over ~/.claude/{commands,skills,rules,hooks} (excluding backups) empty
- Result Log: Mode: HITL — Ste chose Patch all callers. PROBE M5 ok (both listed, own descriptions, control unparsed). doc-sync.md and doc-fix.md md5-matched and deleted. 4 local callers patched to /doc-sync --fix; the 3 M6 sources' patched md5s recorded in reference.md, M7 criterion amended to match them. /doc-fix grep empty (hooks/cache generated snapshots excluded).

### Sub-step 6.1: Prototype detect-checks + branch-info
- Status: COMPLETE
- Mode: HITL
- Dependencies: Sub-step 6.0
- Prototype-Required: YES
- Acceptance Criteria:
  - PROTOTYPE line; plan amended before 5.2 if verdict-changes-plan is YES
- Result Log: Mode: HITL — prototype f453c929 on prototype/commit-and-push-detect: both scripts meet the contract on all fixtures and edge cases; shellcheck clean. Overlap finding → Ste: SKILL.md runs the first detected kind only; verdict-changes-plan: NO.

### Sub-step 6.2: RED — bats, EXPECTED, ADOPTED
- Status: COMPLETE
- Mode: AFK
- Dependencies: Sub-step 6.1
- Acceptance Criteria:
  - fails for the missing scripts and skills; committed alone
- Result Log: Mode: AFK — auto-dispatched. RED committed alone: bats 14/14 fail (scripts and SKILL.md absent); pytest 18 fail (ADOPTED 11, USER_INVOKED commit-and-push, EXPECTED 4 / docstring Four, commit-and-push/git-status-smart/please-proceed/aa-ma-execution checks). Fixture e-mail built at runtime (L-085); private-terms scan 0 hits.

### Sub-step 6.3: Build commit-and-push (scripts + SKILL.md)
- Status: COMPLETE
- Mode: AFK
- Dependencies: Sub-step 6.2
- Acceptance Criteria:
  - bats, frontmatter and invocation-list tests pass; shellcheck clean
- Result Log: Mode: AFK — auto-dispatched. commit-and-push built: scripts from prototype f453c929 (detect-checks.sh, branch-info.sh) + SKILL.md (merges commit-and-push, pre-commit-quick, pre-commit-full via --quick/--full; first-kind rule; stage by name; only push git push -u origin HEAD; footer helper skill-relative then ~/.claude with [[ -r ]], fail closed; no skip footers; names /git-status-smart). bats 14/14; invocation-list, frontmatter, prompt-size and commit-and-push pytest 258 passed; shellcheck clean. /git-status-smart dangles until 6.4.

### Sub-step 6.4: Port git-status-smart; slim please-proceed; fix aa-ma-execution:33
- Status: COMPLETE
- Mode: AFK
- Dependencies: Sub-step 6.3
- Acceptance Criteria:
  - grep and H2 criteria hold
- Result Log: Mode: AFK — auto-dispatched. git-status-smart ported (read-only, recommends /commit-and-push --quick|--full or /doc-sync; no src/ paths; refs ON_DISK). please-proceed slimmed 301→~60 lines: H2s exactly Execution loop + Completion protocol, links rules/aa-ma.md + coding-standards.md, no git add/push (commits via /commit-and-push), no truncated /execute-aa-ma- glob. aa-ma-execution:33 reads /please-proceed. tests/skills + frontmatter + prompt-size 886 passed.

### Sub-step 6.5: Restore refs, allowlist, ADR-0020, spec, counts, regen, review line, HARD gate
- Status: COMPLETE
- Mode: HITL
- Dependencies: Sub-step 6.4
- Acceptance Criteria:
  - the milestone criteria hold; CRITICAL_PATH_REVIEW and GATE APPROVAL written
- Result Log: Mode: HITL — run without a separate pause; Ste's review of it is pending at the §7 HARD-gate panel. M5 temporary prose restored to /commit-and-push (--full/--quick) and /git-status-smart in doc-drift-detection SKILL.md + CHECK-DEFINITIONS (enforcement matrix rows, skip protocol note) and doc-sync; release-prep and doc-auto-render stay prose (not shipped). python-quality-gates 'automatically enforced' corrected to /commit-and-push --full + /doc-sync. spec §VI Applies To names /commit-and-push. ADR-0020 amended in place (commit-and-push bullet; four carry the flag); ADR-0030 'fourth'. gstack review/document-release not referenced → not allowlisted. Counts 51/21 at every site; regen: golden +3 nodes/edges, plugin-surface.md; stamp-only README/component/io reverted; dangling pins {haiku-eval, settings} and 4 orphans unchanged, 0 DANGLING among the 11. Critical-path review line written to provenance. Gate approval not yet written (needs Ste at §7.1).

---

## Milestone 7: M6 live + minor release
- Status: COMPLETE
- Dependencies: Milestone 6
- Gate: HARD
- Audit-Profile: infra
- Critical-Path: version-pipeline
- TDD-Waiver: tooling-config
- Mode: HITL
- Complexity: 30%
- Effort: 1.2 h
- Acceptance Criteria:
  - PROBE M6 listed=git-status-smart,please-proceed flagged=commit-and-push:ok (reference.md PROBE rule 4); 5 command files deleted after md5 match (3 of them against the Step 6.0 patched md5s in reference.md); local callers patched; grep for /pre-commit-full, /pre-commit-quick and /please_proceed empty
  - on main == origin/main, the full suite and bats pass
  - RELEASE DRY-RUN REVIEWED — approved by Ste in context-log before the real run
  - git cat-file -t v0.21.0 = tag; gh release view v0.21.0 rc 0; ## Unreleased has no bullets
  - CRITICAL_PATH_REVIEW and GATE APPROVAL entries written
- Impact-Explained: README.md — changed by release.sh in the bump commit 9a539f39 (Current version v0.21.0), which reached main before this window's merge-base; see the CRITICAL_PATH_REVIEW line
- Impact-Explained: pyproject.toml — cz bump 0.20.0 → 0.21.0 in 9a539f39, on main before the merge-base (release.sh must run on main == origin/main)
- Impact-Explained: VERSION — cz version_files bump to 0.21.0 in 9a539f39, on main before the merge-base
- Impact-Explained: TODOS.md — /sole-dev-merge review notes for PR #120 and #121 (L-037) and the §6.8 W1 wording fix; no behaviour change

### Sub-step 7.0: M6 go-live; retire commit commands; patch local callers
- Status: COMPLETE
- Mode: HITL
- Dependencies: None
- Acceptance Criteria:
  - PROBE M6 line; grep empty
- Result Log: Mode: HITL — Ste chose Proceed. 5 command files md5-matched reference.md (3 patched, 2 original), backed up to ~/.claude/backups/adopt-local-skills-m7-step70-20261216T100641/, deleted. 12 caller lines patched in ~/.claude/commands/{commit-local,release-prep,release-prep-fast}.md, ~/.claude/skills/doc-auto-render/SKILL.md, ~/.claude/docs/lessons.md. Criterion grep empty (hooks/cache generated snapshots excluded, as 6.0). PROBE M6 run by Ste: git-status-smart, please-proceed listed with own descriptions, control unparsed; commit-and-push hidden by disable-model-invocation, listed in a second probe with only that flag flipped.

### Sub-step 7.1: Merge the m6 branch
- Status: COMPLETE
- Mode: HITL
- Dependencies: Sub-step 7.0
- Acceptance Criteria:
  - Ste types /sole-dev-merge; local main == origin/main with the 6.0 evidence
- Result Log: Mode: HITL — Ste chose Proceed and typed /sole-dev-merge. M6 had already merged (PR #119), so this step merged feat/adopt-local-skills-m7 (7.0 evidence): PR #120, C1 0C/0H/1M/3L, C2 0C/0H/0M/1L (notes → TODOS), CI green, main fe6c9684 == origin/main. On main: uv run pytest 4097 passed rc 0; bats tests/hooks+tests/commands 1019 ok / 0 not ok; main CI (Security Scanning, Push on main) success on fe6c9684.

### Sub-step 7.2: Release dry run, review, real run
- Status: COMPLETE
- Mode: HITL
- Dependencies: Sub-step 7.1
- Acceptance Criteria:
  - the milestone criteria hold
- Result Log: Mode: HITL — dry run approved by Ste (context-log RELEASE DRY-RUN REVIEWED, merged in PR #121 before the run); Ste then chose 'Yes — cut v0.21.0 with evals'. release.sh rc 0: bump commit 9a539f39, annotated tag v0.21.0 pushed, GitHub Release published (gh release view rc 0), ## Unreleased has 0 bullets, README Current version v0.21.0. Main CI green on 9a539f39. Evals advisory 30/31 (aa-ma-plan/artifact-names, flaky, pre-existing). Critical-path review entry written to provenance.
