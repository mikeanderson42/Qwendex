#!/usr/bin/env python3
"""Pure tool-envelope policy for the local-Qwen Responses bridge."""

from __future__ import annotations

import re
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from typing import Any

TOOL_MARKUP_MARKER = "LOCAL_MODEL_TOOL_MARKUP_SUPPRESSED"
TOOL_CALL_TOO_LARGE_MARKER = "LOCAL_MODEL_TOOL_CALL_TOO_LARGE"
TOOL_CALL_TRUNCATED_MARKER = "LOCAL_MODEL_TOOL_CALL_TRUNCATED"


def tool_name(tool: dict[str, Any]) -> str:
    function = tool.get("function")
    if isinstance(function, dict):
        return str(function.get("name", ""))
    return str(tool.get("name", ""))


def native_goal_members(tools: list[Any], *, native: bool) -> list[dict[str, Any]]:
    """Project only the client's declared goal methods onto the flat chat tool list."""
    if not native or not isinstance(tools, list):
        return []
    groups = [t for t in tools if isinstance(t, dict) and t.get("type") == "namespace" and t.get("name") == "goals"]
    if len(groups) != 1 or not isinstance(groups[0].get("tools"), list):
        return []
    names = {"create_goal", "get_goal", "update_goal"}
    taken = {tool_name(t).removeprefix("functions.") for t in tools if isinstance(t, dict)}
    members = {}
    for member in groups[0]["tools"]:
        if not isinstance(member, dict) or member.get("type") != "function" or "function" in member:
            continue
        name = member.get("name")
        if not isinstance(name, str) or name not in names or not isinstance(member.get("parameters"), dict):
            continue
        if name in members:
            taken.add(name)
        members[name] = member
    return [member for name, member in members.items() if name not in taken]


def declared_tools(tools: list[Any], *, native: bool) -> Iterator[dict[str, Any]]:
    """Responses groups retain their identity until the chat protocol boundary."""
    members = native_goal_members(tools, native=native)
    for tool in tools:
        if not isinstance(tool, dict):
            continue
        if tool.get("type") == "namespace":
            if tool.get("name") == "goals":
                yield from members
        else:
            yield tool


