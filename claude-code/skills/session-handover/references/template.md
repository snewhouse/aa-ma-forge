# Handover — <one-line title>

- **Created:** YYYY-MM-DD, from <session / project it was written in>
- **Repo state when written:** branch `<branch>` @ `<sha>`, active plan `<task-name or none>` (<milestone>)
- **Status:** NOT STARTED | IN PROGRESS (<where>) | BLOCKED (<on what>)
- **Pick up when:** <trigger, e.g. "plan X archived">
- **Location note:** <gitignored via `<rule>` | tracked by choice>

---

## 1. The problem
<One paragraph: what is wrong or what is wanted, and why it matters.>

## 2. Evidence (re-run these first — do not trust this doc blindly)
| # | Check (exact command) | Result when written |
|---|---|---|
| E1 | `<command>` | <output summary> |

## 3. Root cause / background
<Why it is this way. Link the ADRs, commits, and decisions involved.>

## 4. Blast radius
| File | What depends on it / what changes |
|---|---|
<Include re-verify command(s). Mark anything not verified as UNVERIFIED.>

## 5. Options
### A. <name> — ✅ pros / ❌ cons
### B. <name> — **recommended**? ✅ / ❌ / ⚠️ unverified assumptions
<State: decided | left open for next session.>

## 6. Preconditions (do not start until all true)
1. <...>

## 7. Execution steps (TDD; ❓ = Socratic checkpoint)
1. <prototype / RED / GREEN / integrity check / verify / docs>

## 8. Rollback
<How to undo: revert, restore backups, etc.>

## 9. Open questions for the next session (ask, don't assume)
1. <...>

## 10. Related context
<Anything adjacent, and lessons learned.>
