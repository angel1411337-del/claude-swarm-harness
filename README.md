# Claude Swarm Harness

A TDD-OOP swarm framework for Claude Code that orchestrates parallel agents with enforced pipelines, Pydantic validation, and persistent memory.

## Results

Achieved **64/64 (100%)** on the Aider Polyglot Benchmark:
- Python: 34/34 (100%)
- Rust: 30/30 (100%) — including hard exercises like `doubly-linked-list` (unsafe Rust), `forth` (interpreter), `xorcism` (77 tests)

See [RUN_REPORT.md](benchmark-results/rust/RUN_REPORT.md) for detailed methodology and evidence.

## What This Is

A set of Claude Code skills, hooks, and enforcement layers that turn Claude into a disciplined parallel agent swarm:

### Pipeline (`/swarm`)

```
/swarm-init → /constitution → /clarify → /swarm-architect → /swarm-spawn → /swarm-kickoff → /swarm-sync → /swarm-integrate → /swarm-verify → /auto-pr
```

Each step produces artifacts that gate the next step. Steps cannot be skipped without explicit user approval.

### Key Components

| Component | Path | Purpose |
|-----------|------|---------|
| **Skills** | `.claude/skills/` | 18 slash-command skills (swarm pipeline, TDD, memory, etc.) |
| **RLM Enforcement** | `.claude/rlm/` | Pydantic validators, pipeline state machine, preflight checks |
| **Hooks** | `.claude/hooks/` | Pre-tool hooks that block anti-patterns (subprocess loops, out-of-order execution) |
| **Templates** | `.claude/templates/` | Architecture, decisions, interfaces templates |
| **Agents** | `.claude/agents/` | Specialized agent definitions |
| **CLAUDE.md** | `.claude/CLAUDE.md` | Project constitution and conventions |

### Enforcement Layers

1. **Pydantic Validators** (`.claude/rlm/workflow_validators.py`) — Block subprocess claude loops, batch-without-REPL, parallel-without-swarm
2. **Pipeline State Machine** (`.claude/rlm/pipeline_gates.py`) — Phase gates with artifact requirements, SHA256 verification, audit logging
3. **Pre-Tool Hooks** (`.claude/hooks/validate_workflow.py`) — Runs before every Bash/Write/Edit call, enforces workflow rules

### Persistent Memory

SQLite-based memory system (`.swarm/memory.db`) that persists across sessions:
- Snapshots, decisions, learnings, errors, interfaces
- `/memory save <label>` / `/memory load <label>` / `/memory search <query>`

## Setup

### Prerequisites
- [Claude Code CLI](https://claude.ai/claude-code)
- Python 3.10+
- Git

### Installation

1. Copy the `.claude/` directory into your project root
2. Run the setup script:

```bash
# Linux/Mac
chmod +x setup-mcp.sh && ./setup-mcp.sh

# Windows
powershell -ExecutionPolicy Bypass -File setup-mcp.ps1
```

3. Start the pipeline:

```
claude
> /swarm interactive
```

## Usage

### Full Pipeline
```
/swarm <requirements>
```

### Individual Skills
```
/constitution    # Set governing principles
/clarify         # Disambiguate requirements
/swarm-architect # Design architecture + work units
/swarm-spawn     # Create parallel worktrees
/swarm-kickoff   # Launch agents per unit
/swarm-sync      # Synchronize knowledge across agents
/swarm-integrate # Merge completed units
/swarm-verify    # Final verification
```

### Memory
```
/memory save checkpoint-1
/memory load checkpoint-1
/memory search "authentication"
```

## Architecture

```
.claude/
├── CLAUDE.md                  # Project rules + conventions
├── SWARM-QUICKSTART.md        # Quick start guide
├── agents/                    # Agent definitions
├── docs/                      # Generated documentation
├── hooks/                     # Pre-tool enforcement hooks
├── mcp.json                   # MCP server config
├── rlm/                       # Enforcement layer
│   ├── pipeline_gates.py      # State machine
│   ├── workflow_validators.py # Pydantic validators
│   ├── persistent_memory.py   # SQLite memory
│   ├── repl_runtime.py        # REPL runtime
│   └── preflight.py           # Skill preflight checks
├── skills/                    # 18 slash-command skills
│   ├── swarm/                 # Master orchestrator
│   ├── constitution/          # Governing principles
│   ├── clarify/               # Requirements disambiguation
│   ├── swarm-architect/       # Architecture design
│   ├── swarm-spawn/           # Parallel worktree creation
│   ├── swarm-kickoff/         # Agent launch
│   ├── swarm-sync/            # Knowledge sync
│   ├── swarm-integrate/       # Unit merging
│   ├── swarm-verify/          # Verification
│   ├── memory/                # Persistent memory
│   ├── tdd-design/            # TDD workflow
│   └── ...
├── settings.local.json        # Local settings
└── templates/                 # Doc templates
```

## License

MIT
