---
name: clarify
description: Use this skill when the user asks to "clarify requirements", "resolve ambiguities", "analyze requirements", or needs to systematically identify gaps and assumptions before architecture design.
version: 1.0.0
---

Systematically identify and resolve ambiguities in requirements before architecture begins.

## Arguments
$ARGUMENTS = raw requirements text (or "interactive" for guided Q&A)

## Process

### 1. Gather Raw Requirements

If requirements are provided via `$ARGUMENTS`:
- Parse the raw requirements text
- Move to step 2

If "interactive":
- Ask the user to describe what they want to build using `AskUserQuestion`
- Gather enough context to proceed

### 2. Ambiguity Analysis

Analyze the requirements across these dimensions:

**Functional Gaps:**
- What user actions are described but missing details?
- What happens on error/edge cases?
- What are the implicit workflows not explicitly stated?

**Non-Functional Gaps:**
- Performance: Any latency, throughput, or capacity requirements?
- Security: Authentication, authorization, data privacy?
- Scalability: Expected load, growth projections?
- Reliability: Uptime requirements, failure handling?

**Conflicting Requirements:**
- Do any requirements contradict each other?
- Are there implicit priority conflicts?

**Unstated Assumptions:**
- What technology assumptions are being made?
- What domain knowledge is assumed?
- What user behavior is assumed?

**Missing Scope Boundaries:**
- What is explicitly out of scope?
- What could be interpreted as in-scope but shouldn't be?

### 3. Ask Clarifying Questions

Use `AskUserQuestion` to resolve the most critical ambiguities. Prioritize questions by impact:

1. **Blockers** — Cannot design without an answer
2. **High impact** — Answer significantly changes architecture
3. **Medium impact** — Answer affects implementation details
4. **Low impact** — Nice to know, can assume reasonable defaults

Ask questions in batches of 1-4 using `AskUserQuestion`. Continue until blockers and high-impact questions are resolved.

For medium/low impact items, propose reasonable defaults and let the user confirm or override.

### 4. Produce Clarified Requirements Document

Write to `.claude/docs/requirements.md`:

```markdown
# Clarified Requirements

## Date
[Current date]

## Original Requirements
[Paste or summarize the raw input]

## Clarified Functional Requirements

### FR-1: [Requirement Name]
**Description:** [Clear, unambiguous description]
**Acceptance Criteria:**
- [ ] [Specific, testable criterion]
- [ ] [Specific, testable criterion]

### FR-2: ...

## Non-Functional Requirements

### NFR-1: [Requirement Name]
**Description:** [Clear, unambiguous description]
**Metric:** [How to measure compliance]

### NFR-2: ...

## Scope

### In Scope
- [Explicit list]

### Out of Scope
- [Explicit list]

## Assumptions
- [Assumption 1 — confirmed/assumed]
- [Assumption 2 — confirmed/assumed]

## Open Risks / Unknowns
- [Risk 1 — impact and mitigation if known]
- [Risk 2 — impact and mitigation if known]

## Decisions Made During Clarification
- [Decision 1 — rationale]
- [Decision 2 — rationale]
```

### 5. Output Summary

```
Requirements clarified and written to .claude/docs/requirements.md

Summary:
  Functional requirements:     [N]
  Non-functional requirements: [N]
  Assumptions confirmed:       [N]
  Open risks flagged:          [N]

Next steps:
1. Review .claude/docs/requirements.md
2. Run /constitution to establish governing principles (if not done)
3. Run /swarm-architect to design the system based on clarified requirements
```

### 6. Wait for Approval

Ask: "Do these clarified requirements capture everything? Any additions or corrections before we proceed to architecture?"
