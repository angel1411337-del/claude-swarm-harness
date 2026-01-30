---
name: swarm-init
description: Use this skill when the user asks to "initialize swarm", "setup swarm framework", "start swarm project", or needs to bootstrap the TDD-OOP swarm framework.
version: 1.0.0
---

Initialize a new project with TDD-OOP swarm structure.

## Arguments
$ARGUMENTS = project name and description

## Process

### 1. Create Directory Structure

```bash
mkdir -p src tests/{unit,contracts,integration,fixtures}
mkdir -p .claude/{agents,skills,docs,templates}
mkdir -p .swarm  # SQLite memory database location
mkdir -p interfaces/schemas  # Optional: For OpenAPI specs
```

### 2. Initialize Git

```bash
git init
echo "__pycache__/
*.pyc
.env
.venv/
node_modules/
dist/
build/
" > .gitignore
```

### 3. Create Documentation Templates

Create `.claude/docs/architecture.md`:
```markdown
# Architecture

## Overview
[High-level system description]

## Components
[Major components and their responsibilities]

## Data Flow
[How data moves through the system]

## Technology Stack
[Languages, frameworks, databases]

## Diagrams
[Mermaid diagrams as needed]
```

Create `.claude/docs/decisions.md`:
```markdown
# Architectural Decisions

## Template

### [Date] - [Decision Title]

**Status:** [Proposed | Accepted | Deprecated]

**Context:** What is the issue that we're seeing that is motivating this decision?

**Decision:** What is the change that we're proposing and/or doing?

**Consequences:** What becomes easier or more difficult to do because of this change?

---

## Decisions

[Decisions will be added here during development]
```

Create `.claude/docs/interfaces.md`:
```markdown
# Interface Contracts

## Template

### [Interface Name]

**Provided by:** [Unit/Module]
**Consumed by:** [Unit/Module(s)]

```python
class InterfaceName(Protocol):
    def method_name(self, param: Type) -> ReturnType:
        """Description"""
        ...
```

---

## Interfaces

[Interfaces will be defined here during architecture phase]
```

Create `.claude/docs/tasks.md`:
```markdown
# Work Units

## Template

### Unit N: [Name]

**Agent:** [tdd-oop | data-models | api-layer | frontend]
**Status:** [Not Started | In Progress | Complete]
**Branch:** unit-N-name

**Owns:**
- `path/to/files/`

**Dependencies:**
- Interfaces from: [Unit X]

**Provides:**
- Interface: [InterfaceName]

**Estimated:** [X hours]

---

## Units

[Units will be defined during architecture phase]
```

Create `.claude/docs/learnings.md`:
```markdown
# Learnings

Hard-won knowledge from development.

## Template

### [Date] - [Topic]

**What happened:** [Description of the issue or discovery]

**What we learned:** [The insight]

**Impact:** [How this changes our approach]

---

## Entries

[Learnings will be added during development]
```

Create `tests/contracts/README.md`:
```markdown
# Contract Tests

Consumer-Driven Contract Tests (CDCT) to prevent semantic drift.

## Purpose

Contract tests ensure that:
1. Providers implement behavior that consumers actually need
2. Consumers and providers agree on semantics (not just signatures)
3. Semantic drift is caught before integration

## Structure

```
tests/contracts/
├── README.md
├── test_{interface}_contract.py  # Contract tests per interface
└── conftest.py                    # Shared fixtures
```

## Writing Contract Tests

**Consumers write these tests** to specify what they need from providers.

```python
# test_user_repository_contract.py
# Written by: API unit (consumer)
# Tests: UserRepository (provider)

class TestUserRepositoryContract:
    """Contract: What API unit requires from UserRepository"""
    
    def test_find_by_id_returns_none_for_missing(self, repo):
        """CRITICAL: We expect None, not an exception"""
        result = repo.find_by_id(UserId("nonexistent"))
        assert result is None
    
    def test_save_is_idempotent(self, repo):
        """CRITICAL: Saving twice should not create duplicates"""
        user = User(UserId("123"), Email("test@test.com"))
        repo.save(user)
        repo.save(user)
        # Should still be findable as single user
        assert repo.find_by_id(UserId("123")) == user
```

## Rules

1. **Consumers write contract tests** for interfaces they depend on
2. **Providers must pass** all consumer contract tests
3. **Breaking changes require discussion** before modifying contracts
4. **Document critical semantics** in test docstrings
```

### 4. Setup Complete Message

Output:
```
✓ Project initialized: [project name]

Structure created:
  .claude/
    CLAUDE.md         # Global conventions
    settings.json     # Permissions
    agents/           # Domain agents
    skills/           # Custom commands
    docs/
      architecture.md # High-level design
      decisions.md    # Decision log
      interfaces.md   # Contracts
      tasks.md        # Work units
      learnings.md    # Hard-won knowledge
  .swarm/
    memory.db           # SQLite persistent memory (shared by /memory + REPL)
  src/                # Source code
  tests/
    unit/             # Unit tests
    contracts/        # Consumer-driven contract tests (CDCT)
    integration/      # Integration tests

Next steps:
1. Run `/constitution` to establish governing principles
2. Run `/clarify` to resolve requirement ambiguities
3. Run `/swarm-architect` to design the system
4. Then run `/swarm-spawn` to create worktrees
```

---

## Enhanced Templates (Optional)

For production projects, copy enhanced templates from `.claude/templates/`:

| Template | When to Use | Target Location |
|----------|-------------|-----------------|
| `decisions.md` | All projects | `.claude/docs/decisions.md` |
| `architecture.md` | Complex systems | `.claude/docs/architecture.md` |
| `tests/fixtures/README.md` | TDD projects | `tests/fixtures/README.md` |
| `interfaces/README.md` | API projects | `interfaces/README.md` |
| `observability-contracts.md` | Production deploys | `.claude/docs/observability-contracts.md` |
| `resilience-contracts.md` | Distributed systems | `.claude/docs/resilience-contracts.md` |
| `great-expectations-integration.md` | Data pipelines | `.claude/docs/great-expectations.md` |

### Quick Setup

```bash
# Copy all enhanced templates
cp -r .claude/templates/* .claude/docs/

# Or copy specific templates
cp .claude/templates/decisions.md .claude/docs/
cp .claude/templates/architecture.md .claude/docs/
cp -r .claude/templates/tests/fixtures tests/
```

### When Guards are Enabled

If you enable optional guards, add their contracts:

```bash
# DevOps guard: Add observability and resilience
cp .claude/templates/observability-contracts.md .claude/docs/
cp .claude/templates/resilience-contracts.md .claude/docs/

# DataOps guard: Add Great Expectations integration
cp .claude/templates/great-expectations-integration.md .claude/docs/

# Cross-guard validation (recommended if multiple guards)
# Skill is already installed at .claude/skills/cross-guard-validation.md
```
