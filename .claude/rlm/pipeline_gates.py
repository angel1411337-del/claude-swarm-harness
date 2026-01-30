"""
Pipeline State Machine & Artifact Gates for the Swarm Pipeline.

Enforces the pipeline order:
  clarify → constitution → architect → spawn → kickoff → sync → integrate → verify → done

Each phase has required artifacts that must exist before advancing.
Only the end user can skip phases (via explicit override with reason).

Usage:
    from pipeline_gates import PipelineState, PipelineGate, PhaseTransitionError

    state = PipelineState.load()          # Load from .swarm/state.json
    gate = PipelineGate(state)

    # Check if a phase is allowed
    gate.require_phase("architect")       # Raises if prerequisites missing

    # Advance after completing work
    state.advance("architect")            # Validates artifacts, advances phase
    state.save()

    # Skip (only with explicit reason — logged to audit)
    state.skip("constitution", reason="Toy project, no constitution needed", user_initiated=True)
"""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import time
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Optional

from pydantic import BaseModel, Field


# --- Phase Definitions ---

class Phase(str, Enum):
    INIT = "init"
    CLARIFY = "clarify"
    CONSTITUTION = "constitution"
    ARCHITECT = "architect"
    SPAWN = "spawn"
    KICKOFF = "kickoff"
    SYNC = "sync"
    INTEGRATE = "integrate"
    VERIFY = "verify"
    DONE = "done"


# Ordered pipeline — each phase requires the previous to be complete
PHASE_ORDER = [
    Phase.INIT,
    Phase.CLARIFY,
    Phase.CONSTITUTION,
    Phase.ARCHITECT,
    Phase.SPAWN,
    Phase.KICKOFF,
    Phase.SYNC,
    Phase.INTEGRATE,
    Phase.VERIFY,
    Phase.DONE,
]

# Required artifacts per phase (relative to project root)
PHASE_ARTIFACTS: dict[Phase, list[str]] = {
    Phase.INIT: [],  # No artifacts needed to start
    Phase.CLARIFY: [
        ".claude/docs/requirements.md",
    ],
    Phase.CONSTITUTION: [
        ".claude/docs/constitution.md",
    ],
    Phase.ARCHITECT: [
        ".claude/docs/architecture.md",
        ".claude/docs/tasks.md",
        ".claude/docs/interfaces.md",
    ],
    Phase.SPAWN: [
        ".claude/docs/swarm-status.md",
    ],
    Phase.KICKOFF: [
        # At least one unit branch must have commits
        # (checked dynamically, not by file existence)
    ],
    Phase.SYNC: [
        ".claude/docs/learnings.md",
    ],
    Phase.INTEGRATE: [
        # All unit branches merged — checked dynamically
    ],
    Phase.VERIFY: [
        # Test results must pass — checked dynamically
    ],
    Phase.DONE: [],
}

# Which skills map to which phases
SKILL_TO_PHASE: dict[str, Phase] = {
    "swarm-init": Phase.INIT,
    "clarify": Phase.CLARIFY,
    "constitution": Phase.CONSTITUTION,
    "swarm-architect": Phase.ARCHITECT,
    "swarm-spawn": Phase.SPAWN,
    "swarm-kickoff": Phase.KICKOFF,
    "swarm-sync": Phase.SYNC,
    "swarm-integrate": Phase.INTEGRATE,
    "swarm-verify": Phase.VERIFY,
    "auto-pr": Phase.DONE,
}

# Actions that are gated by phase (tool calls that modify the repo)
GATED_ACTIONS: dict[str, list[Phase]] = {
    # Writing production code only allowed during kickoff+ phases
    "write_src": [Phase.KICKOFF, Phase.SYNC, Phase.INTEGRATE, Phase.VERIFY],
    # Writing test code allowed during kickoff+
    "write_test": [Phase.KICKOFF, Phase.SYNC, Phase.INTEGRATE, Phase.VERIFY],
    # Git operations allowed in most phases
    "git_commit": list(Phase),
    # Architecture docs only during architect phase
    "write_arch_docs": [Phase.ARCHITECT, Phase.SPAWN],
    # Integration only during integrate phase
    "git_merge": [Phase.INTEGRATE],
}


# --- Exceptions ---

