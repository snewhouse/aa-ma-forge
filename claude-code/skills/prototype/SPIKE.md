<!-- aa-ma-forge local addition (not forked; ADR-0003 amendment 2026-12-11). Re-forks leave this file alone. -->
# Spike Prototype

A single runnable file, in the host project's language, that answers **"does this approach actually work?"** by running it and printing a verdict. Use this for backend, data, infrastructure and library code: anywhere the question is settled by executing something, not by clicking through a state model or looking at a screen.

If the question is "does this state model feel right to a person driving it", use [LOGIC.md](LOGIC.md). If it is "what should this look like", use [UI.md](UI.md).

## When this is the right shape

Pick the sub-shape that matches the question. One spike answers one question.

| Sub-shape | The question | What the file does |
|---|---|---|
| **Feasibility** | "Can this library / API / SDK / tool actually do X?" | Calls the real thing for the one capability in doubt and asserts the result. |
| **Interface** | "What should this API / CLI / function signature / schema look like?" | Stubs the interface, then exercises it from a throwaway client written the way a real caller would. The awkward call sites are the finding. |
| **Performance** | "Is it fast / small / cheap enough?" | A minimal benchmark against a stated budget. Prints numbers, versions and hardware. |
| **Data** | "Does this model / query / transform hold up on real-shaped data?" | Loads sample or synthetic data into a scratch store, runs the query or transform, checks the shape and counts. |

If the question is about the logic of a backend module (a state machine, a reducer, a set of rules) and the audience is developers, it is still a spike: write the logic in the host language as in [LOGIC.md](LOGIC.md) step 2 (a pure, liftable module), and drive it from a script that walks the same awkward scenarios LOGIC.md would put in tabs. Only reach for LOGIC.md's HTML page when a non-developer must drive the model, and then accept the core will be re-written, not lifted.

## Process

### 1. Write the question, the falsifier and the time-box

At the top of the file, as a docstring or header comment, not buried:

```
QUESTION:   Can pyoxigraph load our 2 GB ChEMBL RDF dump in under 10 minutes on a laptop?
NO MEANS:   Load fails, or takes > 10 min, or peak RSS > 8 GB.
TIME-BOX:   2 hours. Out of time with no answer = verdict INCONCLUSIVE, not "keep going".
```

The falsifier is decided before running anything. A spike without one always "works".

### 2. One file, one command

- **Python**: a single script with inline dependency metadata (PEP 723), run with `uv run --script spike_<name>.py`. Dependencies under trial stay out of `pyproject.toml` until the verdict is in.
- **Other languages**: the smallest runnable unit the project's tool chain supports (a `go run` file, a `cargo` example, a `node` script, a `just`/`make` target). Same rule: one command, no setup steps to remember.

Name it so it reads as throwaway (`spike_`, `prototype_`, or a `prototype/` directory) and keep it next to the code it is for.

### 3. Encode the question as checks

The file ends in assertions or explicit comparisons that map one-to-one onto the falsifier, and prints a single line:

```
VERDICT: YES | NO | INCONCLUSIVE — <one sentence, with the number that decided it>
```

These checks are not a test suite and are not kept as tests. They are the question, made executable, so the answer is not a matter of opinion and the spike can be re-run when a version changes.

### 4. Surface the state

Print what the spike actually saw: response bodies (trimmed), row counts, timings, peak memory, library versions (`importlib.metadata.version(...)` or the equivalent), and for performance spikes the machine (CPU, cores, RAM). A number without its environment cannot be compared later.

### 5. Keep it safe

- **Secrets** come from environment variables. Never inline a key, never print one, never commit a `.env`.
- **Data** is synthetic, public, or a minimal sample. Never patient-level, clinical or personal data in a spike, even locally. If the question needs that data, the spike is the wrong tool: escalate to a governed environment.
- **External calls** are read-only where possible, rate-limited by hand (a sleep is fine), and pointed at sandbox or test endpoints when the provider offers them.
- **Scratch stores** are local and named `prototype_<name>_wipe_me` (a SQLite file, a throwaway container, a temp directory). Never a shared or production database.

### 6. Capture the answer and the prototype

Capture it the way the [SKILL](SKILL.md) describes. Spike-specific mapping:

- The **verdict line** goes into the issue, the commit message, or the AA-MA `PROTOTYPE` provenance entry verbatim, including the deciding number.
- A validated **interface** or **pure logic module** may be lifted into the real code, then given real tests (TDD from that point). A feasibility, performance or data spike is never lifted: its value is the answer.
- The whole file rides to the throwaway `prototype/<name>` branch, with its pinned versions, so the result can be reproduced.

## Anti-patterns

- **No falsifier.** "Let's see if it works" always ends in "it sort of works". Decide what NO looks like first.
- **Growing a framework.** Fixtures, config loaders, CLI flags, retry wrappers: a spike that needs them is now a project. Hard-code everything.
- **Adding the trial dependency to the project manifest.** Inline it in the spike until the verdict says keep it.
- **Benchmark theatre.** One run, a warm cache, a toy input, no environment recorded. Use realistic input sizes, repeat runs, report the spread.
- **Mocking the thing in doubt.** If the question is whether the API behaves, a mock of the API answers nothing. Mock everything except the thing in question.
- **Overrunning the time-box.** Out of time is an answer: INCONCLUSIVE, with what was learned. Re-scope the question rather than extend the spike.
- **Promoting the spike.** Its code was written with no error handling and hard-coded values. Rewrite properly when the decision is folded in.
