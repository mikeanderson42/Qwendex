#!/usr/bin/env python3
"""Pure runtime guard logic for the local-Qwen Codex bridge.

The bridge is the interception adapter; this module owns deterministic loop and
duplicate-call policy. Keep it side-effect free so tests can exercise the guard
without starting the bridge, Codex, or any MCP server.
"""

from __future__ import annotations

import ast
import hashlib
import json
import os
import re
import warnings
from collections import deque
from dataclasses import dataclass, field
from enum import Enum
from typing import Any

RUNTIME_GUARD_VERSION = "local-qwen-runtime-guard-v1"


class GuardAction(str, Enum):
    ALLOW = "allow"
    RECOVER = "recover"
    STOP = "stop"
    FINALIZE = "finalize"


class LoopType(str, Enum):
    CONSECUTIVE_IDENTICAL_TOOL_CALLS = "consecutive_identical_tool_calls"
    TURN_TOOL_CALL_CAP = "turn_tool_call_cap"
    SHELL_COMMAND_STAGNATION = "shell_command_stagnation"
    GLOBAL_TOOL_CALL_DUPLICATE = "global_tool_call_duplicate"
    ALTERNATING_TOOL_CALL_PATTERN = "alternating_tool_call_pattern"
    READ_FILE_LOOP = "read_file_loop"
    ACTION_STAGNATION = "action_stagnation"
    DUPLICATE_MUTATING_COMMAND = "duplicate_mutating_command"
    DUPLICATE_COMPLETED_COMMAND = "duplicate_completed_command"
    DUPLICATE_READ_COMMAND = "duplicate_read_command"
    REPEATED_INTERFACE_MARKER = "repeated_interface_marker"
    STALE_RECOVERY_LOOP = "stale_recovery_loop"


LOOP_MESSAGES = {
    LoopType.CONSECUTIVE_IDENTICAL_TOOL_CALLS: "the model repeated the same tool call back-to-back",
    LoopType.TURN_TOOL_CALL_CAP: "tool-call cap exceeded",
    LoopType.SHELL_COMMAND_STAGNATION: "git overview inspection repeated without progress",
    LoopType.GLOBAL_TOOL_CALL_DUPLICATE: "duplicate tool call repeated across the turn",
    LoopType.ALTERNATING_TOOL_CALL_PATTERN: "alternating tool pattern detected",
    LoopType.READ_FILE_LOOP: "too many read-like calls after progress",
    LoopType.ACTION_STAGNATION: "same tool/action repeated without progress",
    LoopType.DUPLICATE_MUTATING_COMMAND: "duplicate mutating command suppressed before execution",
    LoopType.DUPLICATE_COMPLETED_COMMAND: "duplicate completed command suppressed after terminal receipt",
    LoopType.DUPLICATE_READ_COMMAND: "duplicate read command was already done",
    LoopType.REPEATED_INTERFACE_MARKER: "repeated local tool-interface failure marker",
    LoopType.STALE_RECOVERY_LOOP: "duplicate recovery already happened for this request",
}


LOCAL_MODEL_INTERFACE_MARKERS = (
    "LOCAL_MODEL_TOOL_CALL_TOO_LARGE",
    "LOCAL_MODEL_TOOL_CALL_TRUNCATED",
    "LOCAL_MODEL_TOOL_MARKUP_SUPPRESSED",
    "LOCAL_MODEL_LOOP_DETECTED",
)


BOUNDED_COMMAND_MESSAGE = (
    "Command skipped by the local bridge. No changes were made by this command. "
    "Use a smaller bounded operation or the declared apply_patch tool for edits."
)
BOUNDED_COMMAND_FEEDBACK = f"printf '%s\\n' '{BOUNDED_COMMAND_MESSAGE}'"
BOUNDED_TEXT_MESSAGE = (
    "Command skipped by the local bridge. A heredoc (<<) mentioning a text or data file can be blocked even on a read. "
    "Do not retry that form. Reuse the values already shown or use a direct read with cat or head. "
    "For a file, use apply_patch if available with the final contents. Put *** Begin Patch and *** End Patch on "
    "separate lines. Prefix every added line with +. Verify the saved result separately."
)
BOUNDED_TEXT_FEEDBACK = f"printf '%s\\n' '{BOUNDED_TEXT_MESSAGE}'"
BOUNDED_PATCH_MESSAGE = (
    "No edit was made. Retry apply_patch with one complete patch in input, "
    "from *** Begin Patch through *** End Patch. Prefix every added line with +. Keep the edit small."
)
BOUNDED_PATCH_FEEDBACK = f"printf '%s\\n' '{BOUNDED_PATCH_MESSAGE}'"
CLIPPED_EDIT_FEEDBACK = (
    "printf '%s\\n' 'The patch reached the output limit. None of that patch was applied. "
    "Check the current diff and run focused tests. If more edits are needed, send one short "
    "complete patch at a time. Finish the requested delivery before reporting back.'"
)
CLIPPED_CHECK_FEEDBACK = (
    "printf '%s\\n' 'Command skipped by the local bridge. The output limit cut off the command. "
    "Keep the edits already applied. Use short checks on the current diff. "
    "Complete the requested delivery before reporting back.'"
)
BOUNDED_NOTICES = (
    BOUNDED_COMMAND_FEEDBACK, BOUNDED_TEXT_FEEDBACK, BOUNDED_PATCH_FEEDBACK,
    CLIPPED_EDIT_FEEDBACK, CLIPPED_CHECK_FEEDBACK,
)
DUPLICATE_READ_FEEDBACK = (
    "printf '%s\\n' 'DUPLICATE_READ_ALREADY_DONE: duplicate read command was skipped; "
    "check the previous result and answer or continue with a different bounded command.'"
)
RECOVERY_FEEDBACK = {
    "no_change": (
        "printf '%s\\n' 'Skipped an identical patch with no text change. Inspect the current diff. "
        "Send a small update with different removed and added lines if needed. "
        "Run a focused check and complete the requested delivery.'"
    ),
    "diagnostic": (
        "printf '%s\\n' 'Skipped a repeated temporary test. Six consecutive attempts reported the same "
        "result. Use that evidence to address the task or change the experiment. Verify the requested "
        "work before finishing.'"
    ),
    "intervening": (
        "printf '%s\\n' 'Skipped a repeated inline check. Other work followed the earlier success, "
        "so its result may be stale. If an edit is pending, make it and run a focused test. "
        "Otherwise check current state directly or finish from the available evidence.'"
    ),
    "scratch": (
        "printf '%s\\n' 'Skipped another numbered temporary check. The last three ran the same code "
        "with identical output. Reuse that result. If an edit was requested, make the change and "
        "verify it. Otherwise finish from the evidence.'"
    ),
    "directory": (
        "printf '%s\\n' 'DUPLICATE_DIRECTORY_CHECK: skipped directory setup and listing. "
        "They succeeded earlier. Check the current state if needed, then continue with a different action.'"
    ),
    "check": (
        "printf '%s\\n' 'DUPLICATE_READ_ALREADY_DONE: this check already completed. "
        "Use the previous result. Do not repeat the check unchanged. If the task needs an edit, "
        "make the requested change now, then verify it. Otherwise answer from the evidence.'"
    ),
}


READ_NOTICES = (DUPLICATE_READ_FEEDBACK, RECOVERY_FEEDBACK["check"], RECOVERY_FEEDBACK["intervening"])


def is_bridge_notice(name: str, arguments: Any) -> bool:
    if name not in ("exec_command", "functions.exec_command"):
        return False
    if isinstance(arguments, str):
        try:
            arguments = json.loads(arguments)
        except (ValueError, RecursionError):
            return False
    cmd = arguments.get("cmd") if isinstance(arguments, dict) else None
    return isinstance(cmd, str) and cmd.strip() in (
        DUPLICATE_READ_FEEDBACK, *RECOVERY_FEEDBACK.values(), *BOUNDED_NOTICES
    )


