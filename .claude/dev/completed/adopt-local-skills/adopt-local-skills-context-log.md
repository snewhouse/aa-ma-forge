<!-- ARCHIVED: 2026-12-16 11:32 -->
<!-- Plan: adopt-local-skills - COMPLETE -->
<!-- Total Milestones: 8 (M0-M7, all COMPLETE) | Duration: 2026-12-14 to 2026-12-16 -->
<!-- Release: v0.21.0 (annotated tag -> commit 9a539f39) on origin -->

# adopt-local-skills Context Log

## [2026-12-14] Initial Context

**Feature Request:** "What are my most used skills that I have authored that are not in aa-ma-forge (like `rigor`)? Consider moving them into aa-ma-forge. Review and triage first; rigor is a definite. AskUserQuestions, grill with docs, make no assumptions, break nothing." Invoked with /ops-mode, /rigor and /aa-ma-plan.

**Triage evidence:**
- Skill-tool and typed slash-command invocations across `~/.claude/projects/**/*.jsonl` modified since 2026-06-01: 4,257 transcripts.
- Local, non-forge items: rigor 45, double-check 44, extract-lessons 32, session-handover 30, please_proceed 16, git-status-smart 13, plan-eng-review 9 (gstack), the local config-backup skill 8, doc-drift-detection 5, plan-ceo-review 5 (gstack), plan-authoring-standards 1.
- Third-party items (gstack, graphify) are excluded.

**Grill decisions (grill-with-docs → grilling, 2026-12-14; all by Ste):**
- Q1: skills to promote: rigor, double-check, doc-drift-detection, plan-authoring-standards, session-handover.
- Q2: commands to promote (converted to skills per ADR-0020): extract-lessons, please_proceed, git-status-smart. the local config-backup skill stays local (private backup script).
- Q3: genericise for the public repo.
- Q4: one plan and one ADR, following the ADR-0019 pattern.
- Q5: back up then retire the local copies (count-verified tarball).
- Q6: feature branch + /sole-dev-merge.
- Q7: please_proceed → slim `please-proceed` (kebab name required by NAME_RE). No `git add .` and no push.
- Q8: lessons format is the forge format, with a path fallback: `docs/lessons.md`, else `.claude/docs/lessons.md`. This deliberately differs from the global self-improvement-loop rule's path. Planner's call: new entries follow the format of the target file.
- Q9: also promote the doc and commit commands (scope widened). After the closure audit:
  - Q13: release-prep and release-prep-fast are NOT shipped. They amend after cz tags (local defect, TODO), regenerate the CHANGELOG from commit subjects, and have no main guard.
  - Q14: commit-and-push, pre-commit-full and pre-commit-quick become one `commit-and-push --quick/--full` with disable-model-invocation, scoped staging, a main refusal and emit_aa_ma_footer.
  - Q15: doc-sync and doc-fix become one `doc-sync --fix`, with no CHANGELOG stubs.
  - Q16: env-var-drift is also promoted. Other leftovers become prose or detection; gstack review and document-release are allowlisted only if referenced.
