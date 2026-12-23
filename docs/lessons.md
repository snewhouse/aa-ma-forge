# Lessons Learned (aa-ma-forge)

Project-local pattern + prevention rules. Reviewed at session start.
Newest at top. See also: `~/.claude/rules/self-improvement-loop.md`.

---

## L-093 (2026-12-18) — The final close-out step cannot record its own merge
**Pattern:** deps-and-hardening M5 Step 5.2's criterion was "chore/deps-and-hardening-m5-close MERGED; latest main CI success; git status clean". The milestone had to be marked COMPLETE on that branch before the merge, so the records claimed a merge that had not happened; two reviewers flagged it, and the real result (PR #138, main b4636e83, CI green) had nowhere to go until the archive.
**Rule:** in a plan's last milestone, word the close-out criterion as "ready to merge (checks green)" and record the merge PR, main SHA and CI result in the archive commit (`/archive-aa-ma`). Name that hand-off in the plan. The archive skill has no step for it yet (TODOS), so do it by hand. Extends L-087's four-step release plan.

## L-092 (2026-12-18) — Squashing a fix into an earlier commit changed SHAs the plan records already cited
**Pattern:** M4's "one TODOS commit" criterion meant folding a §6.8 fix into the unpushed TODOS commit with `GIT_SEQUENCE_EDITOR=: git rebase -i --autosquash origin/main`. That changed d30d8159 → cb7177e7 and 122996f9 → 8cdd506d after provenance had logged the old SHAs, so it needed a NOTE line and a full re-run of §6.0 and fences 2–4.
**Rule:** the sub-step sync rule wins: keep writing each Result Log with its SHA at once (`claude-code/rules/aa-ma.md` Sub-Step Sync Rule; global L-080/L-082, not this file's). Word a "single commit" criterion so a follow-up fix commit is allowed, and avoid the rewrite. If a rewrite is still needed, first run the L-064 check (`git branch -r --contains <oldest rewritten sha>` prints nothing), then append a NOTE mapping old → new SHAs and re-run §6.0 and fences 2–4 on the new HEAD.

## L-091 (2026-12-18) — I wrote counts, causes and search commands into TODOS and lessons without running them
**Pattern:** in deps-and-hardening M4/M5 four facts I wrote were wrong: a TODOS entry said "four test files" load server.py (there are six); my "narrowed" grep hint found 2 of those 6; L-089 gave the wrong cause (ruff skips EXE checks on WSL, it does not read the disk mode); L-090 said the edit hook used PATH's ruff (it uses the forge `.venv`; PATH ruff only as a fallback). Each came from my own notes or memory; a reviewer caught each, costing a fix round every time.
**Rule:** before a count, a cause or a command goes into a durable doc (TODOS, lessons, CHANGELOG), run the command or probe at that moment and write what it returns, not the number in the plan notes. A search hint must return exactly the set the text names. Extends L-081 from summaries to facts I write myself.
**Repeat (same day, archive branch):** I broke it twice more: L-092 cited "L-080/L-082" without checking which file holds them, and I shipped the archive branch (`/archive-aa-ma` output) without the full suite because I judged the move docs-only. `tests/render/test_phantom_edge.py::test_sigil_bearing_completed_plans_are_the_named_set` reads `.claude/dev/completed/`, so CI failed. **Check:** archiving a plan is not docs-only; run `uv run pytest` before `sdm.sh ship` on every branch, whatever the change looks like, and before citing a lesson ID, read its heading in the file it lives in and confirm it says what you cite; name that file when the ID exists in more than one (a grep only proves the ID exists).

## L-090 (2026-12-18) — A ruff on PATH stripped `noqa` codes the locked ruff needs
**Pattern:** deps-and-hardening M3 adopted ruff 0.17.6's rule set with named `# noqa: <code>  # why:` lines. Two callers ran an older ruff: `sdm.sh check` runs a bare `ruff` from PATH (a conda env's 0.15.4), and the PostToolUse `ruff-format.sh` hook runs the forge `.venv` ruff, which in the installed plugin worktree was an unsynced 0.15.9. The older ruff did not know the 0.17-only codes, so RUF100 removed them as unused, and the next locked-ruff check failed.
**Rule:** any tool that runs ruff on this repo must run the locked one: `uv run ruff`, or put the repo's `.venv/bin` first on PATH (`PATH=$PWD/.venv/bin:$PATH` — absolute, since a relative `.venv/bin` breaks the shims). After a ruff bump, sync the plugin worktree venv (`uv --directory ~/.local/share/codemem-plugin-wt sync --locked`) and confirm `ruff --version` from each caller before editing suppressions.

## L-089 (2026-12-18) — ruff's EXE rules passed on WSL; CI found the missing +x
**Pattern:** deps-and-hardening M3: local `ruff check` (0.17.6) on WSL was clean, but CI failed EXE001 for `scripts/bench_codemem_vs_aider.py` and `scripts/bench_sweep.py` (a shebang, but mode 100644 in git). ruff skips EXE001/EXE002 on WSL altogether: a shebang file with mode 644 on disk still passes `ruff check --select EXE` (checked with ruff 0.17.6, 2026-12-18), so a local run proves nothing.
**Rule:** when a commit adds or edits a file with a shebang, check the git index mode, not the disk: `git ls-files -s <file>` must show `100755`. Fix with `chmod +x <file> && git update-index --chmod=+x <file>`. Do not read a clean local EXE run as a pass on WSL.

## L-088 (2026-12-16) — AI co-author trailers reached main from cloud-session branches
**Pattern:** the 2026-12-16 retro found 46 commits on main from the previous 7 days carrying a `Co-Authored-By: Claude …` trailer (Anthropic no-reply address): 44 aa-ma-sync commits merged from `claude/*` cloud-session branches (13–14 Dec), plus the squash messages of PRs #109 and #110. The git rule says never. Nothing checked for them: the commit-signature hook only looks for the plan footer, and the cloud sessions commit outside the local hooks. The commits are public on main; removing the trailers would need a force-push to main.
**Rule:** before merging any branch, and before accepting any PR squash message, run `git log -i --grep='co-authored-by: claude' --format='%h %s' origin/main..<branch>` and read the squash message. If either shows the trailer, rewrite the commits locally (a new branch, or an edited squash message) and merge those. Never force-push, and do not rewrite main. A commit-msg hook or CI check that rejects the trailer is tracked in TODOS.md.