@dataclass(frozen=True)
class GuardConfig:
    profile: str = "balanced"
    enabled: bool = True
    consecutive_identical_tool_call_threshold: int = 5
    turn_tool_call_cap: int = 100
    global_duplicate_tool_call_threshold: int = 6
    alternating_tool_call_pattern_cycles: int = 3
    read_loop_threshold: int = 8
    read_loop_window: int = 15
    action_stagnation_threshold: int = 8
    shell_command_stagnation_threshold: int = 8
    repeated_interface_marker_threshold: int = 2
    stop_after_duplicate_read_recovery: bool = False
    run_max_wall_time_seconds: int = -1
    run_max_tool_calls: int = -1
    track_repeated_reads: bool = False
    read_only_mcp_alias: str = ""

    def __post_init__(self) -> None:
        profile = self.profile.strip().lower() or "balanced"
        if profile not in {"balanced", "max_safety"}:
            profile = "balanced"
        object.__setattr__(self, "profile", profile)
        if profile == "max_safety":
            object.__setattr__(self, "track_repeated_reads", False)
            object.__setattr__(self, "stop_after_duplicate_read_recovery", True)
            object.__setattr__(self, "repeated_interface_marker_threshold", 1)

    @classmethod
    def from_env(cls, env: dict[str, str] | None = None) -> GuardConfig:
        source = env if env is not None else os.environ
        profile = (
            source.get("LOCAL_QWEN_GUARD_PROFILE")
            or source.get("CODEX_TEXTGEN_GUARD_PROFILE")
            or source.get("CODEX_TEXTGEN_RUNTIME_GUARD_PROFILE")
            or "balanced"
        )
        enabled = parse_bool(source.get("CODEX_TEXTGEN_RUNTIME_GUARD", "1"), default=True)
        return cls(
            profile=profile,
            enabled=enabled,
            consecutive_identical_tool_call_threshold=parse_int(
                source.get("CODEX_TEXTGEN_CONSECUTIVE_TOOL_CALL_THRESHOLD"), 5
            ),
            turn_tool_call_cap=parse_int(source.get("CODEX_TEXTGEN_TURN_TOOL_CALL_CAP"), 100),
            global_duplicate_tool_call_threshold=parse_int(
                source.get("CODEX_TEXTGEN_GLOBAL_DUPLICATE_TOOL_CALL_THRESHOLD"), 6
            ),
            alternating_tool_call_pattern_cycles=parse_int(
                source.get("CODEX_TEXTGEN_ALTERNATING_TOOL_CALL_PATTERN_CYCLES"), 3
            ),
            read_loop_threshold=parse_int(source.get("CODEX_TEXTGEN_READ_LOOP_THRESHOLD"), 8),
            read_loop_window=parse_int(source.get("CODEX_TEXTGEN_READ_LOOP_WINDOW"), 15),
            action_stagnation_threshold=parse_int(
                source.get("CODEX_TEXTGEN_ACTION_STAGNATION_THRESHOLD"), 8
            ),
            shell_command_stagnation_threshold=parse_int(
                source.get("CODEX_TEXTGEN_SHELL_COMMAND_STAGNATION_THRESHOLD"), 8
            ),
            run_max_wall_time_seconds=parse_budget_int(
                source.get("LOCAL_QWEN_CODEX_MAX_WALL_TIME_SECONDS")
                or source.get("CODEX_TEXTGEN_RUN_MAX_WALL_TIME_SECONDS"),
                default=-1,
                allow_zero=False,
            ),
            run_max_tool_calls=parse_budget_int(
                source.get("LOCAL_QWEN_CODEX_MAX_TOOL_CALLS")
                or source.get("CODEX_TEXTGEN_RUN_MAX_TOOL_CALLS"),
                default=-1,
                allow_zero=True,
            ),
        )

    def thresholds(self) -> dict[str, int]:
        return {
            "consecutive_identical_tool_call_threshold": self.consecutive_identical_tool_call_threshold,
            "turn_tool_call_cap": self.turn_tool_call_cap,
            "global_duplicate_tool_call_threshold": self.global_duplicate_tool_call_threshold,
            "alternating_tool_call_pattern_cycles": self.alternating_tool_call_pattern_cycles,
            "read_loop_threshold": self.read_loop_threshold,
            "read_loop_window": self.read_loop_window,
            "action_stagnation_threshold": self.action_stagnation_threshold,
            "shell_command_stagnation_threshold": self.shell_command_stagnation_threshold,
        }

    def status_payload(self) -> dict[str, Any]:
        return {
            "runtime_guard_version": RUNTIME_GUARD_VERSION,
            "runtime_guard_profile": self.profile,
            "runtime_guard_enabled": self.enabled,
            "read_loop_basis": "repeated_reads" if self.track_repeated_reads else "all_reads",
            "guard_thresholds": self.thresholds(),
            "run_budget_defaults": {
                "max_wall_time_seconds": self.run_max_wall_time_seconds,
                "max_tool_calls": self.run_max_tool_calls,
            },
        }


@dataclass(frozen=True)
class ToolRecord:
    name: str
    arguments: Any
    normalized_arguments: str
    key: str


@dataclass(frozen=True)
class GuardDecision:
    action: GuardAction = GuardAction.ALLOW
    loop_type: LoopType | None = None
    message: str = ""
    marker: str = ""
    threshold: int | None = None
    observed: int | None = None
    tool_name: str = ""
    args_hash: str = ""
    safe_next_action: str = ""
    metadata: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def allow(cls) -> GuardDecision:
        return cls()

    @classmethod
    def stop(
        cls,
        loop_type: LoopType,
        *,
        threshold: int | None = None,
        observed: int | None = None,
        tool_name: str = "",
        key: str = "",
        detail: str = "",
        metadata: dict[str, Any] | None = None,
    ) -> GuardDecision:
        return cls(
            action=GuardAction.STOP,
            loop_type=loop_type,
            message=detail or LOOP_MESSAGES[loop_type],
            marker=marker_for_loop(loop_type, metadata),
            threshold=threshold,
            observed=observed,
            tool_name=tool_name,
            args_hash=hash_key(key) if key else "",
            safe_next_action=safe_next_action_for_loop(loop_type),
            metadata=metadata or {},
        )

    @classmethod
    def recover(
        cls,
        loop_type: LoopType,
        *,
        threshold: int | None = None,
        observed: int | None = None,
        tool_name: str = "",
        key: str = "",
        detail: str = "",
        metadata: dict[str, Any] | None = None,
    ) -> GuardDecision:
        return cls(
            action=GuardAction.RECOVER,
            loop_type=loop_type,
            message=detail or LOOP_MESSAGES[loop_type],
            marker=marker_for_loop(loop_type, metadata),
            threshold=threshold,
            observed=observed,
            tool_name=tool_name,
            args_hash=hash_key(key) if key else "",
            safe_next_action=(
                "Check the current directory state or continue with a distinct action."
                if metadata and metadata.get("completion") == "directory"
                else safe_next_action_for_loop(loop_type)
            ),
            metadata=metadata or {},
        )

    def to_payload(self) -> dict[str, Any]:
        return {
            "action": self.action.value,
            "loop_type": self.loop_type.value if self.loop_type else "",
            "marker": self.marker,
            "reason": self.message,
            "threshold": self.threshold,
            "observed": self.observed,
            "tool_name": self.tool_name,
            "args_hash": self.args_hash,
            "safe_next_action": self.safe_next_action,
            "metadata": self.metadata,
        }


def marker_for_loop(loop_type: LoopType, metadata: dict[str, Any] | None = None) -> str:
    if loop_type == LoopType.DUPLICATE_READ_COMMAND:
        return "DUPLICATE_READ_ALREADY_DONE"
    if loop_type == LoopType.DUPLICATE_COMPLETED_COMMAND:
        return "DUPLICATE_COMPLETED_COMMAND"
    if loop_type == LoopType.REPEATED_INTERFACE_MARKER and metadata:
        marker = metadata.get("marker")
        return str(marker) if marker else "LOCAL_MODEL_LOOP_DETECTED"
    return "LOCAL_MODEL_LOOP_DETECTED"


def safe_next_action_for_loop(loop_type: LoopType) -> str:
    if loop_type == LoopType.DUPLICATE_READ_COMMAND:
        return "Use the prior successful read output; answer or run a different bounded command."
    if loop_type == LoopType.DUPLICATE_COMPLETED_COMMAND:
        return "Finalize from the terminal receipt; do not rerun the completed command."
    if loop_type == LoopType.REPEATED_INTERFACE_MARKER:
        return "Stop this command shape and retry only once with a smaller bounded command."
    if loop_type == LoopType.DUPLICATE_MUTATING_COMMAND:
        return "Do not rerun the mutating command; inspect the artifact or receipt instead."
    return "Stop the loop and summarize current state before any further tool call."


