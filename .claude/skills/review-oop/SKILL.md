---
name: review-oop
description: Use this skill when the user asks to "review OOP", "check OOP compliance", "validate object-oriented design", or needs to review code for OOP principles compliance.
version: 1.0.0
---

Review code for OOP compliance and provide actionable feedback.

## Arguments
$ARGUMENTS = file path, directory, or "all" for entire codebase

## Process

### 1. Load OOP Enforcer Agent

Load `.claude/agents/oop-enforcer.md` for review criteria.

### 2. Identify Target Files

If "all": Find all source files (excluding tests, config, generated)
If directory: Find all source files in directory
If file: Review single file

### 3. Review Each Class

For each class found:

#### a. Single Responsibility Check
- Can I describe this class in one sentence without "and"?
- Does it have one reason to change?
- How many public methods? (>7 is suspicious)
- How many lines? (>300 is suspicious)

#### b. Dependency Injection Check
- Are dependencies passed via constructor?
- Any `new ConcreteClass()` inside methods?
- Any static method calls to singletons?

#### c. Encapsulation Check
- Are fields private?
- Do getters expose internal collections?
- Are invariants protected?

#### d. Interface Segregation Check
- Are interfaces focused?
- Do implementing classes use all methods?

#### e. Testability Check
- Can this be instantiated in a test easily?
- Are dependencies mockable?
- Any hidden dependencies?

### 4. Score Each Class

| Class | SRP | DIP | Encap | ISP | Test | Overall |
|-------|-----|-----|-------|-----|------|---------|
| ... | 1-5 | 1-5 | 1-5 | 1-5 | 1-5 | avg |

### 5. Identify Issues

Categorize by severity:

**CRITICAL (must fix):**
- God classes
- No dependency injection
- Global mutable state

**MAJOR (should fix):**
- Feature envy
- Primitive obsession
- Long methods

**MINOR (consider fixing):**
- Minor naming issues
- Small encapsulation leaks
- Missing value objects

### 6. Generate Recommendations

For each issue:
```markdown
### Issue: {Description}
**Location:** {file:line}
**Severity:** {CRITICAL|MAJOR|MINOR}
**Problem:** {What's wrong}
**Solution:** {How to fix}
**Example:**
```python
# Before
{current code}

# After
{improved code}
```
```

### 7. Output Review Report

```markdown
## OOP Review: {target}

### Summary
- Classes reviewed: {N}
- Average score: {X}/5
- Critical issues: {N}
- Major issues: {N}
- Minor issues: {N}

### Score by Class
| Class | SRP | DIP | Encap | ISP | Test | Overall |
|-------|-----|-----|-------|-----|------|---------|
| User | 5 | 5 | 5 | 5 | 5 | 5.0 ✅ |
| OrderService | 3 | 4 | 4 | 4 | 4 | 3.8 ⚠️ |
| Utils | 2 | 2 | 3 | 3 | 2 | 2.4 ❌ |

### Critical Issues
{List with details}

### Major Issues
{List with details}

### Minor Issues
{List with details}

### Top 5 Refactoring Priorities
1. {Most impactful fix}
2. {Second most impactful}
3. ...

### Classes Needing No Changes
- {Class1} - Excellent design ✅
- {Class2} - Excellent design ✅
```
