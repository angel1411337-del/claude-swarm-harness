#!/usr/bin/env python3
"""
Preflight check script for swarm skills.

Usage from skill markdown:
    Before starting, run preflight:
    ```bash
    python .claude/rlm/preflight.py <skill-name>
    ```

Exit code 0 = proceed, exit code 1 = blocked (missing prerequisites).
Prints human-readable status to stdout.
"""

import sys
import os

sys.path.insert(0, os.path.dirname(__file__))

from pipeline_gates import PipelineState, SKILL_TO_PHASE, Phase


def main():
    if len(sys.argv) < 2:
        print("Usage: python preflight.py <skill-name>")
        sys.exit(1)

    skill = sys.argv[1]
    root = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))

    state = PipelineState.load(root=__import__("pathlib").Path(root))

    # Check if pipeline is active
    state_path = os.path.join(root, ".swarm", "state.json")
    if not os.path.exists(state_path):
        print(f"Pipeline not initialized. Current skill: /{skill}")
        print("Run /swarm-init or /swarm to start the pipeline.")
        print("Proceeding without enforcement.")
        sys.exit(0)

    print(f"Pipeline Phase: {state.phase.value}")
    print(f"Skill: /{skill}")

    if skill in SKILL_TO_PHASE:
        target = SKILL_TO_PHASE[skill]
        print(f"Required Phase: {target.value}")

    ok, msg = state.preflight(skill)

    if msg:
        print(f"\n{msg}")

    if not ok:
        print(f"\nBLOCKED: /{skill} cannot run in current pipeline state.")
        sys.exit(1)

    # Check git status
    if not state.check_git_clean():
        print("\nWARNING: Uncommitted changes. Commit before proceeding.")

    print(f"\nPreflight OK — /{skill} may proceed.")
    sys.exit(0)


if __name__ == "__main__":
    main()
