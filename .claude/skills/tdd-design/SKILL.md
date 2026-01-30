---
name: tdd-design
description: Use this skill when the user asks to "design with TDD", "write tests first", "test-driven design", or needs to follow test-driven development methodology.
version: 1.0.0
---

Design a new class or feature using TDD as the design engine.

## Arguments
$ARGUMENTS = description of what to build

## Process

### 1. Understand the Requirement

Parse $ARGUMENTS to understand:
- What behavior is needed?
- What inputs and outputs?
- What collaborators might be needed?

### 2. Design Through Tests

Write tests BEFORE any implementation:

```python
# Start with the simplest case
def test_{class}_{method}_{scenario}():
    # Arrange - What do I need?
    # This reveals dependencies
    
    # Act - What do I call?
    # This reveals the interface
    
    # Assert - What do I expect?
    # This reveals the contract
```

### 3. Extract Design from Tests

After writing 3-5 tests, document what they revealed:

```markdown
## Design Revealed by Tests

### Class: {ClassName}

**Responsibility:** {Single sentence}

**Dependencies (injected via constructor):**
- {Dependency1}: {Purpose}
- {Dependency2}: {Purpose}

**Public Interface:**
```python
class {ClassName}:
    def __init__(self, dep1: Dep1, dep2: Dep2): ...
    def method1(self, param: Type) -> ReturnType: ...
    def method2(self, param: Type) -> ReturnType: ...
```

**Value Objects Identified:**
- {ValueObject1}: Wraps {primitive} because {reason}
- {ValueObject2}: Wraps {primitive} because {reason}

**Design Decisions:**
- {Decision 1}
- {Decision 2}
```

### 4. Get Approval

Present the test-driven design:

"Based on the tests I wrote, here's the design that emerged. Does this look right before I implement?"

### 5. Implement (Red → Green → Refactor)

For each test:

1. **Red:** Confirm test fails
2. **Green:** Minimal code to pass
3. **Refactor:** Clean up, extract patterns

```bash
# After each green
git add -A
git commit -m "Green: {test description}"
```

### 6. Document

Update:
- `.claude/docs/interfaces.md` if new interface
- `.claude/docs/decisions.md` if non-obvious choice

### 7. Output

```markdown
## TDD Design Complete: {ClassName}

### Tests Written
1. test_{scenario1} - {description}
2. test_{scenario2} - {description}
3. test_{scenario3} - {description}

### Classes Created
- {ClassName} - {responsibility}
- {ValueObject1} - {purpose}
- {ValueObject2} - {purpose}

### Dependencies
- {Dep1} (interface) - {injected/created}
- {Dep2} (interface) - {injected/created}

### Patterns Applied
- {Pattern}: {why}

### Files
- src/{path}/{class}.py
- tests/{path}/test_{class}.py
```