- Q10: plan-authoring-standards becomes the one source; verification-standards.md becomes a pointer; IDs become PAS-01..10.
- Q11: merge and install per milestone (go-live in the next milestone's step 0).
- Q12: minor release at the end (HARD gate).
- Approach A: leaf-first clusters (alternatives B, commit cluster first, and C, one big milestone, were rejected).
- Themes: all 6. Prototype-Required: YES for M5 (commit-and-push detection and guard).
- Wave-1 follow-ups:
  - the glossary term **Promotion** is added to CONTEXT.md;
  - main was pushed (`0463e2ec..f2763d12`) with Ste's explicit yes, 2026-12-14;
  - orphans are handled with real inbound references, not by extending the pin.
- Wave-2 follow-ups:
  - the G1 private layer is a local plaintext list (`~/.claude/private-terms.txt`, mode 600) that CI skips with a stderr line; unsalted hashes were rejected as reversible;
  - terms: former employer and its projects, clients and client projects, username plus private repo. Ste's own company is not listed;
  - rigor's description is rewritten with broad triggers.

**Key planner calls (correctable):**
- doc-drift-detection is split by moving tier procedures into references/.
- commit-and-push detects checks in the order Makefile → pre-commit → pyproject/uv → package.json.
- The AA-MA plan serves as the design doc. Phase 4.5 adversarial verification replaces the brainstorming builder check.
- Optional gstack reviews (Phase 4.2) were skipped as not requested.
- The extract-lessons staging write is dropped: `extract-lessons-gate.sh` is `exit 0`, and `show-pending-lessons.sh` exits 0 when no staging file exists.

**Skill assessment (Theme 3):**
- ops-mode, rigor, aa-ma-plan, grill-with-docs and grilling, superpowers:brainstorming, plan-verification (6 angles).
- To fire during execution: impact-analysis (M3, M4), prototype (M5), bash-defensive-patterns (M4, M5 scripts), logging-and-comments, python-quality-gates, double-check (before COMPLETE), sole-dev-merge (each merge).

**Research findings:**
- 3 read-only fact-finder reports (5 skills; 3 commands; 6 more commands plus closure).
- Context7 on Claude Code skill-vs-command precedence: a skill wins over a project command; for personal commands this is unverified.
- `docs/research/adopt-local-skills-triage.md` is created in M0.

**Verification (Phase 4.5, automated):**
- rev 1: 16 CRITICALs (wave 1: 11; wave 2: 5) plus about 40 WARNINGs.
- rev 3: all CRITICALs addressed; lint-views PASS; coverage 0 undrawn. See verification.md.

**Remaining Questions:**
- Whether a personal skill shadows a same-name `~/.claude/commands` file (unverified; mitigated by retiring each file right after its PROBE).

_This log will be updated via context compaction as the task progresses._

## [2026-12-14] Milestone 0 complete
- Approved by Ste (SOFT gate). All 9 criteria verified; fences 1–4 PASS; §6.8 docs-only: 0 CRITICAL, 1 WARNING fixed.
- Decision: fence 3 runs with `GIT_CONFIG_GLOBAL=/dev/null` (CI-equivalent), because the user's global `core.autocrlf=input` breaks `test_crlf_preserved` on main too. This is environmental, not a forge bug.
- The private terms list (6 terms) is confirmed by Ste and stored locally, mode 600.

## [2026-12-14T18:52:36Z] Compaction Summary (auto-generated by hook)
- Active step at compaction: Sub-step 1.0: Merge M0; create the m1 branch
- Snapshot saved to: ~/.claude/hooks/cache/compaction-snapshots/adopt-local-skills-snapshot.md
- Note: Context compacted. Reload AA-MA files to resume.

## [2026-12-14] Decision: commit-and-push allows commits on main (amends Q14)
- Ste: "i need to be able to commit to main". The planned main refusal is dropped.
- Why: the skill is user-only (disable-model-invocation), so typing it is the ask; the global rule gates only the push to main; `/sole-dev-merge` is GitHub-only, so a refusal pointing to it dead-ends on GitLab repos.
- New design: `guard-branch.sh` becomes `branch-info.sh` (reports default branch and host: github/gitlab/unknown, dual push URLs). On the default branch the skill commits, then asks once before the push, with a host hint (`/sole-dev-merge` or `gh pr create`; `glab mr create`). The dual-remote advisory from the local command is kept.
- Out of scope: GitLab support in `/sole-dev-merge` (TODOS.md).

## [2026-12-14] Decision: fix the PR #112 helper findings inside M1
- PR #112 review (C1 + C2) found 3 MEDIUM and 5 LOW issues in `tests/skills/_private_terms.py`. Two MEDIUMs weaken G1: a skipped private layer still prints `hits=0` exit 0, and the home-path regex misses common forms.
- M1 is the first milestone to gate promoted skills with the helper, so the fixes come first: RED tests in Step 1.1, the fix in Step 1.2. Contract gains the helper, its tests and TODOS.md (the PR #112 entry is removed when fixed).
- Exit-code contract after the fix: 0 clean, 1 hits, 2 usage or unreadable input (missing path, non-UTF-8 terms file). A skipped private layer stays exit 0 (CI has no list, by design) but the summary line says `private=skipped`.

## [2026-12-14T22:36:40Z] Compaction Summary (auto-generated by hook)
- Active step at compaction: Sub-step 2.0: M1 go-live (merge, pull, install.sh, PROBE)
- Snapshot saved to: ~/.claude/hooks/cache/compaction-snapshots/adopt-local-skills-snapshot.md
- Note: Context compacted. Reload AA-MA files to resume.

## [2026-12-15] Milestone 1 COMPLETE
- Ste approved M1 (SOFT gate): 12/12 acceptance criteria, fences 1–4 PASS, §6.8 PASS_WITH_WARNINGS.
- CHANGELOG.md sole-dev-merge E2 entry: employer name replaced with "legacy convention" (G1); the old wording stays in git history.
- Next: Step 2.0, M1 go-live: Ste types /sole-dev-merge.

## [2026-12-15] Decision: PROBE control corrected (L-1315 repeat)
- First M1 probe listed `zz-control` (`name: [zz`): Claude Code's frontmatter reader is lenient, so a malformed value still loads. L-1315 already said so (2026-10-09 refinement); the plan copied its older wording.
- PROBE now: control has a line-1 HTML comment before the frontmatter; pass = each skill shows its own description and the control shows `zz-control-marker`, not its frontmatter description. Provenance line gains `descriptions=` and `control=<unparsed|parsed>`.

## [2026-12-15] Decision: extract-lessons must not lose project lessons (G3 amended)
- Ste's concern: the converted skill no longer found the old `.claude/docs/lessons-*.md` layout (still used by one local repo, with `GA-`-style prefix IDs) and skipped project lessons when no file existed.
- Ste chose "find all + ask": resolve `docs/lessons.md`, then `.claude/docs/lessons.md`, then a single `.claude/docs/lessons-*.md`; IDs keep the file's own prefix. Several `lessons-*.md` → ask which. No project file → ask: create `docs/lessons.md`, global only, or drop. Never skip silently.
- Three resolution-test cases added (RED first): prefix, ambiguous, none.

## [2026-12-15] Milestone 2 COMPLETE
- Ste approved M2 (SOFT gate): 8/8 criteria, fences 1–4 PASS (tests 3915), §6.8 0 CRITICAL / 5 WARNING (all fixed test-first) / 13 INFO.
- G3 amended mid-milestone at Ste's request: extract-lessons finds every project lessons layout and asks rather than skipping.
- Next: Step 3.0, M2 go-live: Ste types /sole-dev-merge; then install.sh and the PROBE (corrected control). The local commands/extract-lessons.md is retired only after its PROBE passes (plan risk 2).

## [2026-12-15] Decision: older lessons entry reworded (G1)
- The M2 pre-merge scan flagged docs/lessons.md L-057 (lines 139-141): 5 mentions of a former employer, already on main. Ste chose to reword on the M3 branch; history is unchanged. Line 1199 (`/home/.../`) is a placeholder, a scanner false positive, left as is.

## [2026-12-15] Decision: PAS-01..11, not ..10 (counting slip)
- The source skill has 11 checks: 10 cite lessons (L-054, 055, 058, 059, 061-066) and Vertical Slicing has none. The plan said PAS-01..10 with Vertical Slicing as PAS-10. Numbered in source order, Vertical Slicing is PAS-10 and Cross-Session Coordination PAS-11, so both criteria hold with ..11.
- Remap scope: only the 8 Contract citations. `L-054`/`L-060` in sdm.sh, aa-ma-footer.sh and pre-compact-aa-ma.sh cite the forge's own docs/lessons.md and are not touched.
- EVD map: EVD-01 = L-117 (scan every module), EVD-02 = L-118 (.env.example verified against code), EVD-03 = L-119 (integrator contract doc).
- The PR #114 MEDIUM (extract-lessons realpath -> `-ef`) is fixed here test-first, with an Impact-Explained line.

## [2026-12-15] Decision: add Milestone 3b — private-terms scan before every push
- Ste: "have the merge step scan every changed file automatically, so a slip can't reach GitHub". Answers: new M3b in this plan (guards M4–M6 merges); a missing terms list refuses the push unless SDM_PRIVATE_TERMS=none; every hit blocks (terms, home paths, e-mails).
- Design: the scanner moves to claude-code/skills/sole-dev-merge/scripts/private_terms.py (stdlib) with a --range mode reading added lines, file names and commit messages of every commit being pushed (the M2 leak was in intermediate commits); sdm.sh ship calls it before git push and fails closed on any exit other than 0. Known public-layer false positives (git@host, /home/<user>/, /home/.../) are tested not to fire.
- M3's go-live moves to Step 3b.0; M4's Step 4.0 becomes the M3b go-live (installed sdm.sh help shows the new ABORT lines).

## [2026-12-15] M3 §6.8 review dispositions
- 0 CRITICAL / 11 WARNING / 15 INFO; all warnings fixed test-first (RED 706a32a5, GREEN 6c0ba8a2) except the scope note: the PR #114 realpath fix riding on M3 is accepted (it was flagged as scheduled for M3 in TODOS and done test-first).

## [2026-12-15] Decision: renumber — the privacy scan is Milestone 4
- "Milestone 3b" failed the strict-writer heading lint (tests/test_active_plans_canonical.py: `## Milestone <int>` only; the tolerant reader admits `2a`, new plans may not). Ste chose to renumber: the scan is M4; doc cluster M4→M5, commit cluster M5→M6, release M6→M7 (headings, sub-steps, Dependencies, PROBE/LIVE lines, count progression, milestone graph regenerated).
- Earlier context-log, provenance and completed Result Log entries keep the old numbers: in them, M4/M5/M6 mean today's M5/M6/M7.

## [2026-12-15] Milestone 3 COMPLETE
- Ste approved M3 (SOFT gate): 8/8 criteria, fences 1–4 PASS (tests 3946), §6.8 0 CRITICAL / 11 WARNING (fixed test-first) / 15 INFO.
- Next: Step 4.0 (M3 go-live) when Ste types /sole-dev-merge; then Milestone 4, the private-terms scan before push.

## [2026-12-15] Step 4.4
Decision (M4, 2026-12-15): ship scans HEAD --not --remotes=origin (private_terms.py --unpushed origin), not $BASE_REF..HEAD as the AC text says. A strict superset in intent: BASE_REF can fall back to local main, whose unpushed commits a push also publishes (security review). --range BASE..HEAD stays as specified. Also from that review: sdm passes the list it checked to the scanner and requires private=active|skipped in the summary; an empty AA_MA_PRIVATE_TERMS means the default; ship ABORTs when origin's push URL differs from its fetch URL (pushurl/pushInsteadOf), since the scan trusts origin/* refs. Reproduced each in a scratch repo before fixing.

## [2026-12-15] M4 §6.8 review dispositions
- Round 1 (5 agents): 2 CRITICAL / 13 WARNING / 14 INFO. Ste accepted both CRITICALs (binary/-diff files unread; stale or re-pointed origin refs) and chose to fix all four warning groups in M4. Re-run #2 found 1 CRITICAL (non-UTF-8 PR body skipped), accepted; Ste chose "binary = hit + SDM_ALLOW_BINARY=1 per run" for compressed files. Re-run #3: 0 CRITICAL, 1 WARNING (binary-ness from git's heuristic), fixed. Loop closed there: severity fell each round and every fix was reproduced, then tested RED-first.
- Every finding was reproduced in a scratch repo before it was fixed. The scan found two literal fixture e-mails in this milestone's own test commits; the first was amended before any push.
- Left open (P3 TODOS entry): clear-text home path/e-mail in the local ABORT line, Unicode NFC/casefold, SKILL.md at its 150-line budget, first-push performance.
- Behaviour to know at go-live: a binary file (incl. latin-1 text) or LFS oid line on the branch ABORTs ship until SDM_ALLOW_BINARY=1; ship now calls `git ls-remote origin` (one network call) and refuses when origin is unreachable or has more than one URL.

## [2026-12-15] Milestone 4 COMPLETE
- Ste approved M4 (SOFT gate): 8/8 criteria; fences 1–4 PASS (tests 3991, impact unexplained=0, diagram edges=1 phantom=0); §6.8 3 rounds — 3 CRITICAL accepted and fixed, final security re-run 0 CRITICAL. Double-check (quick): Partially verified, one Question (F1, below).
- Decision (F1, go-live): the installed /sole-dev-merge is pre-M4 until install.sh runs after the merge, so the M4 merge itself is not guarded by the new scan. Ste chose: run the branch's scanner by hand (`--unpushed origin`) right before typing /sole-dev-merge, and merge only if clean. Added to Sub-step 5.0's acceptance criteria.
- Next: Milestone 5 (Step 5.0 go-live, then the doc cluster) — Dependencies: Milestone 4.

## [2026-12-15] Step 5.0
Step 5.0 go-live done 2026-12-15. The installed skills point at ~/.local/share/codemem-plugin-wt, not this checkout, so go-live meant moving that worktree to main (Ste approved), then install.sh. The PR #116 push itself already ran the new scan, because inside the forge sdm.sh runs the branch's own copy.

## [2026-12-15] Milestone 5 §6.8 — dispositions (Ste)
- Round 1: code-reviewer 2C/7W/5I, security-auditor 0C/4W/5I, tdd-sequence PASS (0C/0W/2I), context7 0/0/0, future-proofing 0C/1W/7I.
- CRITICAL `grep -c … || echo 0` (reproduced: X="0\n0", the test errors, Tier 2 "CHANGELOG Behind", Tier 3b install checks and Tier 5 empty INDEX never fire): **Accepted** — fix test-first, running the shipped procedure blocks against fixtures.
- CRITICAL TODOS.md outside the Contract Files: **Disputed** — G5 sdm side effect plus Ste's own request, explained by an Impact-Explained line; fence 4 unexplained=0.
- WARNINGs: Ste chose to fix all four groups in M5: (1) Tier 6 sources repo code: say so, drop `scripts/doc-counts.sh`, ask before sourcing; (2) analyser hardening: control chars in JSON, `--since` validation, git errors not hidden, header claims; (3) Tier 1 paths with spaces; (4) consistency: Quick-mode `/doc-sync --fix`, one owner for Tier 7, CHECK-DEFINITIONS points to the procedure instead of repeating bash, P8 count, test_tier1.sh comment and silent FAIL branch, BREAKING CHANGE footers.
- Round 2 (2026-12-15): 0 CRITICAL. 5 new WARNINGs (tag-name option injection, three Tier 2 matching bugs my rewrite introduced, a stale docstring) fixed test-first in 3e0c8173/5faa8700 without a third review round: the fix is covered by 4 new tests that reproduce each finding; the 4 INFOs are recorded in impl-review.md and left as is.

## [2026-12-15] Milestone 5 COMPLETE
- Approved by Ste (SOFT gate, 9/9 criteria). Fences at the final HEAD: diagram edges=1 phantom=0; tests passed=4058; impact changed=19 unexplained=0 (API-Break declared for surface_allowlist.EXTERNAL).
- §6.8: two rounds; round 1 CRITICAL `grep -c || echo 0` accepted and fixed, TODOS scope CRITICAL disputed (G5); all 17 WARNINGs across both rounds fixed test-first; INFOs recorded in impl-review.md.
- Before approval, the --unpushed scan caught a literal fixture e-mail in a test commit; Ste approved a local rewrite (fixup + autosquash; mapping in provenance; backup branch kept). L-085 sharpened with the trigger and the check (Ste's yes).
- Next: Milestone 6, Step 6.0 — Ste types /sole-dev-merge for this branch, then install.sh and the LIVE/PROBE checks for doc-drift-detection and doc-sync.

## [2026-12-15] Step 6.1
6.1 prototype verdict: detect-checks.sh keeps printing every kind in contract order; commit-and-push SKILL.md runs only the first kind's lines and lists the rest as information (Ste, 2026-12-15), because pre-commit commonly already wraps ruff and running every line duplicates work.

## [2026-12-16] M6 §6.8 round 1 dispositions and a Contract clarification
- C1 accepted (Ste): `/commit-and-push` now stages before it checks, because `pre-commit run` checks only staged files; formatter edits are re-staged on the same paths.
- Contract clarification: `branch-info.sh` prints `default=<yes|no|unknown>` (was yes|no). Round 2 tightened it: with origin/HEAD unset, `yes` only on main or master and `unknown` on any other branch (a local main no longer hides a develop default); the skill asks before pushing on `yes` or `unknown` (W2, Ste chose to fix). Still never refuses a commit.
- `detect-checks.sh` without uv.lock prints `python -m <tool>` (W1).
- `--full`'s doc gate is quick mode (Tier 1-2); the docs no longer claim it blocks on AA-MA (W4).
- New guards: SKILL.md's stated order equals the script's emit order (test_adopted_skills); README's slash list equals the foundations slash table (test_doc_counts).

## [2026-12-16] GATE APPROVAL: Milestone 6: M5 live + commit cluster (commit-and-push, git-status-smart, please-proceed)
- Gate: HARD
- Approved by: Ste (AskUserQuestion, 2026-12-16)
- Criteria verified: 12/12 checkable before approval (this approval is the 13th)
- Evidence: TESTS_VERIFIED passed=4097; IMPACT_VERIFIED unexplained=0; DIAGRAM_VERIFIED phantom=0; PROTOTYPE verdict-changes-plan NO; CRITICAL_PATH_REVIEW doc-count-drift; §6.8 PASS_WITH_WARNINGS (C1 fixed); double-check Partially verified (approval pending, hooks/cache exclusion accepted)
- Accepted as is: /doc-fix grep excludes ~/.claude/hooks/cache (generated snapshots); round-2 fixes tested but not re-reviewed (two-round rule); CLAUDE.md:55 count stays manual
- Decision: APPROVED

## [2026-12-16] Milestone 6 COMPLETE
- Ste approved at the HARD gate. Lesson L-086 recorded (HITL Result Logs never claim a review before it happens).
- Next: Milestone 7 (M6 live + minor release). Dependencies: Milestone 6. Starts when Ste types /sole-dev-merge for feat/adopt-local-skills-m6.

## [2026-12-16] M7 step 7.1 — m7 branch merged; PROBE rule for user-only skills
- Step 7.1's heading says "Merge the m6 branch", but M6 had merged as PR #119. Ste chose to merge feat/adopt-local-skills-m7 (7.0 evidence + PR #119 TODOS) through /sole-dev-merge: PR #120, main fe6c9684.
- PR #120 C1 MEDIUM: the first PROBE M6 line put commit-and-push under listed= though only a flag-flipped copy listed it. Fixed by a corrected provenance line and reference.md PROBE rule 4 (flagged=<name>:ok); the M7 criterion now reads flagged=commit-and-push:ok.

## [2026-12-16] RELEASE DRY-RUN REVIEWED — approved by Ste
- Command: scripts/release.sh minor --headline "local skills promoted into the forge: doc-sync, commit-and-push, git-status-smart, please-proceed and more" --dry-run (on main fe6c9684 == origin/main, clean tree), rc 0.
- Plan shown: v0.20.0 → v0.21.0; CHANGELOG '## Unreleased' → '## v0.21.0 (2026-12-16)'; README Current version line with that headline; tag v0.21.0; increment MINOR.
- Unreleased notes reviewed: Added (M1 rigor/double-check, M2 session-handover/extract-lessons, M3 plan-authoring-standards/env-var-drift, M5 doc-drift-detection//doc-sync, M6 commit-and-push/git-status-smart/please-proceed), Changed (PR #118 sole-dev-merge model-invocable), Security (M4 private-terms scan).
- Approved by: Ste (AskUserQuestion, 2026-12-16: "Approve — headline as dry-run"). The real run is a separate ask (it pushes main and the tag).

## [2026-12-16] GATE APPROVAL: Milestone 7: M6 live + minor release
- Gate: HARD
- Approved by: Ste (AskUserQuestion, 2026-12-16)
- Criteria verified: 4/5 checkable before approval (this approval completes the 5th)
- Evidence: PROBE M6 (flagged=commit-and-push:ok); 5 commands retired after md5 match, grep empty; main fe6c9684 pytest 4097 + bats 1019/0; RELEASE DRY-RUN REVIEWED committed in 0ae06842 before the release commit 9a539f39; v0.21.0 annotated tag + published Release, main CI green; CRITICAL_PATH_REVIEW version-pipeline; DIAGRAM_VERIFIED phantom=0; TESTS_VERIFIED passed=4097; IMPACT_VERIFIED unexplained=0; §6.8 PASS_WITH_WARNINGS; double-check Partially verified (approval pending)
- Accepted as is: advisory evals 30/31 (aa-ma-plan/artifact-names flaky, pre-existing); 7.1 heading left as "m6 branch" (explained); CHANGELOG has no Unreleased heading until the next change
- Decision: APPROVED

## [2026-12-16] Milestone 7 COMPLETE
- Ste approved at the HARD gate. v0.21.0 released. All milestones M0–M7 of adopt-local-skills are COMPLETE.
- Next: /archive-aa-ma adopt-local-skills (Ste's call).
