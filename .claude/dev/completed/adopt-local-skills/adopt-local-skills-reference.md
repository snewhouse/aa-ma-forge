<!-- ARCHIVED: 2026-12-16 11:32 -->
<!-- Plan: adopt-local-skills - COMPLETE -->
<!-- Total Milestones: 8 (M0-M7, all COMPLETE) | Duration: 2026-12-14 to 2026-12-16 -->
<!-- Release: v0.21.0 (annotated tag -> commit 9a539f39) on origin -->

# adopt-local-skills Reference

_Immutable facts. Load first. Last Updated: 2026-12-14._

## Repo state at planning
- Repo: aa-ma-forge (PUBLIC on GitHub). Base commit `f2763d12`; main was pushed 2026-12-14, so main == origin/main.
- Live install target: `~/.local/share/codemem-plugin-wt` (a detached worktree, ADR-0025). `scripts/install.sh` advances it to **local** main and links from it. A branch is never live.
- `install.sh` backs up a real dir at `~/.claude/skills/<name>` to `~/.claude/backups/aa-ma-forge-<ts>/` (`cp -a`), then replaces it with a symlink (install.sh:179-190, 226-253, 300-306). It never touches regular files in `~/.claude/commands/`.
- `/sole-dev-merge`: `disable-model-invocation: false` since PR #118 (2026-12-15): the model may run it when Ste asks to merge; before that Ste typed it. It merges via a GitHub PR, fast-forwards local main, and **deletes the branch** (sdm.sh:294-296). It needs a clean tree (sdm.sh:87).
- Skills: 40 dirs in `claude-code/skills/` (plus `FORKS.json`); 13 slash entry points. Next ADR number: 0030.
- `CLAUDE.md` is gitignored (`.gitignore:2`). Edit it locally; it is never a Contract row.

## Sources (14 rows; md5 at 2026-12-14, `~/.claude/` relative)

| # | Source | Target skill | Kind | Files and md5 |
|---|---|---|---|---|
| 1 | skills/rigor | rigor | Promotion | SKILL.md `1e1ac7d08e67a545d60d2c72eaa22cdc` |
| 2 | skills/double-check | double-check | Adaptation | SKILL.md `d32f703ed837d82503dc5f24dac2c288`; references/report-template.md `39c63fa95e7c22481ff19b6b62cbb2e1` |
| 3 | skills/session-handover | session-handover | Promotion | SKILL.md `fac4af73960dbb2d702cf387eac8b81c`; references/template.md `8d94e6f096babe4c6742f443722da495` |
| 4 | commands/extract-lessons.md | extract-lessons | Promotion | `6608a1ddbfb04d9b5e2ab786a78f5fe5` |
| 5 | skills/plan-authoring-standards | plan-authoring-standards | Promotion | SKILL.md `702a570970be29cbcbc40df8384b4158` |
| 6 | skills/env-var-drift | env-var-drift | Promotion | SKILL.md `1d0110f84b3a334527a3d374fb7b6e09` |
| 7 | skills/doc-drift-detection | doc-drift-detection | Promotion | SKILL.md `f904c611446e42ece8c232c10b0199bf`; CHECK-DEFINITIONS.md `f5c7bf2fc49399f7e4443e214ae25e66`; scripts/analyze-skip-history.sh `1adbed491edbeddd70ec45e0be224fb6`; tests/test_tier1.sh `7867af1072c813ab3ffe6713abeedbec`; tests/fixtures/{DEPENDENCIES.md `3c14425c9b994b4448d9e5bc6f59b0a3`, MIGRATION.md `2e9029023537b66da58aea2876f33368`, README.md `74d424d075b2c9514662387e14220895`, pyproject.toml `add92d7dc2a4c2b4e65bfbb58380cc5b`} |
| 8 | commands/doc-sync.md | doc-sync | Promotion (merged) | `141206ba6920f84b1af8c2439c83d190` |
| 9 | commands/doc-fix.md | doc-sync | Promotion (merged) | `d93cd1f7399f87309733c79e053f5055` |
| 10 | commands/commit-and-push.md | commit-and-push | Promotion (merged) | `2394eba734d3cc80bd6c308bcc294e67` |
| 11 | commands/pre-commit-full.md | commit-and-push | Promotion (merged) | `632186d8fae50968282a78feb28489b9` |
| 12 | commands/pre-commit-quick.md | commit-and-push | Promotion (merged) | `e72e365e57885de9c9825cebb421177f` |
| 13 | commands/git-status-smart.md | git-status-smart | Promotion | `48a77500c2f3476fe2f1b83f986423dc` |
| 14 | commands/please_proceed.md | please-proceed | Promotion | `0ca96b56b6e8f11c9a40d94b57c3df78` |