class PhaseTransitionError(Exception):
    """Raised when a phase transition is invalid."""
    def __init__(self, current: Phase, requested: Phase, missing_artifacts: list[str], message: str = ""):
        self.current = current
        self.requested = requested
        self.missing_artifacts = missing_artifacts
        super().__init__(message or self._build_message())

    def _build_message(self) -> str:
        lines = [
            f"Cannot advance to phase '{self.requested.value}'.",
            f"Current phase: '{self.current.value}'.",
        ]
        if self.missing_artifacts:
            lines.append("Missing required artifacts:")
            for a in self.missing_artifacts:
                lines.append(f"  - {a}")
        return "\n".join(lines)


class PhaseGateError(Exception):
    """Raised when an action is blocked by the current phase."""
    def __init__(self, action: str, current_phase: Phase, allowed_phases: list[Phase]):
        self.action = action
        self.current_phase = current_phase
        self.allowed_phases = allowed_phases
        allowed_str = ", ".join(p.value for p in allowed_phases)
        super().__init__(
            f"Action '{action}' is not allowed in phase '{current_phase.value}'. "
            f"Allowed phases: [{allowed_str}]."
        )


# --- Audit Log ---

class AuditEntry(BaseModel):
    timestamp: str = Field(default_factory=lambda: datetime.now().isoformat())
    event: str
    phase: str
    details: str = ""
    user_initiated: bool = False
    artifacts_present: list[str] = Field(default_factory=list)
    artifacts_missing: list[str] = Field(default_factory=list)


class AuditLog:
    """Append-only audit log at .swarm/audit.log"""

    def __init__(self, root: Path):
        self.path = root / ".swarm" / "audit.log"
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def log(self, entry: AuditEntry):
        with open(self.path, "a", encoding="utf-8") as f:
            f.write(entry.model_dump_json() + "\n")

    def read_all(self) -> list[AuditEntry]:
        if not self.path.exists():
            return []
        entries = []
        for line in self.path.read_text(encoding="utf-8").strip().split("\n"):
            if line.strip():
                entries.append(AuditEntry.model_validate_json(line))
        return entries


# --- Unit Status ---

class UnitStatus(BaseModel):
    name: str
    owner: str = ""
    phase: str = "pending"  # pending, in_progress, done, failed
    branch: str = ""
    files_owned: list[str] = Field(default_factory=list)


# --- Pipeline State ---

