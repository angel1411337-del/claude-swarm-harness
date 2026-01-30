# Project Constitution

> These principles are **non-negotiable**. All agents, all sessions, all code must comply.
> Violations require explicit human approval and documentation in decisions.md.

## Last Updated
2026-01-30

## Context
Fixing 4 failed Exercism Python exercises (dot-dsl, food-chain, forth, grep) from the aider polyglot benchmark. Each exercise has existing test files that MUST NOT be modified.

---

## 1. Quality Standards

### 1.1 Tests Are Sacred
**Rule:** Test files are read-only. Never modify, delete, or work around test assertions. The tests define the spec.
**Rationale:** The benchmark measures whether solutions pass unmodified tests. Changing tests invalidates results.
**Violation Response:** block

### 1.2 All Tests Must Pass
**Rule:** A solution is only complete when `pytest -q --tb=short` returns exit code 0 with zero failures.
**Rationale:** Partial passes don't count in the benchmark.
**Violation Response:** block

### 1.3 Run Tests Before Declaring Done
**Rule:** After writing or modifying any solution, run the test suite and verify the output. Never declare an exercise complete without a green test run.
**Rationale:** Prevents false confidence from untested code.
**Violation Response:** block

---

## 2. Coding Principles

### 2.1 Standard Library Only
**Rule:** Solutions must use only Python standard library. No pip installs, no third-party packages.
**Rationale:** Exercism constraint. Tests run in isolation without package managers.
**Violation Response:** block

### 2.2 Preserve Public API
**Rule:** Do not rename functions, classes, or methods that the test file imports. The public API is defined by the test's imports.
**Rationale:** Tests import specific names. Renaming breaks imports.
**Violation Response:** block

### 2.3 Match Exact Exception Types and Messages
**Rule:** When tests assert specific exception types (ValueError, TypeError) or specific exception messages, the solution must raise exactly those types with exactly those messages.
**Rationale:** dot-dsl failed because exception types didn't match. This is the #1 failure pattern.
**Violation Response:** block

### 2.4 Match Exact Return Types
**Rule:** If tests compare with `assertEqual`, the return type must match exactly (str vs list, None vs empty string, etc.).
**Rationale:** food-chain failed because functions returned None instead of strings.
**Violation Response:** block

---

## 3. Debugging Principles

### 3.1 Read the Test First
**Rule:** Before writing any fix, read the entire test file. Understand every assertion, every edge case, every expected exception.
**Rationale:** Most failures come from not understanding what the test expects.
**Violation Response:** warn

### 3.2 Read the Existing Solution
**Rule:** Before rewriting, read the current (broken) solution. Identify the specific bug rather than rewriting from scratch.
**Rationale:** Targeted fixes are less error-prone than full rewrites.
**Violation Response:** warn

### 3.3 Diagnose Before Fixing
**Rule:** Run the failing test with `--tb=long` first. Read the traceback. Identify the root cause. Then fix.
**Rationale:** Blind fixes often introduce new bugs.
**Violation Response:** warn

---

## 4. Workflow Principles

### 4.1 Use REPL for Execution
**Rule:** Use RLM/REPL for code analysis and test execution. Do not spawn `claude -p` subprocesses.
**Rationale:** Token efficiency. Each subprocess burns a full context window.
**Violation Response:** block (enforced by pre-tool hook)

### 4.2 Accumulate Learnings
**Rule:** After fixing each exercise, save the error pattern and resolution to persistent memory via `/memory save`.
**Rationale:** Patterns from one exercise (e.g., "Exercism expects ValueError") help fix the next.
**Violation Response:** warn

### 4.3 One Exercise Per Work Unit
**Rule:** Each exercise is an independent work unit. No shared state between exercises.
**Rationale:** Exercises are independent Exercism problems. Coupling them creates unnecessary complexity.
**Violation Response:** warn

---

## 5. Testing Requirements

### 5.1 Use Pytest
**Rule:** Run tests with `python -m pytest -q --tb=short` from the exercise directory.
**Rationale:** Consistent with the benchmark harness.
**Violation Response:** warn

### 5.2 Verify Edge Cases
**Rule:** Pay special attention to edge cases in test names containing "malformed", "invalid", "error", "empty", "boundary".
**Rationale:** Edge case handling is where the previous solutions failed.
**Violation Response:** warn

---

## Amendment Process

To amend this constitution:
1. Propose change in `.claude/docs/decisions.md`
2. Get explicit human approval
3. Document rationale for the change
4. Update this file
