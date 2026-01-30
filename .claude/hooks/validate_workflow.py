#!/usr/bin/env python3
"""
Pre-tool hook: validates tool calls against workflow rules AND pipeline phase gates.

Two enforcement layers:
1. Anti-pattern detection (no subprocess claude loops)
2. Pipeline phase gating (no writing code before architect phase, etc.)

Exit code 0 = allow, exit code 2 = block with message to stderr.

Configured in .claude/settings.json under hooks.PreToolUse.
"""

import json
import os
import sys

# Add RLM to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "rlm"))


def main():
    try:
        input_data = json.loads(sys.stdin.read())
    except (json.JSONDecodeError, Exception):
        sys.exit(0)

    tool_name = input_data.get("tool_name", "")
    tool_input = input_data.get("tool_input", {})

    if tool_name not in ("Bash", "Write", "Edit"):
        sys.exit(0)

    errors = []
    warnings = []

    # === Layer 1: Anti-pattern detection ===
    command = tool_input.get("command", "")
    content = tool_input.get("content", "")
    new_string = tool_input.get("new_string", "")
    text_to_check = command + content + new_string

    if "claude" in text_to_check.lower() or "subprocess" in text_to_check.lower():
        try:
            from workflow_validators import validate_tool_call
            violations = validate_tool_call(
                tool=tool_name,
                command=command,
                code=content + new_string,
            )
            for v in violations:
                if v.severity.value == "error":
                    errors.append(f"[{v.rule}] {v.message}\n  Fix: {v.suggestion}")
                elif v.severity.value == "warning":
                    warnings.append(f"[{v.rule}] {v.message}\n  Suggestion: {v.suggestion}")
        except ImportError:
            pass

    # === Layer 2: Pipeline phase gating ===
    try:
        from pipeline_gates import gate_tool_call

        # Find project root (walk up from cwd looking for .swarm/state.json)
        root = os.getcwd()
        for _ in range(10):
            if os.path.exists(os.path.join(root, ".swarm", "state.json")):
                break
            parent = os.path.dirname(root)
            if parent == root:
                break
            root = parent

        allowed, reason = gate_tool_call(tool_name, tool_input, root)
        if not allowed:
            errors.append(f"[PHASE_GATE] {reason}")
    except ImportError:
        pass
    except Exception as e:
        # Don't block on gate errors — log warning
        warnings.append(f"[GATE_ERROR] Pipeline gate check failed: {e}")

    # === Output ===
    if errors:
        msg = "WORKFLOW VIOLATION — BLOCKED:\n\n"
        for e in errors:
            msg += f"  {e}\n\n"
        msg += "Fix the violations above or get user approval to skip.\n"
        print(msg, file=sys.stderr)
        sys.exit(2)

    if warnings:
        msg = "WORKFLOW WARNING:\n"
        for w in warnings:
            msg += f"  {w}\n"
        print(msg, file=sys.stderr)

    sys.exit(0)


if __name__ == "__main__":
    main()