Patched in Step 6.0 (2026-12-15, Ste: "Patch all callers"; `/doc-fix` → `/doc-sync --fix`); the M0 tarball keeps the originals. M7 retires these by matching the **patched** md5s:
- commands/commit-and-push.md `690cd62b4ab917763d726661bbab070c` (was 2394eba7…)
- commands/pre-commit-full.md `0d507d814fb1011fa9014d164bd2e275` (was 632186d8…)
- commands/git-status-smart.md `8b76b267f1d35d4cc9b3a4541c576c1e` (was 48a77500…)
- Pre-patch backup: `~/.claude/backups/adopt-local-skills-m6-step60-20261215T212637/`.

Also backed up in M0 but not promoted (they are local files patched later): `commands/{commit-local,release-prep,release-prep-fast}.md` and `skills/doc-auto-render/`.

## double-check upstream (Adaptation evidence)
- Local clone: `~/.claude/plugins/marketplaces/cc-marketplace/plugins/double-check/commands/double-check.md`, 18 lines, md5 `61a291dd842e99fea5084896e98553d4`, author "Robert S" v1.0.0.
- Repo: `ananddtyagi/claude-code-marketplace` @ `b643305146890bda9b2e694d2c42206ae4d0a4df`. No licence is stated in the file or at the root.
- No shared sentences were found in the 2026-12-14 audit. M1 adds the 8-word shingle check.

## Count sites (skills / slash entry points)
| Site | Form | Test |
|---|---|---|
| `SECURITY.md:11` | "N skills directories" + a sorted name list | test_doc_counts, test_security_md_asset_lists_match_disk |
| `docs/spec/claude-code-foundations.md:93` | `### Skills (N)` + per-skill rows; `### Slash commands` table (:73) | test_foundations_count_headings_match_disk |
| `README.md:214-229` | the "All slash commands" list (names must be shipped skills) | test_readme_slash_names_are_shipped_skills (subset only) |
| `README.md:232+` | the `### Skills` table, one row per skill | none: manual |
| `CLAUDE.md:55` (gitignored) | "N skills — M are /slash entry points" | none: manual, local |
| `CHANGELOG.md` | `## Unreleased` (created in M1) | none |

Progression of skills / slash entry points: 40/13 → M1 42/15 → M2 44/17 → M3 46/17 → M4 46/17 → M5 48/18 → M6 51/21 (renumbered 2026-12-15: the privacy scan is M4).