class PipelineState(BaseModel):
    """
    Single source of truth for pipeline state.
    Stored at .swarm/state.json.
    """
    phase: Phase = Phase.INIT
    artifacts: dict[str, str] = Field(default_factory=dict)  # path → sha256 hash
    units: list[UnitStatus] = Field(default_factory=list)
    last_memory_save: Optional[str] = None
    last_commit_hash: Optional[str] = None
    git_clean: bool = True
    skipped_phases: dict[str, str] = Field(default_factory=dict)  # phase → reason
    started_at: Optional[str] = None
    updated_at: Optional[str] = None

    _root: Path = Path(".")
    _audit: Optional[AuditLog] = None

    class Config:
        arbitrary_types_allowed = True

    @classmethod
    def load(cls, root: Path = Path(".")) -> "PipelineState":
        """Load state from .swarm/state.json, or create new."""
        state_path = root / ".swarm" / "state.json"
        if state_path.exists():
            data = json.loads(state_path.read_text(encoding="utf-8"))
            state = cls.model_validate(data)
        else:
            state = cls(started_at=datetime.now().isoformat())
        state._root = root
        state._audit = AuditLog(root)
        return state

    def save(self):
        """Persist state to .swarm/state.json."""
        self.updated_at = datetime.now().isoformat()
        state_path = self._root / ".swarm" / "state.json"
        state_path.parent.mkdir(parents=True, exist_ok=True)
        state_path.write_text(
            self.model_dump_json(indent=2),
            encoding="utf-8",
        )

    def _audit_log(self) -> AuditLog:
        if self._audit is None:
            self._audit = AuditLog(self._root)
        return self._audit

    # --- Artifact Checking ---

    def check_artifacts(self, phase: Phase) -> tuple[list[str], list[str]]:
        """Check which artifacts exist/missing for a phase. Returns (present, missing)."""
        required = PHASE_ARTIFACTS.get(phase, [])
        present = []
        missing = []
        for artifact in required:
            path = self._root / artifact
            if path.exists():
                present.append(artifact)
                # Update hash
                content = path.read_bytes()
                self.artifacts[artifact] = hashlib.sha256(content).hexdigest()[:16]
            else:
                missing.append(artifact)
        return present, missing

    def check_git_clean(self) -> bool:
        """Check if git working tree is clean."""
        try:
            result = subprocess.run(
                ["git", "status", "--short"],
                cwd=self._root,
                capture_output=True, text=True, timeout=10,
            )
            self.git_clean = len(result.stdout.strip()) == 0
            if self.git_clean:
                # Get latest commit hash
                result2 = subprocess.run(
                    ["git", "rev-parse", "HEAD"],
                    cwd=self._root,
                    capture_output=True, text=True, timeout=10,
                )
                self.last_commit_hash = result2.stdout.strip()[:12]
        except Exception:
            self.git_clean = False
        return self.git_clean

    # --- Phase Transitions ---

    def phase_index(self, phase: Phase) -> int:
        return PHASE_ORDER.index(phase)

    def can_advance_to(self, target: Phase) -> tuple[bool, list[str]]:
        """Check if we can advance to target phase. Returns (can_advance, missing_artifacts)."""
        current_idx = self.phase_index(self.phase)
        target_idx = self.phase_index(target)

        # Can't go backwards
        if target_idx <= current_idx:
            return False, [f"Already at or past phase '{target.value}'"]

        # Check all intermediate phases have their artifacts (or were skipped)
        all_missing = []
        for i in range(current_idx + 1, target_idx + 1):
            intermediate = PHASE_ORDER[i]
            if intermediate.value in self.skipped_phases:
                continue
            _, missing = self.check_artifacts(intermediate)
            # For the target phase, we check the PREVIOUS phase's artifacts
            if i < target_idx:
                all_missing.extend(missing)

        # Check the previous phase's artifacts are present
        prev_phase = PHASE_ORDER[target_idx - 1]
        if prev_phase.value not in self.skipped_phases:
            _, prev_missing = self.check_artifacts(prev_phase)
            all_missing.extend(prev_missing)

        return len(all_missing) == 0, all_missing

    def advance(self, target: Phase):
        """Advance to target phase. Raises PhaseTransitionError if prerequisites missing."""
        can, missing = self.can_advance_to(target)
        if not can:
            raise PhaseTransitionError(self.phase, target, missing)

        old_phase = self.phase
        self.phase = target
        self._audit_log().log(AuditEntry(
            event="phase_advance",
            phase=target.value,
            details=f"Advanced from {old_phase.value} to {target.value}",
        ))
        self.save()

    def skip(self, phase_name: str, reason: str, user_initiated: bool = True):
        """
        Skip a phase. Only allowed when user_initiated=True.
        Logged to audit trail.
        """
        if not user_initiated:
            raise ValueError("Only the end user can skip phases. Set user_initiated=True.")

        self.skipped_phases[phase_name] = reason
        self._audit_log().log(AuditEntry(
            event="phase_skip",
            phase=phase_name,
            details=f"SKIPPED: {reason}",
            user_initiated=True,
        ))
        self.save()

    def complete_phase(self, phase: Phase):
        """Mark current phase as complete and advance to next."""
        if phase != self.phase:
            raise ValueError(f"Cannot complete phase '{phase.value}' — current phase is '{self.phase.value}'")

        current_idx = self.phase_index(phase)
        present, missing = self.check_artifacts(phase)

        if missing:
            raise PhaseTransitionError(phase, phase, missing,
                f"Cannot complete phase '{phase.value}' — missing artifacts: {missing}")

        self._audit_log().log(AuditEntry(
            event="phase_complete",
            phase=phase.value,
            details=f"Completed with artifacts: {present}",
            artifacts_present=present,
        ))

        # Advance to next phase
        if current_idx + 1 < len(PHASE_ORDER):
            self.phase = PHASE_ORDER[current_idx + 1]

        self.save()

    def record_memory_save(self):
        """Record that /memory save was called."""
        self.last_memory_save = datetime.now().isoformat()
        self.save()

    # --- Action Gating ---

    def is_action_allowed(self, action: str) -> tuple[bool, str]:
        """Check if an action is allowed in the current phase."""
        if action not in GATED_ACTIONS:
            return True, ""  # Unknown actions are allowed by default

        allowed_phases = GATED_ACTIONS[action]
        if self.phase in allowed_phases:
            return True, ""

        allowed_str = ", ".join(p.value for p in allowed_phases)
        return False, (
            f"Action '{action}' not allowed in phase '{self.phase.value}'. "
            f"Allowed in: [{allowed_str}]."
        )

    # --- Preflight for Skills ---

    def preflight(self, skill_name: str) -> tuple[bool, str]:
        """
        Run preflight check for a skill.
        Returns (ok, message).
        """
        if skill_name not in SKILL_TO_PHASE:
            return True, ""

        target_phase = SKILL_TO_PHASE[skill_name]
        target_idx = self.phase_index(target_phase)
        current_idx = self.phase_index(self.phase)

        # Check if we're at the right phase
        # Skills can run if we're at or one step before their phase
        if target_idx > current_idx + 1:
            # Check intermediate phases
            skipped = []
            missing_all = []
            for i in range(current_idx + 1, target_idx):
                intermediate = PHASE_ORDER[i]
                if intermediate.value in self.skipped_phases:
                    skipped.append(intermediate.value)
                    continue
                _, missing = self.check_artifacts(intermediate)
                if missing:
                    missing_all.extend(
                        f"[{intermediate.value}] {a}" for a in missing
                    )

            if missing_all:
                lines = [
                    f"Cannot run /{skill_name} — pipeline prerequisites missing:",
                    "",
                ]
                for m in missing_all:
                    lines.append(f"  - {m}")
                lines.append("")
                lines.append("Run /swarm for the full pipeline, or explicitly skip phases with reason.")
                return False, "\n".join(lines)

        # Check git is clean (warn, don't block)
        warnings = []
        if not self.check_git_clean():
            warnings.append("WARNING: Uncommitted changes detected. Commit before proceeding.")

        # Check memory save recency for sync/integrate/verify
        if skill_name in ("swarm-sync", "swarm-integrate", "swarm-verify"):
            if self.last_memory_save is None:
                warnings.append("WARNING: No /memory save recorded. Save memory before proceeding.")

        msg = "\n".join(warnings) if warnings else ""
        return True, msg


