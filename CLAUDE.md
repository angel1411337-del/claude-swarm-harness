# TDD-OOP Swarm Framework

## Philosophy
- **TDD is the design engine** - Tests design interfaces, implementation follows
- **OOP everywhere** - Classes, not scripts. Objects, not primitives.
- **Parallel execution** - Swarm of agents working isolated units
- **Knowledge accumulates** - Every session adds to project memory

---

## OOP Conventions (Non-Negotiable)

### Class Design
- Single Responsibility: One reason to change per class
- Dependency Injection: Pass dependencies via constructor, never instantiate internally
- Interface Segregation: Small, focused interfaces over fat ones
- Composition over Inheritance: Prefer has-a over is-a

### Naming
- Classes: `PascalCase` (e.g., `PaymentProcessor`)
- Methods: `snake_case` for Python, `camelCase` for JS/TS
- Private members: Prefix with `_` (e.g., `_gateway`)
- Interfaces/Protocols: Prefix with `I` or suffix with `Protocol`/`Interface`

### Structure
- One class per file (exceptions: tightly coupled small classes)
- Max 300 lines per class
- Max 30 lines per method
- Max 5 parameters per method (use parameter objects)

### Patterns to Apply
- **Factory**: Complex object creation
- **Strategy**: Varying algorithms/behaviors
- **Repository**: Data access abstraction
- **Builder**: Objects with many optional params
- **Value Object**: Wrap primitives with meaning (Money, Email, UserId)

### Anti-Patterns to Avoid
- God classes (does too much)
- Anemic domain models (all getters, no behavior)
- Primitive obsession (raw strings for emails, IDs, money)
- Feature envy (method uses another class more than its own)
- Static methods that should be instance methods

---

## TDD Rules

1. **Never write production code without a failing test**
2. **Test names describe behavior**: `test_<method>_<scenario>_<expected>`
3. **One assertion per test** (mostly)
4. **Tests are documentation** - If the test is unclear, the design is unclear
5. **Mock only at boundaries** (DB, API, filesystem)
6. **Refactor only when green**

---

## Swarm Workflow

### Pipeline Order (Enforced)

The swarm pipeline MUST be followed in this order. Use `/swarm` to run the full pipeline automatically.

```
/swarm-init → /constitution → /clarify → /swarm-architect → /swarm-spawn → /swarm-kickoff → /swarm-sync → /swarm-integrate → /swarm-verify → /auto-pr
```

**When any swarm skill is invoked directly**, check that its prerequisite artifacts exist before proceeding:

| Skill | Required Artifacts |
|-------|-------------------|
| `/constitution` | Project directory initialized (tests/, .claude/docs/) |
| `/clarify` | Project directory initialized |
| `/swarm-architect` | `.claude/docs/constitution.md` OR user skip, `.claude/docs/requirements.md` OR user skip |
| `/swarm-spawn` | `.claude/docs/architecture.md` with components defined, `.claude/docs/tasks.md` with units defined |
| `/swarm-kickoff` | `.claude/docs/swarm-status.md`, unit worktrees exist |
| `/swarm-integrate` | Unit branches with commits |
| `/swarm-verify` | All units merged to main branch |

**If prerequisites are missing:** Warn the user, list what's missing, and suggest running `/swarm` instead. Do not silently proceed. The user may confirm to proceed anyway — that is their choice, but always warn first.

### Human Responsibilities
- Define project/feature requirements
- Approve architecture
- Approve work unit plans
- Sync knowledge periodically
- Final integration decisions
- Ship it

### Agent Responsibilities
- Design architecture (with human approval)
- Break into parallelizable units
- Execute TDD loop per unit
- Self-review via subagents
- Accumulate knowledge to docs
- Resolve integration issues

---

## File Conventions

### Code Files
- Source: `src/` or language-specific convention
- Tests: `tests/` mirroring source structure
- One test file per source file

### Documentation
- `.claude/docs/architecture.md` - High-level design
- `.claude/docs/constitution.md` - Non-negotiable governing principles
- `.claude/docs/requirements.md` - Clarified requirements
- `.claude/docs/decisions.md` - "We chose X because Y"
- `.claude/docs/interfaces.md` - Contract definitions
- `.claude/docs/tasks.md` - Work unit tracking
- `.claude/docs/learnings.md` - Hard-won knowledge

### Persistent Memory
- `.swarm/memory.db` - SQLite database shared by `/memory` skill and RLM/REPL
- Namespaces: `snapshots`, `decisions`, `learnings`, `errors`, `interfaces`, `repl`
- Use `/memory save <label>` to snapshot, `/memory load <label>` to restore, `/memory search <query>` to find
- In REPL: `get_snapshots()`, `get_decisions()`, `search_memory("query")` query the same DB