def select_tools(
    payload: dict[str, Any], *, native: bool, schema: Callable[[dict[str, Any]], dict[str, Any] | None],
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Apply client selection before adapting Responses tools to chat functions."""
    sanitized = dict(payload)
    removed_tools: list[dict[str, str]] = []
    tools = payload.get("tools")
    kept: list[dict[str, Any]] = []
    choice = payload.get("tool_choice")
    subset = None
    if isinstance(choice, dict) and choice.get("type") == "allowed_tools":
        permitted = choice.get("tools")
        mode = choice.get("mode", "auto")
        subset = set()
        if isinstance(permitted, list) and mode in ("auto", "required"):
            subset = {
                (entry.get("namespace"), str(entry.get("type")), tool_name(entry))
                for entry in permitted
                if isinstance(entry, dict) and entry.get("namespace") in (None, "goals")
            }
        sanitized["tool_choice"] = mode
    elif isinstance(choice, dict) and choice.get("namespace") is not None:
        # A forced namespaced choice must not fall back to a flat namesake.
        subset = set()
        if choice.get("type") == "function" and choice["namespace"] == "goals":
            subset.add(("goals", "function", tool_name(choice)))
            sanitized["tool_choice"] = {"type": "function", "name": tool_name(choice)}
    if isinstance(tools, list):
        def selected(tool: dict[str, Any], namespace: str | None = None) -> bool:
            return subset is None or (namespace, str(tool.get("type")), tool_name(tool)) in subset

        # Only selected top-level tools can collide with a selected goal.
        goals = []
        if subset is not None or choice in (None, "auto", "required"):
            candidates = [t for t in tools if isinstance(t, dict) and (t.get("type") == "namespace" or selected(t))]
            goals = [m for m in native_goal_members(candidates, native=native) if selected(m, "goals")]
        # Never guess which client protocol a colliding patch name denotes.
        patch_count = sum(
            isinstance(t, dict) and tool_name(t).removeprefix("functions.") == "apply_patch"
            for t in tools
        )
        for tool in tools:
            if not isinstance(tool, dict):
                removed_tools.append({"type": type(tool).__name__, "name": ""})
                continue
            ambiguous = patch_count > 1 and tool_name(tool).removeprefix("functions.") == "apply_patch"
            if goals and tool.get("type") == "namespace" and tool.get("name") == "goals":
                kept.append({**tool, "tools": goals})
            elif selected(tool) and not ambiguous and schema(tool):
                kept.append(tool)
            else:
                removed_tools.append(
                    {"type": str(tool.get("type", "")), "name": tool_name(tool)}
                )
    if kept:
        sanitized["tools"] = kept
    else:
        sanitized.pop("tools", None)
        sanitized.pop("tool_choice", None)
        sanitized.pop("parallel_tool_calls", None)
    return sanitized, {
        "removed_tool_count": len(removed_tools),
        "removed_tools": removed_tools,
        "remaining_tool_count": len(kept),
    }


class CallIds:
    """Reserve unique IDs for one response, including replacement calls."""

    def __init__(self, history: list[Any]) -> None:
        self._seen = {
            item["call_id"]
            for item in history
            if isinstance(item, dict) and isinstance(item.get("call_id"), str)
        }

    def reserve(self, call: dict[str, Any], ordinal: int, suffix: str = "") -> str:
        base = str(call.get("id") or call.get("call_id") or f"call_{ordinal}") + suffix
        candidate = base
        while candidate in self._seen:
            candidate = f"{base}_{ordinal}"
            ordinal += 1
        self._seen.add(candidate)
        return candidate


def history_call_id(item: dict[str, Any], *, native: bool, ordinal: int | None = None) -> str:
    """Native outputs must refer to the exact call, never a guessed item ID."""
    key = item.get("call_id")
    if native:
        return key if isinstance(key, str) and key.strip() else ""
    if ordinal is not None:
        return str(key or item.get("id") or f"call_{ordinal}")
    return str(key or "")


def native_chat_turns(messages: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], bool]:
    """Keep each assistant tool batch adjacent to its results, even with late replies."""
    turns: list[list[dict[str, Any]]] = []
    waiting: dict[str, list[dict[str, Any]]] = {}
    ambiguous: set[str] = set()
    incomplete = False
    for message in messages:
        role = message["role"]
        if role == "tool":
            target = waiting.pop(message.get("tool_call_id", ""), None)
            if target is not None:
                target.append(message)
            else:
                incomplete = True
            continue
        elif role == "assistant":
            previous = turns[-1][0] if turns else {}
            calls = message.get("tool_calls")
            if calls:
                if previous.get("role") == "assistant" and "tool_calls" not in previous:
                    # Responses often sends commentary just before the call.
                    turns.pop()
                    message = {**message, "content": previous["content"]}
                batch = [message]
                turns.append(batch)
                for call in calls:
                    key = call["id"]
                    if not key:
                        continue
                    if key in waiting:
                        ambiguous.add(key)
                        del waiting[key]
                    elif key not in ambiguous:
                        waiting[key] = batch
                continue
            if waiting and previous.get("tool_calls"):
                # Commentary can also appear between parallel results.
                text = "\n\n".join(part for part in (previous["content"], message["content"]) if part)
                turns[-1][0] = {**previous, "content": text}
                continue
        else:
            waiting.clear()
            ambiguous.clear()
        turns.append([message])

    # Once results have been grouped, remove any unmatched calls from a
    # partial batch. A tool message with no unique caller is never a user turn.
    history = []
    for first, *results in turns:
        calls = first.get("tool_calls")
        if calls and len(results) != len(calls):
            incomplete = True
            received = {result["tool_call_id"] for result in results}
            kept = [call for call in calls if call["id"] in received]
            if kept:
                first = {**first, "tool_calls": kept}
            elif first["content"]:
                first = {"role": "assistant", "content": first["content"]}
            else:
                continue
        history.append(first)
        history.extend(results)
    return history, incomplete


def is_literal_text_write(command: str) -> bool:
    """Recognize one quoted literal here document to a simple local text file."""
    first, sep, body = command.partition("\n")
    if not sep:
        return False
    header = re.fullmatch(
        r"cat[ \t]+>[ \t]*[A-Za-z0-9_][A-Za-z0-9_.-]*\.txt[ \t]+<<[ \t]*'([A-Za-z_][A-Za-z0-9_]*)'",
        first,
    )
    if not header or "\x00" in body or "\r" in body:
        return False
    lines = body.split("\n")
    delimiter = header.group(1)
    return len(lines) > 1 and lines[-1] == delimiter and delimiter not in lines[:-1]


@dataclass(frozen=True)
class VisibleMarkupClassification:
    present: bool
    marker: str = ""
    family: str = ""
    reason: str = ""


def classify_visible_tool_markup(text: str) -> VisibleMarkupClassification:
    if not text:
        return VisibleMarkupClassification(False)
    lowered = text.lower()
    checks = (
        ("gemma_tool_call", ("<|tool_call>", "<tool_call|>")),
        ("xml_tool_call", ("<tool_call>", "</tool_call>")),
        ("xml_function", ("<function=", "</function>", "<parameter=", "</parameter>")),
        ("xml_parameter", ("</cmd>", "</chars>", "</path>", "</parameter>")),
    )
    for family, needles in checks:
        if any(needle in lowered for needle in needles):
            return VisibleMarkupClassification(
                True,
                marker=TOOL_MARKUP_MARKER,
                family=family,
                reason="raw tool-call markup remained in assistant text after parsing",
            )
    return VisibleMarkupClassification(False)


def suppress_visible_tool_markup(text: str, *, parsed_tool_call: bool = False) -> str:
    classification = classify_visible_tool_markup(text)
    if not classification.present:
        return text
    if parsed_tool_call:
        return ""
    return (
        f"{classification.marker}: raw tool-call markup remained in assistant text "
        "after parsing. Restart from a smaller command; do not emit large heredoc file bodies."
    )


def suppressed_exec_marker(message: str) -> str:
    safe_message = message.replace("'", "'\"'\"'")
    return f"printf '%s\\n' '{safe_message}'"