# --- Convenience Functions ---

def load_state(root: str = ".") -> PipelineState:
    """Load pipeline state from project root."""
    return PipelineState.load(Path(root))


def preflight_check(skill_name: str, root: str = ".") -> tuple[bool, str]:
    """Quick preflight check for a skill."""
    state = load_state(root)
    return state.preflight(skill_name)


def classify_file_action(filepath: str) -> str:
    """Classify a file write into an action category."""
    fp = filepath.replace("\\", "/").lower()

    if "/tests/" in fp or fp.endswith("_test.py") or fp.endswith(".test.ts") or fp.endswith(".test.js"):
        return "write_test"
    elif "/src/" in fp or fp.endswith(".py") or fp.endswith(".ts") or fp.endswith(".js"):
        return "write_src"
    elif "architecture.md" in fp or "tasks.md" in fp or "interfaces.md" in fp:
        return "write_arch_docs"
    elif ".claude/docs/" in fp:
        return "write_arch_docs"
    else:
        return "unknown"


def gate_tool_call(tool: str, tool_input: dict, root: str = ".") -> tuple[bool, str]:
    """
    Gate a tool call based on pipeline state.
    Returns (allowed, reason).

    Used by the PreToolUse hook.
    """
    state = load_state(root)

    # If pipeline hasn't been initialized (no state.json), allow everything
    state_path = Path(root) / ".swarm" / "state.json"
    if not state_path.exists():
        return True, ""

    if tool == "Write":
        filepath = tool_input.get("file_path", "")
        action = classify_file_action(filepath)
        allowed, reason = state.is_action_allowed(action)
        if not allowed:
            return False, reason

    if tool == "Bash":
        command = tool_input.get("command", "")
        # Gate git merge operations
        if "git merge" in command or "git rebase" in command:
            allowed, reason = state.is_action_allowed("git_merge")
            if not allowed:
                return False, reason

    return True, ""
