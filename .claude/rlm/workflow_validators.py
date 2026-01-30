"""
Pydantic validators that enforce correct workflow patterns.

These validators are used by skills and hooks to ensure:
1. Batch tasks use RLM/REPL instead of subprocess loops
2. Swarm pipeline is followed when instructed
3. Persistent memory is used for knowledge accumulation
4. Token-expensive patterns are blocked in favor of efficient alternatives

Usage:
    from workflow_validators import (
        validate_task_plan,
        validate_tool_call,
        WorkflowViolation,
    )

    # Before executing a task plan
    plan = TaskPlan(steps=[...])
    violations = validate_task_plan(plan)

    # Before making a tool call
    call = ToolCall(tool="Bash", command="claude -p ...")
    violations = validate_tool_call(call)
"""

from __future__ import annotations

import re
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field, model_validator


class Severity(str, Enum):
    ERROR = "error"      # Must fix, blocks execution
    WARNING = "warning"  # Should fix, allowed with justification
    INFO = "info"        # Suggestion


class WorkflowViolation(BaseModel):
    """A detected violation of workflow rules."""
    rule: str
    severity: Severity
    message: str
    suggestion: str
    context: str = ""


# --- Anti-patterns to detect ---

SUBPROCESS_CLAUDE_PATTERN = re.compile(
    r"(subprocess\.(run|call|Popen|check_output).*claude)|"
    r"(claude\.cmd|claude\s+-p)|"
    r"(os\.system.*claude)",
    re.DOTALL,
)

BATCH_LOOP_PATTERN = re.compile(
    r"(for\s+\w+\s+in\s+.*:\s*.*subprocess)|"
    r"(ThreadPoolExecutor.*subprocess)|"
    r"(while.*subprocess\.run)",
    re.DOTALL,
)

NAIVE_RETRY_PATTERN = re.compile(
    r"(attempt.*claude\s+-p)|"
    r"(retry.*subprocess.*claude)|"
    r"(tries\s*=.*claude)",
    re.DOTALL,
)


# --- Models ---


class ToolCall(BaseModel):
    """Represents a tool invocation about to be made."""
    tool: str
    command: str = ""
    code: str = ""
    description: str = ""

    def validate_call(self) -> list[WorkflowViolation]:
        """Check this tool call for anti-patterns."""
        violations = []

        # Rule 1: No subprocess loops calling claude
        if self.tool == "Bash" and SUBPROCESS_CLAUDE_PATTERN.search(self.command):
            violations.append(WorkflowViolation(
                rule="NO_SUBPROCESS_CLAUDE",
                severity=Severity.ERROR,
                message="Detected subprocess call to claude CLI. Use RLM/REPL for direct code execution instead of spawning claude -p subprocesses.",
                suggestion="Use create_repl_for_repo() to execute code directly in-process. Each subprocess call burns a full context window.",
                context=self.command[:200],
            ))

        # Rule 2: No batch loops with subprocesses
        if self.tool in ("Bash", "Write") and BATCH_LOOP_PATTERN.search(self.command + self.code):
            violations.append(WorkflowViolation(
                rule="NO_BATCH_SUBPROCESS_LOOP",
                severity=Severity.ERROR,
                message="Detected batch loop spawning subprocesses. Use swarm pipeline for parallel work or REPL for batch execution.",
                suggestion="Use /swarm-spawn for parallel agents, or REPL execute() in a loop for batch code tasks.",
                context=(self.command + self.code)[:200],
            ))

        # Rule 3: Naive retry without knowledge accumulation
        if NAIVE_RETRY_PATTERN.search(self.command + self.code):
            violations.append(WorkflowViolation(
                rule="NO_NAIVE_RETRY",
                severity=Severity.WARNING,
                message="Detected naive retry pattern. Retries should accumulate learnings via persistent memory.",
                suggestion="Use /memory save after failures, search_memory() before retries, and /swarm-sync to propagate patterns.",
                context=(self.command + self.code)[:200],
            ))

        return violations


class TaskStep(BaseModel):
    """A single step in a task plan."""
    action: str
    tool: str
    uses_repl: bool = False
    uses_swarm: bool = False
    uses_memory: bool = False
    spawns_subprocess: bool = False
    estimated_token_cost: str = Field(default="unknown", description="low/medium/high/unknown")


