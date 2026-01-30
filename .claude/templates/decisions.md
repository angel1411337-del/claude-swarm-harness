# Architecture Decision Records (ADR)

This document follows [Michael Nygard's ADR format](https://cognitect.com/blog/2011/11/15/documenting-architecture-decisions).

## ADR Template

Copy this template for new decisions:

```markdown
## ADR-NNN: [Short Title]

**Date:** YYYY-MM-DD

**Status:** [Proposed | Accepted | Deprecated | Superseded by ADR-XXX]

**Deciders:** [Who was involved in this decision]

### Context

What is the issue that we're seeing that is motivating this decision or change?
Include relevant constraints, forces, and context.

### Decision

What is the change that we're proposing and/or doing?
State the decision in full sentences, with active voice. "We will..."

### Consequences

What becomes easier or more difficult to do because of this change?

**Positive:**
- [Benefit 1]
- [Benefit 2]

**Negative:**
- [Tradeoff 1]
- [Tradeoff 2]

**Neutral:**
- [Side effect that's neither good nor bad]

### Alternatives Considered

| Alternative | Pros | Cons | Why Not |
|-------------|------|------|---------|
| Option A | ... | ... | ... |
| Option B | ... | ... | ... |
```

---

## Decision Log

### Quick Reference

| ADR | Title | Status | Date |
|-----|-------|--------|------|
| 001 | [Example: Use PostgreSQL for persistence] | Accepted | YYYY-MM-DD |

---

## ADR-001: [Title]

**Date:** YYYY-MM-DD

**Status:** Proposed

**Deciders:** [Team/Person]

### Context

[Describe the context and problem]

### Decision

We will [describe the decision].

### Consequences

**Positive:**
- [Benefit]

**Negative:**
- [Tradeoff]

### Alternatives Considered

| Alternative | Pros | Cons | Why Not |
|-------------|------|------|---------|
| [Option] | [Pros] | [Cons] | [Reason] |

---

<!-- 
## Search Tips

- Find all accepted decisions: grep "Status: Accepted"
- Find decisions about databases: grep -i "database\|postgresql\|mysql"
- Find deprecated decisions: grep "Status: Deprecated"
- Find superseded decisions: grep "Superseded by"
-->
