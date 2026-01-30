Base directory for this skill: c:\Users\Angel\projects\test-app\.claude\skills\benchmark

Run coding benchmarks (e.g., aider polyglot) using the swarm pipeline and RLM/REPL.

## Arguments
 = benchmark type and options (e.g., "polyglot --languages python,go" or "polyglot --all")

## Pre-flight Validation

Before starting, run the Pydantic workflow validator:

```python
import sys; sys.path.insert(0, '.claude/rlm')
from workflow_validators import validate_task_plan

valid, report = validate_task_plan(
    goal="Run coding benchmark",
    steps=planned_steps,
    is_batch=True,
    is_parallel=True,
    user_requested_swarm=True,
    user_requested_repl=True,
)
if not valid:
    print(report)
    # STOP — fix plan before proceeding
```

## Mandatory Workflow

### 1. Use REPL for Code Execution (NOT subprocess)

Each exercise must be solved by the REPL, not by spawning `claude -p`:

```python
from repl_runtime import create_repl_for_repo

repl = create_repl_for_repo(repo_path=exercise_dir)

# Read the exercise instructions
instructions = (exercise_dir / ".docs/instructions.md").read_text()

# Execute solution directly — NO subprocess.run(['claude', '-p', ...])
result = repl.execute(f'''
# Read the stub file
stub = files["{solution_file}"]

# Generate solution based on instructions
# ... (agent generates code here)
''')
```

### 2. Use Swarm for Parallelism

Break exercises into work units by language:

```
/swarm-architect  → Decompose by language (python, go, java, js, rust, cpp)
/swarm-spawn      → Create worktree per language
/swarm-kickoff    → Launch parallel agents per language
/swarm-sync       → Share learnings (e.g., "Exercism expects ValueError not TypeError")
/swarm-integrate  → Merge all results
/swarm-verify     → Validate final scores
```

### 3. Accumulate Knowledge with Memory

After each exercise (pass or fail):

```python
from persistent_memory import SQLiteMemory
mem = SQLiteMemory(".swarm/memory.db")

# On failure — save error pattern
mem.store(
    key=f"{date}_{exercise}_error",
    value={"exercise": name, "error": test_output, "language": lang},
    namespace="errors",
)

# Before retry — search for similar errors
similar = mem.search(f"*{error_type}*", namespace="errors")
# Use similar errors to inform the retry
```

### 4. Run Tests Directly (NOT via subprocess)

```python
import subprocess
result = subprocess.run(
    ["python", "-m", "pytest", "-q", "--tb=short"],
    cwd=exercise_dir,
    capture_output=True, text=True, timeout=60,
)
passed = result.returncode == 0
```

This is fine — running pytest directly is correct. What's NOT allowed is running `claude -p` as a subprocess.

### 5. Score and Report

After all exercises complete:

```python
# Save results to memory
mem.store(
    key=f"{date}_benchmark-results",
    value={"total": N, "passed": P, "percentage": pct, "by_language": {...}},
    namespace="snapshots",
)
```

Output summary table:

```
| Language   | Passed | Total | Score |
|------------|--------|-------|-------|
| python     | 30     | 34    | 88%   |
| go         | ...    | ...   | ...   |
| TOTAL      | ...    | 225   | ...   |
```

## Anti-Patterns (BLOCKED by hook)

- `subprocess.run(['claude', '-p', ...])` — Use REPL instead
- `ThreadPoolExecutor` + `subprocess` + `claude` — Use swarm agents instead
- Retry without `search_memory()` — Always check for prior error patterns
- Scripts that don't import `SQLiteMemory` — Always persist learnings

## Validation

The pre-tool hook (`.claude/hooks/validate_workflow.py`) will automatically block any Bash or Write call that contains these anti-patterns. If blocked, restructure to use REPL and swarm.