class RuntimeGuard:
    def __init__(self, config: GuardConfig | None = None):
        self.config = config or GuardConfig.from_env()

    def evaluate_history(self, raw_items: list[Any]) -> GuardDecision:
        if not self.config.enabled:
            return GuardDecision.allow()
        records = tool_call_records_after_latest_user(raw_items, attribute_notices=self.config.track_repeated_reads)
        marker_decision = self._check_repeated_interface_markers(raw_items)
        if marker_decision.action != GuardAction.ALLOW:
            return marker_decision
        if not records:
            return GuardDecision.allow()

        decision = self._check_call_budgets(records)
        if decision.action != GuardAction.ALLOW:
            return decision
        decision = self._check_consecutive_identical(records)
        if decision.action != GuardAction.ALLOW:
            return decision
        decision = self._check_shell_stagnation(records)
        if decision.action != GuardAction.ALLOW:
            return decision
        decision = self._check_global_duplicate(records)
        if decision.action != GuardAction.ALLOW:
            return decision
        decision = self._check_alternating_pattern(records)
        if decision.action != GuardAction.ALLOW:
            return decision
        decision = self._check_read_loop(records)
        if decision.action != GuardAction.ALLOW:
            return decision
        return self._check_action_stagnation(records)

    def evaluate_proposed_call(self, raw_items: list[Any], proposed_call: dict[str, Any]) -> GuardDecision:
        if not self.config.enabled:
            return GuardDecision.allow()
        proposed = tool_record_from_item(proposed_call)
        if proposed is None:
            return GuardDecision.allow()
        # A recovery replaces a proposed call and consumes a real tool slot.
        # Check both caps before any branch can return an early recovery.
        prior = tool_call_records_after_latest_user(raw_items)
        budget_decision = self._check_call_budgets([*prior, proposed])
        if budget_decision.action != GuardAction.ALLOW:
            return budget_decision
        if (
            self.config.stop_after_duplicate_read_recovery
            and duplicate_read_recovery_seen_after_latest_user(raw_items)
        ):
            return GuardDecision.stop(
                LoopType.STALE_RECOVERY_LOOP,
                observed=1,
                tool_name=proposed.name,
                key=proposed.key,
            )
        prior_keys = {record.key for record in prior}
        if proposed.name == "apply_patch" and proposed.key in prior_keys:
            return GuardDecision.stop(
                LoopType.DUPLICATE_MUTATING_COMMAND,
                observed=2,
                tool_name=proposed.name,
                key=proposed.key,
            )
        inspection = ""
        if proposed.key in prior_keys and proposed.name == "exec_command":
            if self.config.profile == "balanced":
                inspection = completed_inspection(raw_items, proposed, check_reads=self.config.track_repeated_reads)
            if inspection == "unconfirmed":
                return GuardDecision.stop(
                    LoopType.DUPLICATE_MUTATING_COMMAND, observed=2, tool_name=proposed.name, key=proposed.key,
                    detail="duplicate inline command suppressed because the prior result is ambiguous",
                )
            if inspection != "edited" and exec_command_looks_read_only(proposed.normalized_arguments):
                return GuardDecision.recover(
                    LoopType.DUPLICATE_READ_COMMAND,
                    observed=2,
                    tool_name=proposed.name,
                    key=proposed.key,
                    metadata={"completion": "read"} if self.config.track_repeated_reads else {},
                )
            if not inspection and exec_command_looks_mutating(proposed.normalized_arguments):
                if completed_no_next_output_seen_after_latest_user(raw_items, proposed.key):
                    return GuardDecision.recover(
                        LoopType.DUPLICATE_COMPLETED_COMMAND,
                        observed=2,
                        tool_name=proposed.name,
                        key=proposed.key,
                        metadata={"completion": "terminal_no_next_item"},
                    )
                if self.config.track_repeated_reads:
                    inspection = completed_check_notice(raw_items, proposed)
                if not inspection:
                    return GuardDecision.stop(
                        LoopType.DUPLICATE_MUTATING_COMMAND,
                        observed=2,
                        tool_name=proposed.name,
                        key=proposed.key,
                    )
        decision = self.evaluate_history([*raw_items, proposed_call])
        # Preserve hard limits. An intervening edit invalidates the old
        # result of a check, but not the identity of any write or patch.
        if decision.action == GuardAction.ALLOW:
            if self.config.track_repeated_reads and proposed.name == "exec_command" and len(prior) >= 3:
                if repeated := numbered_probe_loop(raw_items, proposed):
                    return repeated
            if inspection == "directory":
                return GuardDecision.recover(
                    LoopType.DUPLICATE_COMPLETED_COMMAND, observed=2, tool_name=proposed.name, key=proposed.key,
                    detail="duplicate directory setup skipped after a successful listing",
                    metadata={"completion": "directory"},
                )
            if inspection == "stale":
                return GuardDecision.stop(LoopType.STALE_RECOVERY_LOOP, observed=1)
            if inspection in ("check", "intervening") or (
                inspection == "git" and not duplicate_read_recovery_seen_after_latest_user(raw_items)
            ):
                return GuardDecision.recover(
                    LoopType.DUPLICATE_READ_COMMAND, observed=2, tool_name=proposed.name, key=proposed.key,
                    metadata={"completion": inspection} if inspection != "git" and self.config.track_repeated_reads else {},
                )
        return decision

    def evaluate_proposed_budget(
        self, raw_items: list[Any], proposed_call: dict[str, Any]
    ) -> GuardDecision:
        if not self.config.enabled:
            return GuardDecision.allow()
        proposed = tool_record_from_item(proposed_call)
        if proposed is None:
            return GuardDecision.allow()
        return self._check_call_budgets([*tool_call_records_after_latest_user(raw_items), proposed])

    def _check_call_budgets(self, records: list[ToolRecord]) -> GuardDecision:
        run = self._check_run_tool_budget(records)
        return self._check_turn_cap(records) if run.action == GuardAction.ALLOW else run

    def _check_run_tool_budget(self, records: list[ToolRecord]) -> GuardDecision:
        threshold = self.config.run_max_tool_calls
        if threshold >= 0 and len(records) > threshold:
            return GuardDecision.stop(
                LoopType.TURN_TOOL_CALL_CAP,
                threshold=threshold,
                observed=len(records),
                tool_name=records[-1].name,
                key=records[-1].key,
                detail="run tool-call budget exceeded",
                metadata={"budget": "run_max_tool_calls"},
            )
        return GuardDecision.allow()

    def _check_turn_cap(self, records: list[ToolRecord]) -> GuardDecision:
        threshold = self.config.turn_tool_call_cap
        if threshold > 0 and len(records) > threshold:
            return GuardDecision.stop(
                LoopType.TURN_TOOL_CALL_CAP,
                threshold=threshold,
                observed=len(records),
                tool_name=records[-1].name,
                key=records[-1].key,
            )
        return GuardDecision.allow()

    def _check_consecutive_identical(self, records: list[ToolRecord]) -> GuardDecision:
        threshold = self.config.consecutive_identical_tool_call_threshold
        if threshold <= 0:
            return GuardDecision.allow()
        streak = 0
        last_key = ""
        for record in records:
            if record.key == last_key:
                streak += 1
            else:
                last_key = record.key
                streak = 1
            if streak >= threshold:
                return GuardDecision.stop(
                    LoopType.CONSECUTIVE_IDENTICAL_TOOL_CALLS,
                    threshold=threshold,
                    observed=streak,
                    tool_name=record.name,
                    key=record.key,
                )
        return GuardDecision.allow()

    def _check_shell_stagnation(self, records: list[ToolRecord]) -> GuardDecision:
        threshold = self.config.shell_command_stagnation_threshold
        if threshold <= 0:
            return GuardDecision.allow()
        streak = 0
        last_shell_key = ""
        for record in records:
            key = exec_command_git_overview_inspection_key(record.normalized_arguments)
            if not key:
                streak = 0
                last_shell_key = ""
                continue
            if key == last_shell_key:
                streak += 1
            else:
                last_shell_key = key
                streak = 1
            if streak >= threshold:
                return GuardDecision.stop(
                    LoopType.SHELL_COMMAND_STAGNATION,
                    threshold=threshold,
                    observed=streak,
                    tool_name=record.name,
                    key=record.key,
                )
        return GuardDecision.allow()

    def _check_global_duplicate(self, records: list[ToolRecord]) -> GuardDecision:
        threshold = self.config.global_duplicate_tool_call_threshold
        if threshold <= 0:
            return GuardDecision.allow()
        counts: dict[str, int] = {}
        by_key: dict[str, ToolRecord] = {}
        for record in records:
            counts[record.key] = counts.get(record.key, 0) + 1
            by_key[record.key] = record
            if counts[record.key] >= threshold:
                return GuardDecision.stop(
                    LoopType.GLOBAL_TOOL_CALL_DUPLICATE,
                    threshold=threshold,
                    observed=counts[record.key],
                    tool_name=record.name,
                    key=record.key,
                )
        return GuardDecision.allow()

    def _check_alternating_pattern(self, records: list[ToolRecord]) -> GuardDecision:
        cycles = self.config.alternating_tool_call_pattern_cycles
        window_size = 2 * cycles
        if cycles <= 0 or len(records) < window_size:
            return GuardDecision.allow()
        keys = [record.key for record in records]
        for start in range(0, len(keys) - window_size + 1):
            window = keys[start : start + window_size]
            first, second = window[0], window[1]
            if first == second:
                continue
            if all(key == (first if index % 2 == 0 else second) for index, key in enumerate(window)):
                record = records[start + window_size - 1]
                return GuardDecision.stop(
                    LoopType.ALTERNATING_TOOL_CALL_PATTERN,
                    threshold=cycles,
                    observed=cycles,
                    tool_name=record.name,
                    key=record.key,
                )
        return GuardDecision.allow()

    def _is_read(self, record: ToolRecord) -> bool:
        return record_is_read_like(record) or (
            self.config.track_repeated_reads
            and bool(self.config.read_only_mcp_alias)
            and record.name == self.config.read_only_mcp_alias
        )

    def _check_read_loop(self, records: list[ToolRecord]) -> GuardDecision:
        threshold = self.config.read_loop_threshold
        window_size = self.config.read_loop_window
        if threshold <= 0 or window_size <= 0:
            return GuardDecision.allow()
        # Exploration before the first action is exempt. Do not put those
        # reads in the active window and charge them to the first edit.
        recent: deque[str | None] = deque(maxlen=min(window_size, len(records)))
        for record in records:
            is_read = self._is_read(record)
            if not recent and is_read:
                continue
            recent.append(record.key if is_read else None)
            if not is_read or len(recent) < threshold:
                continue
            reads = [key for key in recent if key is not None]
            # A branch checkout can precede legitimate exploration. On the
            # native balanced path, count revisits inside the rolling window.
            read_count = len(reads) - len(set(reads)) if self.config.track_repeated_reads else len(reads)
            if read_count >= threshold:
                return GuardDecision.stop(
                    LoopType.READ_FILE_LOOP,
                    threshold=threshold,
                    observed=read_count,
                    tool_name=record.name,
                    key=record.key,
                )
        return GuardDecision.allow()

    def _check_action_stagnation(self, records: list[ToolRecord]) -> GuardDecision:
        threshold = self.config.action_stagnation_threshold
        if threshold <= 0:
            return GuardDecision.allow()
        streak = 0
        last_action = ""
        for record in records:
            action = action_stagnation_key(record)
            if self.config.track_repeated_reads and record.name != "exec_command" and self._is_read(record):
                action = ""
            if not action:
                streak = 0
                last_action = ""
                continue
            if action == last_action:
                streak += 1
            else:
                last_action = action
                streak = 1
            if streak >= threshold:
                return GuardDecision.stop(
                    LoopType.ACTION_STAGNATION,
                    threshold=threshold,
                    observed=streak,
                    tool_name=record.name,
                    key=record.key,
                )
        return GuardDecision.allow()

    def _check_repeated_interface_markers(self, raw_items: list[Any]) -> GuardDecision:
        threshold = self.config.repeated_interface_marker_threshold
        if threshold <= 0:
            return GuardDecision.allow()
        counts = interface_marker_counts_after_latest_user(raw_items)
        for marker, count in counts.items():
            if count >= threshold:
                return GuardDecision.stop(
                    LoopType.REPEATED_INTERFACE_MARKER,
                    threshold=threshold,
                    observed=count,
                    metadata={"marker": marker},
                )
        return GuardDecision.allow()