class TaskPlan(BaseModel):
    """A plan for executing a multi-step task."""
    goal: str
    steps: list[TaskStep]
    is_batch_task: bool = False
    is_parallel_task: bool = False
    user_requested_swarm: bool = False
    user_requested_repl: bool = False

    @model_validator(mode="after")
    def validate_workflow_compliance(self) -> "TaskPlan":
        """Validate the entire plan for workflow compliance."""
        # Collected during validation, accessible via .violations property
        self._violations: list[WorkflowViolation] = []

        # Rule: If user requested swarm, at least one step must use it
        if self.user_requested_swarm:
            swarm_steps = [s for s in self.steps if s.uses_swarm]
            if not swarm_steps:
                self._violations.append(WorkflowViolation(
                    rule="SWARM_REQUESTED_NOT_USED",
                    severity=Severity.ERROR,
                    message="User explicitly requested swarm workflow but no steps use swarm tools.",
                    suggestion="Restructure plan to use /swarm-architect, /swarm-spawn, /swarm-kickoff pipeline.",
                ))

        # Rule: If user requested REPL, at least one step must use it
        if self.user_requested_repl:
            repl_steps = [s for s in self.steps if s.uses_repl]
            if not repl_steps:
                self._violations.append(WorkflowViolation(
                    rule="REPL_REQUESTED_NOT_USED",
                    severity=Severity.ERROR,
                    message="User explicitly requested RLM/REPL but no steps use it.",
                    suggestion="Use create_repl_for_repo() for code execution tasks.",
                ))

        # Rule: Batch tasks should use REPL, not subprocess loops
        if self.is_batch_task:
            subprocess_steps = [s for s in self.steps if s.spawns_subprocess]
            repl_steps = [s for s in self.steps if s.uses_repl]
            if subprocess_steps and not repl_steps:
                self._violations.append(WorkflowViolation(
                    rule="BATCH_SHOULD_USE_REPL",
                    severity=Severity.WARNING,
                    message="Batch task uses subprocesses but not REPL. REPL is more token-efficient for batch execution.",
                    suggestion="Execute batch work via REPL.execute() loop instead of spawning claude -p per item.",
                ))

        # Rule: Parallel tasks should use swarm
        if self.is_parallel_task:
            swarm_steps = [s for s in self.steps if s.uses_swarm]
            if not swarm_steps:
                self._violations.append(WorkflowViolation(
                    rule="PARALLEL_SHOULD_USE_SWARM",
                    severity=Severity.WARNING,
                    message="Parallel task doesn't use swarm pipeline. Swarm provides knowledge sync and integration.",
                    suggestion="Use /swarm-architect to decompose, /swarm-spawn for parallel agents.",
                ))

        # Rule: Multi-step tasks should use persistent memory
        if len(self.steps) > 3:
            memory_steps = [s for s in self.steps if s.uses_memory]
            if not memory_steps:
                self._violations.append(WorkflowViolation(
                    rule="MULTI_STEP_NEEDS_MEMORY",
                    severity=Severity.INFO,
                    message="Multi-step task doesn't use persistent memory. Learnings may be lost.",
                    suggestion="Use /memory save at key checkpoints to persist learnings.",
                ))

        return self

    @property
    def violations(self) -> list[WorkflowViolation]:
        return getattr(self, "_violations", [])

    @property
    def has_errors(self) -> bool:
        return any(v.severity == Severity.ERROR for v in self.violations)

    def report(self) -> str:
        """Generate a human-readable violation report."""
        if not self.violations:
            return "Plan validated: no workflow violations detected."

        lines = ["WORKFLOW VALIDATION REPORT", "=" * 40]
        for v in self.violations:
            icon = {"error": "BLOCK", "warning": "WARN", "info": "INFO"}[v.severity.value]
            lines.append(f"\n[{icon}] {v.rule}")
            lines.append(f"  {v.message}")
            lines.append(f"  Fix: {v.suggestion}")
            if v.context:
                lines.append(f"  Context: {v.context}")

        errors = sum(1 for v in self.violations if v.severity == Severity.ERROR)
        warnings = sum(1 for v in self.violations if v.severity == Severity.WARNING)
        lines.append(f"\nTotal: {errors} errors, {warnings} warnings")
        if errors:
            lines.append("PLAN BLOCKED — fix errors before proceeding.")
        return "\n".join(lines)


# --- Convenience functions ---


def validate_tool_call(tool: str, command: str = "", code: str = "", description: str = "") -> list[WorkflowViolation]:
    """Quick validation of a single tool call."""
    call = ToolCall(tool=tool, command=command, code=code, description=description)
    return call.validate_call()


def validate_task_plan(
    goal: str,
    steps: list[dict],
    is_batch: bool = False,
    is_parallel: bool = False,
    user_requested_swarm: bool = False,
    user_requested_repl: bool = False,
) -> tuple[bool, str]:
    """
    Validate a task plan. Returns (is_valid, report).

    Example:
        valid, report = validate_task_plan(
            goal="Run benchmark on 225 exercises",
            steps=[
                {"action": "Run exercises", "tool": "Bash", "spawns_subprocess": True},
            ],
            is_batch=True,
            user_requested_swarm=True,
        )
        if not valid:
            print(report)  # Shows what to fix
    """
    plan = TaskPlan(
        goal=goal,
        steps=[TaskStep(**s) for s in steps],
        is_batch_task=is_batch,
        is_parallel_task=is_parallel,
        user_requested_swarm=user_requested_swarm,
        user_requested_repl=user_requested_repl,
    )
    return not plan.has_errors, plan.report()


def check_code_for_antipatterns(code: str) -> list[WorkflowViolation]:
    """
    Scan a code string for workflow anti-patterns.
    Use this before writing scripts to catch issues early.
    """
    violations = []

    if SUBPROCESS_CLAUDE_PATTERN.search(code):
        violations.append(WorkflowViolation(
            rule="NO_SUBPROCESS_CLAUDE",
            severity=Severity.ERROR,
            message="Code spawns claude as subprocess. Use REPL for direct execution.",
            suggestion="Replace subprocess.run(['claude', '-p', ...]) with REPL.execute(code).",
            context=code[:200],
        ))

    if BATCH_LOOP_PATTERN.search(code):
        violations.append(WorkflowViolation(
            rule="NO_BATCH_SUBPROCESS_LOOP",
            severity=Severity.ERROR,
            message="Code loops over subprocess calls. Use REPL or swarm agents.",
            suggestion="Use swarm pipeline for parallel work, REPL for sequential batch.",
            context=code[:200],
        ))

    # Detect missing memory usage in long scripts
    if code.count("def ") > 3 and "memory" not in code.lower() and "persist" not in code.lower():
        violations.append(WorkflowViolation(
            rule="NO_MEMORY_IN_COMPLEX_SCRIPT",
            severity=Severity.INFO,
            message="Complex script doesn't reference persistent memory.",
            suggestion="Import SQLiteMemory and save learnings/errors for cross-session knowledge.",
        ))

    return violations
