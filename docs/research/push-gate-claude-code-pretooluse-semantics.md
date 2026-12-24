# How does a settings-level PreToolUse Bash hook behave in Claude Code (output, failures, auto mode, precedence, environment)?

**Created:** 2026-12-21
**Author:** aa-ma-researcher (Claude), for push-gate plan (`.claude/dev/completed/push-gate/`)
**Reviewed-Through-Date:** 2026-12-21 (official docs fetched this day; changelog head = 2.1.353, Dec 18 2026; installed CLI 2.1.353)
**Valid-Through:** 2027-Q1 (invalidated by any Claude Code release that changes hook decision control, `onFailure`, auto-mode hook handling or settings `env` reload; note the Feb 16 2027 auto-mode server-side review change flagged in permission-modes)
**Sources:**
- https://code.claude.com/docs/en/hooks — PreToolUse decision control, JSON output, exit codes, timeouts, `onFailure`, input fields, inherited env, subagents
- https://code.claude.com/docs/en/hooks-guide — combining hooks, hooks and permission modes, limitations, "Hook JSON has no effect"
- https://code.claude.com/docs/en/permissions — precedence among rules/hooks/mods, hook approvals in auto and plan mode, mode table
- https://code.claude.com/docs/en/permission-modes — classifier decision order, actions no mode auto-approves, dontAsk, bypassPermissions, protected paths
- https://code.claude.com/docs/en/auto-mode-config — `autoMode.soft_deny` semantics, "add a human checkpoint"
- https://code.claude.com/docs/en/settings — when settings edits take effect (hot reload)
- https://code.claude.com/docs/en/settings-reference — `env` key: when applied, shell interaction, ignored variables
- https://code.claude.com/docs/en/env-vars — shell vs settings env, precedence, `CLAUDE_ENV_FILE`, subprocess scrub
- https://code.claude.com/docs/en/tools-reference — Bash env persistence; split-pane teammate env
- https://code.claude.com/docs/en/sub-agents — background subagent permission prompts
- https://code.claude.com/docs/en/changelog — version entries 2.1.77, 2.1.101, 2.1.211, 2.1.288, 2.1.295, 2.1.323, 2.1.345

## Answer

Print one JSON object on stdout and exit 0: `{"hookSpecificOutput":{"hookEventName":"PreToolUse","permissionDecision":"ask"|"allow","permissionDecisionReason":"…"}}`. A crash, an exit code other than 0 or 2, invalid JSON or a timeout **fails open**: the call goes on through the normal permission flow. The exception is a hook with `"onFailure": "block"` (v2.1.295+), which makes any failure block the call. In auto mode, a settings-file hook's `"ask"` normally goes to the user prompt, not the classifier. Its `"allow"` "can skip the classifier", so the classifier-internal `autoMode.soft_deny` is not consulted. `permissions.deny` and `permissions.ask` rules are still evaluated over any hook decision. Several hooks combine as deny > defer > ask > allow. Hooks inherit Claude Code's process environment. A shell export before launch reaches them. Bash-tool `export`s and `CLAUDE_ENV_FILE` do not (no doc says they do). A settings `env` edit **is** applied to the running session when the file is saved.

## Evidence

### 1. Output JSON for ask and allow