def parse_int(raw: str | None, default: int) -> int:
    if raw is None or str(raw).strip() == "":
        return default
    try:
        return int(str(raw).strip())
    except ValueError:
        return default


def parse_bool(raw: str | None, *, default: bool) -> bool:
    if raw is None:
        return default
    normalized = str(raw).strip().lower()
    if not normalized:
        return default
    if normalized in {"0", "false", "no", "off"}:
        return False
    if normalized in {"1", "true", "yes", "on"}:
        return True
    return default


def parse_budget_int(raw: str | None, *, default: int, allow_zero: bool) -> int:
    if raw is None or str(raw).strip() == "":
        return default
    value = int(str(raw).strip())
    if value == -1:
        return value
    if value == 0 and allow_zero:
        return value
    if value <= 0:
        raise ValueError(f"invalid budget value {raw!r}")
    return value


def hash_key(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8", errors="replace")).hexdigest()


def check_notice_id(args_hash: str) -> str:
    """Identify a skipped check on the round trip without echoing the command."""
    return f"call_check_{args_hash[:24]}"


def check_notice_origin(call_id: Any) -> str:
    if not isinstance(call_id, str):
        return ""
    match = re.fullmatch(r"(call_check_[0-9a-f]{24})(?:_[0-9]+)?", call_id)
    return match[1] if match else ""


def normalize_role(role: str) -> str:
    lowered = role.strip().lower()
    if lowered in {"assistant", "model"}:
        return "assistant"
    if lowered in {"tool", "function"}:
        return "tool"
    return "user" if lowered == "user" else lowered


def extract_text(content: Any) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for item in content:
            if isinstance(item, dict):
                text = item.get("text")
                if isinstance(text, str):
                    parts.append(text)
            elif isinstance(item, str):
                parts.append(item)
        return "\n".join(parts)
    if isinstance(content, dict):
        text = content.get("text")
        return text if isinstance(text, str) else ""
    return ""


def extract_output_text(item: dict[str, Any]) -> str:
    output = item.get("output")
    return extract_text(output) or extract_text(item.get("content"))


def item_type(item: dict[str, Any]) -> str:
    raw = str(item.get("type", ""))
    if not raw and ("role" in item or "content" in item):
        return "message"
    return raw


def reset_on_user_message(item: dict[str, Any]) -> bool:
    if item_type(item) != "message":
        return False
    return normalize_role(str(item.get("role", "user"))) == "user" and bool(extract_text(item.get("content")).strip())


def normalize_tool_call_name(name: str) -> str:
    name = name.strip()
    if name.startswith("functions."):
        return name.split(".", 1)[1]
    return name


def normalize_tool_arguments_for_loop_key(arguments: Any, *, name: str = "") -> str:
    if isinstance(arguments, str):
        try:
            parsed = json.loads(arguments)
        except json.JSONDecodeError:
            return " ".join(arguments.split())
        arguments = parsed
    normalized_name = normalize_tool_call_name(name)
    if normalized_name == "apply_patch" and isinstance(arguments, dict):
        patch = arguments.get("input")
        if isinstance(patch, str):
            # Normalize only the identity used for comparisons, never the edit.
            arguments = {**arguments, "input": patch.replace("\r\n", "\n").removesuffix("\n")}
    if normalized_name == "exec_command" and isinstance(arguments, dict):
        cmd = arguments.get("cmd")
        if not isinstance(cmd, str) and isinstance(arguments.get("command"), str):
            cmd = arguments.get("command")
        literal = str(cmd or "").strip()
        # Heredoc data can contain indentation or literal whitespace even
        # when the command starts with setup steps or invokes an interpreter.
        preserve = "\n" in literal and "<<" in literal
        semantic: dict[str, str] = {"cmd": literal if preserve else " ".join(literal.split())}
        workdir = arguments.get("workdir")
        if isinstance(workdir, str) and workdir:
            semantic["workdir"] = workdir
        return json.dumps(semantic, sort_keys=True, ensure_ascii=True)
    if isinstance(arguments, dict):
        return json.dumps(arguments, sort_keys=True, ensure_ascii=True)
    return json.dumps(arguments, sort_keys=True, ensure_ascii=True)


def tool_call_key(name: str, arguments: Any) -> str:
    normalized_name = normalize_tool_call_name(name)
    normalized_args = normalize_tool_arguments_for_loop_key(arguments, name=normalized_name)
    return f"{normalized_name}:{normalized_args}"


def tool_record_from_item(item: dict[str, Any]) -> ToolRecord | None:
    kind = item_type(item)
    if kind not in {"function_call", "custom_tool_call"}:
        return None
    name = normalize_tool_call_name(str(item.get("name") or ""))
    function = item.get("function")
    if kind == "custom_tool_call":
        if name != "apply_patch" or not isinstance(item.get("input"), str):
            return None
        arguments = {"input": item["input"]}
    elif not name and isinstance(function, dict):
        name = normalize_tool_call_name(str(function.get("name") or ""))
        arguments = function.get("arguments")
    else:
        arguments = item.get("arguments")
    normalized = normalize_tool_arguments_for_loop_key(arguments, name=name)
    return ToolRecord(name=name, arguments=arguments, normalized_arguments=normalized, key=f"{name}:{normalized}")


def tool_call_records_after_latest_user(raw_items: list[Any], *, attribute_notices: bool = False) -> list[ToolRecord]:
    records: list[ToolRecord] = []
    originals: dict[str, ToolRecord] = {}
    for item in raw_items:
        if not isinstance(item, dict):
            continue
        if reset_on_user_message(item):
            records = []
            originals.clear()
            continue
        record = tool_record_from_item(item)
        if record is None:
            continue
        if attribute_notices and record.name == "exec_command":
            # For loop counting only, charge each fixed notice to the
            # attempted command. Count every slot and never use this
            # projection for execution, permissions or receipt matching.
            if original_command(record) in READ_NOTICES:
                origin = check_notice_origin(item.get("call_id"))
                record = originals.get(origin, record)
            else:
                originals[check_notice_id(hash_key(record.key))] = record
        records.append(record)
    return records


def unique_result_indices(raw_items: list[Any]) -> set[int]:
    """Match one call to one later result of the right type in this user turn."""
    occurrences: dict[str, list[int]] = {}
    for i, item in enumerate(raw_items):
        if not isinstance(item, dict):
            continue
        if reset_on_user_message(item):
            occurrences.clear()
            continue
        key = item.get("call_id")
        if isinstance(key, str) and key.strip():
            occurrences.setdefault(key, []).append(i)
    good: set[int] = set()
    for indices in occurrences.values():
        if len(indices) == 2:
            first, last = indices
            kind = item_type(raw_items[first])
            if kind in ("function_call", "custom_tool_call") and item_type(raw_items[last]) == kind + "_output":
                good.add(last)
    return good


def calls_with_receipts(
    raw_items: list[Any], *, require_output: bool = True
) -> list[tuple[int, ToolRecord, int | None]]:
    """Attach the index of a unique successful shell receipt to its call."""
    calls: list[tuple[int, str, ToolRecord]] = []
    paired = unique_result_indices(raw_items)
    completed: dict[str, int] = {}
    for i, item in enumerate(raw_items):
        if not isinstance(item, dict):
            continue
        if reset_on_user_message(item):
            calls.clear()
            completed.clear()
            continue
        key = item.get("call_id")
        key = key if isinstance(key, str) and key.strip() else ""
        record = tool_record_from_item(item)
        if record:
            calls.append((i, key, record))
        elif i in paired and item_type(item) == "function_call_output":
            header, sep, output = extract_output_text(item).partition("Output:")
            if sep and (output.strip() or not require_output) and re.search(r"(?m)^Process exited with code 0$", header):
                completed[key] = i

    return [(i, record, completed.get(key)) for i, key, record in calls]


def confirmed_patch_repeat(raw_items: list[Any], patch: str) -> bool:
    """Allow one notice for an exact repeat of the latest confirmed custom edit."""
    calls = calls_with_receipts(raw_items, require_output=False)
    if any(r.name == "exec_command" and original_command(r) == RECOVERY_FEEDBACK["no_change"] for _, r, _ in calls):
        return False
    for index, record, done in reversed(calls):
        item = raw_items[index]
        if record.name != "apply_patch":
            if done is None:
                return False
            continue
        if item_type(item) != "custom_tool_call" or item.get("input") != patch:
            return False
        for i in unique_result_indices(raw_items):
            if raw_items[i]["call_id"] == item.get("call_id"):
                return successful_patch_receipt(extract_output_text(raw_items[i]))
        break
    return False


def successful_patch_receipt(output: str) -> bool:
    header, _, body = output.partition("Output:")
    return (
        header.count("Exit code:") == 1 and header.startswith("Exit code: 0\n")
        and body.startswith("\nSuccess. Updated the following files:")
    )


def _last_call_has_settled_predecessors(raw_items: list[Any], start: int) -> bool:
    """Check all calls, including custom tools outside the loop classifier."""
    prior = {raw_items[i]["call_id"] for i in unique_result_indices(raw_items) if i < start}
    for i in range(len(raw_items) - 1, -1, -1):
        item = raw_items[i]
        if not isinstance(item, dict):
            continue
        if reset_on_user_message(item):
            break
        if i == start or item_type(item) not in ("function_call", "custom_tool_call"):
            continue
        key = item.get("call_id")
        if i > start or not isinstance(key, str) or key not in prior:
            return False
    return True


def bounded_feedback(
    raw_items: list[Any], requested: str, *, clipped_edit: bool = False, clipped_command: bool = False,
) -> str:
    """Return a fixed correction, at most twice per turn, without dispatching the rejected call."""
    if requested not in BOUNDED_NOTICES:
        return ""
    calls = calls_with_receipts(raw_items)
    notices = [call for call in calls if call[1].name == "exec_command" and original_command(call[1]).strip() in BOUNDED_NOTICES]
    if not notices:
        return requested
    if len(notices) != 1:
        return ""
    start, first, acknowledged = notices[0]
    if acknowledged is None:
        return ""
    header, _, text = extract_output_text(raw_items[acknowledged]).partition("Output:")
    if header.count("Process exited with code") != 1:
        return ""
    # A shorter command can meet a different restriction. Explain it once
    # after a confirmed notice. Neither rejected command is ever dispatched.
    previous = original_command(first)
    confirmed = text.removesuffix("\n")
    command_notice = previous == BOUNDED_COMMAND_FEEDBACK and confirmed == "\n" + BOUNDED_COMMAND_MESSAGE
    text_notice = previous == BOUNDED_TEXT_FEEDBACK and confirmed == "\n" + BOUNDED_TEXT_MESSAGE
    data_correction = command_notice and requested == BOUNDED_TEXT_FEEDBACK
    # Both notices explicitly suggest switching to a patch. A format
    # error on that attempt warrants one correction, not an inferred edit.
    # Distinguish it from a patch cut off by the model's output limit.
    if clipped_edit:
        retry_patch = (
            previous in (BOUNDED_COMMAND_FEEDBACK, BOUNDED_TEXT_FEEDBACK)
            and text.strip().startswith("Command skipped by the local bridge.")
        )
    else:
        retry_patch = command_notice or text_notice
    if data_correction or (retry_patch and requested == BOUNDED_PATCH_FEEDBACK):
        if _last_call_has_settled_predecessors(raw_items, start):
            if data_correction:
                return BOUNDED_TEXT_FEEDBACK
            return CLIPPED_EDIT_FEEDBACK if clipped_edit else BOUNDED_PATCH_FEEDBACK
    # A corrected edit can be followed by a restricted verification command.
    # Only the client's matching patch result establishes that progress.
    if (
        previous == BOUNDED_PATCH_FEEDBACK and requested == BOUNDED_TEXT_FEEDBACK
        and confirmed == "\n" + BOUNDED_PATCH_MESSAGE
    ):
        index, record, _ = calls[-1]
        if (
            index > acknowledged and record.name == "apply_patch"
            and item_type(raw_items[index]) == "custom_tool_call"
            and _last_call_has_settled_predecessors(raw_items, index)
        ):
            key = raw_items[index].get("call_id")
            if any(
                raw_items[i]["call_id"] == key and successful_patch_receipt(extract_output_text(raw_items[i]))
                for i in unique_result_indices(raw_items)
            ):
                return BOUNDED_TEXT_FEEDBACK
    if (
        clipped_command and requested == previous == BOUNDED_COMMAND_FEEDBACK
        and text.strip().startswith("Command skipped by the local bridge.")
    ):
        # A newly applied edit is progress even when the intervening
        # inspections were compound shell commands. Match the client's
        # receipt, not a success string printed by a shell.
        edits = {
            raw_items[i].get("call_id") for i, record, _ in calls
            if i > acknowledged and record.name == "apply_patch" and item_type(raw_items[i]) == "custom_tool_call"
            and isinstance(raw_items[i].get("call_id"), str)
        }
        if any(
            raw_items[i]["call_id"] in edits and successful_patch_receipt(extract_output_text(raw_items[i]))
            for i in unique_result_indices(raw_items)
        ):
            return CLIPPED_CHECK_FEEDBACK
    seen: set[str] = set()
    for i, record, receipt in calls:
        if i > acknowledged and record.key not in seen and record.name == "exec_command" and receipt is not None:
            if record_is_read_like(record) or printed_python_check(original_command(record)):
                return requested
        seen.add(record.key)
    return ""


def parsed_exec_args(normalized_arguments: str) -> dict[str, Any]:
    try:
        parsed = json.loads(normalized_arguments)
    except json.JSONDecodeError:
        return {}
    return parsed if isinstance(parsed, dict) else {}


def exec_command_from_normalized(normalized_arguments: str) -> str:
    parsed = parsed_exec_args(normalized_arguments)
    return str(parsed.get("cmd") or parsed.get("command") or "").strip()


_GIT_INSPECTION = r"git (?:status(?: --short)?(?: --branch)?|diff --stat)"
_DIRECTORY_LISTING = re.compile(
    r"mkdir -p (?P<path>/?[A-Za-z0-9_.][A-Za-z0-9_.-]*(?:/[A-Za-z0-9_.-]+)*) && ls(?: -la| -al)? (?P=path)"
)
_CD_GIT_INSPECTION = re.compile(
    r"cd /?[A-Za-z0-9_.][A-Za-z0-9_.-]*(?:/[A-Za-z0-9_.-]+)* && "
    rf"{_GIT_INSPECTION}(?: && {_GIT_INSPECTION})?(?: \| head -220)?"
)
_SINGLE_READ = re.compile(
    rf"(?:{_GIT_INSPECTION}|(?:cat|wc -l|head(?: -\d+)?|tail(?: -\d+)?|sed -n '\d+(?:,\d+)?p') "
    r"/?[A-Za-z0-9_.][A-Za-z0-9_.-]*(?:/[A-Za-z0-9_.-]+)*)"
)


def quoted_python_input(cmd: str, *, allow_prefixes: bool = False) -> tuple[str, str] | None:
    """Separate literal Python stdin from any subsequent shell commands."""
    header, _, rest = cmd.partition("\n")
    if allow_prefixes:
        # Identify the literal input only. Keep the full command for
        # execution, size limits, loop keys and working directory identity.
        header = re.sub(r"^cd /?[A-Za-z0-9_.][A-Za-z0-9_.-]*(?:/[A-Za-z0-9_.-]+)* && ", "", header, count=1)
        header = header.removeprefix("/usr/bin/")
    # Python reads stdin both with and without a lone dash. The shell
    # does not require a space before an input redirection.
    match = re.fullmatch(r"""python3?(?:[ \t]+-)?[ \t]*<<[ \t]*(['"])([A-Za-z_]\w*)\1[ \t]*""", header)
    if not match or "\x00" in rest or "\r" in rest:
        return None
    lines = rest.split("\n")
    if match[2] not in lines:
        return None
    end = lines.index(match[2])
    return "\n".join(lines[:end]), "\n".join(lines[end + 1 :])


def _literal_reads_only(tree: ast.Module, body: str) -> bool:
    """Every open reference must be a direct open(literal).read() expression."""
    reads = 0
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call) or node.args or node.keywords:
            continue
        if not isinstance(node.func, ast.Attribute) or node.func.attr != "read":
            continue
        call = node.func.value
        if not isinstance(call, ast.Call) or not isinstance(call.func, ast.Name) or call.func.id != "open":
            continue
        if len(call.args) != 1 or call.keywords or not isinstance(call.args[0], ast.Constant):
            return False
        if not isinstance(call.args[0].value, str) or not call.args[0].value:
            return False
        reads += 1
    return reads > 0 and reads == len(re.findall(r"\bopen\b", body))


