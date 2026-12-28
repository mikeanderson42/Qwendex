"""Translate the client-declared Codex patch tool without executing edits."""

from __future__ import annotations

import json
from collections.abc import Callable
from typing import Any


def is_patch_tool(tool: Any) -> bool:
    if (
        not isinstance(tool, dict)
        or tool.get("type") != "custom"
        or tool.get("name") != "apply_patch"
        or "function" in tool
    ):
        return False
    fmt = tool.get("format", {"type": "text"})
    if not isinstance(fmt, dict):
        return False
    if fmt.get("type") == "text":
        return True
    grammar = fmt.get("definition")
    return (
        fmt.get("type") == "grammar"
        and fmt.get("syntax") == "lark"
        and isinstance(grammar, str)
        and "*** Begin Patch" in grammar
        and "*** End Patch" in grammar
    )


def patch_function() -> dict[str, Any]:
    # A Chat function accepts a JSON object. The client still requires the
    # original freeform patch, including every space and trailing newline.
    return {
        "name": "apply_patch",
        "description": (
            "Edit workspace files. Pass the complete patch text in input. "
            "Use relative paths. For updates, prefix context lines with a space, "
            "removed lines with - and inserted lines with +. Change real text. "
            "Do not resend an identical patch. Example update:\\n"
            "*** Begin Patch\\n*** Update File: example.txt\\n@@\\n context\\n-old\\n+new\\n*** End Patch\\n"
            "For new files use *** Add File: path with every line prefixed +. "
            "For deletion use *** Delete File: path."
        ),
        "parameters": {
            "type": "object",
            "properties": {"input": {"type": "string", "description": "The complete patch text."}},
            "required": ["input"],
            "additionalProperties": False,
        },
    }


def _unique_fields(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("duplicate field")
    return result


def patch_input(arguments: Any) -> str | None:
    """Check the transport envelope. Codex owns the grammar, paths and permissions."""
    if isinstance(arguments, str):
        try:
            arguments = json.loads(arguments, object_pairs_hook=_unique_fields)
        except (ValueError, RecursionError):
            return None
    if not isinstance(arguments, dict) or set(arguments) != {"input"}:
        return None
    text = arguments["input"]
    if not isinstance(text, str) or "\x00" in text:
        return None
    try:
        text.encode("utf-8")
    except UnicodeEncodeError:
        return None
    lines = text.splitlines()
    if len(lines) < 3 or lines[0] != "*** Begin Patch" or lines[-1] != "*** End Patch":
        return None
    if not lines[1].startswith(("*** Add File: ", "*** Update File: ", "*** Delete File: ")):
        return None
    if not lines[1].partition(": ")[2].strip():
        return None
    if "*** Begin Patch" in lines[1:] or "*** End Patch" in lines[:-1]:
        return None
    return text


def no_change_hunk(patch: str) -> bool:
    """Recognize only a single update with identical before and after text."""
    lines = patch.replace("\r\n", "\n").removesuffix("\n").split("\n")
    if (
        len(lines) < 4
        or lines[0] != "*** Begin Patch"
        or not lines[1].startswith("*** Update File: ")
        or lines[-1] != "*** End Patch"
    ):
        return False

    # Restrict the hint to a single update hunk. Leave moves, other file
    # operations, mixed hunks and unfamiliar syntax entirely to the client.
    start = 3 if lines[2] == "@@" or lines[2].startswith("@@ ") else 2
    body = lines[start:-1]
    if not body or not all(line.startswith((" ", "+", "-")) for line in body):
        return False
    before = [line[1:] for line in body if not line.startswith("+")]
    after = [line[1:] for line in body if not line.startswith("-")]
    return before == after


def patch_result_for_history(patch: str, result: str) -> str:
    """Flag unambiguous no-op text hunks. A client receipt is not a diff."""
    header, sep, output = result.partition("\nOutput:\n")
    if sep and not header.startswith("Exit code: 0\n"):
        return result
    if not (output if sep else result).startswith("Success. Updated the following files:"):
        return result
    if not no_change_hunk(patch):
        return result
    return (
        "Patch review: this hunk specifies no text change. Check the file and "
        "send a corrected hunk with different - or + lines if needed. "
        "Do not repeat this patch.\nClient receipt:\n" + result
    )


def patch_history(
    items: list[Any], output_text: Callable[[dict[str, Any]], str]
) -> tuple[dict[int, dict[str, Any]], bool, bool]:
    """Translate only confirmed pairs, without changing the original guard history."""
    pending: dict[str, int] = {}
    ambiguous: set[str] = set()
    translated: dict[int, dict[str, Any]] = {}
    unconfirmed = False
    orphan_failure = False
    for index, item in enumerate(items):
        if not isinstance(item, dict):
            continue
        kind = item.get("type", "message")
        if kind in ("", "message") and item.get("role") not in ("assistant", "tool"):
            unconfirmed |= bool(pending)
            pending.clear()
            ambiguous.clear()
            continue
        call_id = item.get("call_id")
        edit = kind == "custom_tool_call" and item.get("name") == "apply_patch"
        if not isinstance(call_id, str) or not call_id.strip():
            unconfirmed |= edit
            continue
        if edit:
            if call_id in pending or call_id in ambiguous or not isinstance(item.get("input"), str):
                unconfirmed = True
                ambiguous.add(call_id)
                pending.pop(call_id, None)
            else:
                pending[call_id] = index
        elif kind == "custom_tool_call_output":
            prior = pending.pop(call_id, None)
            result = output_text(item)
            if prior is None:
                # Compaction can leave only the failure. Preserve the diagnostic
                # category without putting arbitrary tool text in a user message.
                detail = result.partition("\nOutput:\n")[2] if result.startswith("Exit code: ") else result
                orphan_failure |= detail.startswith((
                    "apply_patch verification failed:", "Failed to find expected lines in ", "Failed to find context ",
                ))
                continue
            call = items[prior]
            patch = call["input"]
            translated[prior] = {**call, "type": "function_call", "arguments": {"input": patch}}
            translated[index] = {
                **item, "type": "function_call_output", "output": patch_result_for_history(patch, result)
            }
    return translated, bool(pending) or unconfirmed, orphan_failure
