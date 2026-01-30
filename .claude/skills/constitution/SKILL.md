---
name: constitution
description: Use this skill when the user asks to "set constitution", "define principles", "establish constraints", "set project rules", or needs to define immutable governing principles for the project.
version: 1.0.0
---

Establish immutable governing principles that all agents must follow throughout the project.

## Arguments
$ARGUMENTS = project context and constraints (or "interactive" for guided Q&A)

## Process

### 1. Gather Project Context

If context is provided via `$ARGUMENTS`:
- Parse the project context
- Move to step 2

If "interactive":
- Ask the user about their project's constraints and priorities using `AskUserQuestion`:
  - What is the project's primary language/stack?
  - What quality standards matter most? (correctness, performance, security, maintainability)
  - Are there regulatory or compliance requirements?
  - What are the hard technical constraints?
  - What testing philosophy should be enforced?

### 2. Draft Constitutional Principles

Organize principles into these categories:

**Quality Standards:**
- Test coverage requirements
- Code review requirements
- Documentation requirements
- Performance benchmarks

**Security Constraints:**
- Authentication/authorization requirements
- Data handling rules (PII, encryption, retention)
- Dependency management (approved sources, vulnerability policies)
- Secret management

**Coding Principles:**
- Language-specific standards
- Error handling philosophy
- Logging and observability requirements
- API design standards

**Architectural Boundaries:**
- Allowed/forbidden patterns
- Dependency direction rules
- Module boundary enforcement
- Technology constraints (approved libraries, frameworks)

**Testing Requirements:**
- Minimum coverage thresholds
- Required test types (unit, integration, contract, e2e)
- Test naming and organization conventions
- Mocking boundaries

### 3. Review with User

Present the draft constitution and use `AskUserQuestion` to confirm or adjust each section. Focus on:
- Are any principles too strict or too loose?
- Are there domain-specific constraints to add?
- What should happen when a principle is violated? (block, warn, document)

### 4. Write Constitution

Write to `.claude/docs/constitution.md`:

```markdown
# Project Constitution

> These principles are **non-negotiable**. All agents, all sessions, all code must comply.
> Violations require explicit human approval and documentation in decisions.md.

## Last Updated
[Current date]

## 1. Quality Standards

### 1.1 [Standard Name]
**Rule:** [Clear, enforceable rule]
**Rationale:** [Why this matters]
**Violation Response:** [block | warn | document]

## 2. Security Constraints

### 2.1 [Constraint Name]
**Rule:** [Clear, enforceable rule]
**Rationale:** [Why this matters]
**Violation Response:** [block | warn | document]

## 3. Coding Principles

### 3.1 [Principle Name]
**Rule:** [Clear, enforceable rule]
**Rationale:** [Why this matters]
**Violation Response:** [block | warn | document]

## 4. Architectural Boundaries

### 4.1 [Boundary Name]
**Rule:** [Clear, enforceable rule]
**Rationale:** [Why this matters]
**Violation Response:** [block | warn | document]

## 5. Testing Requirements

### 5.1 [Requirement Name]
**Rule:** [Clear, enforceable rule]
**Rationale:** [Why this matters]
**Violation Response:** [block | warn | document]

## Amendment Process

To amend this constitution:
1. Propose change in `.claude/docs/decisions.md`
2. Get explicit human approval
3. Document rationale for the change
4. Update this file
```

### 5. Update CLAUDE.md

Add a reference to the constitution in CLAUDE.md under the Documentation section:

```markdown
- `.claude/docs/constitution.md` - Non-negotiable governing principles
```

### 6. Output Summary

```
Constitution established and written to .claude/docs/constitution.md

Principles defined:
  Quality standards:        [N]
  Security constraints:     [N]
  Coding principles:        [N]
  Architectural boundaries: [N]
  Testing requirements:     [N]

Next steps:
1. Review .claude/docs/constitution.md
2. Run /clarify to resolve requirement ambiguities
3. Run /swarm-architect to design the system
```

### 7. Wait for Approval

Ask: "Does this constitution capture the right principles? Any additions or changes before we lock it in?"