def printed_python_check(
    cmd: str, *, literal_only: bool = False, allow_prefixes: bool = False, for_notice: bool = False,
) -> bool:
    program = quoted_python_input(cmd, allow_prefixes=allow_prefixes)
    if not program or program[1] or "print" not in program[0]:
        return False
    # Bound parsing of historical tool input. Preserve the old size heuristic
    # for larger custom budgets without extending it to new command forms.
    if len(cmd) > 16_384:
        return bool(
            not literal_only
            and re.match(r"python3?[ \t]+-[ \t]+<<", cmd)
            and "print(" in program[0]
            and _no_obvious_write(cmd, program[0])
        )
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", SyntaxWarning)
            tree = ast.parse(program[0])
    except (SyntaxError, ValueError, OverflowError, RecursionError):
        return False

    def is_print(node: ast.AST) -> bool:
        return isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "print"

    if not any(is_print(node) for node in ast.walk(tree)):
        return False
    # A filename or the words "input file" can be literal sample output.
    # This narrow case permits no imports, assignments, redirection, other
    # functions, attributes, interpolations or print keyword arguments.
    if all(
        isinstance(node, (ast.Module, ast.Expr, ast.Load, ast.Constant, ast.Compare, ast.cmpop))
        or (isinstance(node, ast.Name) and node.id == "print")
        or is_print(node)
        for node in ast.walk(tree)
    ):
        return True
    if literal_only:
        return False
    return _no_obvious_write(cmd, program[0], notice_tree=tree if for_notice else None)