- PreToolUse puts its decision inside `hookSpecificOutput`. `hookEventName: "PreToolUse"` is required, and the decision fields are `permissionDecision` (`allow`/`deny`/`ask`/`defer`), `permissionDecisionReason`, `updatedInput` and `additionalContext`. The top-level `decision`/`reason` fields are deprecated for this event. https://code.claude.com/docs/en/hooks#pretooluse-decision-control ; `hookSpecificOutput` "requires a `hookEventName` field set to the event name" — https://code.claude.com/docs/en/hooks#json-output
- `"ask"` "prompts the user to confirm". `"allow"` "skips the permission prompt, except for actions no mode auto-approves and reads from network paths". https://code.claude.com/docs/en/hooks#pretooluse-decision-control
- `permissionDecisionReason`: for `"ask"` it "can be shown to the user in the permission prompt". For `"allow"` and `"defer"` it is "written to the debug log only". For `"deny"` it is "shown to Claude". (same section)
- The ask prompt carries a source label: `[settings]` for a hook from any settings file. (same section)
- Universal fields (https://code.claude.com/docs/en/hooks#json-output):
  - `continue` (default `true`): if `false`, Claude ends its turn. It "doesn't block a PreToolUse tool call".
  - `stopReason`: shown to the user when `continue` is `false`.
  - `suppressOutput` (default `false`): "Has no effect".
  - `systemMessage`: "Warning message shown to the user". The docs add that "some events discard them or deliver `systemMessage` somewhere other than the transcript".
- `systemMessage` on an **allow** outcome: there is no explicit statement for PreToolUse+allow. The closest text is the Windows guidance: "To still show the warning on `PreToolUse`, print it to stdout as the `systemMessage` field of one JSON object" (a hook that exits 0 so the call goes ahead). https://code.claude.com/docs/en/hooks#failed-hooks-on-windows-without-git-bash. Explicit PreToolUse+allow display: **not stated**.
- Stdout must be exactly one JSON object with only whitespace around it. Output that doesn't start with `{` is treated as plain text, so a shell-profile `echo` silently voids the JSON. https://code.claude.com/docs/en/hooks#exit-code-0 ; https://code.claude.com/docs/en/hooks-guide#hook-json-has-no-effect
- A misplaced `permissionDecision` at the top level is ignored without an error (debug log: `Hook JSON output had unrecognized keys`). https://code.claude.com/docs/en/hooks-guide#fields-at-the-wrong-level
- 10,000-character cap on `systemMessage`/`additionalContext`. https://code.claude.com/docs/en/hooks#json-output

### 2. Exit codes, failure, timeout (fail-open question)

- Exit 0 means success and the JSON fields apply. Exit 0 with no output means "no decision; normal permission flow applies … staying silent doesn't approve it". https://code.claude.com/docs/en/hooks#exit-code-output ; https://code.claude.com/docs/en/hooks#how-a-hook-resolves
- Exit 2 is a blocking error and blocks the PreToolUse call. The reason is stderr, or the JSON's reason if the JSON blocks. "Even a `permissionDecision` of `"allow"` doesn't let the action through." https://code.claude.com/docs/en/hooks#exit-code-2
- Any other exit code, a failure to start, or invalid JSON is a **non-blocking error**: "The action proceeds unless the hook is one whose failure blocks the action, such as a hook with its `onFailure` field set to `"block"`." https://code.claude.com/docs/en/hooks#exit-code-output
- Stdout × exit-code table (https://code.claude.com/docs/en/hooks#exit-code-output):
  - Valid JSON with a non-0/2 exit: "Success. Claude Code ignores the exit code, and the fields alone decide." Under `onFailure: "block"` the run counts as a failure instead.
  - Unparseable JSON with exit 0: non-blocking error (the call proceeds).
- "Exit code 1 without valid JSON output is a non-blocking error … To enforce a policy, use `exit 2`." https://code.claude.com/docs/en/hooks#other-exit-codes
- Timeout:
  - Defaults are 600 s for `command`/`http`/`mcp_tool`, 30 s for `prompt` and 60 s for `agent`. Change one with the handler's `timeout` field, in seconds. https://code.claude.com/docs/en/hooks#timeouts ; https://code.claude.com/docs/en/hooks#common-fields
  - "On `PreToolUse`, a timed-out `command` … hook doesn't block the tool call … The call continues through the normal permission flow, so don't count on a stalled hook to act as a gate." (same section)
- `onFailure: "block"` (command/HTTP hooks; requires v2.1.295+): blocks on all of these:
  - can't start;
  - an exit code other than 0 or 2, "even if it printed JSON that allows the action";
  - timeout;
  - invalid output (unparseable JSON or a schema failure). Plain-text stdout is not a failure.

  "With `"block"` set, a failure does what exit code 2 does on that event." https://code.claude.com/docs/en/hooks#block-the-action-when-a-hook-fails ; changelog 2.1.295: "Added `onFailure: "block"` for command and HTTP hooks"
- A hook that prints its decision and then leaves a background process with stdout/stderr open: Claude Code **blocks** the call (`stdio went quiet`). https://code.claude.com/docs/en/hooks#hooks-that-start-a-background-process
- Changelog 2.1.288: hooks whose matching failed, or whose tool input could not be serialised, now block the call. Changelog 2.1.323: if the permission check errors after a hook `"allow"`, the call is "decide[d] … as if no hook had answered". https://code.claude.com/docs/en/changelog

### 3. Auto mode: does "ask" reach the user, and does "allow" skip the classifier?

- **ask**: "In auto mode, a PreToolUse hook's `"ask"` normally sends the tool call to the permission prompt, and the classifier doesn't decide it." The exceptions are:
  - calls Claude Code's own checks also flag (protected-path writes, unsandboxed retries), where "the classifier can deny one of these calls before any prompt appears";
  - `SubagentHandback`, which never prompts.

  https://code.claude.com/docs/en/hooks#pretooluse-ask-decisions-in-auto-mode
- Auto mode "still shows you those prompts" forced by ask rules or a hook. https://code.claude.com/docs/en/permission-modes#switch-permission-modes. Changelog 2.1.211: "a hook `ask` now floors the decision at a prompt" (fix for unsandboxed Bash). https://code.claude.com/docs/en/changelog
- **allow**: auto mode ignores `"allow"` from hooks in a skill, command or subagent (v2.1.345+). To lift that, "move the hook to a settings file … a call that it allows can skip the classifier". https://code.claude.com/docs/en/permissions#hook-approvals-in-auto-mode. The wording is "can skip", not "always skips". The full set of conditions under which a settings-hook allow still goes to the classifier is **not stated**, beyond the listed exceptions (actions no mode auto-approves, network-path reads).
- **`autoMode.soft_deny`** is a classifier-internal list of "prose descriptions, read as natural-language rules". The tiers inside the classifier are hard_deny > soft_deny > allow > user intent. https://code.claude.com/docs/en/auto-mode-config#override-the-block-and-allow-rules. The classifier is "a second gate that runs after the permissions system". https://code.claude.com/docs/en/auto-mode-config#where-the-classifier-reads-configuration. So an entry such as `"Bash(git push:*)"` in `soft_deny` is prose to the classifier, not a permission pattern. A call that skips the classifier does not reach it (derived from the two cites above; the docs do not name soft_deny or hard_deny in the hook-allow text).
- Classifier decision order: (1) allow/ask/deny rules resolve first, and "Ask rules that match on a command's content, such as `Bash(git push *)`, fall back to a permission prompt"; (2) read-only and working-dir edits; (3) everything else goes to the classifier. https://code.claude.com/docs/en/permission-modes#how-auto-mode-evaluates-actions
- The docs' own push-checkpoint recipe is `permissions.ask: ["Bash(git push *)", "Bash(gh pr create *)"]`. They note that `git -C <dir> push` / `git -c k=v push` don't match and say "For a checkpoint that inspects the full command text, add a PreToolUse hook". https://code.claude.com/docs/en/auto-mode-config#add-a-human-checkpoint
- `autoMode` is read only from `~/.claude/settings.json`, managed settings and `--settings`, never from project or local settings. https://code.claude.com/docs/en/auto-mode-config#where-the-classifier-reads-configuration
- Version requirements: `onFailure` needs ≥2.1.295. The skill/agent-hook allow limit needs ≥2.1.345 (settings hooks are exempt). The ask floor was fixed in 2.1.211. Installed 2.1.353 meets all three. Permission-modes also says auto mode needs v2.1.345+ to keep working from Feb 16 2027. https://code.claude.com/docs/en/permission-modes#eliminate-permission-prompts-with-auto-mode

### 4. Precedence

- "PreToolUse hook decisions don't bypass permission rules. Claude Code evaluates deny and ask rules regardless of what a PreToolUse hook returns: a matching deny rule blocks the call, and a matching ask rule still prompts even when the hook returned `"allow"` or `"ask"`." https://code.claude.com/docs/en/permissions#precedence-among-rules-hooks-and-mods
  - Consequence: `permissions.deny: ["Bash(git push --force*)"]` still blocks over a hook `allow`, and any `permissions.ask` rule matching `git push` would defeat the autopilot `allow` (derived).
- Changelog fixes: 2.1.77 "Fixed PreToolUse hooks returning `"allow"` bypassing `deny` permission rules". 2.1.101 "Fixed `permissions.deny` rules not overriding a PreToolUse hook's `permissionDecision: "ask"`". https://code.claude.com/docs/en/changelog
- A hook that exits 2 "stops the tool call before permission rules are evaluated", so it beats allow rules. https://code.claude.com/docs/en/permissions#precedence-among-rules-hooks-and-mods
- Permission rules among themselves are evaluated deny → ask → allow, first match wins. https://code.claude.com/docs/en/permissions#manage-permissions
- Multiple PreToolUse hooks: "precedence is `deny` > `defer` > `ask` > `allow`". https://code.claude.com/docs/en/hooks#pretooluse-decision-control ; "the most restrictive decision applies". Matching hooks "run in parallel", and identical handlers across settings files run once. https://code.claude.com/docs/en/hooks-guide#combine-results-from-multiple-hooks ; https://code.claude.com/docs/en/hooks#hook-handler-fields
- Mods: without managed settings or a Team/Enterprise `/login`, an installed mod handling `tool.check` "can approve a call that a PreToolUse hook blocked" and can skip a hook-forced prompt. https://code.claude.com/docs/en/permissions#precedence-among-rules-hooks-and-mods

### 5. Environment the hook inherits

- "A hook process inherits the parent environment." Claude Code strips `OTEL_*` exporter variables, `CLAUDE_CODE_OAUTH_TOKEN`, and the scrub list when `CLAUDE_CODE_SUBPROCESS_ENV_SCRUB=1`. https://code.claude.com/docs/en/hooks#environment-variables-a-hook-inherits. "Handlers run in the current directory with Claude Code's environment." https://code.claude.com/docs/en/hooks#hook-handler-fields
- The scrub targets credential-looking names and values. "A secret whose variable name and value don't look like a credential" is left in place. https://code.claude.com/docs/en/env-vars#what-the-subprocess-environment-scrub-removes. Whether `CLAUDE_AUTOPILOT` survives is not named explicitly; by the stated rule it is not credential-shaped.
- Shell export before launch: "Set the variable before launching `claude`". "Claude Code reads shell environment variables at startup, so changes to them take effect the next time you launch `claude`." https://code.claude.com/docs/en/env-vars#set-environment-variables ; https://code.claude.com/docs/en/env-vars#precedence. So yes, a launch-shell export reaches hooks (via "inherits the parent environment").
- Bash tool `export`: "Environment variables don't persist. An `export` in one command won't be available in the next." https://code.claude.com/docs/en/tools-reference#what-persists-between-commands. No doc says a Bash-tool export reaches hook processes. **Not stated** explicitly.
- `CLAUDE_ENV_FILE` is a script "Claude Code runs before each Bash command" (env-vars `CLAUDE_ENV_FILE` row). It is writable by SessionStart, Setup, CwdChanged and FileChanged hooks only. https://code.claude.com/docs/en/hooks#persist-environment-variables. No doc says hooks source it. **Not stated**.
- **Settings `env` changes mid-session (the live vector):**
  - "A running session applies new and changed values to its environment when you save the file … Removing a variable from the file doesn't unset it in a running session." https://code.claude.com/docs/en/env-vars#set-variables-in-settings-files
  - User/managed `env` applies "at startup, and again in a running local session when a saved change alters the merged `env`". Project/local `env` applies after workspace trust and is likewise reapplied on save. https://code.claude.com/docs/en/settings-reference#when-claude-code-applies-env-values
  - "Claude Code writes each `env` entry into the process environment." https://code.claude.com/docs/en/env-vars#precedence
  - Combined with "inherits the parent environment", a saved `"env": {"CLAUDE_AUTOPILOT": "1"}` in `~/.claude/settings.json` or `.claude/settings.local.json` would reach later hook runs and persist until restart (derived chain; the docs do not mention hooks in the reload text).
  - `CLAUDE_AUTOPILOT` is not on the list of variables project/local settings can't set. https://code.claude.com/docs/en/settings-reference#variables-claude-code-ignores-in-env
- Guards on that vector:
  - `.claude` (project and `~/.claude/`) is a protected path. In auto mode, protected-path writes are "Routed to the classifier, which decides". In `dontAsk` they are denied; in `bypassPermissions` they are allowed. https://code.claude.com/docs/en/permission-modes#protected-paths
  - A `ConfigChange` hook (matchers `user_settings`, `project_settings`, `local_settings`) can block the reload with exit 2. https://code.claude.com/docs/en/hooks#configchange ; https://code.claude.com/docs/en/hooks#exit-code-2-behavior-per-event
  - Exception: rules saved via "Yes, and don't ask again", `/permissions` or `/model` take effect without running ConfigChange hooks in that session. (same section)
- Hooks hot-reload too: "Direct edits to hooks in settings files are normally picked up automatically by the file watcher." https://code.claude.com/docs/en/hooks#disable-or-remove-hooks ; https://code.claude.com/docs/en/settings#when-edits-take-effect
- Split-pane agent-team teammates: "Claude Code passes the teammate a fixed set of environment variables that doesn't include the one you exported". `--settings '{"env":{…}}'` does propagate. https://code.claude.com/docs/en/tools-reference#task-tracking-tools-in-subagents-and-agent-teams

### 6. Input fields

- Common fields include `session_id`, `transcript_path`, `cwd` ("Current working directory when the hook is invoked"), `permission_mode` (`default|plan|acceptEdits|auto|dontAsk|bypassPermissions`; Manual arrives as `"default"`; "Not all events receive this field"), and `hook_event_name`. PreToolUse adds `tool_name`, `tool_input` and `tool_use_id`. https://code.claude.com/docs/en/hooks#common-input-fields. The PreToolUse/Bash example includes `permission_mode`. (same section)
- Bash `tool_input` fields are `command`, `description`, `timeout` and `run_in_background`. https://code.claude.com/docs/en/hooks#bash
- `agent_id` identifies "the subagent or in-process teammate the hook fires in". `agent_type` is present with `--agent` or inside a subagent. https://code.claude.com/docs/en/hooks#common-input-fields
- Subagents: "Hooks from settings files, managed policy settings, and plugins also run inside subagents … `PreToolUse` … fire the same configured hooks as in the main conversation." https://code.claude.com/docs/en/hooks#hook-locations. Background subagents "surface every permission prompt in your main session". https://code.claude.com/docs/en/sub-agents#tools-permissions-and-results-of-background-subagents
- The `if` filter strips leading `VAR=value` assignments and checks subcommands, `$()` and backticks. It is "best-effort". "When Claude Code can't split the Bash input into subcommands, it runs your hook without applying the pattern." https://code.claude.com/docs/en/hooks#how-if-patterns-match-bash-commands

### 7. Hook "ask" in bypassPermissions / dontAsk

- `"deny"` holds in every mode: "PreToolUse hooks fire before any permission-mode check, in every permission mode, including `dontAsk`", and deny "blocks the tool even in `bypassPermissions`". https://code.claude.com/docs/en/hooks-guide#hooks-and-permission-modes
- **bypassPermissions + hook ask:**
  - The mode "Skips permission prompts, except for the actions no mode auto-approves". That list names explicit **ask rules** but not hook `ask`. https://code.claude.com/docs/en/permission-modes#actions-no-mode-auto-approves
  - Troubleshooting for the rm-prompt override lists "A `PreToolUse` hook answers `ask` for a removal" as a reason the prompt stays on. https://code.claude.com/docs/en/permission-modes#why-the-critical-path-removal-prompt-stays-on
  - Whether a hook `ask` prompts in bypassPermissions for an ordinary command such as `git push`: **not stated**.
- **dontAsk + hook ask:** dontAsk "auto-denies every call that would otherwise prompt". https://code.claude.com/docs/en/permission-modes#deny-tool-calls-that-need-approval-with-dontask-mode. That implies a hook `ask` becomes a deny. The page's explicit deny list names ask rules, not hook `ask`, so the hook case is **not stated** explicitly. Separately, in a `-p` run "where no one can answer that prompt", an ask is denied and Claude reads the reason. https://code.claude.com/docs/en/hooks#pretooluse-decision-control
- Plan mode: a hook `"allow"` "has no effect on a file edit or another call that isn't read-only". https://code.claude.com/docs/en/permissions#hook-approvals-in-plan-mode

## Not pursued
- Context7 `/websites/code_claude` — Context7 tools were not available in this agent's toolset; went straight to the official `.md` pages (fetched as markdown and read in full sections).
- Live test of hook ask/allow in auto mode on 2.1.353 — out of scope for a read-only researcher; the plan's M1 prototype covers it.
- Whether a Bash-tool write (e.g. `jq … > ~/.claude/settings.json`) counts as a protected-path write, as Edit/Write do — the docs list protected paths per tool class; Bash coverage not checked.
- `/sole-dev-merge`'s `sdm.sh` (whether pushes inside a script are visible to a PreToolUse hook) — repo code question, not asked here.
- The user's actual `~/.claude/settings.json` (`permissions.ask`/`deny`, `autoMode`) — not read; precedence answer is doc-level only.
- Mods (`tool.check`) override paths in detail — noted only; the user's setup (managed settings / login type) not checked.
- Code Mode PreToolUse timeout differences (https://code.claude.com/docs/en/code-mode#tool-call-refused-by-a-hook) — not fetched.
- PermissionRequest hook as an alternative gate — not evaluated.
- February 16 2027 auto-mode server-side review change and its effect on hook allow — not followed beyond the version note.