---

## Commit Policy (Non-Negotiable)

**Every meaningful change MUST be committed immediately.** Do not accumulate uncommitted work.

### When to Commit
- After completing any pipeline step (`/constitution`, `/clarify`, `/swarm-architect`, etc.)
- After creating or modifying any file in `.claude/docs/`
- After each TDD cycle (red → green → refactor = commit)
- After any code change that passes tests
- Before ending any session
- Before running `/swarm-sync`

### Commit Rules
1. **Never leave uncommitted changes.** If `git status --short` shows output, commit before proceeding.
2. **Commit after every skill completes.** Each pipeline step produces artifacts that must be committed.
3. **Commit messages must be descriptive.** Format: `[step]: description` (e.g., `[clarify]: Clarified auth requirements - 8 FRs, 3 NFRs`)
4. **Stage specific files, not `git add -A`.** Avoid committing secrets or temp files.
5. **If tests fail, do not commit broken code.** Fix first, then commit.

### Enforcement
After completing any task, always run:
```bash
git status --short
```
If there is output, commit the changes before doing anything else. This is not optional.

---

## Session Protocol

### Starting a Session
1. State which unit you're working on
2. Load appropriate domain agent
3. Enter Plan Mode
4. Show plan, wait for approval

### During a Session
- TDD loop: Red → Green → Refactor
- **Commit after each green→refactor cycle**
- Document decisions as you go
- `/compact` when context gets heavy

### Ending a Session
1. All tests passing
2. Update `.claude/docs/decisions.md`
3. Update `.claude/docs/interfaces.md` if new contracts
4. Update `CLAUDE.md` if new conventions discovered
5. **Commit all changes** — `git status --short` must be empty
6. Save memory: `/memory save {unit-label}-complete`

---

## Workflow Enforcement (Non-Negotiable)

### Token Efficiency Rules

1. **Never spawn `claude -p` as a subprocess.** Use RLM/REPL (`create_repl_for_repo()`) for direct code execution. Each subprocess call burns a full context window.
2. **Never loop over subprocesses for batch tasks.** Use REPL.execute() in a loop, or swarm agents for parallel work.
3. **When the user says "use swarm", use swarm.** Follow the swarm pipeline — do not substitute with a standalone script.
4. **When the user says "use REPL/RLM", use REPL/RLM.** Do not default to subprocess execution.
5. **Accumulate knowledge with persistent memory.** Use `/memory save` at checkpoints. Use `search_memory()` before retrying failed tasks.

### Pydantic Validators (Programmatic Enforcement)

The file `.claude/rlm/workflow_validators.py` contains Pydantic models that validate workflow compliance:

- `validate_task_plan()` — Validates a plan before execution. Blocks if swarm/REPL requested but not used.
- `validate_tool_call()` — Validates individual tool calls for anti-patterns.
- `check_code_for_antipatterns()` — Scans code for subprocess loops, missing memory usage, etc.

**Before writing any script or executing any batch task**, run:
```python
from workflow_validators import validate_task_plan, check_code_for_antipatterns
valid, report = validate_task_plan(goal=..., steps=[...], is_batch=True, user_requested_swarm=True)
if not valid:
    # STOP — fix the plan before proceeding
```

### Pre-Tool Hook (Automatic Enforcement)

A pre-tool hook (`.claude/hooks/validate_workflow.py`) automatically blocks Bash and Write calls that contain subprocess-claude anti-patterns. This runs before every tool call via the `PreToolUse` hook in `settings.json`.

**Blocked patterns:**
- `subprocess.run(['claude', '-p', ...])`
- `for exercise in exercises: subprocess.run(claude...)`
- `ThreadPoolExecutor` + `subprocess` + `claude`

### When to Use What

| Task Type | Use This | NOT This |
|-----------|----------|----------|
| Solve coding exercises | REPL.execute() | `claude -p` subprocess |
| Batch operations | REPL loop or swarm agents | ThreadPoolExecutor + subprocess |
| Parallel work units | `/swarm-spawn` + `/swarm-kickoff` | Python threading + subprocess |
| Knowledge accumulation | `/memory save` + `search_memory()` | Isolated subprocess runs |
| Retries after failure | Swarm-sync learnings + retry | Dump test errors, re-run blind |

---

## Known Issues
<!-- Add issues discovered during development -->
- Pre-tool hook requires Python in PATH and `.claude/rlm/` accessible from working directory

## Learnings
- Claude Code subprocess calls (`claude -p`) burn a full context window per invocation — use REPL instead
- Batch benchmark tasks should use swarm pipeline for knowledge accumulation across exercises
- Pydantic validators catch anti-patterns at plan time, hooks catch them at execution time