def _only_compile_modes(tree: ast.Module, body: str) -> bool:
    """Count exact mode literals. A call to exec or eval must still stop."""
    modes = 0
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call) or not isinstance(node.func, ast.Name) or node.func.id != "compile":
            continue
        if len(node.args) != 3 or node.keywords or not isinstance(node.args[2], ast.Constant):
            continue
        if ast.get_source_segment(body, node.args[2]) in ("'exec'", '"exec"', "'eval'", '"eval"'):
            modes += 1
    return modes > 0 and modes == len(re.findall(r"\b(?:exec|eval)\b", body))


def _no_obvious_write(cmd: str, body: str, *, notice_tree: ast.Module | None = None) -> bool:
    # > in the body is data for Python, not shell redirection. Keep the
    # other write checks. This heuristic never grants tool permissions.
    if exec_command_looks_mutating(json.dumps({"cmd": cmd.replace(">", " ")})):
        return False
    # Only a fixed notice can replace a duplicate file analysis. Never
    # extend its command budget or allow it to run again after an edit.
    if re.search(r"\bopen\b", body) and (notice_tree is None or not _literal_reads_only(notice_tree, body)):
        return False
    if re.search(r"\b(?:exec|eval)\b", body) and (notice_tree is None or not _only_compile_modes(notice_tree, body)):
        return False
    return not re.search(
        r"\b(?:input|file|os|sys|subprocess|shutil|pathlib|requests|socket|tempfile|sqlite3)\b"
        r"|\b(?:write\w*|touch|unlink|rename|replace|mkdir|rmdir|remove|dump|save|store)\s*\(",
        body,
    )


def original_command(record: ToolRecord) -> str:
    """Read the original shell input. Loop keys can collapse newlines."""
    args = record.arguments
    if isinstance(args, str):
        args = parsed_exec_args(args)
    cmd = args.get("cmd") if isinstance(args, dict) else None
    return cmd if isinstance(cmd, str) else ""


_NUMBERED_PROBE = re.compile(
    r"cat > (?P<path>/tmp/(?:check|probe)(?P<number>[1-9][0-9]{0,7})\.py) "
    r"""(?P<input><<(?P<quote>['"])[A-Za-z_]\w*(?P=quote))"""
)


_DIAGNOSTIC_SCRIPT = re.compile(
    r"cat > (?P<path>/tmp/(?:[A-Za-z0-9_-]+/){0,4}[A-Za-z_][A-Za-z_-]*(?P<number>[1-9][0-9]{0,7})"
    r"(?P<suffix>\.[A-Za-z][A-Za-z0-9]{0,9})) <<[ \t]*(?P<q>['\"])(?P<tag>[A-Za-z_]\w*)(?P=q)"
)


@dataclass(frozen=True)
class _Probe:
    number: int
    shape: dict[str, Any]
    diagnostic_path: str = ""
    printed_status: bool = False


def _diagnostic_probe(header: str, rest: str, args: dict[str, Any]) -> _Probe | None:
    """Keep the program literal. Compare only the numbered source and matching executable paths."""
    m = _DIAGNOSTIC_SCRIPT.fullmatch(header)
    if not m or "\r" in rest or "\x00" in rest:
        return None
    program, end, run = rest.partition(f"\n{m['tag']}\n")
    if not end or not program.strip() or "/tmp/" in program or "__file__" in program:
        return None
    if "<<" in run:
        driver = quoted_python_input(run)
        if not driver or driver[1]:
            return None
    if re.search(r"(?m)(?:^|[;&|])\s*(?:touch|rm|mv|cp|git|mkdir|tee)\b|\b(?:open|write\w*|unlink)\s*\(", rest):
        return None
    path = m["path"]
    stem = path.removesuffix(m["suffix"])
    normalized = re.sub(rf"""(?<![\w./-]){re.escape(path)}(?![\w./-])""", "<source>", run)
    if normalized == run or "<source>" in run or "<binary>" in run:
        return None
    # A companion executable can vary only as the output and the command
    # immediately following a successful compilation. Other arguments matter.
    if "<<" not in run:
        normalized = re.sub(
            rf"([ \t]-o +){re.escape(stem)}(?=[ \t])", r"\1<binary>", normalized,
        )
        if "<binary>" in normalized:
            normalized = re.sub(rf"(&& +){re.escape(stem)}(?=;|\n|$)", r"\1<binary>", normalized)
        # Only a simple invocation of the scratch file, an optional compiled
        # executable and an exit report. Leave all other shell work alone.
        step = (
            r"(?:/usr/bin/)?[\w.-]+(?: +-[\w.-]+)*(?: +-o +<binary>)? +<source>"
            r"(?: +&& +<binary>)?(?:; +echo +[a-zA-Z_]*exit[: ]+\$\?)?"
        )
        if not all(re.fullmatch(step, line) for line in normalized.splitlines()):
            return None
    if "/tmp/" in normalized:
        return None
    shape = header[:m.start("number")] + "#" + header[m.end("number"):] + "\n" + program + end + normalized
    direct = re.fullmatch(r"(?:/usr/bin/)?python3 +<source>; +echo +exit:\$\?", normalized)
    printed = bool(direct) and printed_python_check("python3 - " + header[header.index("<<"):] + "\n" + program + end)
    return _Probe(int(m["number"]), {**args, "cmd": shape}, path, printed)


def _diagnostic_output(body: str, probe: _Probe) -> str | None:
    """Compare verified print results or recurring errors. A failure never credits an edit."""
    if len(body) > 16_384:
        return None
    if probe.printed_status and body.rstrip().endswith("\nexit:0"):
        text = body.rstrip().removesuffix("\nexit:0")
        conflict = r"(?im)^[a-z_]*exit[: ]|traceback \(most recent call|\b\w+error:|keyboardinterrupt"
        if not text.strip() or re.search(conflict, text):
            return None
        return body
    if len(re.findall(r"(?im)^[a-z_]*exit[: ]+-?[1-9]\d*$", body)) != 1:
        return None
    terminal = (
        r"(?m)^(?:\w+(?:Error|Exception)(?:: .*)?|KeyboardInterrupt)"
        r"(?:\n[a-zA-Z_]*exit[: ]+-?[1-9]\d*)?\s*\Z"
    )
    if not re.search(terminal, body):
        return None
    path = probe.diagnostic_path
    frame = rf'(?m)^  File "{re.escape(path)}", line [0-9]+(?:, in .*)?$'
    normalized, count = re.subn(frame, lambda m: m[0].replace(path, "<probe>", 1), body)
    return normalized if count and path not in normalized else None