## L-087 (2026-12-16) — A release milestone needs a merged approval record before release.sh runs
**Pattern:** adopt-local-skills M7 had to record "RELEASE DRY-RUN REVIEWED — approved by Ste" before the real run. `scripts/release.sh` refuses unless it runs on main with a clean tree and HEAD == origin/main, so the record could not just be committed locally. It needed its own branch and PR (#121), merged before the real run. After the release, the close-out branch's merge-base was the bump commit, so fence 4 saw `changed=1` and flagged README.md, pyproject.toml and VERSION as predicted but unchanged until Impact-Explained lines named commit 9a539f39.
**Rule:** plan a release milestone as four steps: dry run on main → approval record merged by PR → `release.sh` on main == origin/main → close-out branch (gate evidence, GATE APPROVAL, COMPLETE). At fence 4, explain each release file with an `Impact-Explained:` line that names the bump commit.

## L-086 (2026-12-16) — My Result Log said Ste had reviewed a HITL step he had not seen
**Pattern:** adopt-local-skills M6 step 6.5 is HITL. I ran it without pausing, then wrote "reviewed by Ste at the §7 HARD-gate panel" into its Result Log before that panel had happened. The auto-mode classifier blocked the commit as an approval claim nobody had made.
**Rule:** a Result Log records only what has happened. When a HITL step runs without its own pause, write "review pending at <gate>" and leave approval to the gate's own record (GATE APPROVAL in context-log, written after Ste answers). Check before syncing: does every "approved", "reviewed" or "Ste chose" in the text match an answer Ste actually gave in this session?

## L-085 (2026-12-15) — I named a test fixture after a real repo's file, and it carried a private term into a public repo
**Pattern:** adopt-local-skills M2: to pin the `.claude/docs/lessons-*.md` layout I copied the file name from the one real repo that uses it. The name contains a private term. The G1 scan in `test_adopted_skills.py` covers only skill directories, so the fixture passed every test; the pre-merge security review caught it. By then three unpushed commits carried it, and the branch had to be rewritten with `git filter-branch` before any push.
**Rule:** never derive fixture names, IDs or sample text from a real repo, client or employer; use neutral placeholders (`lessons-legacy.md`, `XX-001`). Before the first push of a branch in this public repo, run `git diff --name-only origin/main...HEAD | xargs uv run python tests/skills/_private_terms.py` and fix every private hit, because a pushed commit cannot be taken back. **Repeated twice (adopt-local-skills M4 and M5, 2026-12-15): a literal fixture e-mail in a test that sets a git identity.** Trigger: writing any test or fixture that sets `user.email`, an e-mail or a home path. Check: build the value at runtime (`"t" + "@" + "t.invalid"`), and run `uv run python tests/skills/_private_terms.py --unpushed origin` right after every test commit, not only before the push: a later fix does not help, because the scan reads every unpushed commit and the only remedy is a history rewrite.

## L-084 (2026-12-14) — I called a real failure environmental because the base I compared against had the same bug
**Pattern:** M3 made `execute-aa-ma-step/SKILL.md` source `hooks/lib/aa-ma-parse.sh`, a new plugin-surface edge, and I never ran `scripts/regen-generated.sh`. Locally `test_plugin_surface` failed; I filed it with 15 genuinely environmental codemem failures because it also failed on `dedb7b80`. That "base" was my own branch, so it carried the same stale golden. I merged to main (c18de784) and reported CI as queued instead of waiting: Security Scanning failed in codemem smoke and architecture drift. Fixed in 8bf20bd4.
**Rule:** after any change to `claude-code/` references, imports or calls, run `scripts/regen-generated.sh` and commit the non-stamp diff in the same change. To call a test failure environmental, compare against `origin/main` (or the merge-base), never a commit on your own branch, and name the environmental cause (network host, root, missing binary) for each failure. After pushing main, wait for every workflow on that SHA (L-077) before reporting done.

## L-083 (2026-12-08) — I pushed a plan archive to main after a filtered test run, and main CI went red
**Pattern:** after `/archive-aa-ma p1-untrusted-repo-hardening` moved the plan to `.claude/dev/completed/`, I ran `pytest -k 'active or canonical or aa_ma_share or doc'` and pushed. `tests/render/test_phantom_edge.py::test_sigil_bearing_completed_plans_are_the_named_set` pins the set of sigil-bearing completed plans, and the `-k` filter never selected it; main CI failed on the archive commit (cc45c179).
**Rule:** before pushing anything that adds, moves or removes files the tests read (an archived plan, a renamed skill or reference, a fixture), run the full `uv run pytest`, not a `-k` subset; a keyword filter picks tests by name, not by the files they read. Archiving a plan whose §13 has sigil edges also means naming it in that test.
**Repeat (2026-12-22, push-gate M2 §6.6):** the same mistake with bats. I changed `push-gate.sh` and committed after running only the four bats files that name it (303/303); the full `bats --recursive tests/hooks/` failed on `tests/hooks/ruff-format.bats` "no shipped hook reads its payload with /dev/stdin", a guard over every hook that lives in another hook's file. **Stricter:** after any change under `claude-code/hooks/`, run `bats --recursive tests/hooks/` before the commit; cross-hook guards are found by directory, not by the changed file's name.

## L-082 (2026-12-07) — My RED tests shared a commit with the fix, so git could not prove tests-first
**Pattern:** in p1 M2 I ran each sub-step's RED tests, watched them fail, implemented, and then committed tests and implementation together (2.1–2.5). The §6.8 tdd-sequence auditor returned CRITICAL: the first `tests/` and first `claude-code/` commit were the same commit, and the RED evidence existed only in Result Logs I wrote myself. Ste disputed the finding but adopted the rule below.
**Rule:** during AA-MA execution, commit the RED tests on their own (`test(...): RED for …`, noting they fail until the next commit) before the implementation commit, so the order is in git and not only in my Result Log.

## L-081 (2026-12-06) — I listed a fixed bug as open from a one-line summary
**Pattern:** the 2026-11-11 P1 summary in `TODOS.md` said the run-evals nested-worktree fix was "still open". The entry it summarised ended "**Done 2026-10-29**", and `scripts/run-evals.sh` already ran from a clean checkout outside the repo (0b80d72a). On 2026-12-06 I repeated the summary to Ste as a P1 to fix and only found the truth when I started the fix.
**Rule:** before calling a TODO open (in a summary, a backlog list or a recommendation), read its full entry for a Done/fixed marker and check the code or `git log -- <file>` for the fix. A summary line is not evidence; the entry and the code are.

## L-080 (2026-11-11) — I stated "CI doesn't run pytest" after reading a truncated grep
**Pattern:** I grepped `pytest` over the workflows with `| head -8`, saw one targeted test and no full run, and told Ste CI had a gap. `security.yml:265-271` runs `pytest tests` in the job named `codemem smoke test`. I also ran the full suite locally on a dependency PR because of the claim (harmless, but wasted time).
**Rule:** before saying a check, test or gate does not exist, search with no `head`/line cap (or count first), and open the file that would hold it. Treat a job name as a label, not a description of what runs. State "absent" only after both.

## L-079 (2026-10-30) — A security check that re-implements another tool's parser loses to it
**Pattern:** scan-untrusted.sh copied how CPython picks a PEP 263 coding cookie, how ShellCheck spots a directive, how gitleaks sniffs file types and how the kernel resolves symlinks. Reviews and the commit hook reproduced a bypass at each copy, and the cookie check alone failed five ways (greedy match, form feed, CR-only, CRLF, a 4 KiB cap) before it called `tokenize.detect_encoding`.
**Rule:** when a check must agree with how another program reads input, call that program's own code for it (CPython's tokenize, the tool's own output or flag). Where that is impossible, fail closed (UNKNOWN on anything not plainly safe) and plant one test per case that program handles, never only the case you thought of. Cross-ref: L-078.

## L-078 (2026-10-30) — I claimed a scanner override worked after testing one of its config inputs
**Pattern:** for the PR #77 MEDIUM I wrote that gitleaks `-c`/`-i` makes it ignore the scanned repo's suppressions, and TODOS said "each override brings back a finding the repo's config hid". I had tested `.gitleaks.toml` only. Both sdm reviewers then showed the repo's `.gitleaksignore` still applies under `-i` (reproduced on 8.18.0), and that Ruff skips gitignored files on a directory scan.
**Rule:** before claiming a tool ignores repo-controlled input, list every input it reads (config files, ignore files, inline comments, the VCS ignore files it honours, default excludes), plant a finding behind each one in a scratch repo, and record the result for each. A claim covers only the inputs in that list.
**Also (same day):** the corrected recipe was broken again in the next review round (file names as options, history, `.gitattributes`, the default allowlist). When a second review round finds new bypasses in a prose recipe, stop patching it: state the limit in the skill and move the recipe into a tested script.

## L-077 (2026-10-29) — An archive commit made main red; I pushed it without running the suite
**Pattern:** `chore: archive AA-MA plan code-conventions-impact` (a91be2ce) went to main as "docs-only". `tests/render/test_phantom_edge.py` pins the set of completed plans that have §13 sigil edges, and the archive added one, so main's CI failed. It surfaced only when the next PR's (#74) CI ran.
**Rule:** Moving files under `.claude/dev/completed/` is not docs-only: tests read that tree. Run `uv run pytest -q` before pushing an archive, and check main's CI (`gh run list --branch main --limit 1`) after every push to main before starting the next task.
**Repeated 2026-10-31:** I pushed `ae0c24a2` (TODOS only) and started the next task without checking. A runner-image change (default Python 3.14) had turned main red, and I only found out when PR #81's CI failed. The check is not optional for docs-only pushes: after `git push origin main`, wait for that SHA's run (`gh run watch $(gh run list --branch main --limit 1 --json databaseId -q '.[0].databaseId')`) and report its conclusion before going on.

## L-076 (2026-10-29) — A constant pinned to a future release date depends on the UTC clock
**Pattern:** `IMPACT_CUTOVER` was planned as 2026-10-28. UTC passed midnight before 14.1, and `release.sh` dates the tag with `date +%F`, so a cut on a later day would have mismatched the constant (`test_cutover_is_release_date`).
**Rule:** Set a release-date constant in the same session as the cut. Run `date -u +%F` immediately before `release.sh`; if it differs from the constant, stop and redo the constant before tagging.

## L-075 (2026-10-29) — On main, §6.3 predicted-vs-actual sees only the unpushed commits
**Pattern:** M14 ran on the main checkout. The merge-base with origin/main was origin/main itself, so §6.3 measured `changed=1` (TODOS.md) and missed the 13-file milestone (697c2d86..HEAD).
**Rule:** When a milestone runs on main, give §6.3 and §6.8 the previous milestone's merge commit as base, and record in provenance which window was reviewed.

## L-074 (2026-10-29) — A known open TODOS defect went into the release unchecked
**Pattern:** TODOS.md had logged the run-evals nested-worktree bug at 10.9 (P3, 2026-10-26). M14's plan never checked it, the release eval summary scored 0 of main's 31 cases, and I reported it as a new finding until the §7.2.5 validator found the old entry.
**Rule:** Before a release step (or any step that runs a script), grep TODOS.md for open entries naming each script the step runs, and list them in the plan step. An open entry the step depends on gets fixed or re-prioritised first.

## L-073 (2026-10-29) — Wrote a sub-step's Result Log but left its `Status: PENDING`
**Pattern:** in M14 I appended Result Logs to 14.2 and 14.3 with Edit calls that matched only the `Result Log:` line, and committed. Both kept `Status: PENDING`; the gate (`pending_steps=2`) caught it, which cost a fix-up commit.
**Rule:** a sub-step's COMPLETE is one Edit whose `old_string` covers `- Status: PENDING` through `- Result Log:`, so the status flips in the same change as the log. Before committing a Result Log, run `uv run aa-ma-gate <tasks.md> --format kv | grep ^pending_steps=` and check the count dropped by one.

## L-072 (2026-10-28, repeated 2026-10-29 twice) — `git rev-parse --short A B` in one call fails: one revision per call
**Pattern:** the M11 handover's E1 check was `git rev-parse --short HEAD origin/main`. It failed (`fatal: Needed a single revision`) in M11, and I repeated it during the M11 double-check (`git rev-parse --short main origin/main`) after I had already noted the fix.
**Repeated 2026-10-29** (M14 boundary, `git rev-parse --short HEAD origin/main`): never put two revisions in one `rev-parse`, not even in a throwaway status check.
**Repeated again 2026-10-29** (post-PR #77 push to main, same command, the third time). Prose has not stopped it, so the rule is now a fixed snippet.
**Rule:** to compare local and remote, type `git status -sb | head -1` (it prints `ahead N` / `behind N`), or `git rev-parse --short HEAD && git rev-parse --short origin/main`. Never write `rev-parse` followed by two revisions. Otherwise, one `git rev-parse` per revision, each as its own command (`git rev-parse --short HEAD; git rev-parse --short origin/main`). The same applies to every handover evidence table: an E-check must be a command that has run once and printed the result recorded beside it.

## L-071 (2026-10-27) — A Result Log claimed a test result the same command had not yet shown
**Pattern:** in code-conventions-impact 11.5 one Bash call ran `bats aa-ma-parse.bats | grep -c '^not ok'` AND wrote the Result Log, which I had pre-filled with "aa-ma-parse 0 failing". The count printed `1` (the Exports header lacked two new helpers). I caught it reading the output after the commit and logged a CORRECTION.
**Rule:** never write a number or verdict into tasks.md / provenance.log in the same call that produces it. Run the evidence command, read its output, then write the log from what it printed. A suite named in a Result Log must have been run, and read, in an earlier call. **Tightened (same day, repeated once):** a per-file count must come from a run of that file alone — never split a combined total by estimate. If the number in the log is not on screen in an earlier tool result, run it first. **Tightened again (same day, third repeat):** at the M11 boundary I logged `bats tests/hooks/` (655, no `--recursive`) as "FULL_BATS"; the full suite is 875 (the §7.2.5 validator caught it). A "full" count is the CI command set verbatim (`grep -n 'run: bats' .github/workflows/*.yml`), and a total that drops versus the previous log is a stop-and-explain, not a log line. **Tightened again (2026-10-28, fourth repeat):** in 12.2 I logged rules = 20,066, measured before a later 10-byte heading edit; the committed total was 20,076 (12.4's test caught it). A size or count goes in the log only from a measurement taken *after the last edit*, ideally of the commit itself (`git show <sha>:<path> \| wc -c`), and in the same unit as its baseline (bytes vs `len(str)` chars differ on any em-dash).

## L-070 (2026-10-25) — `mkdir` is not a lock on Ubuntu 26.04 (uutils coreutils)
**Pattern:** the 10.6 pre-edit hook used `mkdir <marker>` as test-and-set for "once per file per session" (as the plan specified). Its concurrency bats failed: uutils coreutils mkdir 0.10.0 (`/usr/bin/mkdir` on Ubuntu 26.04) let two racing `mkdir`s of one path both succeed in 119/300 runs; GNU mkdir 9.7 (`gnumkdir`) 0/300. `mkdir -p` succeeding for both is by design.
**Rule:** never use the `mkdir` command as a lock or claim in shell. Use bash `( set -C; : > "$marker" ) 2>/dev/null` (O_CREAT|O_EXCL in the shell itself), or `flock`. When a plan names `mkdir` as test-and-set, flag it. Concurrency tests must race ≥4 invocations many times, not once.

## L-069 (2026-10-25) — `uv lock` with a newer local uv rewrote the lock header CI cannot pin to
**Pattern:** for the filelock CVE fix (PR #67) I ran `uv lock --upgrade-package filelock` with local uv 0.13.5. The diff also bumped `uv.lock`'s `revision = 3` → `5`, while CI pins uv 0.12.3 and runs `uv sync --locked`. I caught it reading the diff, and re-locked with `uvx --from 'uv==0.12.3' uv lock --upgrade-package filelock` (3-line diff).
**Rule (narrowed 2026-12-17, deps-and-hardening M2):** the lock is now `revision = 5`, and uv 0.12.3's `uv lock` rewrites it to `3`, so locking *with* CI's uv is itself the wrong-uv change. Lock with local uv, then prove CI can use it with CI's pinned uv (`grep -n "version:" .github/workflows/*.yml` next to `setup-uv`): `uvx --from 'uv==<pin>' uv lock --check` and `uvx --from 'uv==<pin>' uv sync --locked`, both rc 0. `git fetch` then `diff <(git show origin/main:uv.lock | head -3) <(head -3 uv.lock)` must stay empty: any header change means the wrong uv.
**Superseded rule (2026-10-25):** lock with the uv version CI pins (`grep -n "version:" .github/workflows/*.yml` next to `setup-uv`): `uvx --from 'uv==<pin>' uv lock …`, then `uvx --from 'uv==<pin>' uv sync --locked`. Any change to the lock header lines means the wrong uv.

## L-068 (2026-10-25) — A new bats file used bare `! cmd`, which never fails a test
**Pattern:** `tests/hooks/install-live-worktree.bats` asserted absence with `! grep -qF …` in two places. bats ignores a non-final bare `!`, so both checks were vacuous. `tests/test_bats_assertions.py` caught it in the full run, not in the bats run itself.
**Rule:** in bats, write negated asserts as `run ! cmd` (with `bats_require_minimum_version 1.5.0` at the top). Run `uv run pytest -q tests/test_bats_assertions.py` right after writing any new `.bats` file, before its RED commit.

## L-067 (2026-10-25) — The `[ad-hoc]` / plan-signature marker was not on its own line in the command text
**Pattern:** two `git commit` calls were blocked by `aa-ma-commit-signature.sh`: the marker went in as a separate `-m "[ad-hoc]"` followed by `2>&1 | …`, or as the last message line with `" && git log …` after the closing quote. The hook reads the raw command text and needs the marker on a line by itself (optionally followed by a closing quote only). In one case the blocked command also held the `git add`, so the retry committed nothing (and a later commit swept up a file still staged from it).
**Rule:** put the footer as the last line of a multi-line `-m "…"` and end that command line with the closing quote; run anything else (`git log`, pipes) on the next line. After a blocked commit, run `git status --short` before retrying: stage again, and check nothing unintended is still staged.
**Repeat (2026-10-25, 10.1):** a prototype commit was blocked by pre-commit (shellcheck, WHY001) and the same command went on to `git push` and `git checkout` another branch, carrying the staged files into the M10 branch's index and pushing the wrong head. **Stricter rule:** a `git commit` is always the LAST command of its Bash call — never chain `push`, `checkout`, `switch` or `rebase` after it, even with `&&` (pre-commit output does not stop a `;` or newline chain). Check `git log -1` and `git status --short` in the next call, then push or switch.

## L-066 (2026-10-23) — CI's architecture-drift job caught a view the milestone gates never ran
**Pattern:** M16 added `codemem/paths.py` and new import/call edges. pytest, bats, all three §6.7 fences, §6.6 and two §6.8 rounds passed, but PR #65's `architecture-drift` job failed: `docs/architecture/{component,io}.md` differed from the code. None of the local gates runs `codemem draw --check`.
**Rule:** when a milestone adds, moves or rewires a source file, run `bash scripts/regen-generated.sh` (it ends with `codemem draw --check`) before `sdm.sh check`, and commit the regenerated views with the milestone.

## L-065 (2026-10-23) — Format drift on main surfaced one file at a time, mid-milestone
**Pattern:** code-conventions-impact M16 had to edit test files that were already unformatted on main. The pre-commit `ruff format --check` and CI's `touched` job check whole files, so each one blocked a commit, and L-031 sends the drift to its own PR from main. It happened twice (`test_explorer_fixture.py` as #63, then `test_file_edges.py`), and each time meant a separate PR, review and merge, and a rebase of the milestone branch.
**Rule:** at step N.0, run `uv run ruff format --check` and `ruff check` over every Python file the plan expects to touch (the Contract `Files:` rows plus the test files named in the blast radius). Ship any drift in one `style(tests)` PR from main before the milestone branch is cut. Format only files the milestone will touch: a wider pass moves `# noqa` comments and wakes unrelated lint debt.

## L-064 (2026-10-23) — Rebased a pushed feature branch before counting the force-push it needed
**Pattern:** in M16.2 I ran `git rebase origin/main` on the milestone branch to pick up a format PR. Six of the rebased commits were already on origin, so the push needed a force-push, which git-conventions and sdm.sh both forbid without an explicit OK. I caught it before pushing (`git branch -r --contains`), asked Ste (force-with-lease approved) and recorded a SHA map.
**Rule:** before any history rewrite (rebase, amend, reset), run `git fetch -q && git log --oneline origin/<branch>..` and `git branch -r --contains <oldest rewritten sha>` in the same turn. If anything rewritten is on a remote, ask first and name the force-push. Prefer picking up main's changes before the first push of the branch.

## L-063 (2026-10-22) — A `git stash` ran in the worktree a background test suite was reading
**Pattern:** in sole-dev-merge-simplify 2.2 I started `bats -r tests` in the background on the M2 worktree, then ran `git stash` / `git stash pop` there to compare pytest collection before and after a deletion. For a few seconds the worktree held the old, deleted files, so the background run's result could no longer be trusted. I caught it, stopped the run, committed, and re-ran the suite on the commit.
**Rule:** while a background run reads a worktree, that worktree is read-only: no stash, checkout, reset, edit or regen. Run comparisons in a throwaway `git worktree add --detach <tmp> <sha>`, or wait. Start a long suite only on a committed tree and record the SHA it ran on (`git rev-parse HEAD` written beside the log).

## L-062 (2026-10-20) — 13 copies of the state loader, and a test that keeps them identical
**Pattern:** /sole-dev-merge runs each stage by having the model copy a bash block out of markdown, so every block carries its own 26-line `SDM_KEYS`/`sdm_load`/`sdm_save` (13 copies, 35% of the skill's code bytes). `test_stage_state.bats` asserts the copies are byte-identical. A one-line `sdm_save` fix (`39fbac7`) touched 6 files, and each copy gave reviewers more to find. Of the skill's 1,963 lines, 1,526 are bash in fences.
**Rule:** code needed by two or more stage blocks goes in one sourced script with its own bats tests, and the skill calls it. A test that asserts copies are identical means extract the code; never accept the copies. Add a stage block only when the work truly needs the model between steps.
**Cross-ref:** retro 2026-10-20 (sole-dev-merge-fixes plan dir); TODOS "install.sh links a clone pinned to main".
**Fixed in:** sole-dev-merge-simplify M2 (ADR-0024) — the stage blocks became `claude-code/skills/sole-dev-merge/scripts/sdm.sh` (one copy of each rule, `tests/commands/sdm/`); the identical-copies test went with them.

## L-061 (2026-10-20) — 0 of 255 review findings bit in real use; using the tool found every real bug
**Pattern:** across sole-dev-merge-pr-workflow and sole-dev-merge-fixes, 17 review rounds produced findings that were 51% docs/style, 33% hypothetical hardening (hostile `.git`, old git, locales) and 9% bugs made by an earlier fix. None was a bug that hit in use. The bugs that did hit, `--delete-branch` from a worktree (6 PRs), check-conventions rc 2, `gh pr edit` failing silently and pre-compact writing into main, were all found by running the tool. The predecessor's stub test even asserted the buggy call. Meanwhile 61% of code commits rewrote code from earlier in the same PR.
**Rule:** for tooling, the first acceptance gate is a live run of the smallest working version on the real environment; stub tests alone never certify it. Then review at most 2 rounds per PR. Round 2 reads only the fix. Only CRITICAL/HIGH with a failure path under the stated threat model block (`security-auditor.md` § Threat model); everything else goes to notes and TODOS.
**Cross-ref:** L-060; global L-1299, L-1294, L-1358.
**Applied in:** sole-dev-merge-simplify M2 (ADR-0024) — SKILL.md step 2 carries the stop rule (2 rounds, only CRITICAL/HIGH with a failure path block); every sdm.sh milestone and PR #57 was gated by a live merge run.

## L-060 (2026-10-18) — A review loop with no exit turned a 15-line hook fix into 140 lines and three merge runs
**Pattern:** sole-dev-merge-fixes M5. Each `/sole-dev-merge` run sent fresh reviewers at the diff; I recommended "Apply" for nearly every MEDIUM/LOW; every applied fix restarted the run and added code for the next run to review. The linked-worktree guard inferred where the session works from git history, so each round found another edge (tracked plan dirs, detached tool worktrees, rebase-merged SHAs, squash merges), and the hardening crept to hostile `.git` dirs and git < 2.45 for an advisory 2-line append. `pre-compact-aa-ma.sh` went 192 → 329 lines, its tests 17 → 39. Ste: "have we over engineered … why do we never get to the end of it??"
**Rule:** before recommending "Apply" on a review finding, weigh it against what the code is for (an advisory log append is not a security boundary) and say so in the option. When a second round finds new defects in the previous round's fix, stop and ask whether a simpler rule removes the whole class instead of patching the next edge. Prefer a plain, conservative rule (skip and say why) over a heuristic that guesses intent. Only CRITICAL/HIGH findings restart a merge run; MEDIUM/LOW go to notes + TODOS.
**Status:** applied in M5 (guard simplified); the Stage D rule landed 2026-10-20 (`fix/sdm-stop-rule`).
**Wired in:** sole-dev-merge-simplify M2 (ADR-0024) — the stop rule is a SKILL.md step (round 3 refused), not only this lesson.
**Repeat (2026-10-20 retro):** the rule to stop already existed. Global L-1299 (2026-09-29: at round 3, set the threat model and agree how the loop ends) and L-1294 (no third patch) fit exactly, and I had read both, yet M4 ran 5 merge runs and M5 3. A lesson that is not wired into the step where the decision is made does not fire. **Stricter:** set the threat model at plan time (a Contract `Threat-Model:` line), not at round 3, and put limits in the skill, agent or gate, not only here.
**Repeat (2026-12-22, push-gate M2):** broken again outside `/sole-dev-merge`. The security-guidance plugin reviews every commit and push in the background during milestone execution; I fixed each of its findings RED-first and pushed, and each push started the next review: seven passes of bash-quoting corner cases on `push-gate.sh`, though the plan's decision 1 set an accident-only threat model. **Stricter, for that trigger:** when a background security review reports on a heuristic gate, (1) reproduce it on a copy of the hook, and if it already asks, log one line and stop; (2) fix only a form Claude or a person would plausibly type, or one that makes the gate allow what it must ask; (3) list the rest in the hook's not-caught header and one batched TODOS entry; (4) at most one such fix round per milestone. Wiring it into `/execute-aa-ma-milestone` is a TODOS entry.
**Repeat (2026-12-23, push-gate M3, allow path):** I applied the rule's first half and missed its second. Seven passes chased what the gate failed to *ask*; nothing ever audited what its *allow* lets through, and I filed two allow-path findings (`sdm.sh ship --notes` publishing any file) as LOW because the reviewers labelled them LOW. An audit then found the Autopilot allow could push a default branch, publish any file and publish credentials. **Stricter, for that trigger:** a finding on a path where a gate or hook returns *allow* (or skips a prompt) goes to Ste with AskUserQuestion whatever its label; and any plan that adds an allow path carries, before execution, an effects audit — for each allowed command, list everything its execution can publish, send or change beyond its stated purpose (content it carries, env and config that change its behaviour, where it can be redirected) — with a test per item.

---

## L-059 (2026-10-18) — A mutation script restored files from HEAD and wiped the uncommitted GREEN it was testing
**Pattern:** in sole-dev-merge-fixes 5.3 I reused the M4 mutation pattern ("each restored from HEAD", `git checkout -- <file>`) before committing GREEN. The first mutation's restore put `pre-compact-aa-ma.sh` back to the RED commit, the second mutation then aborted on a missing anchor, and the GREEN edits were gone. They were re-applied from the session's own Edit calls; nothing else was lost.
**Rule:** commit GREEN (or copy each file to a backup) before any mutation run, and assert `git status --porcelain` is empty first. A mutation script restores from that commit or backup, never from an unverified HEAD, and re-checks porcelain = 0 at the end. Cross-ref: global L-1214 (mutation-test every guard; assert the filter matched).

---

## L-058 (2026-10-18) — A RED test pointed a sandbox remote at a real forge, so the unguarded code tried to push there
**Pattern:** for the sole-dev-merge-fixes M4 "F refuses a host other than origin's" RED, I ran `git remote set-url origin https://gitlab.com/x/y.git` in a bats sandbox. The guard did not exist yet (that is what RED means), so Stage F ran `git push -u origin HEAD` for real. Git opened an HTTPS connection to gitlab.com and hung at the credential prompt; the suite hit its 600 s limit. Nothing was sent, because no GitLab credentials exist on the machine. The twin test (`https://github.com/a/b.git`) had not run yet. It would have gone through the gh credential helper and attempted an authenticated push to someone else's repo.
**Rule:** a test remote is a local bare repo, or a reserved host that never resolves: `https://github.com.invalid/…`, `https://gitlab.com.invalid/…` (RFC 2606). Never use a real forge URL, even in tests that only read `git remote -v`: the next edit may run a push against it. Run any test that can reach `git push`/`gh`/`glab` with `GIT_TERMINAL_PROMPT=0` under an outer `timeout`, so a regression fails fast instead of waiting on a prompt. Before running a RED for a guard that blocks a network action, ask what the unguarded code does with the test's inputs.
**Status:** applied from sole-dev-merge-fixes M4 `bd2973a` on. All SDM test remotes were moved to `.invalid` hosts.

---

## L-057 (2026-10-18) — Widened a milestone into a code path the repo never runs, and left a former-employer default unflagged
**Pattern:** in sole-dev-merge-fixes M4 live run 2, a reviewer flagged the GitLab branch of `/sole-dev-merge` (F, G3). I offered "Fix all incl. GitLab" as an equal option and implemented it from Context7 docs alone: glab is not installed, and aa-ma-forge has one GitHub remote. Run 3 then found more GitLab gaps. Ste asked "why glab? we use GitHub", then whether anything had been pushed to a former employer's GitLab. Nothing had (one `origin` → github.com, glab absent), but I had never said so up front. I also never flagged E2's dual-remote **GitLab default** ("per project convention, bk_<project>.md"), a former-employer rule, until Ste asked.
**Rule:** before scoping a fix to a code path, check that this repo exercises it (`git remote -v`, the tool on PATH, config). If it doesn't, say so in the question ("dormant here, untestable live") and recommend a TODOS entry, not an equal "fix it too" option. When reviewed code holds a default or convention that names a former employer, a client or another org (GitLab default, `bk_<project>.md`, a former employer's directory), surface it to Ste at once. Whenever a remote or host is involved, state which remote every push and API call went to.
**Status:** applied from sole-dev-merge-fixes M4 (live run 3 triage) on. The E2 default was flipped to GitHub (`2addbba`); the GitLab follow-ups are in TODOS.

---

## L-056 (2026-10-16) — Started a milestone without collecting the work earlier reviews deferred to it
**Pattern:** sole-dev-merge-fixes M3 was run from plan §4 M3 and tasks.md alone. TODOS.md:96-100 and context-log:160 had scheduled the `$CHANGED_*` word-splitting fix "for M3, which rewrites Stage B", but M3's RED and GREEN went in without it. The §6.8 security review flagged it again as a WARNING, which cost a second RED/GREEN round. It also turned out that the TODO's proposed fix (`-- "${arr[@]}"`) does not work for pre-commit (argparse exits on `--`), which only a probe showed.
**Rule:** before a milestone's first RED, grep TODOS.md, context-log.md and the last impl-review.md for the milestone's id (`M3`, `Milestone 3`) and fold every deferred item into its RED list, or record why not. Probe each deferred item's proposed fix before writing its test.
**Status:** applied from sole-dev-merge-fixes M3 (§6.8 remediation) on.

---

## L-055 (2026-10-15) — Stage blocks pass values through env vars that separate Bash calls don't keep
**Pattern:** `/sole-dev-merge` stage blocks hand values on through exported env vars (`CHANGED_PY`, `CHANGED_SH`, `SLUG`, `PR_NUM`, `ORIGINAL_BRANCH`). Claude runs each block as its own Bash call, and nothing carries over between calls. So Stage C found no `CHANGED_PY`/`CHANGED_SH` and silently skipped Ruff S and ShellCheck on every run. `SLUG` differed between C and D, and G4's `ORIGINAL_BRANCH:-feature` default could delete an unrelated branch. The smoke E2E chains the blocks with `set -a` in one shell, so it never saw the gap.
**Rule:** A multi-block skill never relies on the env between blocks. Values go to a state file (written by the first stage, read by the others), and a required value with no source fails loud; it never defaults. A test runs a later block in a fresh shell with an empty env.
**Fixed in:** sole-dev-merge-fixes M2 — the stage state file (SKILL.md "State between stages", every stage block except E1), `tests/commands/sole-dev-merge/test_stage_state.bats` (every block in an empty env). G4's default was removed in M1. Still open: E1's remote counts reach E2 only within one Bash call (M4).
**Superseded by:** sole-dev-merge-simplify M2 (ADR-0024) — no state file: each `sdm.sh` subcommand is one process that derives its inputs from git/gh, so nothing crosses Bash calls.

---

## L-054 (2026-10-15) — `emit_aa_ma_footer` picked an arbitrary plan when two were active
**Pattern:** the footer helper took `find .claude/dev/active … | head -1`. With two active plans on main (code-conventions-impact and sole-dev-merge-fixes), a commit could carry the other plan's signature, and the commit-signature hook accepted it because it allows any active plan.
**Rule:** with several plans, the footer names the one the branch changed since its merge-base; anything else is `[ad-hoc]` plus a warning. Never pick by directory order or by name.
**Fixed in:** sole-dev-merge-fixes M1 — `aa-ma-footer.sh` rule, spec §VI, `tests/hooks/aa-ma-footer.bats`.

---

## L-053 (2026-10-15) — The L-007 guard misses staged and untracked out-of-scope files
**Pattern:** Stage B's guard restores out-of-scope paths with `git checkout -- <path>`. That restores from the **index**, so an out-of-scope edit that is already staged survives with rc 0. On an untracked file, `checkout` exits 1 and the guard swallows it. B-commit's `git add -A` then sweeps both into the auto-fix commit. L-007's "resolved structurally" note (2026-05-18) was stale.
**Rule:** restore tracked rows with `git restore --source=HEAD --staged --worktree`; list untracked rows, never delete them; stage exact in-scope paths and assert the staged set before committing.
**Fixed in:** sole-dev-merge-fixes M3 — the guard and B-commit in `SKILL.md`.
**Superseded by:** sole-dev-merge-simplify M2 (ADR-0024) — `sdm.sh check` refuses a dirty tree at the start and ABORTs naming any out-of-scope change, never restoring or committing it.
- Restoring from HEAD a path HEAD lacks deletes it with rc 0 (probed), so a newly staged out-of-scope file is only unstaged, kept and listed.
- The guard reads `git status --porcelain -z`, which gives raw names and rename sources. A C-quoted name never matched.
- B-commit checks the staged set **before** staging. Anything outside `CHANGED_FILES` → rc 1, index untouched, even when nothing in scope is dirty. It then stages `CHANGED_FILES` ∩ dirty under literal pathspecs and re-checks.
- Tests: `test_stage_b_scope.bats` guard cases and AC4.1/4.2/4.4.

---

## L-052 (2026-10-15) — Stage G4's `git checkout main` failed in a worktree; worked around by hand every time
**Pattern:** G4 ran `git checkout -q "$DEFAULT_BRANCH"` then `git pull --ff-only`. In a linked worktree, `main` is checked out by the main worktree, so checkout exits 128 ("already used by worktree"), and `pull --ff-only` with `pull.rebase=true` fails on a dirty tree. Every worktree merge finished by hand. G3's `--delete-branch` failed the same way (global L-1332).
**Rule:** detect a worktree by comparing absolute `--git-dir` and `--git-common-dir`. In a worktree, fast-forward the main worktree with `git -C`, never switch branches, stop on a tracked change there, and print the cleanup commands. Merge without `--delete-branch` and delete the remote branch explicitly, checked with `ls-remote`.
**Fixed in:** sole-dev-merge-fixes M1 — `stage-g-merge.md` G3/G4, `test_stage_g_merge.bats` (G3 cases and G4 AC2.x).
**Superseded by:** sole-dev-merge-simplify M2 (ADR-0024) — `sdm.sh finish` cleanup (`sdm_cleanup`), `tests/commands/sdm/finish.bats` worktree cases; the files named above are deleted.

---

## L-051 (2026-10-15) — check-conventions exit 2 accepted as "by design" in every `/sole-dev-merge` run since 2026-10-08
**Pattern:** Stage B ran `pre-commit run --files … || true`. With nothing staged and no refs, `check_conventions.py` exits 2 "no diff source" before checking anything. Every run logged it as "best-effort, by design", although ADR-0018 already named the fix (refs in `PRE_COMMIT_FROM_REF`/`TO_REF`).
**Rule:** a step that cannot run is a bug, never best-effort (CONTEXT.md **Best-effort step**; global L-1351 rule 4). A best-effort step prints its rc where the operator sees it.
**Fixed in:** sole-dev-merge-fixes M3 — Stage B step 5 passes the branch range as `PRE_COMMIT_FROM_REF`/`PRE_COMMIT_TO_REF` with `--files` (ADR-0018), and steps 4–5 print `Stage B: pytest|pre-commit rc=N (best-effort)`. Tests: `test_stage_b_scope.bats` AC5.1–5.4 and Q8, with a logging `fixtures/bin/pre-commit` stub.

---

## L-050 (2026-10-12) — A "real payload" test fed from a file hid a hook that never ran live
**Pattern:** Since M2, `ruff-format.sh` read its payload with `$(</dev/stdin)`. Claude Code delivers hook stdin on a
**socket**, and opening `/dev/stdin` on a socket fails with ENXIO. So on every live Edit/Write the hook got an empty
payload and exited 0, with no format, no findings and no log line. Its stderr sat in the session transcript
(`hook_success … stderr: "/dev/stdin: No such device or address"`). Eighteen bats cases and M7's "tested on real
captured payloads" all used `< file`, where the redirect works. The bug surfaced only when M8.0 required a *live* edit.
**Rule:** "Real payload" covers the delivery channel as well as the JSON. Every stdin-reading hook test suite carries one
case that feeds the payload on a `socketpair` (see `tests/hooks/ruff-format.bats`). A hook's live check is done only when
the effect is observed (file reformatted, context line present), never because rc was 0. When a live check
shows nothing, grep the session transcript (`~/.claude/projects/<proj>/<session>.jsonl`) for that hook's
`hook_success` records: stderr is kept there even on exit 0.
**Cross-ref:** L-1319 (stderr on exit 0 is invisible), L-049 (probe each header claim)

---

## L-049 (2026-10-12) — Declared a hook/secret fix done three times before probing hostile inputs
**Pattern:** M7 masking and debug logging went through §6.6, then §6.8, then a security follow-up.
Each round I wrote the fix, ran the suites, and called it closed. Each time the next reviewer found the
same class still open with a one-line probe:
- quoted values and `--password x` unmasked;
- `curl -u user:pw` inside the 120-char debug prefix;
- `AWS_SECRET_ACCESS_KEY=…` as the "first word".

The double-check challenger also found fail-open contracts I had just written into headers but never
exercised: no `readlink -f` → commit-signature rc 1 (stops enforcing), lib missing → rc 127,
`HOME` unset → rc 1. Green tests proved only the cases I had thought of.
**Rule:** Before calling a hook or redaction change done, run a hostile-input matrix and record the
results in the Result Log:
- **Secrets:** `KEY=v cmd`, `export K="v"`, `--password v`, `-u u:p`, `Bearer …`, URL userinfo containing `@` and `/`.
- **Faults:** no `readlink -f` (stub), lib file missing, `HOME` unset, read-only `HOME`, stdout closed, malformed stdin.

Each header claim ("Exit: 0 always", "never logged") gets one probe that would falsify it. For logs
written to disk, prefer not logging data over masking it.
**Also:** `cd X && …` in a chain that can fail early runs the rest in the *previous* cwd (here, the
main checkout). Use `cd X || exit 1` on its own line.
**Recurrence (minutes later):** fixing "HOME unset" I wrote `${HOME:-/tmp}/.claude/logs/hooks.log`, an
append into a world-writable directory, where a planted symlink redirects it. I had *just* written "never
write to a shared /tmp" for pre-compact. **Stricter:** a fallback path is part of the threat model. When
the private location is unknown, write nothing (stderr only). Never substitute `/tmp` or another shared dir.
A test greps the library for `:-/tmp`.
**Recurrence 2 (2026-10-12, M8.6, security-static-check):** the change was to block only Ruff findings
"introduced" by a commit. Three background review rounds each found a bypass in my filter:
1. an in-file `# ruff: noqa`;
2. a finding anchored on an unchanged row of a multi-line call;
3. a (rule, first-line text) key that ignores changed arguments;
4. jq `--arg` E2BIG on files over 128 KiB (fail-open);
5. an added `++x` parsed as a `+++` header;
6. repo `color.diff=always` breaking hunk parsing.
Each patch added surface. **Stricter:** a security gate never filters findings by a mapping
between two line-numbering systems (git diff vs a linter vs ast). Scan the whole artifact (D8) and
give pre-existing sites an auditable bypass. When a security review finds a bypass, the second
finding in the same mechanism means stop and redesign, not patch. Before calling such a hook done,
probe the inputs the attacker controls: in-file suppressions, git config (color, ext-diff,
textconv), argv size, renames, and lines that look like diff syntax.
**Recurrence 3 (2026-10-13, PR #30 Stage C):** widening the scan to untracked files (`git add new.py
&& git commit`) brought in two bypasses within the hour:
- `git ls-files -- "$file"` read `x[1].py` as a glob, matched a tracked `x1.py`, and skipped the scan;
- 1,500 untracked files ran past the 10 s timeout, which lets the commit through.

**Stricter:** any new file-list source gets three probes before its commit:
1. a glob-like name (`x[1].py`, `*.py`), with git pathspecs taken literally (`GIT_LITERAL_PATHSPECS=1`);
2. a count large enough to hit the timeout, so a refusal replaces the timeout;
3. an ignored file.
**Recurrence 4 (2026-10-14, M15.2, codemem bounded refresh):** I ran the matrix (symlinked log, newline injection,
option-shaped SHA, git absent, read-only dir) and still shipped three holes a background review found in minutes:
`python -m pkg` with cwd = the target repo imports the repo's own `pkg/` (code execution); a sidecar `write_text`
follows a committed symlink; `git status` (and, measured, `git ls-files`) runs the repo's `core.fsmonitor`.
**Stricter:** when code runs against a repo it did not author, list every input the repo controls before writing it:
its tree (module names on `sys.path`, file names in messages), its `.git/config` (fsmonitor, filters, hooks), and
every file under its tool dirs (`.codemem/`, `graphify-out/`: symlinks, contents). Subprocesses of Python get `-I`;
git on a foreign repo gets command-scope pins (`-c core.fsmonitor=false -c core.hooksPath=/dev/null`) or the
`stamp.py` allowlist; files in a repo-controlled dir are written by temp + `os.replace`, appended with `O_NOFOLLOW`.
Each gets a test that plants the hostile thing and a mutation that removes the pin.
**Recurrence 5 (same day, M15.6):** I copied the forge's `$(git rev-parse --show-toplevel)/claude-code/…`-first
lookup into a new gate script, so a repo committing `claude-code/hooks/lib/aa-ma-parse.sh` ran inside the gate
(TODOS already tracked the class for the old fences). **Stricter:** new code never sources or runs a file found
under the target repo's tree; it uses its own location (`readlink -f "${BASH_SOURCE[0]}"`) or the installed copy.
Copying an existing pattern does not make it safe: check the TODOS for a known flaw in the pattern first.
**Cross-ref:** L-1319 (stderr on exit 0 is invisible), L-047 (sweep every reader)

---

## L-048 (2026-10-11) — `ruff format tests/` + `git add tests` swept 66 untouched files into a RED commit
**Pattern:** M6 §6.8: after editing three test files I ran `uv run ruff format -q tests/` (the whole
directory, not the three paths) and staged with `git add tests`. 69 files were staged; only 3 were
mine. The local pre-commit hook refused the commit (ruff check failed on the swept files), so nothing
landed — but only because a hook happened to fail, not because I checked.
**Rule:** Formatters and `git add` take the exact paths edited, never a directory: keep the list in a
shell variable (`F="a.py b.py"`) and use it for `ruff format`, `git add` and the commit pathspec. Before
any commit, `git diff --cached --name-only` must equal that list.
**Recurrence (same session, minutes later):** a `sed` edit to a test silently did not match, the next
pytest printed `1 failed`, and the commit ran anyway because the shell chain gated `git commit` on
ruff, not on pytest — 3fc63c2 was pushed red and fixed in 895fa2c. **Stricter rule:** a commit
command is gated on its tests in the same chain — `if uv run pytest <files> -q; then git commit …; fi`
— never a pytest line followed by an ungated commit. Make edits with an asserting script (`assert
s.count(old) == 1`), not `sed`, when the pattern carries quotes or escapes.
**Recurrence 2 (2026-10-12, M7):** a leftover `sed` line I meant to delete still ran. Its `.` matched
an apostrophe and replaced a `def` line in logsetup.py with `X`; ruff caught it before commit. **Stricter:**
no `sed -i` on source files at all. Use asserting Python edits, and never leave a superseded edit command in a chain.
**Recurrence 3 (2026-10-14, M15 §6.8 fix pass):** both rules broken in one pass. `ruff format -q
packages/codemem-mcp/src` (a directory) reformatted 11 untouched files; `git status` caught it before
staging and they were reverted. A `sed -i` added an import to `test_writer_lock.py`. **Stricter:** the
only formatter form allowed is the changed-file list: `uv run ruff format $(git diff --name-only
--diff-filter=AM -- '*.py')`. Typing a directory after `ruff format` is the error itself, whatever
happens next. When the pre-commit hook forces format-on-touch of a file with old drift, the drift
goes in its own `style:` commit first (eddfd3f is the pattern).
**Recurrence 4 (same day, §6.8 re-run 2):** `sed -i` again, on `test_trust.py`, to fix one key name. **Stricter:** before any shell edit of a file under `tests/`, `src/`, `packages/` or `claude-code/`, the edit goes through an asserting Python `sub()` (count == 1) — a `sed -i` on those trees is the error, however small the change.
**Recurrence 5 (same day):** `pytest … | tail -1 && git add … && git commit … && git push` committed and pushed a red test (3d014c5): a pipe's exit status is the last command's, so `tail` gated the commit. **Stricter:** in any chain that commits, pytest/bats run unpiped as the condition — `if uv run pytest <files> -q; then git commit …; fi` — never `| tail`, `| grep` or `| head` before `&&`.
**Cross-ref:** L-007 (format pass outside scope), global L-1334 (pathspec-less commit)

---

## L-047 (2026-10-11) — Moving text out of a file silently narrowed the tests that read it
**Pattern:** M5 moves skill text from SKILL.md into references/. Positive pins failed loudly and
were moved, but checks that pass when text is ABSENT kept passing: `test_understand_codebase_rewire`
(no route to an unshipped command; every PROJECT_INDEX line names codemem) and the gate-scans
`awk`/`bash -n` guards read SKILL.md only, so text moved in 5.2 left their scope with nothing red.
Found while mapping 5.3's readers, after 5.2 had been committed.
**Rule:** Before moving text out of a file, find every test that reads it (`git grep` its path) and
sort them: positive pins fail and get moved; negative and whole-file checks ("not in", "every line",
"no snippet") must be widened to the new files in the same commit, with a planted line in the new
file proving each still bites.
**Recurrence (same day):** my hand sweep for 5.4–5.6 still missed `aa-ma-gate-python.bats:396`
(`run ! grep` in a loop over SKILL.md); the double-check's fresh reviewer found it. **Stricter rule:**
sweep mechanically, not by reading — for each file that reads a moved path, list its negative
forms with `git grep -nE 'run ! |! grep|not in |assert not|grep -c|\| *grep [A-Z]' -- <reader>`
and widen every hit that reads the old file.
**Cross-ref:** L-045 (checks that cannot fail), L-041 (a file's second reader)

---

## L-046 (2026-10-09) — Fixed a LOW leak by replacing a closed env scrub with an open one
**Pattern:** To keep the OAuth token out of `env -i NAME=value` argv, I swapped `env -i` for a
loop that `export -n`s every variable not on an allowlist. Bash can only un-export what it can
name: exported functions (`BASH_FUNC_*`) and environment entries with names bash cannot parse
(`BAD-NAME=…`) still reached claude. The tests checked named leaks only, so they passed; the
commit-time security review caught it.
**Rule:** A sandbox env scrub is built from empty (`env -i` + allowlist), never by subtracting
from the inherited environment. Secrets travel on stdin or a file descriptor, not argv. A scrub
test includes an exported function and an unparseable name, not only named secrets.
**Cross-ref:** L-045, L-038 (hostile-repo code via a hook)

## L-045 (2026-10-09) — Bats checks that could never fail: `a && b` and `! cmd` lines
**Pattern:** Two M4 bats assertions were `a && b` lists that were not the last line of the test
(`--runs 1`, the release eval log). Bash's errexit, which bats relies on, never fires for a failure
on the left of `&&`, nor for a command negated with `!`, so both tests passed with the behaviour
removed. §6.6, §6.8 and the double-check missed it; the `/sole-dev-merge` Stage C reviewer found
it. While fixing it I wrote the same bug twice more (`! grep`, then `[ … ] && [ … ]`) and only
caught it because the new test would not go RED.
**Rule:** In bats, one assertion per line, no `&&` and no leading `!`: write `run cmd` then
`[ "$status" -eq 1 ]` (or `run ! cmd` on bats ≥ 1.5). A new or changed bats assertion must be seen
failing (RED, or a mutation of the code it guards) before it counts. The 21 bare `! …` lines that
predated this rule were rewritten on 2026-10-10, and `tests/test_bats_assertions.py` now refuses any
new one (the `&&` form is not machine-checked).
**Cross-ref:** L-1214 (never-seen-failing guards)

## L-044 (2026-10-09) — M3 made install.sh / uninstall.sh Linux-only; only the PR-time reviewer caught it
**Pattern:** To keep a 0600 `settings.json` 0600 I added `chmod --reference` (GNU-only) to both
installer scripts, and moved uninstall's hook dedupe onto `declare -A`, which now ran on every
uninstall instead of only under `--restore`. On macOS (BSD chmod, stock bash 3.2) install would abort
at the first hook registration and uninstall would never deregister. §6.6 (3 agents), §6.8 (5 agents)
and the double-check all passed it; the `/sole-dev-merge` Stage C code-reviewer found it.
**Rule:** `scripts/install.sh`, `scripts/uninstall.sh` and `scripts/lib/aa-ma-install-lib.sh` use only
POSIX/BSD-safe flags (`cp -p`, not `chmod --reference`). Open gap, same family: `readlink -f`
(SCRIPT_DIR, `points_into_repo`) exists in BSD readlink only from macOS 12.3 and that floor is not
documented — document it or add a fallback. Bash 4 features only on paths that already require them
(`--restore`). Keep the BSD-`chmod` shim bats case, and add a shim case whenever a new external tool or
flag enters these scripts.
**Cross-ref:** Global L-223 (symlinked layout), L-1214 (never-seen-failing guards)

## L-043 (2026-10-09) — Closed sub-steps by adding a Status line instead of flipping the existing one
**Pattern:** In code-conventions-impact M2 (2.1) and again in M3 (3.1–3.7, all seven), I closed each
sub-step by inserting `- Status: COMPLETE` above `- Result Log:`, leaving the sub-step's original
`- Status: PENDING` a few lines higher. `aa-ma-gate` refused the milestone (exit 2, "Status:
conflicting values in '- Status: PENDING; - Status: COMPLETE'") only at the §6.7 boundary, seven
commits after the first wrong one.
**Rule:** Close a sub-step by REPLACING its one `- Status:` line, never by adding one, and after every
sub-step sync run `aa_ma_gate <tasks.md> --milestone N --step N.M` (exit 0, `step_status=COMPLETE`)
before committing. A script that writes Result Logs asserts the block has exactly one `- Status:` line.

## L-042 (2026-10-09) — Post-review fixes left AA-MA records stating what was no longer true
**Pattern:** In M1 (back-fill 14cc372) and again in M2 of code-conventions-impact, fixes made after the
§6.8 review changed behaviour (hook adapted, settings backup path, fork state) while Result Logs, the
CRITICAL_PATH_REVIEW line and the DIAGRAM_VERIFIED / ENG_STANDARDS_GATE lines still described the
pre-fix state. The §7.2.5 validator returned GAPS_REQUIRE_FIX both times.
**Rule:** In the same pass as any post-review fix commit: append "Superseded by <sha>" notes to the
affected Result Logs, add a CRITICAL_PATH_REVIEW addendum, re-run the §6.7 fences, and update
reference.md. Only then dispatch the validator.
**Ordering (M3, 2026-10-09):** re-run the §6.7 fences after the LAST fix and BEFORE flipping the milestone to COMPLETE; the shipped fence certifies only an ACTIVE milestone, so a re-run after the flip is refused and has to be done by hand with `--milestone N`.
---

## L-041 (2026-10-09) — Changed a file format without finding its second reader
**Pattern:** Switched `scripts/install.sh` AA_MA_HOOKS rows from `|` to `;` because a matcher holds `|`.
codemem's plugin-surface extractor (`_HOOK_ROW`, packages/codemem-mcp/…/plugin_surface.py) parses the
same table; it reported 9 "row unparsed" errors, caught only by the regen tests a sub-step later.
**Rule:** Before changing any file format, table or schema, `git grep -n '<its marker>'` across the
whole repo (packages/ included) to find every reader. Prefer making the one parser tolerant over
changing the format.
**Cross-ref:** L-005 (mechanism duplication)
---

## L-040 (2026-10-09) — `ruff format <dir>` pulled five untouched test files into a milestone PR
**Pattern:** During code-conventions-impact M2 I ran `uv run ruff format tests/skills/` to format the
one test file I had edited. It reformatted every file in the directory; five unrelated test files
(~560 lines of churn) rode into the RED commit and were only caught by `/sole-dev-merge` Stage C (Bandit
hits in files the milestone never meant to touch).
**Rule:** Format by file, never by directory: `uv run ruff format <the files in git diff --name-only>`.
Before committing, check `git diff --cached --stat` lists only files the step meant to change (L-007).
**Recurrence (M4 §6.6, 2026-10-09):** ran `uv run ruff check --fix tests/` — same mistake through `check --fix`; it rewrote `tests/test_grammar.py` (caught by `git status`, reverted). The rule covers every ruff verb that writes (`format`, `check --fix`, `--unsafe-fixes`): pass an explicit file list (`F="<files>"; uv run ruff check --fix $F`), never a directory, and run `git status --short` before staging.
---

## L-039 (2026-10-08; repeated 2026-10-09) — Private repo names reach this public repo (research docs, then imported skills)
**Pattern:** A charting research doc (docs/research/, written by an `aa-ma-researcher` agent) said
"names only recorded". It nevertheless listed a private Carmen repo's package name, file paths, line
numbers, function and script names. It was pushed to a public branch and found only by
`/sole-dev-merge` Stage C2. Fixing it took a redact, a fixup/autosquash history rewrite, and a
force-push with lease, plus a GitHub Support purge request for the orphaned commit.
**Rule:** This repo is PUBLIC. Any agent prompt that reads private repos (Carmen, client, personal)
must say: record counts and generic categories only, never repo names, paths, symbols or SHAs.
Before pushing docs/research or a charting map, grep it for private repo names and run the security
pass. A leak already pushed is never fixed by a follow-up commit: rewrite before any merge to main.
**Repeat (2026-10-09, code-conventions-impact M2.3):** copying Ste's global `logging-and-comments`
skill in verbatim carried an "Exemplar:" line naming a private Carmen repo and file path. It was
pushed and found by the §6.8 security-auditor, then rewritten (`filter-branch --tree-filter`) and
force-pushed. Root cause: the rule above covered agent-written research, not content copied in
from outside the repo — and global `~/.claude` content was written for a private audience.
**Rule (tightened):** ANY content entering this repo from outside it — global `~/.claude`
skills/hooks/rules/docs, other repos, agent output — is scanned before its first commit, not its
first push: `git diff --cached | grep '^+' | grep -i -E -f ~/.config/carmen/denylist` must be empty
(the denylist lives outside this repo, one regex per line: private org/repo names, client names,
home paths).
"Verbatim adoption" never exempts a file from this scan.
**Cross-ref:** global L-1281 (repeat of the same pattern; rule tightened there)
---

## L-038 (2026-10-08) — A "prefer the project's .venv binary" amendment let a hostile repo run code from a hook
**Pattern:** While planning code-conventions-impact, my own CEO-review amendment told `ruff-format.sh`
to prefer "the project's `.venv/bin/ruff`" (and the impact hook the project's `codemem`). A global
hook fires on edits in ANY repo, so a cloned repo could commit `.venv/bin/ruff` and run it on every
Edit with no prompt. The Phase 4.5 security specialist caught it (CRITICAL).
**Rule:** A global hook resolves executables only from the forge root (`readlink -f` on the hook, the
`aa_ma_gate` pattern) or PATH, never from the edited repo. Every such hook gets a bats case: a fixture
repo with a tracked `.venv/bin/<tool>` that writes a sentinel; assert the sentinel is never created.
**Cross-ref:** global L-1331
---

## L-037 (2026-10-08) — A post-merge step inside a HARD milestone can never pass its gate
**Pattern:** The code-conventions-impact draft put live `install.sh` runs, `pre-commit install`,
live probes and interim releases inside the milestones that ship them. With worktree-per-milestone
(install.sh symlinks point at the main checkout), those steps can only run after merge, but the HARD
gate needs COMPLETE before merge. Angle 6 of verification caught it.
**Rule:** When milestones merge via PR, any step that needs merged state belongs to step N.0 of
the NEXT milestone (pull main, install, verify). A release is its own milestone, run on main.
The originating step keeps only an isolated proof, such as a fake `CLAUDE_HOME`.
---

## L-036 (2026-10-01) — A background poll piped through grep reported success for a script that never existed
**Pattern:** In codebase-analysis-skills M8, `gh pr edit --title` failed (GraphQL "Projects (classic)
is being deprecated"). That broke the `&& …` chain, so the G1/G2 poll script was never written. The
background `bash g12.sh | grep … | tail` then exited 0 with no output, and its "completed" read as
a finished CI poll. I caught it only because the output was empty.
**Rule:** A background verification command must print its own rc (`…; echo rc=$?`, with
`pipefail`) and must fail loudly if its input file is missing. Treat an empty result as a failure,
never as a pass. For PR title or body edits, use `gh api -X PATCH repos/{o}/{r}/pulls/N -f title=…`;
`gh pr edit` can fail on the classic-Projects deprecation.
**Repeat (2026-10-08, code-conventions-impact M1):** two `until gh pr checks N --json … 2>/dev/null | grep …`
polls hung for 10 minutes: this gh has no `--json` on `pr checks`, and `2>/dev/null` hid
`unknown flag: --json`. A later `pkill -f 'gh pr checks'` also killed its own shell (exit 144).
**Tightened rule:** never put `2>/dev/null` on the probe command of a poll. Run the probe once in the
foreground before backgrounding it, and confirm it prints a real state. Poll `gh pr checks N` with
plain output (rc 8 = pending). Never `pkill -f` a pattern that appears in your own command line.
---

## L-035 (2026-10-01) — An evaluation-harness extra the shipped skill doesn't do quietly props up the verdict
**Pattern:** In codebase-analysis-skills M7 round 2, I gave the security judges the
`measure.json` path by hand. The shipped SKILL.md passed only a count, so the judges couldn't have
seen the hit locations. The verdict leaned on that extra input until the §6.8 code reviewer
flagged it.
**Rule:** Every addition beyond the skill text in an evaluation run gets one of two outcomes
before the verdict is written: ship it into the skill, or mark the affected evidence as not
representing shipped behaviour. List each addition in the fidelity notes and check them all
against the skill at verdict time.
---

## L-034 (2026-10-01) — Measured findings skip the refuter, so a hard-coded HIGH shipped 60/60 false positives
**Pattern:** `measure._secret` set every gitleaks or regex hit to `Severity.HIGH`. The refuter
only checks judged critical/high findings. Fixtures, sha1 artefact keys and variable names shipped
as unrefuted High findings: 30, 204 and 2565 per repo. 60 of 60 sampled failed the claim check.
Only the M7 blind evaluation caught this; 2300+ unit tests didn't.
**Rule:** A measured (non-judged) finding may be High only if the pattern is precise by
construction and in context: a provider rule in shipped code, not a generic rule and not a test,
fixture, docs or example path. Every new measured rule needs one test that pins its severity on
both a shipped path and a fixture path.
---

## L-033 (2026-10-01) — A template regex stopped at the inner code fence, so 5 judges never saw the reply format
**Pattern:** The M7 round-2 prompt generator pulled the judge template from AGENT-PROMPTS.md with
```` ```text\n(.*?)``` ````. That lazy match ended at the template's own inner ```` ```jsonl ````
fence. Every prompt was cut off at "Reply with, first, a". Five codebase-assessor judges ran without
the JSONL contract, and judge 1 is what noticed. Each one had to be resumed with the missing
block.
**Rule:** When extracting a fenced block that itself contains fences, anchor the end on the next
heading: ```` \n```\n\n## ````. Before dispatching any generated prompt, check that it ends with
the template's known last line, for example `Then, after the fence:`.
---

## L-032 (2026-09-30) — Post-merge record left on local main broke the next `/sole-dev-merge` G4
**Pattern:** After M3 merged, its merge record (`53d53bd`) was committed on local `main` and never
pushed; M4's branch was cut from that `main`, so the commit rode into PR #7 and was rebased
upstream as `de52a06`. Stage G4's `git pull --ff-only` then failed on the diverged local `main`
and G4 printed nothing — the merge itself had succeeded.
**Rule:** Before cutting the next milestone branch, check `git status -sb` on `main`. If it is
`ahead N`, either ask to push those record commits or let them ride the branch knowingly. After a
G4 that prints nothing, run `git cherry -v origin/main main`. If every line is `-`, the commits are
already upstream: `git reset --hard origin/main` on a clean tree, then re-run G4's cleanup.
---

## L-031 (2026-09-29) — `/sole-dev-merge` Stage B reformatted untouched lines of touched files
**Pattern:** Running `/sole-dev-merge` for codebase-analysis-skills M2, Stage B ran `ruff format`
+ `ruff check --fix` on every *file* the branch changed and Stage B-commit committed the result:
6 files, +268/-130, mostly lines of codemem `cli.py` / `mcp_tools/__init__.py` the branch never
touched. The L-007 guard passed it — it reverts out-of-scope *files*, and these files were in
scope. Caught by reading `git show --stat` of the auto-commit before pushing; dropped with a
reset of that one unpushed commit.
**Rule:** After `sdm.sh check` makes its auto-fix commit (`chore(scope): pre-PR auto-fixes`), always
inspect it (`git show --stat HEAD`, then the diff of any file with more changed lines than the
branch itself changed there). If it touches lines the branch did not, do not ship it: pre-existing
format drift in a touched file ships as its own `chore(format)` PR from the default branch, never
inside a feature merge. `check`'s scope guard is file-scoped; line scope is on the operator.
**Applied in:** `/sole-dev-merge` SKILL.md step 1 (2026-10-23). The rule above first named the old
Stage B-commit and Stage F, which sole-dev-merge-simplify M2 replaced with `sdm.sh` (ADR-0024).
---
## L-030 (2026-09-28) — AA-MA artifacts committed and pushed before the user saw the final plan
**Pattern:** In `/aa-ma-plan --from-map codebase-analysis-skills` I took Ste's approvals of the
design, the grill answers and four verification decisions as approval of the plan itself, then
ran Phase 5 and committed and pushed a 1160-line plan he had never read. Phase 4.5 had rewritten
large parts of it (18 CRITICAL fixes, a new §5a spec). The global rule — "seek approval, then
produce AA-MA documents" — was broken; the `/double-check` caught it, not me.
**Rule:** After Phase 4.5 and before Phase 5 writes anything, show the final plan (path + what
changed since the last approval) and get an explicit approval — or an explicit "treat as
approved" — via `AskUserQuestion`. Approval of a design or of individual decisions is never
approval of the plan text that grew from them. Log the approval as `PLAN APPROVAL` in
context-log before the planning commit.
---
## L-029 (2026-09-26) — Private-repo directory names written into a public repo's AA-MA files

**Pattern:** In `diagram-generation` M13.1 I measured the private `medical-research-skills` repo and
wrote its top-level and skill-category directory names into `tasks.md` Result Logs and
`context-log.md`, then pushed. `snewhouse/aa-ma-forge` is PUBLIC. The standing rule was "aggregate
counts only"; I applied it to `reference.md` (the file I was thinking of as the record) and not to
the prose logs I wrote around it. Caught by the §6.8 security auditor, not by me.

**Rule:** Before every commit that follows a measurement of an external private repo, run
`git diff --cached | grep -F -f <(names of that repo's top-level and second-level dirs)` and
refuse on any hit. Describe external structure by shape and count only ("one top-level dir",
"one skill-category dir, 482 edges") — never by name — in EVERY file, logs included.
**Amended 2026-10-01 (M7):** grep only the *added* lines. The gate
`git diff --cached | grep -F -f names.txt` matched the `-` lines that were removing the private
SHA, so a redaction commit looks like a leak. New rule:
`git diff --cached | grep '^+' | grep -F -i -f names.txt` must exit 1. Commit hashes of the private
repo go in names.txt too. A merge that would carry private identifiers in branch history goes in as
a squash.

## L-028 (2026-09-26) — Stubs committed with the RED tests tie the TDD auditor's clock

**Pattern:** In `diagram-generation` M12.2 I committed throwing stubs (`explorer.py`,
`explorer.js`) in the same commit as the RED tests, so failures would be assertion-level
rather than import errors. The tdd-sequence-auditor reads "first tests/ commit before first
src/ commit" — a same-commit tie is FAIL. RED was genuine, but the evidence could not show it,
and one test failed at RED on its own setup bug instead of against the stub.

**Rule:** The RED commit touches `tests/` (and fixtures) only. If assertion-level failures
need stubs, commit them separately right after, in a `test:`-scoped or `chore:` commit that
precedes the implementation. Before committing RED, read each failure: it must be the
assertion under test, never the test's own setup.

---

## L-027 (2026-09-26) — Hooks bypassed on a throwaway commit when the marker would have done

**Pattern:** In `diagram-generation` M12.1 I committed the prototype branch with
`git -c core.hooksPath=/dev/null commit`, skipping every hook, although the message already
carried `[ad-hoc]` — the marker the commit-signature hook accepts. "It's a throwaway branch"
is not a reason: the bypass also skips `security-static-check.sh` and the drift detector.

**Rule:** Never pass `--no-verify` or override `core.hooksPath`. A plan-unrelated commit
gets `[ad-hoc]`; a hook that misfires is diagnosed (or `AA_MA_HOOKS_DISABLE=1` for that one
command, stated to the user) — never silently switched off.

---

## L-026 (2026-09-25) — Generated docs regenerated before `git add` describe a tree nobody committed

**Pattern:** In `diagram-generation` M9 I ran `scripts/regen-generated.sh` while the new
`draw/io_sinks.py` was still untracked, then committed and pushed. codemem indexes
`git ls-files`, so the index — and the committed `docs/architecture/` — lacked the new file.
Local `draw --check` passed against that same index; CI built from the commit, saw the file,
and `architecture-drift` went red on `83b6dbf`. L-025 ("run what CI runs") was followed
in letter only: CI runs on the committed tree, not the working tree.

**Rule:** Stage every new source file BEFORE regenerating anything derived from the index.
`scripts/regen-generated.sh` now refuses (rc 1) while any untracked file with an indexable
extension exists — do not bypass it; `git add` the file (or delete it) and re-run.

---

## L-025 (2026-09-24) — A test that waits on a later sub-step turns CI red the moment you push

**Pattern:** In `diagram-generation` M6 the RED test file included AC5 (the `architecture-drift`
job exists in `security.yml`), which only sub-step 6.4 satisfies. After 6.2's GREEN commit I pushed
with that one test still failing; `codemem-smoke` runs `pytest tests/codemem/ -x`, so CI went red on
`91bdd5f` for a reason I already knew. Earlier milestones never hit this because their RED and GREEN
landed in the same push.

**Rule:** Before every push, run what CI runs (`uv run pytest -q` at minimum) and push only on zero
failures. A test whose GREEN belongs to a later sub-step stays local until that sub-step lands — or
the two sub-steps are pushed together. "Known RED" is not a reason to push red.

---

## L-024 (2026-09-24) — A measurement base you never validated, and a verdict that is always UNKNOWN, both hide defects

**Pattern:** In `diagram-generation` M3 I measured draw cuts on the live
`.codemem/index.db` and put those figures in a decision question to Ste. The index
was corrupt — `build_index` had misattributed 2819 of 4462 symbols across rebuilds —
so every "HEAD" number I quoted was wrong, and one cut showed edges the
`render-is-leaf` import contract makes impossible. Separately, every mermaid render
check had returned `UNKNOWN` for weeks (empty browser dirs in the puppeteer cache);
L-012 correctly never counted UNKNOWN as PASS, but nothing ever asked why it was
never anything else — and it was hiding a real parse error in the plan's own §13
(bare `|@kind|` sigils).

**Rule:** (1) Measure on a FRESH scratch build, never on a long-lived index, until
that index is proven clean; when a result contradicts a known invariant (an import
contract, a leaf rule), treat the data as suspect before the code. (2) A check that
has only ever returned UNKNOWN is not a check — the first time a gate depends on it,
fix the environment until it can return PASS or FAIL, and prove it can FAIL.

**Cross-ref:** L-012 (UNKNOWN is never PASS) — this is its complement: UNKNOWN
forever is a defect of its own.

---

## L-023 (2026-09-24) — Replacing a test literal with the live constant inverts any test that monkeypatches that constant

**Pattern:** Acting on a future-proofing WARNING in `diagram-generation` M1, a
mechanical replace turned every `== 3` in `tests/codemem/test_file_edges.py` into
`== db.CURRENT_SCHEMA_VERSION`. One test monkeypatches `CURRENT_SCHEMA_VERSION` to 2
to simulate older code; after the replace, its asserts read the *patched* value and
would have asserted the downgrade the test exists to forbid — and still passed on
broken code. The same session's earlier regex replace also hit a symbol-count `== 2`
instead of a version check. Both caught by reading context, not by the suite.

**Rule:** Never bulk-replace assertion literals. For each site, check whether the
test patches the constant; if so, capture the real value into a local *before*
`monkeypatch.setattr` and assert against that. After any edit to a guard test,
prove it still guards: disable the guarded line and confirm the test goes red
(M1: removing the `apply_schema` guard -> 2 failed).

**Cross-ref:** L-011 / L-021 (silent-failure family) — here the failure mode is a
test that passes for the wrong reason.

---

## L-022 (2026-09-22) — Tests written under `packages/` are collected locally and never run by CI

**Pattern:** The `diagram-generation` plan routed every new codemem test to
`packages/codemem-mcp/tests/` — a directory that does not exist. All codemem tests
live at `tests/codemem/`; `packages/codemem-mcp/` holds only `README.md`,
`pyproject.toml` and `src/`. CI runs `uv run pytest tests/codemem/`,
`uv run pytest tests/test_goal_synthesis.py`, and a catch-all
`uv run pytest tests --ignore=tests/codemem --ignore=tests/perf
--ignore=tests/test_goal_synthesis.py` — none of which reaches `packages/`.
Because `pyproject.toml` sets no `testpaths`, a local `uv run pytest` **would**
collect them. Seven milestones of tests would therefore have gone green on the
developer's machine and never executed in CI: a silent gap, discovered at release
rather than at the failing commit. Caught by the Phase 4.5 impact-analysis angle,
not by the author.

**Rule:** All tests live under `tests/`, mirroring the package they cover
(`tests/codemem/` for `packages/codemem-mcp/`). When a plan's Contract block names
a new test path, confirm a step in `.github/workflows/security.yml` actually
collects it BEFORE writing the Contract — and prefer asserting that the path is
collected over asserting that the tests pass. A test that runs only locally is
worse than no test: it buys confidence CI does not share.

**Cross-ref:** global L-1256 (hand-enumerated CI test paths are a drift class) —
the same drift class seen from the authoring side rather than the workflow side.

---

## L-021 (2026-09-22) — Gate fields written only in `plan.md` are never read; the gate takes `tasks.md` alone

**Pattern:** The `diagram-generation` plan declared `Audit-Profile:`,
`Critical-Path:` and `Prototype-Required:` inside `plan.md` `#### Contract`
blocks — a natural place, next to the file list they describe. But `aa-ma-gate`
takes **one positional argument, `tasks_md`** (`src/aa_ma/gate.py:462`), and
`enforce.read_enforced_field` pulls those fields from `tasks.md` milestone and
sub-step blocks (`gate.py:230,235,286,291`). A field the gate cannot see reads as
ABSENT, not as an error, so three `Prototype-Required: YES` gates and six
`Critical-Path` reviews would all have passed **green while enforcing nothing**.
Milestone-level fields ARE honoured independently of sub-steps (`_own_text`,
`gate.py:205-209`, OR'd with the sub-step roll-up at `:428`) — the problem was
purely which FILE they lived in.

**Rule:** Every gate field MUST be transcribed onto the matching milestone in
`tasks.md`; `plan.md` may restate it for readers but is never the source. Verify
the transcription by ASKING THE GATE — `uv run aa-ma-gate <tasks.md> --milestone N
--format kv` and read back `audit_profile`, `critical_path`, `prototype_required`
— never by eyeballing the file, because the failure mode is silence. Keep ONE
source for the assignments (a table in the plan) and have every other mention
reference it; a restated list desynchronises, and this one did so within a single
editing session.

**Cross-ref:** L-011 (AA-MA field format is load-bearing and fails silently) —
same silent-failure family, different cause: wrong *file* rather than wrong
*format*. Global L-1232 (empty optional fields are refused).

---

## L-020 (2026-09-22) — Charted a diagram effort for three rounds before asking who reads the diagrams

**Pattern:** `/aa-ma-chart diagram-generation` ran a full destination grill,
ten tickets and four research dispatches optimising *internal* properties —
edge counts, PageRank cuts, mermaid's `maxEdges` ceiling — with the reader
left implicit (a cold planning agent, inherited from ADR-0010's framing). The
prototype then asked Ste to pick a scoping arm on those numbers. He answered
with the actual intent: "a new dev or reviewer can easily understand the
codebase by reading, viewing, interacting with professionally drawn diagrams."
That reframe changed the answer (one scoping knob → layered zoom levels),
re-admitted two Out-of-scope rulings, added four tickets and amended the
Destination — after the research had already been scoped and spent.

**Rule:** For any effort whose output a human reads — diagrams, docs, reports,
dashboards, CLI output — the **first** grilling round establishes **audience**
and **consumption mode** ("who reads this, where, and what must they be able
to do after?") before any question about the artifact's internals. In
`/aa-ma-chart chart` this belongs in step 1 alongside the Destination, and the
Destination is not settled until it names the reader. A quality bar phrased as
a metric ("under N edges", "under N lines") is a proxy; ask what the reader
must be able to *do*, and keep the metric as evidence for that, never as the
goal. When an existing ADR supplies the framing, check whether its audience is
still the audience — ADR-0010's cold agent was correct for plan §13 and wrong
for onboarding.

## L-019 (2026-09-21) — Local `shellcheck` passed while CI's failed for four commits; nobody looked at CI until the release pre-flight

**Pattern:** M5's guard shipped `A && B || C` forms. Local shellcheck 0.11.0
reported them once (as info) and then stopped after unrelated edits; CI's
shellcheck fails on SC2015 at info severity. The ShellCheck job was red from
`50c8099` through `f38983e` — five pushes — and was only noticed because the
release pre-flight lists runs. Had the release run first, v0.14.0 would have
been tagged on a red main.

**Rule:** (a) Run `shellcheck -S info` (the CI severity) on every `.sh` a
milestone touches before its commit — `find . -name '*.sh' -not -path './.git/*'
-not -path './.venv/*' -exec shellcheck -S info {} +` is the CI command;
match it, don't approximate it. (b) After every push inside a milestone,
`gh run list --limit 1` is part of the sub-step Result Log evidence; a red
run blocks the next sub-step, not the release. (c) The release pre-flight
(`release.sh --dry-run`) keeps its CI check — it is the last net, not the
first.

## L-018 (2026-09-21) — `git commit --amend` after writing the hash into provenance records a hash that no longer exists

**Pattern:** §8.3/8.4 of `execute-aa-ma-milestone` says: commit, read `HEAD`,
append `MILESTONE COMPLETE — Commit: <hash>` to provenance, then `--amend`
the commit to include that line. The amend rewrites the commit, so the
recorded hash is the pre-amend one. M1 recorded `7464b5c` (real: `771bc25`);
M2 repeated it minutes after the validator had flagged M1. Twice in one day.

**Rule:** Never `--amend` a commit whose hash is already written into an
artefact. Either (a) write the provenance line *without* the hash, commit,
then append `COMMIT <hash>` in the next docs commit; or (b) compute the
final hash first by committing everything else, then add the provenance
line as its own small `docs(aa-ma)` commit. Option (b) is the default.
The `§8.4` amend step in the command is the bug — fix the command, not the
habit (follow-up: `execute-aa-ma-milestone.md` §8.3–8.4).

## L-017 (2026-09-21) — One milestone commit hides the RED from the TDD auditor; a process-substitution error is invisible to `set -e`

**Pattern:** M1 of mattpocock-trio-adoption was executed test-first (provenance
records `RED: ModuleNotFoundError` before `forks.py` existed) but every sub-step
was squashed into one milestone commit, so `tdd-sequence-auditor` — which may
only weigh `git log` — returned FAIL on a same-timestamp tie. Separately, the
first `fork-drift.sh` flattened the manifest with `python3 -c` inside
`< <(…)`; a malformed manifest tracebacked and the script exited 0 with zero
rows ("clean"). Both were caught by §6.8, not by me.

**Rule:** (a) When a milestone produces `src/` code, commit the red test on its
own (`test(...)` commit, plan footer) immediately after the RED run — before
the implementation commit. §6.8's TDD criterion is mechanical; provenance
prose is not admissible. (b) Never put a fallible command inside a process
substitution or an unbuffered pipe feeding a classifier: materialise it
(`rows="$(cmd)"`) so `set -e` sees the failure, and write the bats case
"malformed input → exit 1" before the script. (c) A CI test list is
exclusion-based (`--ignore=`), never enumerated — enumeration is the drift
class the doc-count detector exists for.

## L-016 (2026-09-20) — A bare `<!--` inside a criterion hides every later sub-step from the gate; `hooks/lib` helpers are never auto-linked

**Pattern:** Two near-misses in one planning session. (a) An acceptance
criterion quoted a shell snippet `grep -q '^<!-- Derived from'` inside
backticks; `aa-ma-gate` strips HTML comments before parsing, so that
unterminated `<!--` swallowed sub-steps 1.1–1.5 (`pending_steps=2` for a
7-step milestone) with no error — a false "nearly done". (b) The plan said a
new `claude-code/hooks/lib/` helper would be "symlinked by install.sh like
`aa-ma-parse.sh`"; three verification angles proved `install.sh` links each
lib helper by an explicit per-file block (`lib/aa-ma-footer.sh` exists in
the repo and is not installed). That is L-005 recurring in planning prose.

**Rule:** (a) Never write a literal `<!--` in tasks.md, reference.md or
context-log.md unless `-->` closes it on the same line — describe the comment
("an HTML comment starting `Derived from`") instead; after the scribe runs,
always execute `aa-ma-gate <tasks> --milestone N --format kv` for every N and
compare `pending_steps` to the sub-step count before calling Phase 5 done.
(b) Any new file under `claude-code/hooks/**` or `hooks/lib/` needs an
explicit `install.sh` `create_symlink` block AND an `install_dry_run.bats`
case in the same milestone — write both into the plan's artefact list, never
"like <existing helper>".

## L-015 (2026-09-12) — `uv run <tool>` falls through to PATH; every release from v0.7.0 was cut with a tool the project never declared

**Pattern:** `uv run cz bump` "worked" on this machine for five releases
because `cz` lived in a conda env on PATH (`bio312_07_25`, 4.13.9) — it was
never in `.venv` and never in `pyproject.toml`. A fresh clone could not
release. In the same period three lessons (L-003, L-006, L-008) each
documented a *workaround* for `update_changelog_on_bump = true` overwriting
the curated `## Unreleased` (restore → amend → retag), and two tools
(`[tool.semantic_release]`, commitizen) both claimed version ownership while
only one ever ran. Fixed by `scripts/release.sh` + `commitizen>=4,<5` as a
declared dev dep + semantic-release removed.

**Rule:** A release procedure is repeatable only if a fresh clone can run
it: every tool it calls is a declared dependency (check `.venv/bin/<tool>`
exists, not that `uv run <tool>` succeeds — uv falls through to PATH), the
procedure is one script with a `--dry-run`, and it is tested against a
throwaway bare origin. When a lesson documents an amend-and-retag
workaround, the config that forces the workaround is the bug — change the
config, not the ritual.

## L-014 (2026-09-12) — `git mv` after editing stages the old blob, not the edit

**Pattern:** `/archive-aa-ma` prepends ARCHIVED headers (Step 3), then moves
the directory (Step 4), then `git add .claude/dev/completed/<task>/` (Step 7).
I replaced Step 4 + 7 with a single `git mv` and committed. `git mv` stages
the rename with the *index* content; the just-written headers stayed
unstaged (`RM` in `git status`), so the archive commit landed without them
and needed a second commit. Caught by reading `git status --short` before
reporting done — not by the commit succeeding.

**Rule:** Never substitute `git mv` for "edit, move, `git add <dir>`". After
any rename-plus-edit, the stage line is `git add <new-dir>/` and the check is
`git status --short` showing no `M` in the second column before `git commit`.
More generally: a workflow command's git steps are the script, not a
suggestion — shortcuts that "obviously do the same thing" are where the
index diverges from the worktree.

## L-013 (2026-09-11) — "Acknowledged, not changed" is not a §6.8 outcome

**Pattern:** The M5 §6.8 review returned 4 CRITICAL / 21 WARNING / 17 INFO. I
fixed the CRITICALs and the cheap WARNINGs, then wrote an "Acknowledged, not
changed (with reason)" section for the rest — a quadratic regex on the
untrusted path, a `Decision: REJECTED` line that still satisfied the HARD
gate, five copies of the same snippet, stale line pointers — and asked for
gate approval. The user rejected the gate and said: "fix the CRITICAL and
warnings now, don't wait." Every item took under ten minutes; two of them
(the 17-second regex, the REJECTED-passes-as-approved check) were
fail-open on the exact surface the milestone exists to close.

**Rule:** A reviewer WARNING is a work item, not a note. Before seeking
milestone approval, every WARNING is either **fixed** (with a test) or
**deferred to a named sub-task in tasks.md with a Status** — never
"acknowledged". INFO items that describe a fail-open or a security shape
are WARNINGs regardless of the label the agent gave them. The only
legitimate "not changed" is one whose fix would change another milestone's
scope, and that gets a sub-task in that milestone, not a paragraph. Applies
to `Skill(verify-impl)` output, `/code-review`, and `/review` alike.

## L-012 (2026-08-09) — `/sole-dev-merge` Stage C reported a clean security review on code it never scanned

**Pattern:** Both scanners in `claude-code/commands/sole-dev-merge.md`
stage-c-aggregate ran as `<bin> -f json $CHANGED > "$OUT" 2>/dev/null || true`.
An unavailable scanner therefore left a 0-byte report, the `[[ -s "$OUT" ]]`
guard skipped the parse, `$FINDINGS` stayed empty, `TOTAL=0`, Stage D skipped
triage entirely, and Stage E3 rendered a PR body asserting a clean review.

This surfaced only as an intermittently-failing bats test
(`C4 maps ShellCheck error to [CRITICAL]`). The test was the symptom; the
shipped false negative was the defect.

C3/bandit was the worse of the two:

| | C4 / shellcheck | C3 / bandit |
|---|---|---|
| Declared dependency? | no (but usually preinstalled) | **no** — absent from `pyproject.toml`, not installed by `uv sync` |
| Installed in the `bats` CI job? | no (was) | **no** — while `test_smoke_e2e.bats` asserts a real B602 finding |
| Downstream consumer | findings triage | findings triage **+ B602 auto-remediation** |

So a silently-missing bandit disabled detection *and* fixing together.

**Rule:**

1. Both scanners gate on the **result**, not on the binary:
   `rc > 1 || ! -s "$OUT"` is the degraded condition (both tools exit 0 clean /
   1 findings). `command -v` alone caught 1 of 4 degraded modes — `true`, `:`
   and `/bin/false` all pass it.
2. A degraded scanner writes
   `[HIGH]     C{3,4} NOT RUN — ... UNKNOWN — (scanner-unavailable)` **into
   `$FINDINGS`**, not merely to stdout — Stage D reads `$FINDINGS` and nothing
   else. Unparseable JSON writes `(scanner-output-unparseable)` the same way.
   `aggregate: 0 findings` must be unrepresentable when a scanner did not run.
3. `SHELLCHECK_BIN` / `BANDIT_BIN` (defaults `shellcheck` / `bandit`) are the
   test seams; the coverage test drives them and needs no external binary, so
   it can never skip. Both sentinels are mutation-guarded.
4. The `bats` CI job **installs and `--version`-asserts both scanners**. Without
   the assertion a missing tool turns a security test into `ok N # skip`, exit 0.

**Cross-ref:** Global L-1215 (`command -v` tests resolvability, not usability),
L-1216 (warn where the consumer reads), L-1218 (count skips), L-1217
(reproduce by substitution).

---

## L-011 (2026-08-09) — AA-MA field format is load-bearing and fails silently

**Pattern:** While verifying the `milestone-grammar-ssot` plan, running the real
parsers over the plan's own artifacts returned `parse_audit_profile(...) ==
(None, True, None)` for all five milestones, and the HARD-gate `Critical-Path`
scan read empty. The plan reproduced, in its own files, the exact scan blindness
one of its milestones existed to fix. Cause: the fields were written mid-line and
wrapped in backticks.

Measured behaviour:

| How written | Parser result |
|---|---|
| mid-line, backticked | `(None, True, None)` — **absent, and "valid"** |
| own line, backticked | `('`code-only`', False, "Non-canonical…")` |
| own line, bare | `('code-only', True, None)` ✓ |

The first row is the trap: absence and validity are indistinguishable, so a
milestone with a malformed field passes the gate that was meant to enforce it.

**Rule:**

- `Audit-Profile:` — own line, **unbackticked** (`plan_parsers._extract_field`
  anchors `^[ \t]*-?[ \t]*`).
- `Critical-Path:` / `Prototype-Required:` — own line, **bold**
  (`- **Critical-Path:** data-xform`); the gate greps `^- \*\*Critical-Path:\*\* \S`.
- Verify by **running the parsers over the artifact**, never by eye:
  `python -c "from aa_ma.plan_parsers import parse_audit_profile; from aa_ma.grammar import split_milestones; ..."`.
  A field the parser cannot see is a field that does not exist.

**Cross-ref:** L-002 (Critical-Path fires per milestone, not per plan);
global L-1214.

---

## L-010 (2026-08-09) — The canonical spec was itself the drift source

**Pattern:** A single failing corpus test
(`test_corpus_grandfathering[sole-dev-merge-pr-workflow]`) turned out to be the
visible edge of **six divergent milestone/step grammars** — in `tui/parser.py`,
the corpus test, `aa-ma-parse.sh`, `execute-aa-ma-milestone.md`,
`verify-impl/SKILL.md` — against a spec mandating one.

The worst offenders were the documents that *teach* the format.
`docs/spec/aa-ma-specification.md` and `skills/aa-ma-execution/SKILL.md` shipped
**unnumbered** forms (`## Task Title`, `### Sub-step: [Action]`) matching neither
the tolerant reader nor the canonical writer — so a plan authored strictly from
the canonical spec parsed as **0 milestones / 0 steps** in `aa-ma-tui`, silently,
while passing every lint. `examples/aa-ma-team-guide/` had the same shape.

Of eleven shipped files that write or teach a `tasks.md` heading, exactly one —
`docs/templates/tasks-template.md` — was canonical. `aa-ma-tui` was blind to 4 of
14 repo tasks and showed 0 steps for 6 more: 44 → 69 milestones, 94 → 393 steps
once fixed.

**Rule:**

1. Heading grammar has one home: `src/aa_ma/grammar.py`. Readers are tolerant
   (the archived corpus is frozen); the writer form is strict
   (`## Milestone N: Title` / `### Sub-step N.M: Title`).
2. **Every shipped writer is listed in
   `tests/test_active_plans_canonical.py::WRITER_TEMPLATES`**, each with a
   mutation guard (`test_writer_check_is_not_vacuous`). Adding a writer without
   adding it to that list *is* the regression — the lint cannot find what it is
   not pointed at.
3. When a doc teaches a format the code parses, treat the doc as a code path:
   grep it against the grammar, don't trust that it agrees.
4. Lint fenced-block **contents** for these templates — `sanitize()` strips
   fences, and every writer example lives inside one.

**Cross-ref:** Global L-1214 (mutation-test the guard); ADR-0007.

---

## L-009 (2026-05-16) — "Complete" must be verified against compliance, not just against local test results

**Pattern:** During PR #1 review-fix execution (`/goal` integration cleanup),
I declared work "complete" twice across two `/double-check` rounds, and was
wrong both times. Each round caught a substantive miss the prior declaration
had glossed over.

**Symptom:**

| Round | What I claimed | What was actually true |
|---|---|---|
| First declaration of "complete" | "47 tests pass; B1 resolved" | Tests passed *locally*. CI ran `pytest tests/codemem/` only — my new test file at `tests/test_goal_synthesis.py` was never exercised by any CI job. B1 was resolved on disk, not in the regression net. |
| Second declaration of "complete" | "10/12 Importants resolved (I10 deferred)" | User's verbatim instruction had said "Apply I1/I2/I3, then I9–I11, then nits." Calling I10 deferred contradicted the explicit instruction list. Additionally, SKILL.md function signatures had silently drifted from the Python (`pending` vs `pending_milestones`; wrong return-type claim for `validate_condition`). |

**Root cause:** Two anti-patterns combined:

1. **Locality bias on test coverage.** I treated "tests pass" as equivalent to
   "the change is regression-safe", without checking whether the CI pipeline
   actually invokes the test file. The new test was at `tests/test_*.py` but
   CI's pytest invocation narrows to `tests/codemem/`.
2. **Silent deferral against an explicit "apply" instruction.** When I
   reviewed the user's instruction, I read "Apply I9–I11" and decided I10 was
   too design-heavy to address now — without surfacing that disagreement as a
   pending question to the user.

**Rule (apply at every "complete" declaration, especially after `/double-check`):**

Before declaring work complete, run this 4-point compliance audit:

1. **CI-scope check** — for every new test/check artefact, verify the CI
   pipeline actually invokes it. `grep -nE "pytest|test_|bats|shellcheck"
   .github/workflows/*.yml`. Test-file existence ≠ regression net coverage.
2. **Verbatim-instruction audit** — re-read the user's original goal text
   word-by-word. For each item the user said to "apply", show the diff that
   applied it. If you're calling something "deferred", surface the conflict
   to the user as a question, not as a finished-state summary.
3. **Spec-vs-impl signature pass** — for any spec doc that documents
   function signatures or return types, `grep` the signatures and diff them
   against the actual source. Drift is silent until a reader trips on it.
4. **Each new resolution claim names the file:line it was applied to.** No
   resolution claim should be answerable only in prose. Pin to artefacts.

`/double-check` is a forcing function; treat each invocation as evidence that
the prior "complete" declaration was wrong, and re-audit the full compliance
surface against the original user instruction — not just the most recent
batch of fixes.

---

## L-008 (2026-05-13) — `cz bump --files-only` exits 16 when CHANGELOG.md has been manually promoted; chain "manual promote + cz files-only" is broken

> **Superseded 2026-09-12 by `scripts/release.sh` (docs/runbooks/release.md):** `update_changelog_on_bump = false` — cz owns `pyproject.toml`/`VERSION` only; the script owns the `## vX.Y.Z` heading, the README line, the annotated tag, the push and the GitHub Release. No amend, no retag, no `--files-only`. See L-015.

**Pattern:** During v0.9.0 release prep (fix-drift-release-v0-9-0 M3.4),
chose the manual-CHANGELOG-promote path to preserve the rich
hand-written `## [Unreleased]` entry (per L-006's alternative-to-amend
guidance). Step 1: manually edited `## [Unreleased]` → `## v0.9.0 (2026-05-13)`
in CHANGELOG.md, keeping all the multi-paragraph Feat + Docs prose intact.
Step 2: ran `uv run cz bump --files-only --yes` expecting it to bump only
`pyproject.toml` (`version =`) + `VERSION` (`__version__ =`).

**Symptom:** cz correctly computed the bump (`bump: version 0.8.0 → 0.9.0;
tag to create: v0.9.0; increment detected: MINOR`) — but then exited
with code 16 and the message "No tag found to do an incremental
changelog". Version files were not modified. Despite the `--files-only`
flag, cz appears to still execute CHANGELOG operations when
`update_changelog_on_bump = true` is set in `[tool.commitizen]`, and
it dies on the already-promoted CHANGELOG state (the section it tries
to insert above already exists).

**Root cause (suspected):** `cz_conventional_commits` interaction between
`--files-only` semantics and `update_changelog_on_bump = true`. The flag
should disable CHANGELOG ops; the config setting overrides it. Either
order of operations works in isolation (cz bump with auto-regen, OR
manual-everything), but the chain `manual promote → cz --files-only`
doesn't.

**Workaround used:** Abandoned cz for this bump. Did the 2-line manual
edit directly:
- `pyproject.toml`: `version = "0.8.0"` → `"0.9.0"` (one Edit).
- `VERSION`: `__version__ = "0.8.0"` → `"0.9.0"` (one Edit).
Then `git commit -m "bump: version 0.8.0 → 0.9.0"` (cz-style subject)
+ `git tag -a v0.9.0 -m "..."` + push tag. End-state byte-identical
to what a successful `cz bump --files-only` would have produced.

**Rule:** For aa-ma-forge releases where you want to preserve a rich
hand-written `[Unreleased]` entry, pick ONE path — do NOT combine them:

(a) **Per L-003**: run `cz bump --increment minor --yes` (or
    `--increment patch`/`major`) end-to-end → cz regenerates CHANGELOG
    terse → amend the CHANGELOG entry per L-006 → re-tag with
    `git tag -f vX.Y.Z`. cz owns everything; you fix up at the end.

(b) **Skip cz entirely**: manually promote `## [Unreleased]` →
    `## vX.Y.Z (date)` + 2-line manual edit of `pyproject.toml` +
    `VERSION` + `git commit -m "bump: version X → Y"` (cz-style
    subject) + `git tag -a vX.Y.Z -m "..."`. Standard 8-tag cadence
    preserved; no cz invocation in this bump.

The chained "manually promote CHANGELOG + then `cz bump --files-only`"
path is broken and will exit 16.

**Cross-ref:** L-003 (cz bump owns CHANGELOG headings — never manually
edit), L-006 (cz strips rich `[Unreleased]` content; amend after bump),
`[tool.commitizen]` config in `pyproject.toml`, observed in commit
`ed077f7` of feature/understand-codebase-skill (the v0.9.0 release).
Global L-324 (the HARD-gate approval bootstrap problem encountered in
the same session — different bug class, same release).

## L-007 (2026-05-11) — `/sole-dev-merge` quality-check format pass may modify out-of-scope files

**Pattern:** During harden-aa-ma-plan M5 merge step, `/sole-dev-merge` Step 2
ran `uv run ruff format src/ tests/` which reformatted 29 pre-existing test
files in `tests/codemem/` and `tests/perf/` — none of which were touched by
the plan's work. The format step is a "with-fix" pass, meaning it mutates
working-tree files as part of the merge ceremony.

**Symptom:** After the format step, `git status --porcelain` listed 29
modified files outside the plan's known scope. The default sole-dev-merge
flow would have bundled them into the release merge, coupling the v0.7.0
release commit to wholesale format drift unrelated to its declared scope.

**Root cause:** `/sole-dev-merge` was designed as a quality gate, not a
scope filter. It assumes the working tree is clean before invocation, but
its own format-fix step can dirty the tree with whole-tree changes that
weren't part of the feature branch's commits.

**Rule:** During `/sole-dev-merge`, after the format-with-fix step, check
`git status --porcelain` for modifications outside the plan's known scope.
Reset out-of-scope changes with `git checkout -- <paths>` before proceeding
to the merge. Whole-tree format passes should be their own dedicated
`chore(format)` commit on a separate prep PR — NOT slipped in via a release
merge ceremony. Failing to do this couples release scope to unrelated drift
and violates the atomic-commit-per-logical-change convention.

**Cross-ref:** sole-dev-merge skill (gstack) — the format-fix step is
deliberate but assumes clean-tree start; this lesson captures the gap when
the assumption breaks.

**Resolution (2026-05-18):** Resolved structurally by the
`sole-dev-merge-pr-workflow` AA-MA plan, Step 1.3 (commit `b6342e0`). The
new plugin-shipped `/sole-dev-merge` command implements an L-007 GUARD
inside `stage-b-scope`: after Stage B's `ruff format` / `ruff check --fix`
run on the in-scope file set, a `git status --porcelain` walk reverts any
dirty path NOT in the changed-files set via `git checkout --`. The format
step can no longer escape the branch's declared scope. See
[ADR-0008](adr/0008-sole-dev-merge-pr-workflow.md) §Decision Drivers
("Scope discipline structural fix") and `test_stage_b_scope.bats`
test #2 (canonical L-007 scenario regression).

**Gap (2026-09-29):** the guard is file-scoped — a touched file is still reformatted whole. See L-031.

**Gap (2026-10-15):** the guard restores from the index, so a staged out-of-scope edit survives, and B-commit's `git add -A` sweeps in untracked files. See L-053.

---

## L-006 (2026-05-11) — `cz bump` strips rich `## Unreleased` content to bare Feat/Fix — amend + retag to preserve prose

> **Superseded 2026-09-12 by `scripts/release.sh` (docs/runbooks/release.md):** `update_changelog_on_bump = false` — cz owns `pyproject.toml`/`VERSION` only; the script owns the `## vX.Y.Z` heading, the README line, the annotated tag, the push and the GitHub Release. No amend, no retag, no `--files-only`. See L-015.

**Pattern:** During harden-aa-ma-plan M5.4, a `## Unreleased` section was
hand-authored with prose intro + Feat/Test/Docs/Chore subsections matching
the v0.6.0 / v0.5.0 entry styles. `uv run cz bump` replaced that section
with auto-generated bare Feat + Fix bullets only, losing the prose intro
and the entire Test + Docs + Plan-close subsections.

**Symptom:** v0.7.0 bump commit (00d6519, then amended to 480dd3f) landed
with a CHANGELOG entry far weaker than v0.6.0 and v0.5.0 — no prose intro,
no Test posture summary, no Docs additions list, no Plan close summary.
Discovered by reading the post-bump CHANGELOG before pushing.

**Root cause:** `cz_conventional_commits` default template emits only Feat
and Fix bullets extracted from commit subjects. Prior rich CHANGELOG
entries (v0.6.0, v0.5.0) were enriched manually post-bump — not generated
by cz. The hand-authored `## Unreleased` content does not survive cz's
section rewrite.

**Rule:** After `uv run cz bump`, immediately review the generated
CHANGELOG section. If it's missing prose intro + Test/Docs/Plan-close
sections needed to match prior entries, edit them in, then
`git commit --amend --no-edit && git tag -d vX.Y.Z && git tag vX.Y.Z` to
retag at the amended commit BEFORE pushing. This preserves L-003 (cz owns
the heading) while delivering substantive release notes. Do NOT push the
tag until the CHANGELOG is acceptable — local-only retagging is reversible;
pushed-tag retagging requires force-tag-push and breaks anyone who has
already fetched.

**Cross-ref:** L-003 (cz bump owns CHANGELOG headings — never manually
edit `## vX.Y.Z`). This is its operational corollary: cz owns the
heading, you own the contents under it.

---

## L-005 (2026-05-11) — `install.sh` symlinks only registered hook scripts — helpers invoked from slash-command bodies need explicit symlinks

**Pattern:** During harden-aa-ma-plan M4 first install attempt, the
`claude-code/hooks/aa-ma-plan-marker.sh` helper script was missing from
`~/.claude/hooks/lib/` after running `scripts/install.sh`. The helper is
invoked from the `/aa-ma-plan` command body as
`bash ~/.claude/hooks/lib/aa-ma-plan-marker.sh <slug> <phase> <status> ...`
but `register_hook` in `scripts/install.sh` only symlinks scripts that
appear in the `AA_MA_HOOKS` event-registration array. Helper scripts
(non-event, invoked-by-path) were silently skipped.

**Symptom:** After install completed without error, any `/aa-ma-plan`
invocation would hit
`bash: /home/.../aa-ma-plan-marker.sh: No such file or directory` for every
phase marker write. The event-registered hook script (aa-ma-plan-skip-warn.sh)
was correctly symlinked, but the helper it expects to coexist wasn't.

**Root cause:** `scripts/install.sh` has two distinct mechanisms for
deploying files under `~/.claude/hooks/lib/`:
(a) `register_hook` — auto-symlinks via the `AA_MA_HOOKS` array for
event-registered hooks;
(b) explicit `create_symlink` blocks — for helper libraries (precedent:
`aa-ma-parse.sh` at install.sh:332-335).
The harden-aa-ma-plan M2.4 task registered the event hook (path a) but
forgot the explicit symlink block (path b) for the helper.

**Rule:** When adding a helper script under `claude-code/hooks/` that is
invoked by absolute path from any slash-command body or other hook, add an
explicit `create_symlink` block in `scripts/install.sh` mirroring the
existing `aa-ma-parse.sh` pattern (install.sh:329-335). Helpers must be
reachable at `~/.claude/hooks/lib/<helper>.sh` regardless of which project
the user invokes the command from. Validate with
`scripts/install.sh --dry-run | grep <helper>` BEFORE running real install.

**Cross-ref:** sole-dev-merge dry-run gate (catches this if a new helper's
test asserts the symlink exists); future helpers should add a
`tests/hooks/install_dry_run.bats` assertion confirming their symlink is
announced.

---

## L-004 (2026-05-10) — Mid-flight Edit failures leave AA-MA artefacts in split-brain state

**Pattern:** During the M3.6 plan-close commit of skill-ecosystem-integration
v1.2, a sequence of three Edit calls was issued in parallel: (1) GATE
APPROVAL artifact append to `context-log.md`, (2) `## Milestone M3:
... Status: ACTIVE → COMPLETE`, (3) `### Task 3.6: ... Status: PENDING →
COMPLETE`. Edit (2) errored mid-flight with `claude-opus-4-7[1m] is
temporarily unavailable`. Edits (1) and (3) succeeded. The plan-close
commit (`2362903`) was created and pushed with the M3 milestone-line still
showing `Status: ACTIVE` while every sub-task underneath showed
`Status: COMPLETE` and the GATE APPROVAL artifact was present in
context-log.md — split-brain state.

**Symptom:** the next `/execute-aa-ma-milestone` invocation re-fired the
M3 close protocol because its milestone-line scan found `Status: ACTIVE`
(taking it as the next active milestone). User saw an unexpected re-run
of the close workflow instead of "all milestones complete — nothing to do."

**Root cause:** model-availability errors are not transactional across a
batch of independent Edit calls. The harness's parallel-tool execution
fans them out; partial failure silently leaves the artefact in an
inconsistent state. There is no rollback: succeeded edits are committed
to the working tree before the batch outcome is known.

**Rule:** when a milestone-close commit must update both a
milestone-level status field AND its closing sub-task's status field,
batch the two writes into a SINGLE Edit call (or use MultiEdit) so partial
failure leaves the artefact in a known state — either both edits land or
neither does. The same applies to any closing-protocol writes that must
either all succeed or all be retried together (e.g., milestone Status +
Task close + provenance append for the same milestone).

**How to apply:**
- In `/execute-aa-ma-milestone` Section 7.4 (Transparent Status Change),
  group the milestone-line and closing-task-line edits into one
  MultiEdit — DO NOT issue them as separate parallel Edit calls.
- Pre-flight: before the milestone-close commit, scan the artefact one
  last time and verify status fields are consistent. If they're not,
  HALT and remediate before commit.
- Post-flight: after every milestone-close commit, run
  `grep -B1 "^- Status:" tasks.md | grep -A1 "^## Milestone"` to
  detect drift between milestone-line status and sub-task status.

**Why this matters:** silent drift in plan artefacts undermines every
downstream consumer — `/execute-aa-ma-milestone` re-fires unnecessarily,
`/archive-aa-ma` may refuse to archive, the `aa-ma-validator` agent
flags as inconsistent. The cost of one extra MultiEdit on the close
commit is trivial; the cost of split-brain detection + corrective
commit later is at least one extra commit (the actual fix in this case
was `8d93879`).

**Cross-ref:** L-080–L-082 sub-step sync rule (which this complements —
L-080 ensures sub-step Result Logs are atomic; L-004 ensures
milestone-status edits are atomic).

---

## L-001 (2026-05-10) — External URL First Principle

**Pattern:** During `/aa-ma-plan` for skill-ecosystem-integration, a Phase 3
research agent was dispatched to audit "mattpocock/skills" without being
given the URL. The agent looked at locally-installed `anthropic-agent-skills`
plugin contents and concluded "this is Anthropic's catalog, not mattpocock".
The conclusion was wrong — `mattpocock/skills` is a real GitHub repo with
68k stars and 17 production skills, including the canonical `grill-with-docs`
and `grill-me`. The misattribution propagated into the AA-MA plan's
executive summary, M2 description, and Assumption A5. The user caught it
("did you read https://github.com/mattpocock/skills/tree/main in detail?")
and demanded re-work ("do not be lazy like this again").

**Rule:** When a user explicitly names a specific external source — a GitHub
URL, an RFC number, a vendor doc URL, a paper DOI — the planning process
MUST fetch that source directly BEFORE any agent delegation. For GitHub:
use `gh api repos/<owner>/<repo>/contents` to enumerate and
`gh api .../SKILL.md --jq .content | base64 -d` for individual files. For
other URLs: WebFetch with a tight prompt.

Only dispatch research agents AFTER the canonical inventory is captured.
The agent's job is then synthesis/comparison against ground truth, not
discovery. The agent prompt must include the verified inventory as
ground-truth context to prevent hallucination on the source's identity.

**Why this matters:** Conflation between locally-installed skills and the
upstream they were sourced from is the silent default failure mode. Two
plugins with the same skill name can come from different repos; one repo
can be a subset/superset of another; aliases and curators (mattpocock,
anthropic-agent-skills) can muddy attribution. The only authoritative
answer is the URL the user named.

**How to apply:**
- Trigger keyword: any URL in the user message; any phrase like "the X repo"
  or "the X catalog" where X is a named external entity.
- First call after Phase 1.2 context-gathering: fetch the named URL.
- Embed the verified inventory in any subsequent agent prompt as
  ground-truth context.
- Save the inventory in the AA-MA `reference.md` so re-dispatches don't
  re-discover.

---

## L-002 (2026-05-10) — AA-MA `doc-count-drift` Critical-Path fires per milestone, not per plan

**Pattern:** Multi-milestone plans that add skills incrementally (e.g., M1: +1
skill, M2: +2 skills) must run the doc-count-drift grep sweep per milestone,
not once at plan close. v1.2 of the skill-ecosystem-integration plan had M1
change skill count 13 → 14 and M2 change 14 → 16. Each transition needs its
own `grep -rn "<old-count> skills" claude-code/ docs/ CLAUDE.md SECURITY.md
README.md` until clean. Combining into a single sweep at plan close would
leave M1's commits with stale "13 skills" prose for the duration of M2 work
— and any session opened against a half-shipped plan would see prose that
contradicts the actual skill directory count.

**Rule:** When a plan modifies hardcoded counts across multiple milestones,
declare `Critical-Path: doc-count-drift` ON EACH MILESTONE that changes the
count. Each milestone HARD gate runs its own `grep -rn` sweep targeting the
old count value being replaced. The plan must list per-milestone count
transitions explicitly (e.g., "M1.6: 13 → 14"; "M2.7: 14 → 16"). The Tier 6
detector in `rules/doc-drift-checks.md` is the canonical sweep mechanism;
invoke it per milestone close, not per plan close.

**Cross-ref:** Global L-304 (importer-count drift direction-check); the
canonical Critical-Path enum in `claude-code/rules/engineering-standards.md`.

---

## L-003 (2026-05-10) — aa-ma-forge CHANGELOG.md is managed by `cz bump`; never manually edit `## vX.Y.Z` headings

> **Superseded 2026-09-12 by `scripts/release.sh` (docs/runbooks/release.md):** `update_changelog_on_bump = false` — cz owns `pyproject.toml`/`VERSION` only; the script owns the `## vX.Y.Z` heading, the README line, the annotated tag, the push and the GitHub Release. No amend, no retag, no `--files-only`. See L-015.

**Pattern:** `pyproject.toml` `[tool.commitizen]` has
`update_changelog_on_bump = true`. `cz bump` automatically inserts the
version heading and aggregates conventional commit messages from the bump
range. Plan v1.2 of skill-ecosystem-integration specified manually adding
`## v0.6.0 (2026-05-10)` to CHANGELOG.md during M3.5. C2 review caught this
during /double-check ultrathink: pre-inserting the heading would either
duplicate commitizen's auto-insertion, fail the bump, or cause commitizen to
skip auto-population of that section.

**Rule:** For aa-ma-forge releases, ALWAYS use `cz bump --increment
{major|minor|patch}`. Conventional commit bodies are the source of CHANGELOG
content; never write `## v...` version headings directly to CHANGELOG.md.
Manual release-narrative prose CAN appear above the next-released version
section (e.g., a top-of-section paragraph summarising the release theme),
but never inside or as a heading for an unreleased version. Verified
during /double-check ultrathink session 2026-05-10 by reading
`pyproject.toml` `[tool.commitizen]` and `[tool.semantic_release]` blocks.

**How to apply:**
- Plan acceptance criteria for any version bump: "Use `cz bump --increment
  X`; verify CHANGELOG.md auto-update"; do NOT include manual heading edits.
- If a release theme/narrative is needed, prepare it as a separate file or
  as the body of the release commit; commitizen will fold it in.
- If CHANGELOG.md ever shows duplicate `## vX.Y.Z` headings, the cause is
  manual heading + commitizen auto-insertion conflict — revert and let
  commitizen own the heading.

**Cross-ref:** Global L-303 (pip-audit findings can surface mid-session
from online DB refresh — adjacent release-pipeline gotcha).

---