## Tests that gate this work
- Frontmatter/size: `tests/test_frontmatter_at_top.py` (NAME_RE kebab; name == dir; description in third person, ≤ 1024 chars, no "you"); `tests/test_prompt_size.py` (SKILL.md ≤ 500 lines; references/*.md > 100 lines need a TOC).
- Invocation flag: `tests/skills/test_model_invocation_list.py` (EXPECTED = {aa-ma-share, execute-aa-ma-full, archive-aa-ma} since PR #118; the value may be absent, `true` or `false`; sole-dev-merge sets `false` explicitly).
- Surface: `tests/codemem/test_plugin_surface.py`:
  - `test_orphans_are_the_named_set_and_no_errors`: orphans pinned to {aa-ma-search, aa-ma-execution, complexity-router, debugging-strategies};
  - `test_every_allowlisted_external_is_still_referenced` (:118);
  - the dangling pins: DANGLING = {haiku-eval}; command dangling = {settings}.
- Counts: `tests/test_doc_counts.py`. It reads README, SECURITY, foundations and quick-reference; **not** CLAUDE.md.
- CI bats globs (`.github/workflows/security.yml:227-241`): `tests/hooks/` (recursive), `tests/commands/sdm/`, `tests/commands/*.bats`, `tests/commands/secops/`. pytest: `uv run pytest tests`. shellcheck: every `*.sh` (security.yml:27).
- Regen: `scripts/regen-generated.sh` rewrites `docs/architecture/` and `tests/golden/plugin-surface.json`.

## PROBE (G6 live proof; defined once)
1. `readlink -f ~/.claude/skills/<name>` must start with `~/.local/share/codemem-plugin-wt/claude-code/skills/`.
2. Isolated load probe (L-1315):
   - `P=$(mktemp -d)`
   - `mkdir -p "$P/.claude/skills"`
   - `cp -rL ~/.claude/skills/<name> "$P/.claude/skills/"`
   - add a control: `$P/.claude/skills/zz-control/SKILL.md` whose frontmatter is NOT on line 1 (line 1 is `<!-- zz-control-marker -->`). A malformed value such as `name: [zz` still loads (lenient reader, L-1315), so it is no control;
   - Ste runs, from `$P`: `! claude -p --setting-sources project --strict-mcp-config "For every skill available to you, print its name, a tab, then its description verbatim, one per line." < /dev/null`. A nested `claude -p` is denied in-session.
   - Pass: each `<name>` is listed with its own description, and `zz-control` (if listed) shows the marker comment as its description, proving its frontmatter was not parsed.
3. Provenance: `PROBE M<n> readlink=<ok|fail> listed=<names> descriptions=<ok|fail> control=<unparsed|parsed>`.
4. A skill with `disable-model-invocation: true` is left out of the model's list by design, so step 2 cannot list it. Probe it on a copy whose only change is that flag set to `false` (check with `diff`), and record it as `flagged=<name>:ok`, not under `listed=` (added in M7 after the PR #120 review).

## Lessons format (G3)
- Forge `docs/lessons.md`: `## L-NNN (YYYY-MM-DD) — title`, then **Pattern:** / **Rule:**, newest first (latest L-084).
- Global `~/.claude/docs/lessons.md`: `### L-NNNN: title` under `## <Category>` sections. The body is mostly **Rule:** (526 entries) vs **Prevention rule:** (11). IDs repeat (L-1353 twice), so the next ID = max + 1.
- Live hooks: `extract-lessons-gate.sh` is `exit 0`. `show-pending-lessons.sh` exits 0 when `~/.claude/hooks/staging/lessons-pending.json` is absent (it is), so it is safe to drop the staging write.

## Forge citations to remap in M3 (G4)
`goal-condition-synthesis/SKILL.md:36`, `verify-plan/SKILL.md:144`, `understand-codebase/references/PLAYBOOK-CONTRIBUTE.md:28`, `plan-verification/SKILL.md:11`, `plan-verification/references/angles-1-5.md:8,48,148`, `plan-verification/references/verification-standards.md:18-35,48`.

## doc-drift-detection original `## ` headings (split oracle, M5)
Suppression Markers · Modes · Detection Procedure · Output Structure · Integration Notes. SKILL.md is 516 lines (cap 500). The shellcheck findings in tests/test_tier1.sh are SC2038 :63, SC2155 :76 and SC2015 :167-168.

## Branches
`feat/adopt-local-skills-m0` … `-m6`, one per milestone (sdm deletes each on merge). Prototype: `prototype/commit-and-push-detect`.

## Research files
- `docs/research/adopt-local-skills-triage.md` — which local skills to promote and why (Valid-Through: 2027-06-14), created in M0.

Architecture View: see plan.md §13
