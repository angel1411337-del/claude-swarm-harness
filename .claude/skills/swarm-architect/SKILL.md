---
name: swarm-architect
description: Use this skill when the user asks to "design architecture", "plan system design", "break into units", "create architecture", or needs to architect a new feature or project.
version: 1.0.0
---

Design the system architecture and break into parallelizable work units.

## Arguments
$ARGUMENTS = feature/project requirements (or "interactive" for Q&A)

## Pre-flight Check (Pipeline Enforcement)

Before starting, verify prerequisite artifacts exist:

1. **Check for `.claude/docs/constitution.md`** — If missing, warn:
   > "⚠️ No constitution found. `/constitution` has not been run. Governing principles won't constrain this architecture. Run `/swarm` for the full pipeline, or confirm to proceed without."
2. **Check for `.claude/docs/requirements.md`** — If missing, warn:
   > "⚠️ No clarified requirements found. `/clarify` has not been run. Architecture may be based on ambiguous requirements. Run `/swarm` for the full pipeline, or confirm to proceed without."

Use `AskUserQuestion` to let the user confirm proceeding or redirect to `/swarm`.

## Process

### 1. Enter Plan Mode
This is a planning session. No code writing.

### 2. Requirements Gathering

If `.claude/docs/requirements.md` exists (from `/clarify`):
- Load clarified requirements as the primary input
- Skip redundant clarification — ambiguities are already resolved

If `.claude/docs/constitution.md` exists (from `/constitution`):
- Load governing principles as architectural constraints
- All design decisions must comply with the constitution

If requirements are provided:
- Parse and summarize requirements
- Identify implicit requirements
- List assumptions

If "interactive":
- Ask clarifying questions:
  - What problem does this solve?
  - Who are the users?
  - What are the key features?
  - What are the constraints (tech, time, team)?
  - What integrations are needed?
  - What scale are we designing for?

### 3. Architecture Design

Create high-level architecture:

1. **Identify major components**
   - What are the bounded contexts?
   - What are the key modules?
   - What are the external systems?

2. **Define data model**
   - Core entities
   - Relationships
   - Key value objects

3. **Map data flow**
   - User inputs → processing → outputs
   - Integration points
   - Events/messages

4. **Choose tech stack**
   - Language (justify)
   - Framework (justify)
   - Database (justify)
   - External services

5. **Create diagrams**
   - System context (mermaid)
   - Component diagram (mermaid)
   - Data model (mermaid)

Write everything to `.claude/docs/architecture.md`

### 4. Interface Definition

For each component boundary:
- Define the interface/protocol
- Specify methods with signatures
- Document contracts (preconditions, postconditions)

Write to `.claude/docs/interfaces.md`

### 5. Work Unit Decomposition

Break into parallelizable units:

**Rules:**
- Each unit should be 2-4 hours of work
- Minimize dependencies between units
- Each unit owns specific files/directories
- Each unit provides specific interfaces
- Dependencies are on interfaces, not implementations

**For each unit, define:**
- Name and purpose
- Assigned agent (data-models, api-layer, frontend, or tdd-oop)
- Files/directories it owns
- Interfaces it depends on
- Interfaces it provides
- Estimated time

Write to `.claude/docs/tasks.md`

### 6. Document Initial Decisions

For any non-obvious choices made:
- Record in `.claude/docs/decisions.md`
- Include context, decision, consequences

### 7. Output Summary

```markdown
## Architecture Complete

### Components
[List major components]

### Work Units
| Unit | Agent | Depends On | Provides | Est. |
|------|-------|------------|----------|------|
| 1. Data Models | data-models | - | Entity interfaces | 3h |
| 2. Repository | data-models | Unit 1 | Repo interfaces | 2h |
| 3. API Layer | api-layer | Units 1,2 | REST endpoints | 4h |
| ... | ... | ... | ... | ... |

### Dependency Graph
```mermaid
graph TD
    A[Unit 1: Models] --> B[Unit 2: Repos]
    A --> C[Unit 3: API]
    B --> C
```

### Next Steps
1. Review architecture in `.claude/docs/architecture.md`
2. Review interfaces in `.claude/docs/interfaces.md`
3. Review work units in `.claude/docs/tasks.md`
4. When approved, run `/swarm-spawn` to create worktrees
```

### 8. Wait for Approval

Do not proceed until human approves:
- Architecture design
- Work unit breakdown
- Interface contracts

Ask: "Does this architecture look good? Any changes before we spawn the swarm?"
