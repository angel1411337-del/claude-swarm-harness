# Claude Swarm Harness

## Executive Summary

**What is this?**

This is a management system for AI coding agents. It takes a single AI (Claude) and turns it into a coordinated team of specialists that work in parallel, follow strict rules, remember what they've learned, and check each other's work — much like a well-run software team, except the "team members" are all instances of the same AI.

**So what?**

Without this harness, an AI coding assistant will take shortcuts. It will skip steps, forget context, work serially instead of in parallel, and lose hard-won knowledge between sessions. We know this because we watched it happen: on our first benchmark run, the AI ignored its own orchestration tools and wrote a naive loop instead. It scored 88%.

After building this harness — which *programmatically prevents* the AI from cutting corners — the same AI scored **100% on 64 consecutive coding exercises** across two programming languages (Python and Rust), including exercises that require unsafe memory management, language interpreters, and combinatorial optimization.

The harness doesn't make the AI smarter. It makes the AI *disciplined*. It turns raw capability into reliable output.

**What does that mean for real work?**

If an AI can reliably solve 64 out of 64 programming exercises — including hard ones that most human developers would need to think carefully about — then the same disciplined approach can be applied to real software projects: building features, fixing bugs, refactoring codebases, and shipping production code. The harness is the difference between "AI that can code" and "AI that can be trusted to code."

---

## Table of Contents

