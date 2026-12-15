---
name: extract-lessons
description: "Extract reusable lessons from the current conversation into the project and global lessons files, after the user approves each draft. Use when the user asks to extract, record or capture lessons, after a correction worth keeping, a bug with a non-obvious root cause, an API quirk or a decision with trade-offs, or before ending a session that taught something."
argument-hint: "[focus]"
---

# Extract lessons

Scan the conversation for corrections, root causes, quirks and decisions; draft lessons; write
only the ones the user approves. `$ARGUMENTS`, if given, narrows the scan to that topic.

**Writes:** the project lessons file (if one exists) and the global `~/.claude/docs/lessons.md`.
**Never:** drops a lesson silently, creates a lessons file without the user's yes, or runs `git add`,
commit or push. Changes stay unstaged for review.

Extraction is manual: no hook extracts lessons at session end.

## Step 1 — Resolve the files, their format and the next IDs

Run it from anywhere in the repo (it moves to the git toplevel). It prints one tab-separated line
per file, or a status line when a file is missing, ambiguous or shared.

```bash
# resolve: each target file, its heading form and its next ID.
# why: outside a git repo there is no toplevel, so resolve from the current directory.
cd "$(git rev-parse --show-toplevel 2>/dev/null || pwd)" || exit 1
default_width=3  # the forge form starts at L-001
resolve() {  # $1 = a lessons file -> "<file>\theading=<form>\tnext=<PREFIX>-<id>"
  local ids prefix first form max width
  # Lesson-shaped headings outside code fences: a fenced example is not an entry.
  ids=$(awk '/^([`][`][`]|~~~)/ { fenced = !fenced; next } !fenced' "$1" \
        | grep -oE '^#{2,3} [A-Z][A-Z0-9]*-[0-9]+')
  # L- wins when present, so "## UTF-8" or "## ADR-0001" cannot set the prefix;
  # otherwise the most common prefix (a project file such as GA-).
  if grep -qE '^#{2,3} L-' <<<"$ids"; then prefix=L
  else prefix=$(sed -E 's/^#+ //; s/-[0-9]+$//' <<<"$ids" | sort | uniq -c | sort -rn | awk 'NR == 1 { print $2 }')
  fi
  if [[ -n $prefix ]]; then
    first=$(grep -m1 -E "^#{2,3} ${prefix}-" <<<"$ids"); form=${first%-*}-
    max=$(grep -E "^#{2,3} ${prefix}-" <<<"$ids" | grep -oE '[0-9]+$' | sort -n | tail -n 1)
  else form=none; prefix=L; max=""; fi
  width=${#max}; (( width )) || width=$default_width
  printf '%s\theading=%s\tnext=%s-%0*d\n' "$1" "$form" "$prefix" "$width" "$((10#${max:-0} + 1))"
}
project=""
for f in docs/lessons.md .claude/docs/lessons.md; do
  if [[ -f $f ]]; then project=$f; break; fi
done
if [[ -z $project ]]; then
  shopt -s nullglob; legacy=(.claude/docs/lessons-*.md); shopt -u nullglob
  if (( ${#legacy[@]} == 1 )); then project=${legacy[0]}
  elif (( ${#legacy[@]} > 1 )); then
    (IFS=$'\t'; printf 'project: ambiguous\t%s\n' "${legacy[*]}"); project=-
  fi
fi
case $project in
  "") echo "project: none" ;;
  -) ;;
  *) resolve "$project" ;;
esac
global="$HOME/.claude/docs/lessons.md"
if [[ ! -f $global ]]; then echo "global: none ($global is missing)"
elif [[ -f $project && $(realpath -- "$project") == "$(realpath -- "$global")" ]]; then
  echo "global: same file as the project file"  # one file, one ID sequence
else resolve "$global"; fi
```

The rules it encodes:
- **Project file:** `docs/lessons.md` if present, else `.claude/docs/lessons.md`, else a single
  `.claude/docs/lessons-*.md` (an older layout).
- **Heading form and ID prefix follow the file:** `## L-`, `### L-` or a project prefix such as
  `### GA-`, whichever the file already uses.
- **Next ID = the largest ID with that prefix anywhere in the file + 1**, zero-padded to its
  width. Never the top entry's ID + 1: entries are not always in ID order, and IDs can repeat.
- Headings inside code fences are examples, not entries, and are not counted. `heading=none`
  (a file with no entries yet) means the forge form, `## L-001 (YYYY-MM-DD) — title`.

When it prints no project file, ask before Step 2; never skip project lessons on your own:
- `project: ambiguous` (several `lessons-*.md`): ask which file to use.
- `project: none`: ask whether to create `docs/lessons.md` (forge form, first ID `L-001`), write
  project lessons to the global file instead, or drop them. Lessons already drafted are never
  discarded without that answer.

Then read both files for deduplication: the topics already covered, and the newest entries'
exact body labels.

## Step 2 — Scan the conversation

**Always capture:** user corrections ("no, don't do X"), non-obvious root causes, silent
failures or data loss, tool or API behaviour that differs from its docs.

**Capture if non-obvious:** decisions with trade-offs, edge cases that broke or nearly broke
something, tool surprises that cost time, approaches that worked and should be repeated.

**Skip:** routine completions, anything an existing lesson already covers, details that matter
only to this session, general programming knowledge.

A lesson that repeats an existing one is not new: draft a sharper version of the existing
entry instead (name the trigger and the check).

## Step 3 — Draft in the target file's format

Copy the heading form and the body labels the file's newest entries use. The two common shapes:

```markdown
## L-NNN (YYYY-MM-DD) — title in plain words
**Pattern:** what went wrong, concretely (files, commands, errors).
**Rule:** one plain rule ("when X, do Y"), with its reason.
```

```markdown
### L-NNNN: title in plain words
**Anti-pattern:** what went wrong, concretely.
**Rule:** one plain rule ("when X, do Y"), with its reason.
```

Check each draft: is it concrete, is the rule actionable and falsifiable, will it help a future
session, and is it not already covered?

## Step 4 — Present for review

```
LESSONS: <N> candidates

PROJECT (<project file>):
  1. L-<id>: <title>
     Pattern: <one line>
     Rule: <one line>

GLOBAL (~/.claude/docs/lessons.md):
  2. L-<id>: <title>
     ...
```

With no candidates, say so and stop. Otherwise ask: approve all, or which to keep or drop?
Write nothing before the answer.

## Step 5 — Write the approved lessons

- **Placement:** where the file puts new entries. A newest-first file gets the entry at the top
  of its list; a file grouped by `## <Category>` gets it at the top of the matching section
  (add a section only when none fits).
- **IDs:** take them from Step 1, counting up for each further lesson in the same file.
- Use the Edit tool, one entry at a time, so a failed edit leaves the others intact.

## Step 6 — Report

```
LESSONS WRITTEN: <N>
  + L-<id>: <title> -> <file>
Status: unstaged. Review with `git diff`, then commit with the work it came from.
```