def _numbered_probe(record: ToolRecord) -> _Probe | None:
    """Compare scratch checks only. The command's actual mutation key never changes."""
    if record.name != "exec_command":
        return None
    cmd = original_command(record)
    if len(cmd) > 16_384 or not cmd.startswith("cat > /tmp/"):
        return None
    header, _, rest = cmd.partition("\n")
    args = parsed_exec_args(record.arguments) if isinstance(record.arguments, str) else record.arguments
    match = _NUMBERED_PROBE.fullmatch(header)
    if not match:
        return _diagnostic_probe(header, rest, args)
    program, _, invocation = rest.rpartition("\n")
    path = match["path"]
    if invocation not in (f"python3 {path}", f"/usr/bin/python3 {path}"):
        return _diagnostic_probe(header, rest, args)
    if "__file__" in program or "/tmp/" in program or not printed_python_check(f"python3 - {match['input']}\n{program}"):
        return None
    stem = path.removesuffix(match["number"] + ".py")
    return _Probe(int(match["number"]), {**args, "cmd": cmd.replace(path, stem)})


def numbered_probe_loop(raw_items: list[Any], proposed: ToolRecord) -> GuardDecision | None:
    """Require consecutive matching results from successfully completed shell commands."""
    probe = _numbered_probe(proposed)
    if not probe:
        return None
    needed, feedback = (6, "diagnostic") if probe.diagnostic_path else (3, "scratch")
    calls = calls_with_receipts(raw_items)
    before = len(raw_items)
    notice = ""
    if calls and original_command(calls[-1][1]) == RECOVERY_FEEDBACK[feedback]:
        before, _, acknowledged = calls.pop()
        notice = "stale" if acknowledged is not None else "pending"
    if len(calls) < needed:
        return None
    result = None
    expected = probe.number - 1
    for index, record, receipt in reversed(calls[-needed:]):
        if receipt is None or receipt >= before:
            return None
        other = _numbered_probe(record)
        if not other or other.shape != probe.shape:
            return None
        # The model can retry the skipped number or advance one after the notice.
        if notice and result is None and other.number == probe.number - 2:
            expected -= 1
        if other.number != expected:
            return None
        expected -= 1
        header, _, body = extract_output_text(raw_items[receipt]).partition("Output:")
        if header.count("Process exited with code") != 1 or re.search(
            r"(?im)^(?:cat|bash|sh|python3|error|warning):|permission denied|no such file|tokens truncated", body
        ):
            return None
        if other.diagnostic_path:
            body = _diagnostic_output(body, other)
            if body is None:
                return None
        elif re.search(r"(?i)traceback \(most recent call", body):
            return None
        if result is not None and body != result:
            return None
        result = body
        before = index
    if notice == "pending":
        return GuardDecision.stop(
            LoopType.DUPLICATE_MUTATING_COMMAND, observed=needed + 1, tool_name=proposed.name, key=proposed.key,
            detail="numbered check suppressed while its correction notice is unconfirmed",
        )
    if notice == "stale":
        return GuardDecision.stop(LoopType.STALE_RECOVERY_LOOP, observed=1)
    return GuardDecision.recover(
        LoopType.DUPLICATE_COMPLETED_COMMAND, observed=needed + 1, tool_name=proposed.name, key=proposed.key,
        detail=f"numbered temporary check skipped after {needed} matching results",
        metadata={"completion": feedback},
    )


def completed_check_notice(raw_items: list[Any], proposed: ToolRecord) -> str:
    """Only a fixed warning can replace a recognized check with ordered receipts."""
    if not printed_python_check(original_command(proposed), allow_prefixes=True, for_notice=True):
        return ""
    calls = calls_with_receipts(raw_items)
    matches = [i for i, (_, record, _) in enumerate(calls) if record.key == proposed.key]
    if len(matches) != 1:
        return ""
    sequence = calls[matches[0]:]
    start, first, _ = sequence[0]
    # A command dispatched earlier may still have been running when
    # the first check ran. Require a unique result before that check.
    earlier = {raw_items[i]["call_id"] for i in unique_result_indices(raw_items[:start])}
    prefix_ids = (raw_items[i].get("call_id") for i, _, _ in calls[:matches[0]])
    if any(not isinstance(key, str) or key not in earlier for key in prefix_ids):
        return ""

    def args(record: ToolRecord) -> str:
        value = parsed_exec_args(record.arguments) if isinstance(record.arguments, str) else record.arguments
        return json.dumps(value, sort_keys=True)

    if args(first) != args(proposed):
        return ""
    last = -1
    for index, record, receipt in sequence:
        if record.name != "exec_command" or receipt is None or index <= last:
            return ""
        if is_bridge_notice(record.name, record.arguments):
            # Only a confirmed notice for a different read or check can
            # intervene. Legacy notices lack identity and remain ambiguous.
            if original_command(record) not in READ_NOTICES:
                return ""
            tagged = check_notice_origin(raw_items[index]["call_id"])
            if not tagged or tagged == check_notice_id(hash_key(proposed.key)):
                return ""
            if not any(
                i < index and prior.name == "exec_command" and check_notice_id(hash_key(prior.key)) == tagged
                for i, prior, _ in calls
            ):
                return ""
        header, _, body = extract_output_text(raw_items[receipt]).partition("Output:")
        if header.count("Process exited with code") != 1 or re.search(
            r"(?im)^(?:fatal:|error:|warning:|usage:|[^\n]*: command not found$)", body
        ):
            return ""
        last = receipt
    # Each call above has its own matching receipt. Exclude extra results
    # (including unpaired edits) rather than guessing what they belong to.
    results = sum(
        item_type(item) in ("function_call_output", "custom_tool_call_output")
        for item in raw_items[start:] if isinstance(item, dict)
    )
    if results != len(sequence):
        return ""
    return "check" if len(sequence) == 1 else "intervening"


def completed_inspection(raw_items: list[Any], proposed: ToolRecord, *, check_reads: bool = False) -> str:
    """Match one earlier CLI check, scoped to the latest user request."""
    cmd = original_command(proposed)
    if check_reads and _DIRECTORY_LISTING.fullmatch(cmd):
        # Only the fixed notice can run. Even a successful listing does
        # not prove the directory still exists after intervening work.
        # A newly created directory may have an empty listing.
        calls = calls_with_receipts(raw_items, require_output=False)
        if any(original_command(record) == RECOVERY_FEEDBACK["directory"] for _, record, _ in calls):
            return ""
        matches = [(r, receipt) for _, r, receipt in calls if r.key == proposed.key]
        if len(matches) == 1 and matches[0][1] is not None and original_command(matches[0][0]) == cmd:
            return "directory"
        return ""
    git = bool(_CD_GIT_INSPECTION.fullmatch(cmd))
    read = check_reads and _SINGLE_READ.fullmatch(cmd)
    prefixed = False
    if not read and not git and not printed_python_check(cmd):
        prefixed = check_reads and printed_python_check(cmd, allow_prefixes=True)
        if not prefixed:
            return ""
    paired = unique_result_indices(raw_items)
    completed: dict[str, int] = {}
    patches: set[str] = set()
    edit_index = -1
    recovery = False
    for index in range(len(raw_items) - 1, -1, -1):
        item = raw_items[index]
        if not isinstance(item, dict):
            continue
        if reset_on_user_message(item):
            break
        call_id = item.get("call_id")
        kind = item_type(item)
        if kind in {"function_call_output", "custom_tool_call_output"}:
            # Only trust the CLI header, not a status quoted in stdout.
            header, marker, body = extract_output_text(item).partition("Output:")
            if index not in paired or not marker:
                return "" if read or git else "unconfirmed"
            if kind == "custom_tool_call_output":
                if successful_patch_receipt(extract_output_text(item)):
                    patches.add(call_id)
            elif header.count("Process exited with code") > 1:
                return "" if read or git else "unconfirmed"
            elif read and re.search(r"(?m)^Process exited with code \d+$", header):
                # An edit can create a missing file. Only the order of a
                # simple read matters here, not what was in the file.
                completed[call_id] = index
            elif re.search(r"(?m)^Process exited with code 0$", header) and not re.search(
                r"(?im)^(?:fatal:|error:|warning:|usage:|[^\n]*: command not found$)", body
            ):
                completed[call_id] = index
            continue
        prior = tool_record_from_item(item)
        if prior is None:
            continue
        if not isinstance(call_id, str) or not call_id:
            return ""
        if prior.key == proposed.key:
            if call_id not in completed or original_command(prior) != cmd or patches:
                # A receipt without its call here means a patch could still
                # have been in flight when this check was dispatched.
                return ""
            if edit_index != -1:
                if prefixed:
                    # Recognizing a prefix can justify a fixed notice
                    # only. Keep the original policy for re-execution.
                    return ""
                # A parallel batch does not prove that the first check ran
                # before the edit. Require a completed check first.
                return "edited" if completed[call_id] < edit_index else ""
            if git:
                return "git"
            if read:
                return ""
            if recovery and not (check_reads and completed_check_notice(raw_items, proposed)):
                return "stale"
            return "check"
        if git and not check_reads:
            break
        if kind == "custom_tool_call" and prior.name == "apply_patch" and call_id in patches:
            patches.remove(call_id)
            edit_index = index
        elif read and prior.name == "exec_command":
            # A finished test or correction notice cannot make a pre-edit
            # file read current again. Only a confirmed patch allows the
            # simple read to run again, regardless of the test outcome.
            if call_id not in completed:
                return ""
        elif prior.name == "exec_command" and original_command(prior) in READ_NOTICES:
            recovery = True
        elif prior.name == "exec_command" and call_id in completed and printed_python_check(original_command(prior)):
            # An independent completed check can sit on either side of
            # the patch. It neither invalidates nor replaces this result.
            continue
        elif not record_is_read_like(prior):
            break
    return ""