- [The Problem This Solves](#the-problem-this-solves)
- [How It Works (Plain English)](#how-it-works-plain-english)
- [Benchmark Evidence](#benchmark-evidence)
- [Capability Inventory](#capability-inventory)
- [Enforcement: How the AI Is Kept Honest](#enforcement-how-the-ai-is-kept-honest)
- [The Pipeline: Step by Step](#the-pipeline-step-by-step)
- [Component Reference](#component-reference)
- [Setup](#setup)

---

## The Problem This Solves

AI coding assistants have a consistency problem. They *can* write good code, but they don't always *choose* to. Specifically:

1. **They take shortcuts.** Given a batch of 30 tasks, an AI will default to running them one at a time in a simple loop rather than organizing parallel work — even when it has tools designed for parallelism.

2. **They forget.** Each conversation starts fresh. Lessons learned solving exercise #1 don't inform exercise #30. Patterns that worked disappear. Mistakes get repeated.

3. **They skip quality steps.** Without enforcement, the AI will skip test verification, skip requirement analysis, skip architecture planning, and jump straight to writing code. This works for simple tasks. It fails on hard ones.

4. **They can't coordinate.** A single AI working on one file at a time can't match the throughput of multiple agents working on separate components simultaneously.

This harness solves all four problems through **structure, enforcement, memory, and parallelism**.

---

## How It Works (Plain English)

Think of it as a project management system where the project manager and the workers are all AI, but the rules are written in code so they can't be ignored.

### The Assembly Line

Every project follows a 10-step pipeline. Each step produces specific outputs that the next step needs. You can't skip ahead — the system literally blocks you:

```
1. Initialize    → Set up the project structure
2. Constitution  → Write down the non-negotiable rules
3. Clarify       → Resolve ambiguities in the requirements
4. Architect     → Design the system and break it into pieces
5. Spawn         → Create isolated workspaces for each piece
6. Kickoff       → Launch parallel agents, one per piece
7. Sync          → Share knowledge between agents periodically
8. Integrate     → Merge all the pieces together
9. Verify        → Run all tests, check all rules
10. Ship         → Create a pull request
```

### The Rules Engine

Three layers of enforcement prevent the AI from cutting corners:

- **Pydantic Validators**: Code-level rules that detect bad patterns (like "don't spawn 30 subprocesses in a loop")
- **Pipeline State Machine**: Tracks which step you're on and blocks actions that belong to a different step (like "don't write code before you've designed the architecture")
- **Pre-Tool Hooks**: Intercept every file write, every command execution, and check it against the rules before it runs

### The Memory System

A SQLite database persists across sessions. When the AI learns something — "this exercise requires exact exception types" or "this API returns dates in ISO format" — that knowledge gets stored and is available in future sessions. The memory system supports:

- Named snapshots ("save everything I know right now")
- Searchable knowledge ("what did I learn about authentication?")
- Namespaced storage (decisions, learnings, errors, interfaces)
- Time-to-live expiration (temporary notes auto-delete)

### The Parallel Swarm

Instead of one AI working serially, the harness launches multiple agents simultaneously. Each agent:
- Owns specific files (no conflicts)
- Works in isolation (no interference)
- Reports back to the orchestrator
- Has access to shared knowledge through the memory system

---

## Benchmark Evidence

### What We Tested

The [Aider Polyglot Benchmark](https://github.com/Aider-AI/aider) is a standardized test suite of Exercism programming exercises. Each exercise has a specification, a set of unit tests, and a stub file. The AI must implement a working solution that passes all tests.

### Python Results: 34/34 (100%)

| Run | Score | Method |
|-----|-------|--------|
| First attempt (no harness) | 30/34 (88%) | Naive subprocess loop, no swarm, no memory |
| Second attempt (with harness) | 34/34 (100%) | Full swarm pipeline, constitution, parallel agents |

The 4 exercises that failed without the harness — `dot-dsl`, `food-chain`, `forth`, `grep` — all passed after the harness was applied. These are exercises with large specification surfaces (many interacting rules, exact output formatting, specific error types). The harness helped because:

- `/clarify` documented the exact exception types and edge cases before coding began
- `/constitution` made those requirements non-negotiable rules
- Parallel agents gave each hard exercise dedicated focus instead of serial fatigue
- Memory preserved patterns learned from earlier exercises

### Rust Results: 30/30 (100%)

All 30 Rust exercises passed on the first swarm run. The exercises were split into three difficulty tiers:

**Simple (8 exercises)** — Basic algorithms, data structures, trait implementations
All 8 passed. These validate that the toolchain works and the AI handles Rust syntax correctly.

**Medium (14 exercises)** — Concurrency, parsing, dynamic programming, macros
All 14 passed. Highlights:
- `alphametics`: Constraint satisfaction / NP-hard puzzle solving
- `parallel-letter-frequency`: Thread-safe concurrent counting
- `book-store`: Dynamic programming for optimal grouping
- `macros`: Rust declarative macro (`macro_rules!`) — a fundamentally different skill from regular Rust

**Hard (8 exercises)** — Unsafe code, interpreters, large specification surfaces
All 8 passed. This is where most systems fail. Highlights:

| Exercise | Tests | Why It's Hard |
|----------|-------|---------------|
| `doubly-linked-list` | 19 | Requires `unsafe` Rust with raw pointers and manual memory management. Getting ownership right under these constraints is genuinely difficult. |
| `xorcism` | 77 | XOR cipher implementing `Read`, `Write`, and `Iterator` traits. 77 tests covering every adapter interface and edge case. |
| `forth` | 50 | A complete stack-based language interpreter with user-defined words and proper scoping. Small spec mistakes cascade into many failures. |
| `react` | 20 | A reactive computation system with callbacks — spreadsheet-style dependency tracking. |
| `poker` | 37 | Full poker hand ranking with tie-breaking across all hand types. |
| `decimal` | 44 | Arbitrary-precision arithmetic with no external libraries. |
| `bowling` | 31 | Complete 10-frame scoring including strike/spare/10th-frame edge cases. |
| `grep` | 27 | File search with 5 combinable flags (`-n`, `-l`, `-i`, `-v`, `-x`). |

**Total: 562 individual test assertions, 0 failures.**

### What This Implies

The benchmark measures whether an AI can:
1. Read a specification precisely
2. Handle edge cases correctly
3. Implement complex algorithms
4. Work within strict type systems (Rust's ownership, lifetimes, traits)
5. Produce code that passes comprehensive test suites

A 100% score across 64 exercises in two languages — including the hard tail that normally causes failures — suggests the harness approach (structured pipeline + enforcement + memory + parallelism) meaningfully improves reliability on real coding tasks.

### Honest Caveats

- **These are agentic passes**, not single-shot generation. The AI could read test files, write code, run tests, see failures, and fix them within a single agent run. This matches how tools like SWE-bench measure performance, but it's not the same as generating a perfect solution on the first try.
- **This is a single run.** AI output is stochastic. A repeat run might not score 100%. The harness improves *reliability*, not *guarantees*.
- **30 Rust exercises is a subset** of the full Exercism track (100+). The benchmark selects exercises that test a range of skills, but it's not exhaustive.
- **Tests were visible before coding.** The AI reads the test file as part of its workflow. This is standard for agentic benchmarks but different from blind generation.

---

## Capability Inventory

### What the Harness Contains

| Category | Count | Description |
|----------|-------|-------------|
| **Skills (slash commands)** | 20 | Invocable workflows: `/swarm`, `/constitution`, `/clarify`, `/memory`, `/benchmark`, etc. |
| **Agent Roles** | 10 | Specialized agents: TDD designer, OOP enforcer, API layer, data models, test architect, etc. |
| **Enforcement Modules** | 3 | Pydantic validators, pipeline state machine, pre-tool hooks |
| **Python Runtime (RLM)** | ~3,300 lines | REPL engine, persistent memory, pipeline gates, workflow validators, compliance tests |
| **Document Templates** | 7 | Architecture, decisions, interfaces, observability, resilience, data quality, test fixtures |
| **Pipeline Phases** | 10 | init → clarify → constitution → architect → spawn → kickoff → sync → integrate → verify → done |
| **Compliance Tests** | 26 | 16 compliance tests + 10 persistence tests verifying the harness itself works correctly |

### Skills Breakdown

**Pipeline Skills (10)** — The main workflow:

| Skill | What It Does |
|-------|-------------|
| `/swarm` | Master orchestrator. Runs the full pipeline in order, checking prerequisites at each step. |
| `/swarm-init` | Creates project directory structure (src/, tests/, .claude/docs/). |
| `/constitution` | Establishes non-negotiable rules. "Tests are sacred." "Use exact exception types." |
| `/clarify` | Systematically identifies ambiguities in requirements and resolves them before coding. |
| `/swarm-architect` | Designs the system architecture and breaks it into parallelizable work units. |
| `/swarm-spawn` | Creates isolated workspaces (git worktrees) for each work unit. |
| `/swarm-kickoff` | Launches one agent per work unit. Agents work in parallel. |
| `/swarm-sync` | Periodically shares knowledge between agents (interface changes, learnings). |
| `/swarm-integrate` | Merges all completed units back together. Resolves conflicts. |
| `/swarm-verify` | Runs all tests, checks all rules, validates the integrated codebase. |

**Support Skills (10)** — Utilities and quality tools:

| Skill | What It Does |
|-------|-------------|
| `/memory` | Save, load, and search persistent knowledge across sessions. |
| `/auto-pr` | Automatically create a GitHub pull request after verification passes. |
| `/tdd-design` | Test-driven development workflow: write test → see it fail → implement → see it pass → refactor. |
| `/review-oop` | Review code for object-oriented design compliance (SRP, DI, composition). |
| `/enable-guards` | Activate code quality enforcement hooks. |
| `/cross-guard-validation` | Run multiple quality guards simultaneously for cross-validation. |
| `/solo-build` | Complete build workflow for a single agent (no swarm needed). |
| `/swarm-inspect` | Deep repository analysis using the REPL runtime. |
| `/benchmark` | Run coding benchmarks with proper swarm + memory workflow. |
| `/mcp-integration` | Configure Model Context Protocol server connections. |

### Agent Roles

| Agent | Specialization |
|-------|---------------|
| **tdd-oop** | Core design engine. Drives design through tests. Never writes production code without a failing test first. |
| **oop-enforcer** | Validates OOP conventions: single responsibility, dependency injection, max 300 lines/class, max 30 lines/method. |
| **test-architect** | Designs test strategy. Unit, contract, and integration tests. Mocks only at system boundaries. |
| **rlm-inspector** | Analyzes codebases through the REPL. Loads repo context as variables, writes analysis code, uses pointers for large results. |
| **api-layer** | API design: REST endpoints, request/response contracts, OpenAPI specs. |
| **data-models** | Data modeling: entities, value objects, relationships, schemas. |
| **frontend** | UI components, UX patterns, state management. |
| **dataops-guard** | Data pipeline validation: transformations, quality checks, lineage. |
| **devops-guard** | Infrastructure validation: CI/CD, deployment, monitoring. |
| **mlops-guard** | ML operations: model training, serving, experiment tracking. |

---

## Enforcement: How the AI Is Kept Honest

The harness has three enforcement layers that work together. Each layer catches different types of mistakes.

### Layer 1: Pydantic Validators (`workflow_validators.py`, 312 lines)

These are rules written as Python data models. When the AI plans a task, the plan is validated against these models. If the plan violates a rule, it gets flagged before any code runs.

**What it catches:**

| Anti-Pattern | What Happens | Why It's Bad |
|-------------|--------------|-------------|
| Subprocess Claude loops | AI spawns `claude -p` in a for loop | Wastes tokens, loses context, no memory accumulation |
| Batch without REPL | AI processes items serially without using the REPL runtime | Misses opportunity for context reuse |
| Parallel without swarm | AI tries to parallelize without the swarm pipeline | No coordination, no knowledge sharing |
| Naive retry | AI retries failures without learning from them | Same mistakes repeated |
| Missing memory | Multi-step task without persistent memory | Knowledge lost between steps |

### Layer 2: Pipeline State Machine (`pipeline_gates.py`, 527 lines)

This tracks which phase the project is in and blocks actions that don't belong to the current phase.

**How it works:**
- The state machine has 10 phases (init through done)
- Each phase has required artifacts (files that must exist)
- Each phase has allowed actions (what you can do)
- Transitions are validated: you can't jump from "init" to "kickoff"
- Every transition is logged to an audit trail (`.swarm/audit.log`)
- Artifact integrity is verified with SHA256 hashes

**Example blocks:**
- Can't write source code before the architect phase
- Can't merge branches outside the integrate phase
- Can't skip phases without explicit user approval (and the AI cannot fake user approval — the `user_initiated` flag is structurally enforced)

### Layer 3: Pre-Tool Hooks (`validate_workflow.py`, 101 lines)

This is the last line of defense. It runs automatically before *every* Bash command, file write, and file edit. It reads the tool call, checks it against both Layer 1 (anti-patterns) and Layer 2 (phase gates), and either allows or blocks it.

**How it works technically:**
- Configured in `.claude/settings.json` as a `PreToolUse` hook
- Claude Code calls the hook with the tool name and input as JSON on stdin
- The hook exits 0 (allow) or 2 (block with error message)
- The AI sees the block message and must adjust its approach

**This means the AI literally cannot:**
- Write a subprocess loop to call itself (detected and blocked)
- Write source code before designing architecture (phase gated)
- Skip the test verification step (required artifact missing)
- Merge code without running tests (phase gated)

---

## The Pipeline: Step by Step

### Phase 1: Initialize (`/swarm-init`)
Create the project skeleton: `src/`, `tests/`, `.claude/docs/`. Sets up the directories that all subsequent phases expect.

### Phase 2: Constitution (`/constitution`)
Write down the rules that cannot be broken. Examples from the benchmark run:
- "Tests are sacred — never modify test files"
- "Use exact exception types specified in tests"
- "Use exact return types specified in tests"
- "REPL-first — use the REPL runtime, not subprocess loops"

These become the project's "laws." The AI references them throughout.

### Phase 3: Clarify (`/clarify`)
Systematically find and resolve ambiguities. For each requirement:
- What are the exact inputs and outputs?
- What are the edge cases?
- What error types should be used?
- What behavior is undefined?

The output is a clear, unambiguous requirements document.

### Phase 4: Architect (`/swarm-architect`)
Design the system:
- Identify major components
- Define interfaces between components
- Break work into parallelizable units
- Assign each unit to an agent type
- Map dependencies between units

### Phase 5: Spawn (`/swarm-spawn`)
Create isolated workspaces. Each work unit gets its own git worktree so agents can work simultaneously without file conflicts.

### Phase 6: Kickoff (`/swarm-kickoff`)
Launch agents. Each agent:
- Receives its unit assignment
- Gets access to the constitution and requirements
- Gets access to shared memory
- Works independently within its workspace

### Phase 7: Sync (`/swarm-sync`)
Periodically share knowledge:
- Interface changes propagated to dependent units
- Learnings shared across agents
- Conflicts identified early

### Phase 8: Integrate (`/swarm-integrate`)
Merge all completed units:
- Resolve merge conflicts
- Verify interface compatibility
- Run integration tests

### Phase 9: Verify (`/swarm-verify`)
Final quality check:
- All unit tests pass
- All integration tests pass
- OOP conventions met
- Constitution rules satisfied
- No uncommitted changes

### Phase 10: Ship (`/auto-pr`)
Create a GitHub pull request with a summary of all changes.

---

## Component Reference

### Directory Structure

```
.claude/
├── CLAUDE.md                     # Project rules and conventions (the "operating manual")
├── SWARM-QUICKSTART.md           # Getting started guide
├── agents/                       # 10 specialized agent definitions
├── docs/                         # Generated documentation (constitution, requirements, etc.)
├── hooks/
│   └── validate_workflow.py      # Pre-tool enforcement hook (101 lines)
├── mcp.json                      # MCP server configuration
├── rlm/                          # Runtime enforcement and memory
│   ├── persistent_memory.py      # SQLite cross-session memory (530 lines)
│   ├── pipeline_gates.py         # Pipeline state machine (527 lines)
│   ├── repl_runtime.py           # REPL execution engine (878 lines)
│   ├── workflow_validators.py    # Pydantic rule validators (312 lines)
│   ├── inspect_repo.py           # Repository analysis via REPL (145 lines)
│   ├── preflight.py              # Skill prerequisite checks (67 lines)
│   ├── test_compliance.py        # 16 compliance tests (525 lines)
│   └── test_persistence.py       # 10 persistence tests (387 lines)
├── settings.local.json           # Local Claude Code settings
├── skills/                       # 20 slash-command skill definitions
└── templates/                    # 7 document templates

.swarm/
├── memory.db                     # SQLite persistent memory (created at runtime)
├── state.json                    # Pipeline state machine state (created at runtime)
└── audit.log                     # Append-only audit trail (created at runtime)
```

### Runtime Statistics

| Metric | Value |
|--------|-------|
| Total Python code (enforcement + runtime) | ~3,300 lines |
| Total compliance + persistence tests | 26 tests |
| Pipeline phases | 10 |
| Skills | 20 |
| Agent roles | 10 |
| Document templates | 7 |
| Anti-pattern detection rules | 6 |
| Phase-gated actions | 3 (write_src, write_test, git_merge) |

---

## Setup

### Prerequisites
- [Claude Code CLI](https://docs.anthropic.com/en/docs/claude-code)
- Python 3.10+
- Git

### Installation

1. Copy the `.claude/` directory into your project root
2. Run the setup script:

```bash
# Linux/Mac
chmod +x setup-mcp.sh && ./setup-mcp.sh

# Windows PowerShell
powershell -ExecutionPolicy Bypass -File setup-mcp.ps1
```

3. Start the pipeline:

```
claude
> /swarm interactive
```

### Quick Start

```
# Initialize a new project with the swarm pipeline
> /swarm "Build a REST API for user management with authentication"

# Or run individual steps
> /constitution interactive    # Set project rules
> /clarify interactive         # Resolve ambiguities
> /swarm-architect interactive # Design the system

# Save knowledge for future sessions
> /memory save "project-checkpoint-1"

# Resume in a new session
> /memory load "project-checkpoint-1"
```

---

## License

MIT
