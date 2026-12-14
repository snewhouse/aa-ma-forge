# aa-ma-sync Context Log

## 2026-12-13 Initial context

**Feature request:** a single `aa-ma-sync <step>` command that writes the Result Log, provenance and context-log and makes the commit in one go, replacing the scratch `rl.py`. Evidence: xetabase-toolkit retro 2026-12-13, 73 of 255 commits were chore (29%), provenance.log changed 140 times against 47 source commits.

**Key decisions (Stephen):**
- 2026-12-13: fold the sync into the code commit.
- 2026-12-13: safe writes as a Python port plus parity test.
- 2026-12-13: nothing staged outside the task directory → refuse unless `--aa-ma-only`.
- 2026-12-13: scope = CLI + step-skill text + rule; `/execute-aa-ma-milestone` not edited.
- 2026-12-13: defaults 1-7 accepted; all six engineering themes; automated verification.
- 2026-12-14: dirty AA-MA files before a step are included; exact rollback; partially staged file refused.
- 2026-12-14: the tool runs the installed security hook itself before any write.

**My calls (for Stephen's veto at approval):** see plan.md "My calls".

**Verification:** Wave 1 (angles 1-4) and Wave 2 (angles 5-6) run; all CRITICALs fixed in plan revisions 2 and 3. Report: aa-ma-sync-verification.md.

**Remaining questions:** none open; plan awaits Stephen's approval before any code.

## 2026-12-14 Plan approved

- Stephen: "approved, /execute-aa-ma-milestone Milestone 1". Plan revision 3 and the "My calls" list accepted without veto.