def exec_command_looks_mutating(normalized_arguments: str) -> bool:
    cmd = exec_command_from_normalized(normalized_arguments)
    if not cmd:
        return False
    compact = " ".join(cmd.split()).lower()
    if re.match(r"^cat\s*>>?", compact):
        return True
    readonly_prefixes = (
        "ls",
        "find",
        "rg",
        "grep",
        "sed -n",
        "head",
        "tail",
        "cat",
        "wc ",
        "git status",
        "git diff",
        "git log",
        "pwd",
        "date",
        "python3 -m json.tool",
        "python -m json.tool",
    )
    if compact.startswith(readonly_prefixes):
        return False
    mutating_patterns = (
        r"(^|[;&|]\s*)mkdir\b",
        r"(^|[;&|]\s*)touch\b",
        r"(^|[;&|]\s*)rm\b",
        r"(^|[;&|]\s*)mv\b",
        r"(^|[;&|]\s*)cp\b",
        r"(^|[;&|]\s*)chmod\b",
        r"(^|[;&|]\s*)git\s+(?:add|commit|push|checkout|reset|clean|mv|rm)\b",
        r">\s*[^&]",
        r">>",
        r"\btee\b",
        r"\bwrite_text\s*\(",
        r"\bopen\s*\([^)]*['\"][wa+]",
        r"\bjson\.dump\s*\(",
        r"\blocal_harness_document_section_upsert\.py\b",
    )
    return any(re.search(pattern, compact) for pattern in mutating_patterns)


def exec_command_looks_read_only(normalized_arguments: str) -> bool:
    if exec_command_looks_mutating(normalized_arguments):
        return False
    cmd = exec_command_from_normalized(normalized_arguments)
    if not cmd:
        return False
    compact = " ".join(cmd.split()).lower()
    readonly_prefixes = (
        "ls",
        "find ",
        "rg ",
        "grep ",
        "sed -n",
        "head ",
        "tail ",
        "cat ",
        "wc ",
        "git status",
        "git diff",
        "git log",
        "pwd",
        "date",
        "python3 -m json.tool",
        "python -m json.tool",
    )
    if compact.startswith(readonly_prefixes):
        return True
    if re.search(r"\bpython3?\s+-c\b", compact):
        unsafe_markers = (
            "write_text",
            ".write(",
            ".unlink(",
            ".rename(",
            ".replace(",
            ".mkdir(",
            ".rmdir(",
            "os.remove",
            "os.unlink",
            "os.rename",
            "os.replace",
            "os.makedirs",
            "shutil.",
            "subprocess.",
            "os.system",
        )
        file_read_markers = (".read(", ".read_text(", "open(", "os.path.getsize", ".stat(")
        if any(marker in compact for marker in unsafe_markers):
            return False
        return "print(" in compact and any(marker in compact for marker in file_read_markers)
    return False


def record_is_read_like(record: ToolRecord) -> bool:
    if record.name in {"read_file", "read_many_files", "list_directory"}:
        return True
    if record.name.startswith(("read_", "list_")):
        return True
    if record.name == "exec_command":
        return exec_command_looks_read_only(record.normalized_arguments)
    return False


def git_revision_token(token: str) -> bool:
    return (
        token in {"HEAD", "@"}
        or re.fullmatch(r"(?:HEAD|@)(?:[~^]\d*)+", token) is not None
        or re.fullmatch(r"[0-9a-f]{7,40}", token, flags=re.IGNORECASE) is not None
        or re.fullmatch(r"[^\s]+\.{2,3}[^\s]+", token) is not None
    )


def git_diff_args_are_overview(args: str) -> bool:
    tokens = args.strip().split()
    if not tokens:
        return True
    if "--" in tokens and tokens.index("--") < len(tokens) - 1:
        return False
    return all(token.startswith("-") or git_revision_token(token) for token in tokens)


def shell_segment_is_git_overview(segment: str) -> bool:
    match = re.match(r"^git(?:\s+(?:-C\s+\S+|--no-pager))*\s+(status|diff|ls-files)\b", segment, flags=re.I)
    if not match:
        return False
    command = match.group(1).lower()
    if command != "diff":
        return True
    return git_diff_args_are_overview(segment[match.end() :])


def exec_command_git_overview_inspection_key(normalized_arguments: str) -> str:
    cmd = exec_command_from_normalized(normalized_arguments)
    if not cmd:
        return ""
    segments = [segment.strip() for segment in re.split(r"&&|\|\||[;&|\n]", cmd) if segment.strip()]
    if not segments or not all(shell_segment_is_git_overview(segment) for segment in segments):
        return ""
    return "exec_command:git-overview-inspection"


def action_stagnation_key(record: ToolRecord) -> str:
    if record.name == "apply_patch":
        return record.key
    if record.name != "exec_command":
        return record.name
    overview = exec_command_git_overview_inspection_key(record.normalized_arguments)
    if overview:
        return overview
    if exec_command_looks_read_only(record.normalized_arguments):
        return ""
    return ""


def tool_diagnostics(text: str, markers: tuple[str, ...] = LOCAL_MODEL_INTERFACE_MARKERS) -> set[str]:
    """Recognize emitted diagnostic lines, including inside a Codex output envelope.

    Reading source containing the diagnostic constants is ordinary tool data.
    One tool output can count at most once per marker.
    """
    if not any(marker in text for marker in markers):
        return set()
    if text.lstrip().startswith("{"):
        try:
            envelope = json.loads(text)
        except (ValueError, RecursionError):
            envelope = None
        if isinstance(envelope, dict) and isinstance(envelope.get("output"), str):
            text = envelope["output"]
    return {
        marker for marker in markers
        if re.search(rf"(?m)^[ \t]*(?:Output:[ \t]*)?{re.escape(marker)}[ \t]*(?::|\r?$)", text)
    }


def interface_marker_counts_after_latest_user(raw_items: list[Any]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for item in raw_items:
        if not isinstance(item, dict):
            continue
        if reset_on_user_message(item):
            counts = {}
            continue
        if item_type(item) not in {"function_call_output", "custom_tool_call_output"}:
            continue
        text = extract_output_text(item)
        for marker in tool_diagnostics(text):
            counts[marker] = counts.get(marker, 0) + 1
    return counts


def duplicate_read_recovery_seen_after_latest_user(raw_items: list[Any]) -> bool:
    seen = False
    for item in raw_items:
        if not isinstance(item, dict):
            continue
        if reset_on_user_message(item):
            seen = False
            continue
        if item_type(item) == "function_call_output" and tool_diagnostics(
            extract_output_text(item), ("DUPLICATE_READ_ALREADY_DONE",)
        ):
            seen = True
    return seen


TERMINAL_NO_NEXT_OUTPUT_RE = re.compile(
    r"\b(?:[A-Z0-9_]+_(?:DONE|ALREADY_PRESENT)|DOCUMENT_SECTION_(?:DONE|ALREADY_PRESENT))\b"
    r".*?\baction=[A-Za-z0-9_-]+"
    r".*?\bnext_item=(?:None|null|none)\b",
    flags=re.IGNORECASE | re.DOTALL,
)


def output_has_terminal_no_next_receipt(text: str) -> bool:
    if not text:
        return False
    if TERMINAL_NO_NEXT_OUTPUT_RE.search(text):
        return True
    has_completion_marker = bool(
        re.search(
            r"\b(?:[A-Z0-9_]+_(?:DONE|ALREADY_PRESENT)|DOCUMENT_SECTION_(?:DONE|ALREADY_PRESENT))\b",
            text,
        )
    )
    return has_completion_marker and bool(re.search(r'"next_item"\s*:\s*null\b', text, flags=re.IGNORECASE))


def completed_no_next_output_seen_after_latest_user(raw_items: list[Any], duplicate_key: str) -> bool:
    matching_call_ids: set[str] = set()
    for item in raw_items:
        if not isinstance(item, dict):
            continue
        if reset_on_user_message(item):
            matching_call_ids.clear()
            continue
        current_type = item_type(item)
        if current_type == "function_call":
            record = tool_record_from_item(item)
            if record is not None and record.key == duplicate_key:
                call_id = str(item.get("call_id") or item.get("id") or "")
                if call_id:
                    matching_call_ids.add(call_id)
            continue
        if current_type != "function_call_output":
            continue
        call_id = str(item.get("call_id") or "")
        if call_id in matching_call_ids and output_has_terminal_no_next_receipt(extract_output_text(item)):
            return True
    return False
