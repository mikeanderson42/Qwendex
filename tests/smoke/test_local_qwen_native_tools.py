"""End-to-end protocol boundaries for Codex native tools, without a model."""

from __future__ import annotations

import io
import json
import shlex
from unittest.mock import Mock

import pytest

from scripts.local_qwen_bridge import server

PATCH = "*** Begin Patch\n*** Add File: sample.py\n+def café():\n+    return 42\n*** End Patch\n"
CUSTOM = {
    "type": "custom",
    "name": "apply_patch",
    "format": {
        "type": "grammar",
        "syntax": "lark",
        "definition": 'start: "*** Begin Patch" body "*** End Patch"',
    },
}
EXEC = {"type": "function", "name": "exec_command", "parameters": {"required": ["cmd"]}}


@pytest.fixture(autouse=True)
def native(monkeypatch):
    monkeypatch.setattr(server.ProxyHandler, "native_tools", True)


def request(*tools, **params):
    body, _ = server.sanitize_tools({"model": "qwen-local", "tools": list(tools), **params})
    return body


def call(args, name="apply_patch", key="patch_1"):
    return {"id": key, "type": "function", "function": {"name": name, "arguments": args}}


def answer(body, *calls, content="", finish="tool_calls"):
    message = {"content": content, "tool_calls": list(calls)}
    payload = {"choices": [{"message": message, "finish_reason": finish}]}
    return server.chat_completion_to_response(payload, body)


def assert_blocked(response):
    assert all(x["type"] == "message" for x in response["output"])
    assert "LOCAL_MODEL_" not in json.dumps(response)


GOALS = {
    "type": "namespace", "name": "goals",
    "tools": [
        {"type": "function", "name": "get_goal", "parameters": {"type": "object", "properties": {}}},
        {"type": "function", "name": "update_goal", "parameters": {
            "type": "object", "properties": {"status": {"type": "string"}}, "required": ["status"],
        }},
    ],
}


PREVIEW = {
    "type": "function",
    "name": "preview",
    "parameters": {"type": "object", "properties": {"file": {"type": "string"}}, "required": ["file"]},
}
TABLES = {"type": "namespace", "name": "mcp__tables", "tools": [PREVIEW, {**PREVIEW, "name": "export"}]}


def test_mcp_single_opt_in_roundtrip_and_stream(monkeypatch):
    selector = server.NativeMcpTool.parse("mcp__tables.preview")
    assert selector.alias == "mcp__tables__preview"
    args = {"file": "inventory.csv"}
    proposed = call(args, selector.alias, "p")
    assert_blocked(answer(request(TABLES), proposed))
    monkeypatch.setattr(server.ProxyHandler, "native_mcp_tool", selector)
    body = request(EXEC, TABLES, GOALS)
    chat = server.responses_payload_to_tabby_chat(body)
    assert [t["function"]["name"] for t in chat["tools"]] == ["exec_command", selector.alias, "get_goal", "update_goal"]
    assert chat["tools"][1]["function"]["parameters"] == PREVIEW["parameters"]
    assert len(TABLES["tools"]) == 2 and PREVIEW["name"] == "preview"
    for rejected in (call(args, "preview"), call(args, "mcp__tables__export"), call({}, selector.alias)):
        assert_blocked(answer(body, rejected))
    assert_blocked(answer(body, proposed, finish="length"))
    result = answer(body, proposed)
    item, = result["output"]
    assert (item["namespace"], item["name"], item["call_id"]) == ("mcp__tables", "preview", "p")
    assert json.loads(item["arguments"]) == args
    stream = Mock(wfile=io.BytesIO())
    server.emit_responses_stream(stream, result)
    events = [json.loads(line[6:]) for line in stream.wfile.getvalue().splitlines() if line.startswith(b"data: {")]
    added, done = [e["item"] for e in events if "item" in e]
    assert added["namespace"] == "mcp__tables" and added["name"] == "preview" and done == item
    history = [item, {"type": "function_call_output", "call_id": "p", "output": "row"}]
    replay = {**body, "input": history}
    assistant, tool = server.responses_payload_to_tabby_chat(replay)["messages"][-2:]
    assert assistant["tool_calls"][0]["function"]["name"] == selector.alias
    assert tool["role"] == "tool" and tool["tool_call_id"] == assistant["tool_calls"][0]["id"] == "p"
    assert item["name"] == "preview"
    monkeypatch.setattr(server, "TURN_TOOL_CALL_CAP", 1)
    assert_blocked(answer(replay, proposed))


def test_only_a_declared_trusted_mcp_reader_can_page_past_the_action_limit(monkeypatch):
    ordinary = server.NativeMcpTool.parse("mcp__tables.preview")
    reader = server.NativeMcpTool.parse("read-only:mcp__tables.preview")
    assert reader.alias == ordinary.alias and reader.read_only and not ordinary.read_only
    with pytest.raises(ValueError):
        server.NativeMcpTool.parse("read-only:read-only:mcp__tables.preview")

    def page(n):
        return call({"file": f"page-{n}.csv"}, reader.alias, f"p{n}")

    monkeypatch.setattr(server.ProxyHandler, "native_mcp_tool", reader)
    history = []
    for i in range(12):
        body = request(TABLES, input=history)
        assert server.runtime_guard_response(body) is None
        item, = answer(body, page(i))["output"]
        assert item["type"] == "function_call" and item["namespace"] == "mcp__tables"
        history.extend([item, {"type": "function_call_output", "call_id": item["call_id"], "output": "row"}])
    body = request(TABLES, input=history)
    assert server.responses_payload_to_tabby_chat(body)["messages"][-1]["role"] == "tool"
    eight = request(TABLES, input=history[:16])
    seven = request(TABLES, input=history[:14])
    flat = {**PREVIEW, "name": reader.alias, "annotations": {"readOnlyHint": True}}
    for tools in ([flat], [TABLES, flat], [TABLES, TABLES], [{**TABLES, "defer_loading": True}], []):
        assert not server.runtime_guard_config({"tools": tools}).read_only_mcp_alias
    assert not server.runtime_guard_config().read_only_mcp_alias
    for key in ("READ_LOOP_THRESHOLD", "READ_LOOP_WINDOW", "ACTION_STAGNATION_THRESHOLD"):
        with monkeypatch.context() as scoped:
            scoped.setenv("CODEX_TEXTGEN_" + key, "8")
            assert_blocked(answer(seven, page(7)))
    with monkeypatch.context() as scoped:
        scoped.setattr(server, "RUNTIME_GUARD_CONFIG", server.GuardConfig(profile="max_safety"))
        assert_blocked(answer(seven, page(7)))
    monkeypatch.setattr(server.ProxyHandler, "native_mcp_tool", ordinary)
    assert_blocked(answer(seven, page(7)))
    assert server.runtime_guard_response(eight)


def test_trusted_mcp_reader_still_counts_revisits_and_spends_tool_budget(monkeypatch):
    reader = server.NativeMcpTool.parse("read-only:mcp__tables.preview")
    monkeypatch.setattr(server.ProxyHandler, "native_mcp_tool", reader)

    def check(pages):
        start = {"type": "function_call", "call_id": "b", "name": "exec_command", "arguments": {"cmd": "git switch topic"}}
        history = [start] + [
            {"type": "function_call", "call_id": f"p{i}", "namespace": reader.namespace, "name": reader.name,
             "arguments": json.dumps({"file": f"{page}.csv"})} for i, page in enumerate(pages)
        ]
        body = request(EXEC, TABLES, input=history)
        guard = server.RuntimeGuard(server.runtime_guard_config(body))
        return guard.evaluate_history(server.responses_raw_items(body))

    assert check([0, 1, 2, 3] * 3).loop_type.value == "read_file_loop"
    assert check([0] * 5).action != server.GuardAction.ALLOW
    assert check([0, 1] * 3).action != server.GuardAction.ALLOW
    monkeypatch.setattr(server, "TURN_TOOL_CALL_CAP", 8)
    assert check(range(8)).action != server.GuardAction.ALLOW


def test_mcp_selection_respects_client_scope_and_preserves_flat_tools(monkeypatch):
    selector = server.NativeMcpTool.parse("mcp__tables.preview")
    monkeypatch.setattr(server.ProxyHandler, "native_mcp_tool", selector)
    args = {"file": "inventory.csv"}
    proposed = call(args, selector.alias)
    selected = {"type": "function", "name": "preview", "namespace": "mcp__tables"}

    def choose(entry):
        return {"type": "allowed_tools", "mode": "required", "tools": [entry]}

    for choice in [selected, choose(selected)]:
        body = request(EXEC, TABLES, GOALS, tool_choice=choice)
        assert server.allowed_tool_names(body) == {selector.alias}
        assert server.responses_payload_to_tabby_chat(body)["tool_choice"] == (
            "required" if "tools" in choice else {"type": "function", "function": {"name": selector.alias}}
        )
        item, = answer(body, proposed)["output"]
        assert item["namespace"] == "mcp__tables" and item["name"] == "preview"
    for limited in [
        request(EXEC), request(TABLES, TABLES), request({**TABLES, "defer_loading": True}),
        request({**TABLES, "tools": [PREVIEW, PREVIEW]}), request({**TABLES, "tools": [{**PREVIEW, "defer_loading": True}]}),
        request({**TABLES, "tools": [{**PREVIEW, "type": "custom"}]}),
        request({**TABLES, "tools": [{**PREVIEW, "parameters": None}]}),
        request({**TABLES, "name": "mcp__other"}), request(TABLES, tool_choice="none"),
        request(TABLES, EXEC, tool_choice={"type": "function", "name": "exec_command"}),
        request(TABLES, tool_choice=choose({**selected, "namespace": "other"})),
        request(TABLES, tool_choice=choose({"type": "function", "name": selector.alias})),
        request(TABLES, tool_choice={**selected, "name": "export"}),
        request(TABLES, tool_choice={"type": "function", "name": selector.alias}),
    ]:
        assert_blocked(answer(limited, proposed))
    flat = {**PREVIEW, "name": selector.alias}
    item, = answer(request(flat, TABLES), proposed)["output"]
    assert item["name"] == selector.alias and "namespace" not in item
    assert_blocked(answer(request(flat, TABLES, tool_choice=selected), proposed))
    monkeypatch.setattr(server.ProxyHandler, "native_tools", False)
    assert "tools" not in request(TABLES)


def test_mcp_forced_alias_must_be_declared_and_collision_replay_is_distinct(monkeypatch):
    selector = server.NativeMcpTool.parse("mcp__tables.preview")
    monkeypatch.setattr(server.ProxyHandler, "native_mcp_tool", selector)
    force = {"type": "function", "name": selector.alias}
    for choice in (force, {"type": "function", "function": {"name": selector.alias}}):
        missing = request(EXEC, TABLES, tool_choice=choice)
        assert "tool_choice" not in missing and "tools" not in missing
        assert_blocked(answer(missing, call({"cmd": "pwd"}, "exec_command")))
    flat = {**PREVIEW, "name": selector.alias}
    assert server.allowed_tool_names(request(EXEC, TABLES, flat, tool_choice=force)) == {selector.alias}
    args = {"file": "inventory.csv"}
    item, = answer(request(TABLES), call(args, selector.alias, "p"))["output"]
    ordinary, = answer(request(flat), call(args, selector.alias, "f"))["output"]
    items = [item, ordinary, {"type": "function_call_output", "call_id": "f", "output": "flat"},
             {"type": "function_call_output", "call_id": "p", "output": "table"}]
    body = request(TABLES, EXEC, flat, {**PREVIEW, "name": "mcp_history_0"}, input=items)
    messages = server.responses_payload_to_tabby_chat(body)["messages"]
    names = {t["id"]: t["function"]["name"] for m in messages for t in m.get("tool_calls", [])}
    assert names["f"] == selector.alias
    assert names["p"] != names["f"] and names["p"] not in server.allowed_tool_names(body)
    assert {m["tool_call_id"]: m["content"] for m in messages if m["role"] == "tool"} == {"p": "table", "f": "flat"}
    assert item["name"] == "preview"
    # Reverse the transition. The old flat declaration is gone and the
    # namespace alone is active. Its alias may no longer denote the old call.
    body = request(TABLES, input=items)
    messages = server.responses_payload_to_tabby_chat(body)["messages"]
    names = {t["id"]: t["function"]["name"] for m in messages for t in m.get("tool_calls", [])}
    assert names["p"] == selector.alias and names["f"] not in server.allowed_tool_names(body)
    assert {m["tool_call_id"]: m["content"] for m in messages if m["role"] == "tool"} == {"p": "table", "f": "flat"}
    assert ordinary["name"] == selector.alias


def test_mcp_cli_requires_native_tools(monkeypatch):
    monkeypatch.setattr("sys.argv", ["bridge"])
    assert server.parse_args().native_mcp_tool is None
    monkeypatch.setattr("sys.argv", ["bridge", "--native-mcp-tool", "mcp__tables.preview"])
    with pytest.raises(SystemExit) as exc:
        server.parse_args()
    assert exc.value.code == 2
    monkeypatch.setattr("sys.argv", ["bridge", "--native-tools", "--native-mcp-tool", "mcp__tables.preview"])
    assert server.parse_args().native_mcp_tool.alias == "mcp__tables__preview"


def test_mcp_selector_is_one_qualified_name():
    for value in ("", "*", "goals.get_goal", "mcp__files.", "mcp__a.b.c", "mcp__a__b.c", "mcp__a.*",
                  "mcp__a.b c", "mcp__a._read", "mcp__a_._b", "mcp__a." + "a" * 57):
        with pytest.raises(ValueError):
            server.NativeMcpTool.parse(value)


def test_native_goal_tools_roundtrip_and_stream():
    body = request(EXEC, GOALS)
    chat = server.responses_payload_to_tabby_chat(body)
    assert [t["function"]["name"] for t in chat["tools"]] == ["exec_command", "get_goal", "update_goal"]
    assert_blocked(answer(body, call({}, "update_goal")))
    assert_blocked(answer(body, call({"objective": "new"}, "create_goal")))
    for name, args in [("get_goal", {}), ("update_goal", {"status": "complete"})]:
        result = answer(body, call(args, name, key="goal_1"))
        item, = result["output"]
        assert item["namespace"] == "goals" and item["name"] == name and item["call_id"] == "goal_1"
        assert json.loads(item["arguments"]) == args
        stream = Mock(wfile=io.BytesIO())
        server.emit_responses_stream(stream, result)
        events = [json.loads(line[6:]) for line in stream.wfile.getvalue().splitlines() if line.startswith(b"data: {")]
        added, done = [e["item"] for e in events if "item" in e]
        assert added["namespace"] == "goals" and done == item
        replay = {**body, "input": [item, {"type": "function_call_output", "call_id": "goal_1", "output": "ok"}]}
        assistant, tool = server.responses_payload_to_tabby_chat(replay)["messages"][-2:]
        assert assistant["tool_calls"][0]["function"]["name"] == name
        assert tool["role"] == "tool" and tool["tool_call_id"] == "goal_1"
    shell, = answer(body, call({"cmd": "pwd"}, "exec_command"))["output"]
    assert "namespace" not in shell


def test_goal_tool_scope_is_native_declared_and_unambiguous(monkeypatch):
    get, update = GOALS["tools"]
    other = {**GOALS, "name": "other"}
    missing = call({"status": "complete"}, "update_goal")
    allowed = {"type": "allowed_tools", "tools": [{"type": "function", "name": "exec_command"}]}
    for body in (
        request(EXEC, other), request(GOALS, GOALS), request(GOALS, tool_choice="none"),
        request(EXEC, GOALS, tool_choice=allowed), request(EXEC, GOALS, tool_choice={"type": "function", "name": "exec_command"}),
        request({**GOALS, "tools": [get, update, update]}), request({**GOALS, "tools": [get, None]}),
        request({**GOALS, "tools": [{**update, "type": "custom"}]}),
    ):
        assert_blocked(answer(body, missing))
    collision = request(GOALS, update)
    assert len([t for t in server.responses_payload_to_tabby_chat(collision)["tools"]
                if t["function"]["name"] == "update_goal"]) == 1
    direct, = answer(collision, missing)["output"]
    assert "namespace" not in direct
    assert_blocked(answer(request({**GOALS, "tools": [EXEC]}), call({"cmd": "pwd"}, "exec_command")))
    monkeypatch.setattr(server.ProxyHandler, "native_tools", False)
    assert "tools" not in request(GOALS)


@pytest.mark.parametrize("restricted", [False, True])
def test_selected_goal_never_dispatches_same_named_flat_tool(restricted):
    selected = {"type": "function", "namespace": "goals", "name": "get_goal"}
    flat = {"type": "function", "name": "get_goal", "parameters": {"required": ["unrelated"]}}

    def choose(entry):
        return {"type": "allowed_tools", "tools": [entry]} if restricted else entry

    body = request(flat, GOALS, EXEC, tool_choice=choose(selected))
    chat = server.responses_payload_to_tabby_chat(body)
    tool, = chat["tools"]
    assert tool["function"]["parameters"] == GOALS["tools"][0]["parameters"]
    assert chat["tool_choice"] == ("auto" if restricted else {"type": "function", "function": {"name": "get_goal"}})
    item, = answer(body, call({}, "get_goal", key="goal_1"))["output"]
    assert item["namespace"] == "goals" and item["call_id"] == "goal_1"
    assert_blocked(answer(body, call({"status": "complete"}, "update_goal")))
    for other in (request(flat, tool_choice=choose(selected)),
                  request(flat, GOALS, tool_choice=choose({**selected, "namespace": "other"}))):
        assert_blocked(answer(other, call({"unrelated": True}, "get_goal")))


def test_patch_schema_response_history_and_stream_roundtrip():
    choice = {"type": "custom", "name": "apply_patch"}
    body = request(CUSTOM, EXEC, {"type": "custom", "name": "other"}, tool_choice=choice)
    chat = server.responses_payload_to_tabby_chat(body)
    assert [t["function"]["name"] for t in chat["tools"]] == ["apply_patch", "exec_command"]
    schema = chat["tools"][0]["function"]["parameters"]
    assert schema["required"] == ["input"] and schema["additionalProperties"] is False
    assert schema["properties"]["input"]["type"] == "string"
    assert chat["tool_choice"] == {"type": "function", "function": {"name": "apply_patch"}}
    reply = answer(body, call(json.dumps({"input": PATCH})))
    item, = reply["output"]
    assert item["type"] == "custom_tool_call"
    assert item["call_id"] == "patch_1" and item["name"] == "apply_patch"
    assert item["input"] == PATCH and "arguments" not in item
    body["input"] = [
        item,
        {"type": "custom_tool_call_output", "call_id": "patch_1", "output": "Success"},
        {"type": "custom_tool_call_output", "call_id": "unrelated", "output": "Ignore"},
    ]
    history = server.responses_payload_to_tabby_chat(body)["messages"]
    sent, = [m["tool_calls"][0] for m in history if m["role"] == "assistant"]
    assert json.loads(sent["function"]["arguments"]) == {"input": PATCH}
    assert [m for m in history if m["role"] == "tool"] == [
        {"role": "tool", "tool_call_id": sent["id"], "content": "Success"}
    ]
    assert_blocked(answer(body, call({"input": PATCH})))

    stream = Mock(wfile=io.BytesIO())
    server.emit_responses_stream(stream, reply)
    events = [json.loads(line[6:]) for line in stream.wfile.getvalue().splitlines() if line.startswith(b"data: {")]
    added, delta, done, full = events[2:6]
    assert added["type"] == "response.output_item.added" and added["item"]["input"] == ""
    assert delta["type"] == "response.custom_tool_call_input.delta" and delta["delta"] == PATCH
    assert done["type"] == "response.custom_tool_call_input.done" and done["input"] == PATCH
    assert done["item_id"] == delta["item_id"] == full["item"]["id"]
    assert full["item"] == events[-1]["response"]["output"][0] == item


@pytest.mark.parametrize(
    "bad",
    [
        "not JSON",
        '{"input":"ignored","input":' + json.dumps(PATCH) + "}",
        {"input": None},
        {"input": " "},
        {"input": PATCH, "extra": 1},
        {"input": PATCH.removesuffix("*** End Patch\n")},
        {"input": "*** Begin Patch\n*** End Patch"},
        {"input": PATCH + "also run this"},
        {"input": PATCH.replace("42", "\x00")},
    ],
)
def test_custom_patch_rejects_invalid_envelopes(bad):
    assert_blocked(answer(request(CUSTOM), call(bad)))


def test_no_unrequested_or_ambiguous_patch_tool():
    proposed = call({"input": PATCH})
    function = {"type": "function", "name": "apply_patch"}
    for body in (
        request(EXEC),
        request(CUSTOM, function),
        request(CUSTOM, CUSTOM),
        request({**CUSTOM, "format": {"type": "grammar", "syntax": "regex"}}),
        request(CUSTOM, tool_choice="none"),
        request(CUSTOM, EXEC, tool_choice={"type": "function", "name": "exec_command"}),
    ):
        assert_blocked(answer(body, proposed))
    assert_blocked(answer(request(CUSTOM), proposed, finish="length"))
    assert answer(request(function), proposed)["output"][0]["type"] == "function_call"


def test_native_does_not_guess_tool_names_or_execute_text_examples(monkeypatch):
    body = request(EXEC)
    assert_blocked(answer(body, call({"cmd": "pwd"}, name="sample_command")))
    xml = "<tool_call><function=exec_command><parameter=cmd>pwd</parameter></function></tool_call>"
    assert_blocked(answer(body, content=xml))
    monkeypatch.setattr(server.ProxyHandler, "native_tools", False)
    assert answer(body, content=xml)["output"][0]["type"] == "function_call"
    assert "tools" not in request(CUSTOM)


def test_patch_siblings_respect_disabled_parallel_calls_and_budgets(monkeypatch):
    one = call({"input": PATCH})
    two = call({"input": PATCH.replace("sample", "second")}, key="patch_2")
    single = request(CUSTOM, parallel_tool_calls=False)
    parallel = request(CUSTOM, parallel_tool_calls=True)

    def accepted(body):
        return [v["call_id"] for v in answer(body, one, two)["output"] if v["type"] == "custom_tool_call"]

    assert accepted(single) == ["patch_1"]
    assert accepted(parallel) == ["patch_1", "patch_2"]
    monkeypatch.setattr(server, "RUNTIME_GUARD_CONFIG", server.GuardConfig(run_max_tool_calls=1))
    assert accepted(parallel) == ["patch_1"]


def test_restricted_tool_subset_applies_to_chat_and_dispatch():
    subset = {"type": "allowed_tools", "mode": "auto", "tools": [{"type": "function", "name": "exec_command"}]}
    body = request(CUSTOM, EXEC, tool_choice=subset)
    chat = server.responses_payload_to_tabby_chat(body)
    assert chat["tool_choice"] == "auto"
    assert [x["function"]["name"] for x in chat["tools"]] == ["exec_command"]
    assert_blocked(answer(body, call({"input": PATCH})))
    for invalid in ([], None, [{"type": "function", "name": "apply_patch"}]):
        body = request(CUSTOM, EXEC, tool_choice={**subset, "tools": invalid})
        assert "tools" not in server.responses_payload_to_tabby_chat(body)
        assert_blocked(answer(body, call({"input": PATCH})))


def test_unpaired_patch_history_is_never_a_dangling_tool_call():
    orphan = {"type": "custom_tool_call", "name": "apply_patch", "call_id": "orphan", "input": PATCH}
    body = request(CUSTOM, input=[orphan])
    chat = server.responses_payload_to_tabby_chat(body)
    assert not any(m.get("tool_calls") or m["role"] == "tool" for m in chat["messages"])
    assert "unconfirmed" in str(chat["messages"])
    assert_blocked(answer(body, call({"input": PATCH.rstrip("\n")})))


@pytest.mark.parametrize("position", [0, 1, 2, 3])
def test_native_commentary_stays_with_its_calls(position):
    body = request(CUSTOM, EXEC, parallel_tool_calls=True)
    edit, shell = answer(body, call({"input": PATCH}), call({"cmd": "pwd"}, "exec_command", "read"))["output"]
    batch = [
        edit, shell,
        {"type": "custom_tool_call_output", "call_id": edit["call_id"], "output": "Success"},
        {"type": "function_call_output", "call_id": shell["call_id"], "output": "/app"},
    ]
    batch.insert(position, {"role": "assistant", "content": "Adding the file."})
    body["input"] = [{"role": "user", "content": "Go"}, *batch, {"role": "assistant", "content": "Done."}]
    messages = server.responses_payload_to_tabby_chat(body)["messages"]
    assert [m["role"] for m in messages] == ["system", "user", "assistant", "tool", "tool", "assistant"]
    assert [m["content"] for m in messages[2:]] == ["Adding the file.", "Success", "/app", "Done."]
    assert [c["id"] for c in messages[2]["tool_calls"]] == [m["tool_call_id"] for m in messages[3:5]]
    assert json.loads(messages[2]["tool_calls"][0]["function"]["arguments"]) == {"input": PATCH}


def test_patch_receipt_cannot_cross_a_new_user_request():
    body = request(CUSTOM)
    edit, = answer(body, call({"input": PATCH}))["output"]
    body["input"] = [
        edit, {"role": "user", "content": "New task"},
        {"type": "custom_tool_call_output", "call_id": edit["call_id"], "output": "Success"},
    ]
    messages = server.responses_payload_to_tabby_chat(body)["messages"]
    assert not any(m.get("tool_calls") or m["role"] == "tool" for m in messages)
    assert "unconfirmed" in str(messages)


@pytest.mark.parametrize("error", [
    "Failed to find expected lines in test.py:\nproposed text",
    "apply_patch verification failed: Failed to find context in test.py",
    "Exit code: 1\nWall time: 0.1 seconds\nOutput:\nFailed to find context 'a' in test.py",
])
def test_compacted_patch_failure_has_a_bounded_warning(error):
    user = {"role": "user", "content": "Fix the failing test"}
    orphan = {"type": "custom_tool_call_output", "call_id": "p", "output": error + "\nArbitrary text"}
    messages = server.responses_payload_to_tabby_chat(request(CUSTOM, input=[user, orphan]))["messages"]
    assert [m["role"] for m in messages] == ["system", "user"]
    assert messages[-1] == user
    assert "patch failure" in messages[0]["content"]
    assert "Arbitrary text" not in str(messages)


@pytest.mark.parametrize("break_at", ["user", "developer"])
def test_native_late_result_cannot_belong_to_a_new_turn(break_at):
    body = request(CUSTOM, EXEC)
    first, second = (
        {"type": "function_call", "call_id": name, "name": "exec_command", "arguments": {"cmd": "pwd"}}
        for name in ("first", "second")
    )
    body["input"] = [
        {"role": "user", "content": "Inspect the project"},
        first, {"type": "reasoning"}, second,
        {"type": "function_call_output", "call_id": "second", "output": "/workspace"},
        {"role": break_at, "content": "New request"},
        {"type": "function_call_output", "call_id": "first", "output": "Late receipt"},
    ]
    messages = server.responses_payload_to_tabby_chat(body)["messages"]
    assert [m["role"] for m in messages] == ["system", "user", "assistant", "tool", "user"]
    assert [c["id"] for c in messages[2]["tool_calls"]] == ["second"]
    assert messages[3]["content"] == "/workspace"
    assert "New request" in messages[-1]["content"]
    assert "Late receipt" not in str(messages)
    assert "unconfirmed" in messages[0]["content"]


@pytest.mark.parametrize("kind", ["function", "custom"])
def test_native_ambiguous_call_id_is_never_guessed(kind):
    body = request(CUSTOM, EXEC)
    entry = {"type": "custom_tool_call" if kind == "custom" else "function_call", "call_id": "reused"}
    if kind == "custom":
        entry.update(name="apply_patch", input=PATCH)
    else:
        entry.update(name="exec_command", arguments={"cmd": "pwd"})
    receipt = {"type": entry["type"] + "_output", "call_id": "reused", "output": "Wrong association"}
    body["input"] = [entry, entry, receipt, {"role": "user", "content": "Again"},
                     entry, {**receipt, "output": "Current result"}]
    messages = server.responses_payload_to_tabby_chat(body)["messages"]
    assert "Wrong association" not in str(messages)
    assert [m["content"] for m in messages if m["role"] == "tool"] == ["Current result"]
    assert sum(len(m.get("tool_calls", [])) for m in messages) == 1
    assert "unconfirmed" in str(messages)


def test_native_incomplete_batch_preserves_commentary_and_never_promotes_output():
    shell = {"type": "function_call", "call_id": "a", "name": "exec_command", "arguments": {"cmd": "pwd"}}
    body = request(EXEC, input=[
        {"role": "user", "content": "Look around"},
        {"role": "assistant", "content": "Checking the workspace."},
        shell,
        {"type": "function_call_output", "output": "No id"},
        {"type": "function_call_output", "call_id": "other", "output": "Stray"},
    ])
    messages = server.responses_payload_to_tabby_chat(body)["messages"]
    assert messages[-1] == {"role": "assistant", "content": "Checking the workspace."}
    assert [m["role"] for m in messages] == ["system", "user", "assistant"]
    assert "No id" not in str(messages) and "Stray" not in str(messages)
    assert "unconfirmed" in messages[0]["content"]


@pytest.mark.parametrize("tools", [[], [EXEC]])
@pytest.mark.parametrize("ids, receipt", [
    ({}, "call_1"), ({"id": "fc_1"}, "fc_1"), ({"call_id": 7}, "7"), ({"call_id": "7"}, 7),
])
def test_native_history_never_guesses_missing_or_mistyped_ids(tools, ids, receipt):
    body = request(*tools, input=[
        {"role": "user", "content": "Summarize the result"},
        {"type": "function_call", "name": "exec_command", "arguments": {"cmd": "pwd"}, **ids},
        {"type": "function_call_output", "call_id": receipt, "output": "Mismatched"},
        {"type": "function_call_output", "output": "Detached"},
    ])
    messages = server.responses_payload_to_tabby_chat(body)["messages"]
    assert "Detached" not in str(messages) and "Mismatched" not in str(messages)
    assert "unconfirmed" in messages[0]["content"]
    assert not any(m.get("tool_calls") or m["role"] == "tool" for m in messages)


@pytest.mark.parametrize("key, patch", [(None, PATCH), (" ", PATCH), (9, PATCH), ("p", {})])
def test_unidentified_native_edits_remain_unconfirmed(key, patch):
    body = request(CUSTOM, input=[
        {"role": "user", "content": "Check the edit"},
        {"type": "custom_tool_call", "name": "apply_patch", "call_id": key, "input": patch},
        {"type": "custom_tool_call_output", "call_id": key, "output": "Unrelated success"},
    ])
    messages = server.responses_payload_to_tabby_chat(body)["messages"]
    assert "edit is unconfirmed" in str(messages) and "Unrelated success" not in str(messages)
    assert not any(m.get("tool_calls") or m["role"] == "tool" for m in messages)


def test_tool_free_native_followup_preserves_the_valid_pair_only():
    body = request(input=[
        {"role": "user", "content": "Summarize the result"},
        {"type": "function_call", "name": "exec_command", "arguments": {"cmd": "pwd"}, "call_id": "kept"},
        {"type": "function_call_output", "call_id": "kept", "output": "/workspace"},
        {"type": "function_call_output", "call_id": "extra", "output": "Ignore me"},
    ])
    chat = server.responses_payload_to_tabby_chat(body)
    assert "tools" not in chat
    assert "Ignore me" not in str(chat["messages"])
    assert [m["content"] for m in chat["messages"] if m["role"] == "tool"] == ["/workspace"]


@pytest.mark.parametrize("sequence", ["abAcCB", "abAcBC", "abBcCA", "aAbBcC", "abcCBA"])
def test_overlapping_native_batches_keep_each_result_with_its_call(sequence):
    body = request(CUSTOM, EXEC, parallel_tool_calls=True)
    items = {}
    for key in "abc":
        proposal = call({"input": PATCH}, key=key) if key == "b" else call({"cmd": "pwd"}, "exec_command", key)
        item, = answer(body, proposal)["output"]
        items[key] = item
        items[key.upper()] = {"type": item["type"] + "_output", "call_id": item["call_id"], "output": key}
    body["input"] = [items[key] for key in sequence]
    messages = server.responses_payload_to_tabby_chat(body)["messages"]
    waiting = set()
    results = []
    for message in messages:
        if message["role"] == "tool":
            waiting.remove(message["tool_call_id"])
            results.append(message["content"])
        else:
            assert not waiting
            waiting.update(t["id"] for t in message.get("tool_calls", []))
    assert not waiting and sorted(results) == list("abc")


@pytest.mark.parametrize("finish", ["tool_calls", "length"])
def test_one_bounded_retry_for_incomplete_native_edit(finish, monkeypatch):
    body = request(EXEC, CUSTOM)
    bad = call({"input": PATCH.removesuffix("*** End Patch\n")})
    item, = answer(body, bad, finish=finish)["output"]
    assert item["type"] == "function_call" and item["name"] == "exec_command"
    assert json.loads(item["arguments"]) == {"cmd": server.BOUNDED_PATCH_FEEDBACK}
    assert "sample.py" not in item["arguments"]
    history = [item, {"type": "function_call_output", "call_id": item["call_id"], "output": "Skipped."}]
    assert_blocked(answer({**body, "input": history}, bad, finish=finish))
    corrected, = answer({**body, "input": history}, call({"input": PATCH}))["output"]
    assert corrected["type"] == "custom_tool_call" and corrected["input"] == PATCH
    for limited in (
        request(CUSTOM),
        request(CUSTOM, EXEC, tool_choice={"type": "custom", "name": "apply_patch"}),
        request(CUSTOM, {**EXEC, "parameters": {"required": ["cmd", "other"]}}),
        request(EXEC),
    ):
        assert_blocked(answer(limited, bad, finish=finish))
    for guard in (server.GuardConfig(profile="max_safety"), server.GuardConfig(run_max_tool_calls=0)):
        monkeypatch.setattr(server, "RUNTIME_GUARD_CONFIG", guard)
        assert_blocked(answer(body, bad, finish=finish))


def test_native_reads_use_the_client_output_budget_without_changing_pipeline_status(monkeypatch):
    monkeypatch.setattr(server, "READ_DUMP_GUARD_ENABLED", True)
    for cmd in (
        "cat sample.txt", "cat 'path with spaces/notes.md'", "cat data.json",
        "git diff --stat", "git diff --exit-code", "git diff --stat && false",
        "printf 'git diff is a command'",
    ):
        assert server.sanitize_exec_command(cmd) == cmd
    for unsafe in ("cat *.md", "find . -exec cat {} +"):
        assert server.contains_local_interface_marker(server.sanitize_exec_command(unsafe))
    monkeypatch.setattr(server, "RUNTIME_GUARD_CONFIG", server.GuardConfig(profile="max_safety"))
    assert server.sanitize_exec_command("cat notes.md") == "sed -n '1,220p' notes.md"
    assert server.sanitize_exec_command("git diff --stat").endswith("| head -220")
    monkeypatch.setattr(server, "RUNTIME_GUARD_CONFIG", server.GuardConfig())
    monkeypatch.setattr(server.ProxyHandler, "native_tools", False)
    assert server.sanitize_exec_command("cat notes.md") == "sed -n '1,220p' notes.md"


def test_small_literal_text_write_is_distinct_from_generated_documents(monkeypatch):
    cmd = "cat > report.txt <<'EOT'\ndone\nEOT"
    assert server.sanitize_exec_command(cmd) == cmd
    command = call({"cmd": cmd}, name="exec_command")
    first, = answer(request(EXEC), command)["output"]
    assert json.loads(first["arguments"]) == {"cmd": cmd}
    assert_blocked(answer(request(EXEC, input=[first]), command))
    for other in (
        cmd.replace("'EOT'", "EOT"),
        cmd.replace(".txt", ".csv"),
        cmd.replace("done", "done\nEOT\npwd"),
        cmd.replace("done", "a" * (server.MAX_HEREDOC_COMMAND_CHARS + 1)),
        cmd + "\npwd",
        cmd.removesuffix("\nEOT"),
    ):
        assert server.contains_local_interface_marker(server.sanitize_exec_command(other))
    monkeypatch.setattr(server, "RUNTIME_GUARD_CONFIG", server.GuardConfig(profile="max_safety"))
    assert server.contains_local_interface_marker(server.sanitize_exec_command(cmd))


def test_suppressed_command_gets_one_static_turn_in_balanced_native_mode(monkeypatch):
    body = request(CUSTOM, EXEC)
    blocked = call({"cmd": "cat > report.md <<'EOT'\nprivate fixture\nEOT"}, name="exec_command")
    recovery, = answer(body, blocked)["output"]
    assert recovery["type"] == "function_call" and recovery["name"] == "exec_command"
    args = json.loads(recovery["arguments"])
    assert set(args) == {"cmd"} and args["cmd"].startswith("printf ") and "skipped" in args["cmd"]
    assert "private fixture" not in args["cmd"] and "LOCAL_MODEL_" not in args["cmd"]
    retry = {**body, "input": [recovery]}
    assert_blocked(answer(retry, blocked))
    assert answer(retry, call({"input": PATCH}))["output"][0]["type"] == "custom_tool_call"
    assert_blocked(answer(body, call({"cmd": "echo LOCAL_MODEL_TOOL_CALL_TOO_LARGE"}, name="exec_command")))
    for config in (server.GuardConfig(profile="max_safety"), server.GuardConfig(run_max_tool_calls=0)):
        monkeypatch.setattr(server, "RUNTIME_GUARD_CONFIG", config)
        assert_blocked(answer(body, blocked))


@pytest.mark.parametrize("source", ["print(open('sample.json').read())", "open('sample.json', 'w').write('data')"])
def test_short_text_heredoc_explains_restriction_and_shares_feedback_budget(source):
    body = request(CUSTOM, EXEC)
    command = f"python3 <<'PY'\n{source}\nPY"
    blocked = call({"cmd": command}, "exec_command")
    notice, = answer(body, blocked)["output"]
    args = json.loads(notice["arguments"])
    assert "text or data file" in args["cmd"] and "direct read" in args["cmd"] and "apply_patch" in args["cmd"]
    assert "heredoc" in args["cmd"] and "even on a read" in args["cmd"]
    assert "Reuse the values" in args["cmd"] and len(shlex.split(args["cmd"])) == 3
    assert "smaller" not in args["cmd"] and "sample.json" not in args["cmd"]
    assert "oversized" not in server.sanitize_exec_command(command)
    assert_blocked(answer(body, call(args, "exec_command")))
    pending = {**body, "input": [notice]}
    assert_blocked(answer(pending, call({"cmd": "echo complete"}, "exec_command"), finish="length"))
    assert_blocked(answer(pending, call({"input": "incomplete"})))
    assert answer(pending, call({"input": PATCH}))["output"][0]["type"] == "custom_tool_call"


@pytest.mark.parametrize("first_command", [
    "python3 <<'PY'\n# " + "a" * 3600 + "\nprint(open('private.csv').read())\nPY",
    "sed -i s/a/b/ private.csv",
], ids=["size", "csv-edit"])
def test_new_data_constraint_after_size_notice_can_recover_once(first_command, monkeypatch):
    monkeypatch.setattr(server, "MAX_HEREDOC_COMMAND_CHARS", 3500)
    body = request(EXEC, CUSTOM)
    first, = answer(body, call({"cmd": first_command}, "exec_command", "size"))["output"]
    command = json.loads(first["arguments"])["cmd"]
    assert command == server.BOUNDED_COMMAND_FEEDBACK
    ok = (
        "Chunk ID: ef13bc\nWall time: 0.01 seconds\nProcess exited with code 0\n"
        "Original token count: 30\nOutput:\n"
    )
    receipt = {"type": "function_call_output", "call_id": "size", "output": ok + shlex.split(command)[-1] + "\n"}
    shorter = call({"cmd": "python3 <<'PY'\nprint(open('private.csv').read())\nPY"}, "exec_command", "data")

    def retry(items):
        return answer({**body, "input": items}, shorter)

    correction, = retry([first, receipt])["output"]
    assert correction["type"] == "function_call" and correction["name"] == "exec_command"
    assert json.loads(correction["arguments"]) == {"cmd": server.BOUNDED_TEXT_FEEDBACK}
    assert "private.csv" not in json.dumps(correction)
    ack = {**receipt, "call_id": "data", "output": ok + shlex.split(server.BOUNDED_TEXT_FEEDBACK)[-1] + "\n"}
    history = [first, receipt, correction, ack]
    assert_blocked(answer({**body, "input": history}, call(shorter["function"]["arguments"], "exec_command", "again")))
    patch, = answer({**body, "input": history}, call({"input": PATCH}, key="fix"))["output"]
    assert patch["type"] == "custom_tool_call" and patch["input"].strip() == PATCH.strip()
    history.extend([patch, {"type": "custom_tool_call_output", "call_id": "fix", "output": "Done!"}])
    check, = answer({**body, "input": history}, call({"cmd": "cat sample.py"}, "exec_command", "check"))["output"]
    assert json.loads(check["arguments"])["cmd"] == "cat sample.py"
    assert_blocked(answer({**body, "input": [first, receipt]}, call({"cmd": first_command}, "exec_command", "again")))
    pending = {**first, "call_id": "pending", "arguments": json.dumps({"cmd": "cat example.py"})}
    completed = {"type": "function_call_output", "call_id": "pending", "output": ok + "example\n"}
    other = {"type": "custom_tool_call", "name": "other", "input": "check", "call_id": "custom"}
    result = {"type": "custom_tool_call_output", "call_id": "custom", "output": "done"}
    for settled in ([pending, completed], [other, result], [other, {"role": "user", "content": "new task"}]):
        notice, = retry([*settled, first, receipt])["output"]
        assert json.loads(notice["arguments"])["cmd"] == server.BOUNDED_TEXT_FEEDBACK
    for bad in (
        [first], [first, receipt, receipt], [first, {**receipt, "call_id": "other"}],
        [first, {**receipt, "type": "custom_tool_call_output"}],
        [first, {**receipt, "output": ok + "Command skipped by the local bridge."}],
        [first, {**receipt, "output": receipt["output"] + "extra"}],
        [first, {**receipt, "output": receipt["output"] + "\n"}],
        [first, {**receipt, "output": receipt["output"].replace("Output:\n", "Output:\n ")}],
        [first, {**receipt, "output": receipt["output"].replace("code 0", "code 1")}],
        [pending, first, receipt], [first, receipt, pending],
        [pending, first, completed, receipt], [other, first, receipt], [first, receipt, other],
        [other, first, receipt, result], [other, {**result, "type": "function_call_output"}, first, receipt],
        [first, receipt, other, result],
    ):
        assert_blocked(retry(bad))
    assert_blocked(answer({**request(CUSTOM), "input": [first, receipt]}, shorter))
    monkeypatch.setattr(server, "RUNTIME_GUARD_CONFIG", server.GuardConfig(run_max_tool_calls=1))
    assert_blocked(retry([first, receipt]))
    monkeypatch.setattr(server, "RUNTIME_GUARD_CONFIG", server.GuardConfig(run_max_tool_calls=2))
    notice, = retry([first, receipt])["output"]
    assert json.loads(notice["arguments"])["cmd"] == server.BOUNDED_TEXT_FEEDBACK
    monkeypatch.setattr(server, "TURN_TOOL_CALL_CAP", 1)
    assert_blocked(retry([first, receipt]))


@pytest.mark.parametrize("next_tool", ["exec_command", "apply_patch"])
def test_second_notice_requires_a_new_completed_inspection(monkeypatch, next_tool):
    body = request(CUSTOM, EXEC)
    blocked = call({"cmd": "cat > report.md <<'EOT'\nprivate fixture\nEOT"}, name="exec_command")
    first, = answer(body, blocked)["output"]
    marker = json.loads(first["arguments"])["cmd"]
    assert marker == server.BOUNDED_TEXT_FEEDBACK
    check, = answer(body, call({"cmd": "cat file.py"}, name="exec_command", key="r"))["output"]
    ok = "Process exited with code 0\nOutput:\n"
    acknowledged = {"type": "function_call_output", "call_id": first["call_id"], "output": ok + "Command skipped"}
    read = {"type": "function_call_output", "call_id": "r", "output": ok + "new information"}
    clipped = call('{"cmd":"private partial', name=next_tool)

    def proposed(items):
        return answer({**body, "input": items}, clipped, finish="length")

    progress = [first, acknowledged, check, read]
    retry, = proposed(progress)["output"]
    expected = server.BOUNDED_COMMAND_FEEDBACK if next_tool == "exec_command" else server.BOUNDED_PATCH_FEEDBACK
    assert retry["type"] == "function_call" and retry["name"] == "exec_command"
    assert json.loads(retry["arguments"]) == {"cmd": expected}
    assert "private" not in str(retry)
    probe = {**check, "arguments": json.dumps({"cmd": "python3 <<'PY'\nprint(42)\nPY"})}
    assert proposed([first, acknowledged, probe, read])["output"][0]["type"] == "function_call"
    for unproven in (
        [first, check, acknowledged, read], [first, check, read], progress[:-1],
        [*progress, check], [*progress, read], [*progress[:-1], {**read, "call_id": "other"}],
        [*progress[:-1], {**read, "type": "custom_tool_call_output"}],
        [*progress[:-1], {**read, "output": "Process exited with code 1\nOutput:\n" + ok}],
        [*progress[:-1], {**read, "output": "Process running with session ID 20\nOutput:\n" + ok}],
        [*progress[:-1], {**read, "output": ok}],
        [first, {**acknowledged, "output": "Skipped."}, check, read],
        [first, acknowledged, {**check, "arguments": json.dumps({"cmd": server.DUPLICATE_READ_FEEDBACK})}, read],
        [first, acknowledged, {**check, "arguments": '{"cmd":"echo change > file"}'}, read],
        [{**check, "call_id": "prior"}, {**read, "call_id": "prior"}, *progress],
        [*progress, retry, {**acknowledged, "call_id": retry["call_id"]},
         {**check, "call_id": "c", "arguments": '{"cmd":"cat another.py"}'}, {**read, "call_id": "c"}],
    ):
        assert_blocked(proposed(unproven))
    with monkeypatch.context() as env:
        env.setattr(server, "TURN_TOOL_CALL_CAP", 2)
        assert_blocked(proposed(progress))
    with monkeypatch.context() as env:
        env.setattr(server, "RUNTIME_GUARD_CONFIG", server.GuardConfig(profile="max_safety"))
        assert_blocked(proposed(progress))


@pytest.mark.parametrize("command", [
    "python3 <<'PY'\nprint(open('sample.json').read())\nPY",
    "python3 <<'PY'\n# " + "x" * 3600 + "\nprint(open('sample.json').read())\nPY",
], ids=["text", "size"])
def test_malformed_patch_after_acknowledged_command_notice_gets_format_help_once(monkeypatch, command):
    monkeypatch.setattr(server, "MAX_HEREDOC_COMMAND_CHARS", 3500)
    body = request(EXEC, CUSTOM)
    rejected = call({"cmd": command}, "exec_command", "one")
    first, = answer(body, rejected)["output"]
    expected = server.BOUNDED_COMMAND_FEEDBACK if len(command) > 3500 else server.BOUNDED_TEXT_FEEDBACK
    assert json.loads(first["arguments"]) == {"cmd": expected}
    message = shlex.split(json.loads(first["arguments"])["cmd"])[-1]
    ok = "Process exited with code 0\nOutput:\n"
    ack = {"type": "function_call_output", "call_id": "one", "output": ok + message + "\n"}
    malformed = call({"input": "*** Add File: private.py\nprint(2)\n"}, key="two")

    def propose(items):
        return answer({**body, "input": items}, malformed)

    retry, = propose([first, ack])["output"]
    assert retry["name"] == "exec_command" and retry["call_id"] == "two"
    marker = json.loads(retry["arguments"])["cmd"]
    assert marker == server.BOUNDED_PATCH_FEEDBACK and "*** Begin Patch" in marker and "+" in marker
    assert "private.py" not in marker and "print(2)" not in marker
    read, = answer(body, call({"cmd": "cat file.py"}, "exec_command", "read"))["output"]
    for invalid in (
        [first], [first, ack, ack], [first, {**ack, "call_id": "wrong"}],
        [first, {**ack, "output": ack["output"] + "extra"}], [first, {**ack, "output": ok + "Command skipped"}],
        [first, {**ack, "output": ack["output"] + "\n"}], [first, {**ack, "output": ok + " " + message}],
        [first, {**ack, "output": ack["output"].replace("code 0", "code 1")}],
        [read, first, ack], [first, ack, read], [first, ack, retry, {**ack, "call_id": "two"}],
    ):
        assert_blocked(propose(invalid))
    fixed = call({"input": PATCH}, key="three")
    assert answer({**body, "input": [first, ack, retry, {**ack, "call_id": "two"}]}, fixed)["output"][0]["type"] == "custom_tool_call"
    monkeypatch.setattr(server, "TURN_TOOL_CALL_CAP", 1)
    assert_blocked(propose([first, ack]))


def test_restricted_verification_after_confirmed_patch_gets_file_guidance(monkeypatch):
    body = request(EXEC, CUSTOM)
    edit = PATCH.replace("sample.py", "sample.csv")
    bad = call({"input": edit.removesuffix("*** End Patch\n")}, key="one")
    first, = answer(body, bad)["output"]
    assert json.loads(first["arguments"])["cmd"] == server.BOUNDED_PATCH_FEEDBACK
    ok = "Process exited with code 0\nOutput:\n"
    message = shlex.split(server.BOUNDED_PATCH_FEEDBACK)[-1]
    ack = {"type": "function_call_output", "call_id": "one", "output": ok + message + "\n"}
    patch, = answer({**body, "input": [first, ack]}, call({"input": edit}, key="edit"))["output"]
    saved = {"type": "custom_tool_call_output", "call_id": "edit",
             "output": "Exit code: 0\nWall time: 0 seconds\nOutput:\nSuccess. Updated the following files:\nA sample.csv\n"}
    history = [first, ack, patch, saved]

    def attempt(items):
        check = call({"cmd": "python3 <<'PY'\nprint(open('sample.csv').read())\nPY"}, "exec_command", "two")
        return answer({**body, "input": items}, check)

    notice, = attempt(history)["output"]
    assert notice["type"] == "function_call" and notice["call_id"] == "two"
    assert json.loads(notice["arguments"]) == {"cmd": server.BOUNDED_TEXT_FEEDBACK}
    assert "sample.csv" not in str(notice)
    done = {**ack, "call_id": "two", "output": ok + shlex.split(server.BOUNDED_TEXT_FEEDBACK)[-1] + "\n"}
    progressed = [*history, notice, done]
    assert_blocked(attempt(progressed))
    read, = answer({**body, "input": progressed}, call({"cmd": "cat sample.csv"}, "exec_command", "read"))["output"]
    assert json.loads(read["arguments"]) == {"cmd": "cat sample.csv"}
    pending = {**read, "call_id": "pending"}
    for invalid in (
        [first, ack], history[:-1], [patch, saved, first, ack], [first, patch, ack, saved],
        [first, ack, patch, {**saved, "call_id": "other"}], [*history, saved], [*history, pending],
        [pending, *history], [first, ack, pending, patch, saved],
        [first, {**ack, "output": ok + "skipped"}, patch, saved], [first, ack, ack, patch, saved],
        [first, ack, patch, {**saved, "type": "function_call_output"}],
        [first, ack, patch, {**saved, "output": saved["output"].replace("code: 0", "code: 1")}],
        [first, ack, patch, {**saved, "output": "Exit code: 0\nOutput:\npending"}],
    ):
        assert_blocked(attempt(invalid))
    monkeypatch.setattr(server, "RUNTIME_GUARD_CONFIG", server.GuardConfig(run_max_tool_calls=2))
    assert_blocked(attempt(history))
    monkeypatch.setattr(server, "RUNTIME_GUARD_CONFIG", server.GuardConfig(profile="max_safety"))
    assert_blocked(attempt(history))


def test_second_clipped_command_follows_a_confirmed_patch_only(monkeypatch):
    body = request(EXEC, CUSTOM)
    clipped = call('{"cmd":"private fragment', "exec_command", "one")
    first, = answer(body, clipped, finish="length")["output"]
    ack = {"type": "function_call_output", "call_id": "one",
           "output": "Process exited with code 0\nOutput:\nCommand skipped by the local bridge.\n"}
    patch, = answer(body, call({"input": PATCH}, key="edit"))["output"]
    saved = {"type": "custom_tool_call_output", "call_id": "edit",
             "output": "Exit code: 0\nOutput:\nSuccess. Updated the following files:\nA sample.py\n"}

    def attempt(items):
        retry = call('{"cmd":"another private fragment', "exec_command", "two")
        return answer({**body, "input": items}, retry, finish="length")

    items = [first, ack, patch, saved]
    retry, = attempt(items)["output"]
    assert retry["name"] == "exec_command" and retry["call_id"] == "two"
    assert "private" not in retry["arguments"] and "delivery" in retry["arguments"]
    for invalid in (
        [first, ack], [first, ack, patch], [patch, saved, first, ack], [patch, first, ack, saved],
        [*items, saved], [*items, retry, {**ack, "call_id": "two"}],
        [first, ack, patch, {**saved, "type": "function_call_output"}],
        [first, ack, patch, {**saved, "output": saved["output"].replace("code: 0", "code: 1")}],
    ):
        assert_blocked(attempt(invalid))
    monkeypatch.setattr(server, "TURN_TOOL_CALL_CAP", 2)
    assert_blocked(attempt(items))


def test_clipped_patch_after_edit_and_shell_notice_gets_one_fixed_correction(monkeypatch):
    body = request(EXEC, CUSTOM)
    edit, = answer(body, call({"input": PATCH}))["output"]
    saved = {"type": "custom_tool_call_output", "call_id": edit["call_id"],
             "output": "Exit code: 0\nOutput:\nSuccess. Updated the following files:\nA sample.py\n"}
    validation, = answer(body, call({"cmd": "python3 -m py_compile sample.py"}, "exec_command", "v"))["output"]
    ok = {"type": "function_call_output", "call_id": "v", "output": "Process exited with code 0\nOutput:\n"}
    shell = call({"cmd": "echo " + "x" * server.MAX_EXEC_COMMAND_CHARS}, "exec_command", "b")
    first, = answer(body, shell)["output"]
    assert json.loads(first["arguments"]) == {"cmd": server.BOUNDED_COMMAND_FEEDBACK}
    ack = {**ok, "call_id": "b", "output": ok["output"] + "Command skipped by the local bridge.\n"}
    base = [edit, saved, validation, ok]
    progress = [*base, first, ack]
    fragment = call({"input": PATCH.replace("sample.py", "private_fragment.py")}, key="partial")

    def propose(items):
        return answer({**body, "input": items}, fragment, finish="length")

    retry, = propose(progress)["output"]
    assert retry["type"] == "function_call" and retry["name"] == "exec_command"
    assert "private_fragment" not in retry["arguments"] and "current diff" in retry["arguments"]
    args = json.loads(retry["arguments"])
    assert set(args) == {"cmd"} and args["cmd"].startswith("printf ")
    # A confirmed switch of tool and failure kind is sufficient. No
    # claim about a prior edit or its contents appears in this notice.
    for items in ([first, ack], [edit, saved, first, ack]):
        assert json.loads(propose(items)["output"][0]["arguments"]) == args
    assert_blocked(answer(body, call(args, "exec_command")))
    assert_blocked(answer({**body, "input": progress}, shell))
    assert_blocked(answer({**body, "input": progress}, call({"input": "bad patch"})))
    after = [*progress, retry, {**ack, "call_id": retry["call_id"]}]
    assert_blocked(propose(after))
    assert_blocked(answer({**body, "input": after}, shell))
    repeated = call({"cmd": "  " + server.BOUNDED_PATCH_FEEDBACK + "\n"}, "exec_command")
    assert_blocked(answer({**body, "input": after}, repeated))
    new = call({"input": PATCH.replace("sample.py", "another.py")})
    assert answer({**body, "input": after}, new)["output"][0]["type"] == "custom_tool_call"
    different = {**first, "arguments": json.dumps({"cmd": server.BOUNDED_PATCH_FEEDBACK})}
    for items in (
        progress[:-1], [edit, first, saved, ack], [*base, different, ack],
        [*base, first, {**ack, "output": ok["output"] + "Other output"}],
        [*base, first, {**ack, "output": "Process exited with code 1\n" + ack["output"]}],
        [*base, first, {**ack, "output": "Process exited with code 1\nOutput:\nfailed"}],
        [*base, first, ack, ack], [*base, first, ack, {**validation, "call_id": "pending"}],
        [*base, first, {"type": "custom_tool_call", "call_id": "during", "name": "apply_patch", "input": PATCH}, ack],
    ):
        assert_blocked(propose(items))
    reset = [*after, {"type": "message", "role": "user", "content": "New task"}]
    assert json.loads(propose(reset)["output"][0]["arguments"]) == {"cmd": server.BOUNDED_PATCH_FEEDBACK}
    monkeypatch.setattr(server, "TURN_TOOL_CALL_CAP", 3)
    assert_blocked(propose(progress))


def test_directory_setup_repeat_skips_the_command_once_after_a_confirmed_listing(monkeypatch):
    monkeypatch.delenv("CODEX_TEXTGEN_READ_LOOP_THRESHOLD", raising=False)
    monkeypatch.delenv("CODEX_TEXTGEN_READ_LOOP_WINDOW", raising=False)
    body = request(EXEC, CUSTOM)
    cmd = "mkdir -p /app/build && ls -la /app/build"
    setup = call({"cmd": cmd}, "exec_command", "init")
    first, = answer(body, setup)["output"]
    result = {"type": "function_call_output", "call_id": "init",
              "output": "Process exited with code 0\nOutput:\ntotal 0\n"}
    other, = answer(body, call({"cmd": "mkdir -p other"}, "exec_command", "c"))["output"]
    history = [first, result, other, {**result, "call_id": "c"}]
    retry, = answer({**body, "input": history}, setup)["output"]
    assert retry["type"] == "function_call" and retry["name"] == "exec_command"
    args = json.loads(retry["arguments"])
    assert args == {"cmd": server.RECOVERY_FEEDBACK["directory"]}
    assert "mkdir" not in args["cmd"] and "/app" not in args["cmd"]
    after = {**body, "input": [*history, retry]}
    assert_blocked(answer(after, setup))
    assert_blocked(answer(body, call(args, "exec_command")))
    assert answer(after, call({"input": PATCH}))["output"][0]["type"] == "custom_tool_call"
    for items in ([first], [result, first], [first, result, result], [first, first, result],
                  [first, {**result, "call_id": "c"}], [first, {**result, "type": "custom_tool_call_output"}],
                  [first, {**result, "output": "Process exited with code 1\nOutput:\n" + result["output"]}]):
        assert_blocked(answer({**body, "input": items}, setup))
    for risky in (
        cmd + " && touch file", cmd + " > result", cmd.replace("-la", "-R"),
        cmd.replace("/app/build", "$OUT"), cmd.replace("-p", "-m 777 -p"), "mkdir -p /app/build && rm target",
    ):
        proposal = call({"cmd": risky}, "exec_command", "init")
        prior = {**first, "arguments": json.dumps({"cmd": risky})}
        assert_blocked(answer({**body, "input": [prior, result]}, proposal))
    with monkeypatch.context() as env:
        env.setattr(server, "TURN_TOOL_CALL_CAP", 2)
        assert_blocked(answer({**body, "input": history}, setup))
    monkeypatch.setattr(server, "RUNTIME_GUARD_CONFIG", server.GuardConfig(profile="max_safety"))
    assert_blocked(answer({**body, "input": history}, setup))


def test_recovery_commands_respect_the_last_turn_slot(monkeypatch):
    body = request(EXEC)
    check = call({"cmd": "git status --short"}, "exec_command", "status")
    monkeypatch.setattr(server, "TURN_TOOL_CALL_CAP", 1)
    warning, accepted = answer(body, check, check)["output"]
    assert warning["type"] == "message" and "tool-call cap exceeded" in warning["content"][0]["text"]
    assert accepted["type"] == "function_call"
    assert json.loads(accepted["arguments"])["cmd"] == "git status --short"
    retry = {**body, "input": [accepted]}
    assert_blocked(answer(retry, check))
    monkeypatch.setattr(server, "TURN_TOOL_CALL_CAP", 0)
    notice, = answer(retry, check)["output"]
    assert "DUPLICATE_READ_ALREADY_DONE" in notice["arguments"]
    monkeypatch.setattr(server, "RUNTIME_GUARD_CONFIG", server.GuardConfig(run_max_tool_calls=1))
    assert_blocked(answer(retry, check))


def test_directory_check_accepts_empty_listing_but_never_borrows_another_workdir(monkeypatch):
    monkeypatch.delenv("CODEX_TEXTGEN_READ_LOOP_THRESHOLD", raising=False)
    monkeypatch.delenv("CODEX_TEXTGEN_READ_LOOP_WINDOW", raising=False)
    cmd = "mkdir -p build && ls build"
    item = call({"cmd": cmd, "workdir": "/workspace"}, "exec_command", "dir")
    body = request(EXEC)
    first, = answer(body, item)["output"]
    result = {"type": "function_call_output", "call_id": "dir",
              "output": "Process exited with code 0\nOutput:\n"}
    history = {**body, "input": [first, result]}
    notice, = answer(history, item)["output"]
    assert json.loads(notice["arguments"]) == {"cmd": server.RECOVERY_FEEDBACK["directory"]}
    assert_blocked(answer({**body, "input": [first, result, notice]}, item))
    assert_blocked(answer({**body, "input": [first, {**result, "output": "Process exited with code 0"}]}, item))
    separate = call({"cmd": cmd, "workdir": "/workspace "}, "exec_command", "other")
    normal, = answer(history, separate)["output"]
    assert json.loads(normal["arguments"]) == {"cmd": cmd, "workdir": "/workspace "}


def test_repeated_inline_check_returns_one_actionable_notice(monkeypatch):
    monkeypatch.delenv("CODEX_TEXTGEN_READ_LOOP_THRESHOLD", raising=False)
    monkeypatch.delenv("CODEX_TEXTGEN_READ_LOOP_WINDOW", raising=False)
    body = request(EXEC, CUSTOM)
    cmd = "python3 - <<'PY'\nprint('sample ->', 3)\nPY"
    check = call({"cmd": cmd}, "exec_command", "probe")
    initial, = answer(body, check)["output"]
    result = {"type": "function_call_output", "call_id": "probe",
              "output": "Process exited with code 0\nOutput:\nsample -> 3\n"}
    body["input"] = [initial, result]
    notice, = answer(body, check)["output"]
    args = json.loads(notice["arguments"])
    assert "DUPLICATE_READ_ALREADY_DONE:" in args["cmd"]
    assert "previous result" in args["cmd"] and "requested change" in args["cmd"]
    assert "sample" not in args["cmd"] and "python3" not in args["cmd"]
    assert_blocked(answer(body, call(args, "exec_command")))
    after = {**body, "input": [*body["input"], notice]}
    assert_blocked(answer(after, check))
    assert answer(after, call({"input": PATCH}))["output"][0]["type"] == "custom_tool_call"


@pytest.mark.parametrize("checkout", ["before", "between", "none"])
def test_interleaved_check_notices_are_scoped_to_the_repeated_command(monkeypatch, checkout):
    monkeypatch.delenv("CODEX_TEXTGEN_READ_LOOP_THRESHOLD", raising=False)
    monkeypatch.delenv("CODEX_TEXTGEN_READ_LOOP_WINDOW", raising=False)
    body = request(EXEC, CUSTOM, input=[])
    checks = [call({"cmd": f"python3 - <<'PY'\nprint('sample ->', {n})\nPY"}, "exec_command", "probe")
              for n in (3, 4)]

    def receipt(item):
        return {"type": "function_call_output", "call_id": item["call_id"],
                "output": "Process exited with code 0\nOutput:\nresult\n"}

    for check in checks:
        original, = answer(body, check)["output"]
        body["input"].extend([original, receipt(original)])
    change = call({"cmd": "git checkout -b feature && git status --short --branch"}, "exec_command", "switch")
    switch, = answer(body, change)["output"]
    if checkout == "before":
        body["input"].extend([switch, receipt(switch)])
    first, = answer(body, checks[0])["output"]
    assert json.loads(first["arguments"]) == {"cmd": server.RECOVERY_FEEDBACK["intervening" if checkout == "before" else "check"]}
    # A pending, failed or legacy notice is ambiguous, even for a different command.
    for extra in ([first], [first, {**receipt(first), "output": "Process exited with code 1\nOutput:\nerror"}],
                  [first, {**receipt(first), "output": "Process exited with code 0\nProcess exited with code 1\nOutput:\nok"}],
                  [first, switch, receipt(first), receipt(switch)],
                  [{**first, "call_id": "old_recovery"}, {**receipt(first), "call_id": "old_recovery"}]):
        assert_blocked(answer({**body, "input": [*body["input"], *extra]}, checks[1]))
    body["input"].extend([first, receipt(first)])
    if checkout == "between":
        body["input"].extend([switch, receipt(switch)])
    assert_blocked(answer(body, checks[0]))
    other, = answer(body, checks[1])["output"]
    assert json.loads(other["arguments"]) == {"cmd": server.RECOVERY_FEEDBACK["check" if checkout == "none" else "intervening"]}
    assert other["call_id"] != first["call_id"]
    body["input"].extend([other, receipt(other)])
    for check in checks:
        assert_blocked(answer(body, check))
    assert answer(body, call({"input": PATCH}))["output"][0]["type"] == "custom_tool_call"


def test_confirmed_file_read_notice_does_not_consume_python_check_correction(monkeypatch):
    monkeypatch.delenv("CODEX_TEXTGEN_READ_LOOP_THRESHOLD", raising=False)
    monkeypatch.delenv("CODEX_TEXTGEN_READ_LOOP_WINDOW", raising=False)
    body = request(EXEC, input=[])
    check = call({"cmd": "python3 - <<'PY'\nprint(' -> ', 2)\nPY"}, "exec_command", "probe")
    read = call({"cmd": "cat a"}, "exec_command", "read")
    for proposal in (check, read, read):
        item, = answer(body, proposal)["output"]
        body["input"].extend([item, {"type": "function_call_output", "call_id": item["call_id"],
                                    "output": "Process exited with code 0\nOutput:\nresult\n"}])
    assert json.loads(item["arguments"]) == {"cmd": server.DUPLICATE_READ_FEEDBACK}
    unknown = "call_check_" + "0" * 24
    missing = [*body["input"][:-2], *[{**x, "call_id": unknown} for x in body["input"][-2:]]]
    assert_blocked(answer({**body, "input": missing}, check))
    notice, = answer(body, check)["output"]
    assert json.loads(notice["arguments"]) == {"cmd": server.RECOVERY_FEEDBACK["check"]}
    assert_blocked(answer({**body, "input": [*body["input"], notice]}, check))


def test_different_duplicate_read_notices_do_not_trigger_global_loop(monkeypatch):
    monkeypatch.delenv("CODEX_TEXTGEN_READ_LOOP_THRESHOLD", raising=False)
    monkeypatch.delenv("CODEX_TEXTGEN_READ_LOOP_WINDOW", raising=False)
    body = request(EXEC, CUSTOM, input=[])
    reads = [call({"cmd": f"cat file{n}.py"}, "exec_command", "same_model_id") for n in range(6)]

    def record(proposal):
        item, = answer(body, proposal)["output"]
        body["input"].extend([item, {"type": "function_call_output", "call_id": item["call_id"],
                                    "output": "Process exited with code 0\nOutput:\nresult\n"}])
        return json.loads(item["arguments"])["cmd"]

    for proposal in reads:
        assert record(proposal).startswith("cat ")
    for proposal in reads:
        assert record(proposal) == server.DUPLICATE_READ_FEEDBACK
    guard = server.RuntimeGuard(server.runtime_guard_config())
    assert guard.evaluate_history(body["input"]).action == server.GuardAction.ALLOW
    assert len({item["call_id"] for item in body["input"]}) == 12
    assert answer(body, call({"input": PATCH}))["output"][0]["type"] == "custom_tool_call"
    with monkeypatch.context() as env:
        env.setattr(server, "TURN_TOOL_CALL_CAP", 12)
        assert_blocked(answer(body, call({"input": PATCH})))
    # A sixth request for one read must still stop, even across unrelated work.
    for proposal in (reads[0], reads[1], reads[0], reads[2], reads[0], reads[3], reads[0]):
        assert record(proposal) == server.DUPLICATE_READ_FEEDBACK
    decision = guard.evaluate_history(body["input"])
    assert decision.loop_type.value == "global_tool_call_duplicate" and decision.observed == 6


def intervening_work(cmd="python3 - << 'PY'\nimport json\nprint(' -> ', json.loads('true'))\nPY"):
    receipt = "Process exited with code 0\nOutput:\nresult\n"
    commands = (cmd, "cat sample.txt", "git checkout -b feature && git status --short --branch",
                "python3 - <<'PY'\nprint(4)\nPY")
    history = []
    for i, source in enumerate(commands):
        history.extend([
            {"type": "function_call", "name": "exec_command", "call_id": str(i),
             "arguments": json.dumps({"cmd": source, "workdir": "/app"})},
            {"type": "function_call_output", "call_id": str(i), "output": receipt},
        ])
    return history, call({"cmd": cmd, "workdir": "/app"}, "exec_command", "next")


def test_one_notice_for_completed_check_across_intervening_work(monkeypatch):
    monkeypatch.delenv("CODEX_TEXTGEN_READ_LOOP_THRESHOLD", raising=False)
    monkeypatch.delenv("CODEX_TEXTGEN_READ_LOOP_WINDOW", raising=False)
    history, retry = intervening_work()
    body = request(EXEC, CUSTOM, input=history)
    notice, = answer(body, retry)["output"]
    assert notice["type"] == "function_call" and notice["name"] == "exec_command"
    assert json.loads(notice["arguments"]) == {"cmd": server.RECOVERY_FEEDBACK["intervening"]}
    assert "may be stale" in notice["arguments"] and "python" not in notice["arguments"]
    assert_blocked(answer(body, call(json.loads(notice["arguments"]), "exec_command")))
    pending = {**body, "input": [*history, notice]}
    assert_blocked(answer(pending, retry))
    again = {**body, "input": [*history, notice, {**history[1], "call_id": notice["call_id"]}]}
    assert_blocked(answer(again, retry))
    assert answer(again, call({"input": PATCH}))["output"][0]["type"] == "custom_tool_call"
    monkeypatch.setattr(server, "TURN_TOOL_CALL_CAP", 4)
    assert_blocked(answer(body, retry))


def test_intervening_work_needs_serial_complete_shell_receipts(monkeypatch):
    history, retry = intervening_work()
    pending = {"type": "custom_tool_call", "name": "apply_patch", "call_id": "prior", "input": PATCH}
    for trace in (
        [pending, *history],
        [{**history[0], "call_id": "prior", "arguments": {"cmd": "echo value > file"}}, *history],
        history[:-1],
        [history[0], history[2], history[1], *history[3:]],
        [*history[:5], history[6], history[5], history[7]],
        [history[0], {**history[1], "output": "Process exited with code 0\nOutput:\n"}, *history[2:]],
        [*history[:4], history[1], *history[4:]],
        [*history[:4], {**history[1], "call_id": "other"}, *history[4:]],
        [*history[:5], {**history[5], "output": "Process exited with code 1\nOutput:\nfailed"}, *history[6:]],
        [*history[:5], {**history[5], "output": "Process exited with code 0\nProcess exited with code 1\nOutput:\nok"}, *history[6:]],
        [*history[:5], {**history[5], "output": "Process exited with code 0\nOutput:\nfatal: failed"}, *history[6:]],
    ):
        assert_blocked(answer(request(EXEC, input=trace), retry))
    monkeypatch.setenv("CODEX_TEXTGEN_READ_LOOP_WINDOW", "15")
    assert_blocked(answer(request(EXEC, input=history), retry))
    monkeypatch.delenv("CODEX_TEXTGEN_READ_LOOP_WINDOW")
    monkeypatch.setattr(server, "RUNTIME_GUARD_CONFIG", server.GuardConfig(profile="max_safety"))
    assert_blocked(answer(request(EXEC, input=history), retry))


def test_intervening_correction_never_replays_a_write_or_changes_arguments():
    for cmd in ("cat > sample.txt <<'END'\nvalue\nEND", "python3 - <<'PY'\nprint(open('out', 'w'))\nPY"):
        history, retry = intervening_work(cmd)
        assert_blocked(answer(request(EXEC, input=history), retry))
    history, retry = intervening_work()
    changed = {**retry["function"]["arguments"], "yield_time_ms": 10}
    assert_blocked(answer(request(EXEC, input=history), call(changed, "exec_command")))


@pytest.mark.parametrize("mode", ["exec", "eval"])
def test_completed_compile_mode_is_data_only_for_a_repeat_notice(mode, monkeypatch):
    cmd = (
        "python3 - <<'PY'\n"
        "for sample in ['#include <stdio.h>', '2 > 1']:\n"
        "    try:\n"
        f"        compile(sample, '<probe>', '{mode}')\n"
        "        print('ok')\n"
        "    except SyntaxError as exc:\n"
        "        print(exc)\nPY"
    )
    history, retry = intervening_work(cmd)
    notice, = answer(request(EXEC, input=history), retry)["output"]
    assert json.loads(notice["arguments"]) == {"cmd": server.RECOVERY_FEEDBACK["intervening"]}
    assert not server.printed_python_check(cmd)
    assert_blocked(answer(request(EXEC, input=history[:-1]), retry))
    assert_blocked(answer(request(EXEC, input=[*history, notice]), retry))
    for extra in ("exec(sample)", "eval(sample)", "run = exec", "open('out', 'w')", "out.write(sample)"):
        calls, again = intervening_work(cmd.removesuffix("PY") + extra + "\nPY")
        assert_blocked(answer(request(EXEC, input=calls), again))
    monkeypatch.setattr(server, "MAX_HEREDOC_COMMAND_CHARS", len(cmd) - 1)
    assert "oversized" in server.sanitize_exec_command(cmd)


def test_repeated_python_file_analysis_gets_only_a_fixed_notice(monkeypatch):
    cmd = (
        "python3 - << 'PY'\n"
        "values = open('/app/data.bin').read().splitlines()\n"
        "def count(items):\n"
        "    print(sum(int(v) > 2 for v in items))\n"
        "count(values)\nPY"
    )
    history, retry = intervening_work(cmd)
    for i in (4, 5):
        history.extend([
            {**history[2], "call_id": str(i), "arguments": {"cmd": f"head -{i} input"}},
            {**history[3], "call_id": str(i)},
        ])
    body = request(EXEC, CUSTOM, input=history)
    notice, = answer(body, retry)["output"]
    assert notice["type"] == "function_call" and notice["name"] == "exec_command"
    assert json.loads(notice["arguments"]) == {"cmd": server.RECOVERY_FEEDBACK["intervening"]}
    assert not server.printed_python_check(cmd)
    pending = [*history, notice]
    assert_blocked(answer(request(EXEC, input=pending), retry))
    assert_blocked(answer(request(EXEC, input=[*pending, {**history[1], "call_id": notice["call_id"]}]), retry))
    for trace in (history[:-1], [history[0], history[2], history[1], *history[3:]],
                  [history[0], {**history[1], "output": "Process exited with code 1\nOutput:\nfailed"}, *history[2:]]):
        assert_blocked(answer(request(EXEC, input=trace), retry))
    altered = {**retry["function"]["arguments"], "yield_time_ms": 10}
    assert_blocked(answer(body, call(altered, "exec_command")))
    other = {**retry["function"]["arguments"], "workdir": "/other"}
    independent, = answer(body, call(other, "exec_command"))["output"]
    assert json.loads(independent["arguments"]) == other
    monkeypatch.setattr(server, "RUNTIME_GUARD_CONFIG", server.GuardConfig(profile="max_safety"))
    assert_blocked(answer(body, retry))


def test_python_file_notice_never_expands_what_may_run(monkeypatch):
    template = "python3 - <<'PY'\n{}\nprint(2 > 1)\nPY"
    read = "values = open('/app/values.bin').read()"
    for source in (
        "open('/app/out', 'w').write('x')",
        "open('/app/out', 'w+').read()",
        "open('/app/out', mode='a+').read()",
        "open(name).read()",
        "f = open\n" + read,
        "def open(name): return writer(name)\n" + read,
        "import os\n" + read,
        read + "\nopen('/app/out', 'w').write('x')",
        read + "\noutput.write('x')",
        read + "\nPY\ntouch output\ncat <<'PY'",
    ):
        history, retry = intervening_work(template.format(source))
        assert_blocked(answer(request(EXEC, input=history), retry))
    cmd = template.format(read)
    history, retry = intervening_work(cmd)
    patch = {"type": "custom_tool_call", "name": "apply_patch", "call_id": "p", "input": PATCH}
    done = {"type": "custom_tool_call_output", "call_id": "p",
            "output": "Exit code: 0\nOutput:\nSuccess. Updated the following files:\nA sample.py\n"}
    assert_blocked(answer(request(EXEC, input=[*history[:2], patch, done]), retry))
    assert "text or data file" in server.sanitize_exec_command(cmd.replace("values.bin", "values.json"))
    monkeypatch.setattr(server, "MAX_HEREDOC_COMMAND_CHARS", len(cmd) - 1)
    assert "oversized" in server.sanitize_exec_command(cmd)


def test_recheck_requires_unique_complete_receipts_in_the_current_turn():
    cmd = "python3 - <<'PY'\nprint('result ->', 1)\nPY"
    check = {"type": "function_call", "name": "exec_command", "call_id": "r", "arguments": {"cmd": cmd}}
    done = {"type": "function_call_output", "call_id": "r", "output": "Process exited with code 0\nOutput:\n1"}
    edit = {"type": "custom_tool_call", "name": "apply_patch", "call_id": "p", "input": PATCH}
    receipt = {"type": "custom_tool_call_output", "call_id": "p",
               "output": "Exit code: 0\nOutput:\nSuccess. Updated the following files:\nA file.py\n"}
    runtime = server.RuntimeGuard(server.runtime_guard_config())
    retry = {**check, "call_id": "next"}
    history = [check, done, edit, receipt]
    separator = {"type": "message", "role": "user", "content": "New task"}
    assert runtime.evaluate_proposed_call(history, retry).action == server.GuardAction.ALLOW
    assert runtime.evaluate_proposed_call([*history, separator, *history], retry).action == server.GuardAction.ALLOW
    for wrong in (
        [check, done, done, edit, receipt],
        [check, check, done, edit, receipt],
        [check, done, edit, receipt, receipt],
        [check, {**done, "output": "Process exited with code 0"}, edit, receipt],
        [check, done, edit, receipt, {**receipt, "output": "Exit code: 1\nOutput:\nError"}],
    ):
        assert runtime.evaluate_proposed_call(wrong, retry).action == server.GuardAction.STOP


def test_ambiguous_inline_results_are_not_permission_to_reexecute():
    initial = {"type": "function_call", "name": "exec_command", "call_id": "r",
               "arguments": {"cmd": "python3 - <<'PY'\nprint(1)\nPY"}}
    done = {"type": "function_call_output", "call_id": "r", "output": "Process exited with code 0\nOutput:\n1"}
    retry = {**initial, "call_id": "next"}
    runtime = server.RuntimeGuard(server.runtime_guard_config())
    for history in ([initial, done, done], [initial, initial, done],
                    [initial, {**done, "output": "Process exited with code 0"}]):
        assert runtime.evaluate_proposed_call(history, retry).action == server.GuardAction.STOP


@pytest.mark.parametrize("command,marker", [
    ("mkdir -p work && ls work", "DUPLICATE_DIRECTORY_CHECK:"),
    ("python3 - <<'PY'\nprint(1)\nPY", "DUPLICATE_READ_ALREADY_DONE:"),
])
def test_searching_notice_text_does_not_consume_recovery(command, marker, monkeypatch):
    monkeypatch.delenv("CODEX_TEXTGEN_READ_LOOP_THRESHOLD", raising=False)
    monkeypatch.delenv("CODEX_TEXTGEN_READ_LOOP_WINDOW", raising=False)
    first = {"type": "function_call", "name": "exec_command", "call_id": "r", "arguments": {"cmd": command}}
    done = {"type": "function_call_output", "call_id": "r", "output": "Process exited with code 0\nOutput:\n1"}
    search = {**first, "call_id": "s", "arguments": {"cmd": f"rg '{marker}' scripts"}}
    items = [first, done, search, {**done, "call_id": "s"}]
    runtime = server.RuntimeGuard(server.runtime_guard_config())
    answer = runtime.evaluate_proposed_call(items, {**first, "call_id": "again"})
    assert answer.action == server.GuardAction.RECOVER


def test_command_prefix_does_not_collapse_whitespace_in_a_literal_payload():
    cmd = "mkdir -p work && cat > work/result <<'EOT'\na b\nEOT"
    initial, = answer(request(EXEC), call({"cmd": cmd}, "exec_command", "write"))["output"]
    body = request(EXEC, input=[initial])
    changed = cmd.replace("a b", "a  b")
    next_call, = answer(body, call({"cmd": changed}, "exec_command", "new"))["output"]
    assert json.loads(next_call["arguments"])["cmd"] == changed
    assert_blocked(answer(body, call({"cmd": cmd}, "exec_command", "repeat")))


def test_one_token_no_tool_probe_never_reserves_reasoning(monkeypatch):
    monkeypatch.setattr(server.ProxyHandler, "enable_thinking", True)
    monkeypatch.setattr(server.ProxyHandler, "thinking_min_output_tokens", 0)
    probe = server.responses_payload_to_tabby_chat(request(input="?", max_output_tokens=1))
    assert probe["max_tokens"] == 1
    assert not probe["chat_template_kwargs"]["enable_thinking"]
    assert "thinking_budget_tokens" not in probe


def test_exact_names_preserve_policy_and_recovery_identity():
    name = "functions.exec_command"
    body = request({**EXEC, "name": name})
    assert_blocked(answer(body, call({"cmd": "pwd"}, name="exec_command")))
    proposal = call({"cmd": "cat > report.md <<'EOF'\ntext\nEOF"}, name=name)
    assert_blocked(answer(body, proposal))
    read = call({"cmd": "cat report.txt"}, name=name)
    first, = answer(body, read)["output"]
    retry, = answer({**body, "input": [first]}, read)["output"]
    assert retry["name"] == name and "DUPLICATE_READ_ALREADY_DONE" in retry["arguments"]


def test_literal_file_content_keeps_meaningful_spaces_in_loop_key():
    cmd = "cat > report.txt <<'END'\na b\nEND"
    first, = answer(request(EXEC), call({"cmd": cmd}, name="exec_command"))["output"]
    revised = cmd.replace("a b", "a  b")
    second, = answer(request(EXEC, input=[first]), call({"cmd": revised}, name="exec_command"))["output"]
    assert json.loads(second["arguments"])["cmd"] == revised


@pytest.mark.parametrize("kind", ["duplicate", "incomplete", "oversized"])
def test_native_notices_keep_the_receipt_without_echoing_an_executable_command(kind):
    body = request(EXEC, CUSTOM)
    read = call({"cmd": "cat sample.txt"}, "exec_command", "r")
    first, = answer(body, read)["output"]
    history = [first, {"type": "function_call_output", "call_id": first["call_id"], "output": "sample data"}]
    proposal = {
        "duplicate": read,
        "incomplete": call({"input": PATCH.removesuffix("*** End Patch\n")}),
        "oversized": call({"cmd": "cat > report.md <<'EOF'\ntext\nEOF"}, "exec_command"),
    }[kind]
    notice, = answer({**body, "input": history}, proposal)["output"]
    original = notice["arguments"]
    command = json.loads(original)["cmd"]
    assert command.startswith("printf ")
    history.extend([notice, {"type": "function_call_output", "call_id": notice["call_id"], "output": "Skipped."}])
    body["input"] = history
    messages = server.responses_payload_to_tabby_chat(body)["messages"]
    calls = [c for m in messages for c in m.get("tool_calls", [])]
    assert [json.loads(c["function"]["arguments"]) for c in calls] == [json.loads(first["arguments"]), {}]
    assert [m["content"] for m in messages if m["role"] == "tool"] == ["sample data", "Skipped."]
    assert [c["id"] for c in calls] == [first["call_id"], notice["call_id"]]
    assert notice["arguments"] == original
    for index in range(4):
        assert_blocked(answer(body, call({"cmd": command}, "exec_command", f"copy{index}")))
    ordinary = call({"cmd": "printf 'Skipped.'"}, "exec_command")
    output, = answer(body, ordinary)["output"]
    assert json.loads(output["arguments"]) == {"cmd": "printf 'Skipped.'"}


def test_parallel_patch_batch_ignores_reasoning_and_assigns_unique_ids():
    body = request(CUSTOM, EXEC, parallel_tool_calls=True)
    calls = [
        call({"input": PATCH}, key="x"),
        call({"input": PATCH.replace("sample", "test")}, key="x_3"),
        call({"cmd": "pwd"}, name="exec_command", key="x"),
    ]
    a, b, c = answer(body, *calls)["output"]
    ids = [item["call_id"] for item in (a, b, c)]
    assert len(set(ids)) == 3
    body["input"] = [
        a,
        {"type": "reasoning", "summary": []},
        b,
        c,
        *[{"type": item["type"] + "_output", "call_id": item["call_id"], "output": "OK"} for item in (a, b, c)],
    ]
    messages = server.responses_payload_to_tabby_chat(body)["messages"]
    batch, = [m for m in messages if m.get("tool_calls")]
    assert [x["id"] for x in batch["tool_calls"]] == ids
    assert [m["tool_call_id"] for m in messages if m["role"] == "tool"] == ids


def test_reading_guard_definitions_preserves_tool_results_and_does_not_stop():
    definition = 'MARKERS = (\n    "LOCAL_MODEL_LOOP_DETECTED",\n)\n'
    history = []
    for i in range(2):
        history.extend([
            {"type": "function_call", "call_id": str(i), "name": "exec_command", "arguments": {"cmd": f"cat f{i}.py"}},
            {"type": "function_call_output", "call_id": str(i), "output": "Output:\n" + definition},
        ])
    body = request(EXEC, CUSTOM, input=history)
    assert server.synthetic_response_from_payload(body) == ("", None)
    chat = server.responses_payload_to_tabby_chat(body)
    assert [m["content"] for m in chat["messages"] if m["role"] == "tool"] == ["Output:\n" + definition] * 2
    assert not any(server.interface_marker_counts_after_latest_user_request(history).values())
    assert answer(body, call({"input": PATCH}))["output"][0]["type"] == "custom_tool_call"

    for item in history[1::2]:
        item["output"] = "Process exited with code 0\nOutput:\nLOCAL_MODEL_LOOP_DETECTED: repeated turn"
    kind, stopped = server.synthetic_response_from_payload(body)
    assert kind == "runtime_guard" and stopped["output"][0]["type"] == "message"
    assert "LOCAL_MODEL_" not in json.dumps(stopped)
    assert server.interface_marker_counts_after_latest_user_request(history)["LOCAL_MODEL_LOOP_DETECTED"] == 2
    chat = server.responses_payload_to_tabby_chat(body)
    assert all("repeated turn" not in m["content"] for m in chat["messages"] if m["role"] == "tool")


def test_native_turns_keep_task_and_result_in_their_original_roles(monkeypatch):
    task = "Use the leading requirement. " + "x" * 1000 + " trailing requirement"
    user = {"role": "user", "content": task}
    inputs = [
        {"role": "user", "content": "environment"},
        {"role": "developer", "content": "initial rules"},
        user,
        {"role": "developer", "content": "additional rules"},
    ]
    first = server.responses_payload_to_tabby_chat(request(EXEC, input=inputs))["messages"]
    assert [m["role"] for m in first] == ["system", "user", "user"]
    assert "initial rules\n\nadditional rules" in first[0]["content"]
    assert first[-1] == user
    inputs.extend([
        {"type": "function_call", "call_id": "a", "name": "exec_command", "arguments": {"cmd": "pwd"}},
        {"type": "function_call_output", "call_id": "a", "output": "Output:\n/work"},
    ])
    body = request(EXEC, input=inputs)
    messages = server.responses_payload_to_tabby_chat(body)["messages"]
    assert messages[:-2] == first
    assert messages[-1] == {"role": "tool", "tool_call_id": "a", "content": "Output:\n/work"}
    assert sum("trailing requirement" in m["content"] for m in messages) == 1
    for tools in ([], [{"type": "unknown"}]):
        legacy = server.responses_payload_to_tabby_chat({**body, "tools": tools})
        assert server.LOCAL_QWEN_END_FRAME_ANCHOR in legacy["messages"][-1]["content"]
    monkeypatch.setattr(server.ProxyHandler, "native_tools", False)
    compact = server.responses_payload_to_tabby_chat(body)
    assert server.LOCAL_QWEN_END_FRAME_ANCHOR in compact["messages"][-1]["content"]


def test_native_distinct_reads_after_branch_creation_are_progress(monkeypatch):
    monkeypatch.delenv("CODEX_TEXTGEN_READ_LOOP_THRESHOLD", raising=False)
    monkeypatch.delenv("CODEX_TEXTGEN_READ_LOOP_WINDOW", raising=False)
    monkeypatch.setattr(server, "RUNTIME_GUARD_CONFIG", server.GuardConfig())
    monkeypatch.setattr(server, "READ_LOOP_THRESHOLD", 8)
    monkeypatch.setattr(server, "READ_LOOP_WINDOW", 15)

    def command(i, cmd):
        return {"type": "function_call", "call_id": str(i), "name": "exec_command", "arguments": {"cmd": cmd}}

    branch = command(0, "git checkout -b implement")
    reads = [command(i, f"sed -n '{i},{i + 10}p' module.py") for i in range(1, 18)]
    history = [branch, *reads]
    assert server.synthetic_response_from_payload(request(EXEC, input=history)) == ("", None)
    guard = server.RuntimeGuard(server.runtime_guard_config())
    assert guard.evaluate_proposed_call(history[:-1], reads[-1]).action == server.GuardAction.ALLOW
    cycles = [command(i, f"cat page-{i % 4}.txt") for i in range(12)]
    assert guard.evaluate_history([branch, *cycles]).loop_type.value == "read_file_loop"
    assert guard.evaluate_history([branch, *cycles[:-1]]).action == server.GuardAction.ALLOW
    assert server.runtime_guard_status_payload()["read_loop_basis"] == "repeated_reads"
    for key in ("CODEX_TEXTGEN_READ_LOOP_THRESHOLD", "CODEX_TEXTGEN_READ_LOOP_WINDOW"):
        with monkeypatch.context() as scoped:
            scoped.setenv(key, "8")
            runtime = server.RuntimeGuard(server.runtime_guard_config())
            assert runtime.evaluate_history([branch, *reads[:8]]).loop_type.value == "read_file_loop"
    monkeypatch.setattr(server, "RUNTIME_GUARD_CONFIG", server.GuardConfig(profile="max_safety"))
    assert server.RuntimeGuard(server.runtime_guard_config()).evaluate_history(history).loop_type.value == "read_file_loop"
    monkeypatch.setattr(server, "RUNTIME_GUARD_CONFIG", server.GuardConfig())
    monkeypatch.setattr(server.ProxyHandler, "native_tools", False)
    assert server.RuntimeGuard(server.runtime_guard_config()).evaluate_history(history).loop_type.value == "read_file_loop"


@pytest.mark.parametrize("cmd", ["cat sample.py", "git diff --stat", "sed -n '1,10p' sample.py"])
def test_native_check_after_a_confirmed_edit_runs_on_current_files(cmd, monkeypatch):
    monkeypatch.delenv("CODEX_TEXTGEN_READ_LOOP_THRESHOLD", raising=False)
    monkeypatch.delenv("CODEX_TEXTGEN_READ_LOOP_WINDOW", raising=False)
    read = {"type": "function_call", "call_id": "r", "name": "exec_command", "arguments": {"cmd": cmd}}
    result = {"type": "function_call_output", "call_id": "r", "output": "Process exited with code 0\nOutput:\nold"}
    edit = {"type": "custom_tool_call", "call_id": "p", "name": "apply_patch", "input": PATCH}
    receipt = {"type": "custom_tool_call_output", "call_id": "p",
               "output": "Exit code: 0\nWall time: 0 seconds\nOutput:\nSuccess. Updated the following files:\nA sample.py\n"}
    items = [read, result, edit, receipt]
    runtime = server.RuntimeGuard(server.runtime_guard_config())
    retry = {**read, "call_id": "r2"}
    assert runtime.evaluate_proposed_call(items, retry).action == server.GuardAction.ALLOW
    status = {**read, "arguments": {"cmd": "cd . && git status"}, "call_id": "s"}
    status_done = {**result, "call_id": "s"}
    assert runtime.evaluate_proposed_call([*items, status, status_done], retry).action == server.GuardAction.ALLOW
    test = {**status, "arguments": {"cmd": "/usr/bin/python3 -m pytest -q"}}
    notice = {**status, "arguments": {"cmd": server.BOUNDED_TEXT_FEEDBACK}}
    for step in (test, notice):
        finished = {**status_done, "output": "Process exited with code 1\nOutput:\n1 failed"}
        for between in ([step, status_done], [step, finished]):
            for chain in ([*items, *between], [read, result, *between, edit, receipt]):
                assert runtime.evaluate_proposed_call(chain, retry).action == server.GuardAction.ALLOW
        # A completed test is not an edit. An interrupted test is not proof of a serial sequence.
        assert runtime.evaluate_proposed_call([read, result, step, status_done], retry).action == server.GuardAction.RECOVER
        assert runtime.evaluate_proposed_call([*items, step], retry).action == server.GuardAction.RECOVER
    mixed = {**status_done, "output": "Process exited with code 0\nProcess exited with code 1\nOutput:\n"}
    assert runtime.evaluate_proposed_call([*items, test, mixed], retry).action == server.GuardAction.RECOVER
    for output in ("Process exited with code 0\nOutput:\nWarning: sample",
                   "Process exited with code 1\nOutput:\nNo such file"):
        before = [read, {**result, "output": output}, edit, receipt]
        assert runtime.evaluate_proposed_call(before, retry).action == server.GuardAction.ALLOW
    for state in ([read, result], [read, edit, result, receipt], items[:-1],
                  [*items, retry, {**result, "call_id": "r2"}],
                  [*items[:-1], {**receipt, "output": "Exit code: 1\nOutput:\nError"}]):
        assert runtime.evaluate_proposed_call(state, retry).action == server.GuardAction.RECOVER
    assert runtime.evaluate_proposed_call(items, edit).action == server.GuardAction.STOP
    monkeypatch.setattr(server, "TURN_TOOL_CALL_CAP", 2)
    limited = server.RuntimeGuard(server.runtime_guard_config())
    assert limited.evaluate_proposed_call(items, retry).action == server.GuardAction.STOP


def test_native_recovery_messages_survive_tool_results(monkeypatch):
    tool = {"type": "function_call", "call_id": "a", "name": "exec_command", "arguments": {"cmd": "pwd"}}
    result = {"type": "function_call_output", "call_id": "a", "output": "/work"}
    lost = answer(request(CUSTOM), call({"input": PATCH}))["output"][0]
    diagnostic = {**result, "output": "Output:\nLOCAL_MODEL_LOOP_DETECTED: repeat"}

    def last(*items):
        return server.responses_payload_to_tabby_chat(request(CUSTOM, EXEC, input=list(items)))["messages"][-1]

    assert "unconfirmed" in last(lost, tool, result)["content"]
    assert "interface attempt failed" in last(tool, diagnostic)["content"]
    monkeypatch.setattr(server, "qwen_style_loop_guard_message", lambda *_: "stop now")
    assert "[RUNTIME GUARD]\nstop now" in last(tool, result)["content"]


@pytest.mark.parametrize("lines,warn", [
    (" same", True),
    ("-same\n+same", True),
    ("-a\n-b\n+a\n+b", True),
    ("-a\n+ a", False),
    ("-a\n-b\n+b\n+a", False),
    ("+added", False),
    ("-deleted", False),
    (" same\n@@\n-old\n+new", False),
    (" same\n*** Add File: other\n+new", False),
])
def test_native_patch_receipt_flags_only_clear_no_change_hunks(lines, warn):
    prefix = "*** Begin Patch\n*** Update File: file.txt\n@@\n"
    patch = prefix + lines + "\n*** End Patch\n"
    receipt = "Exit code: 0\nWall time: 0 seconds\nOutput:\nSuccess. Updated the following files:\nM file.txt\n"
    body = request(CUSTOM)
    first, = answer(body, call({"input": patch}))["output"]
    assert first["input"] == patch
    result = {"type": "custom_tool_call_output", "call_id": first["call_id"], "output": receipt}
    body["input"] = [first, result]
    last = server.responses_payload_to_tabby_chat(body)["messages"][-1]
    assert last["role"] == "tool" and last["tool_call_id"] == first["call_id"]
    assert last["content"].endswith(receipt) and result["output"] == receipt
    assert ("no text change" in last["content"]) == warn
    assert_blocked(answer(body, call({"input": patch})))
    corrected = prefix + "-old\n+corrected\n*** End Patch\n"
    assert answer(body, call({"input": corrected}, key="new"))["output"][0]["input"] == corrected
    result["output"] = "Exit code: 1\nOutput:\nVerification failed"
    assert server.responses_payload_to_tabby_chat(body)["messages"][-1]["content"] == result["output"]


@pytest.mark.parametrize("hunk", [" unchanged", "-same\n+same"])
def test_native_repeated_no_change_patch_only_gets_one_fixed_notice(hunk, monkeypatch):
    body = request(CUSTOM, EXEC)
    prefix = "*** Begin Patch\n*** Update File: private.py\n@@\n"
    patch = prefix + hunk + "\n*** End Patch\n"
    first, = answer(body, call({"input": patch}))["output"]
    text = "Exit code: 0\nWall time: 0 seconds\nOutput:\nSuccess. Updated the following files:\nM private.py\n"
    saved = {"type": "custom_tool_call_output", "call_id": first["call_id"], "output": text}
    pair = [first, saved]
    again = call({"input": patch}, key="retry")
    check, = answer(body, call({"cmd": "pwd"}, "exec_command", "check"))["output"]
    done = {"type": "function_call_output", "call_id": "check", "output": "Process exited with code 0\nOutput:\n/work"}

    def attempt(items, **options):
        return answer({**body, "input": items, **options}, again)

    for items in (pair, [*pair, check, done]):
        notice, = attempt(items)["output"]
        assert notice["type"] == "function_call" and notice["name"] == "exec_command"
        assert notice["call_id"] == "retry" and "input" not in notice
        assert json.loads(notice["arguments"]) == {"cmd": server.RECOVERY_FEEDBACK["no_change"]}
        assert "private.py" not in notice["arguments"]
        assert_blocked(attempt([*items, notice]))
        after = [*items, notice, {**done, "call_id": "retry"}]
        assert_blocked(attempt(after))
        corrected = prefix + "-unchanged\n+changed\n*** End Patch\n"
        fixed, = answer({**body, "input": after}, call({"input": corrected}))["output"]
        assert fixed["input"] == corrected
        assert_blocked(answer(body, call(notice["arguments"], "exec_command")))
    for items in ([first], [*pair, saved], [*pair, check], [first, {**saved, "call_id": "unrelated"}],
                  [first, {**saved, "type": "function_call_output"}],
                  [first, {**saved, "output": text.replace("code: 0", "code: 1")}],
                  [first, {**saved, "output": text.replace("Output:", "Exit code: 1\nOutput:")}],
                  [first, {**saved, "output": "Success. Updated the following files:\nM private.py\n"}]):
        assert_blocked(attempt(items))
    assert_blocked(attempt(pair, tool_choice={"type": "custom", "name": "apply_patch"}))
    assert_blocked(attempt(pair, tools=[CUSTOM, {**EXEC, "parameters": {"required": ["cmd", "other"]}}]))
    assert_blocked(attempt(pair, tools=[CUSTOM]))
    # The client can reuse an ID after a new user request. Only that
    # request's unambiguous receipt can justify sending this correction.
    reset = [*pair, {"role": "user", "content": "next request"}, first]
    assert_blocked(attempt(reset))
    assert_blocked(attempt([*reset, {**saved, "output": text.replace("code: 0", "code: 1")}]))
    assert attempt([*reset, saved])["output"][0]["name"] == "exec_command"
    assert_blocked(attempt([*pair, {**first, "call_id": "pending"}]))
    with monkeypatch.context() as env:
        env.setattr(server, "RUNTIME_GUARD_CONFIG", server.GuardConfig(enabled=False))
        assert attempt(pair)["output"][0]["input"] == patch
    with monkeypatch.context() as env:
        env.setattr(server, "TURN_TOOL_CALL_CAP", 1)
        assert_blocked(attempt(pair))
    with monkeypatch.context() as env:
        env.setattr(server, "RUNTIME_GUARD_CONFIG", server.GuardConfig(profile="max_safety"))
        assert_blocked(attempt(pair))


@pytest.mark.parametrize("hunk", ["-abc\n+ abc", "-abc\n+changed", " same\n@@\n+new", " same\n*** Delete File: x"])
def test_native_repeated_write_still_stops_with_shell_available(hunk):
    body = request(CUSTOM, EXEC)
    patch = "*** Begin Patch\n*** Update File: file.txt\n@@\n" + hunk + "\n*** End Patch\n"
    first, = answer(body, call({"input": patch}))["output"]
    receipt = "Exit code: 0\nWall time: 0 seconds\nOutput:\nSuccess. Updated the following files:\nM file.txt\n"
    body["input"] = [first, {"type": "custom_tool_call_output", "call_id": first["call_id"], "output": receipt}]
    assert_blocked(answer(body, call({"input": patch}, key="second")))


@pytest.mark.parametrize("header", ["python3 - << 'PY'", "python3 <<'PY'", "python -<<'PY'", 'python3<<"PY"'])
def test_native_quoted_python_input_retains_its_text_and_limits(monkeypatch, header):
    cmd = header + "\n# it's input\nprint('git diff')\nPY"
    assert server.sanitize_exec_command(cmd) == cmd
    for broken in [cmd[:-2], cmd + "\necho 'unfinished", "python3 - << 'PY'\nprint('test')"]:
        assert server.contains_local_interface_marker(server.sanitize_exec_command(broken))
    monkeypatch.setenv("CODEX_TEXTGEN_MAX_HEREDOC_COMMAND_CHARS", str(len(cmd) - 1))
    monkeypatch.setattr(server, "MAX_HEREDOC_COMMAND_CHARS", len(cmd) - 1)
    assert server.contains_local_interface_marker(server.sanitize_exec_command(cmd))


@pytest.mark.parametrize("header", [
    "python3 tool.py <<'PY'", "python3 -c unsafe <<'PY'", "python3- <<'PY'", "python3 <<PY",
    "python3 <<'PY' > sample.txt", "python3 <<'PY' && echo extra",
])
def test_only_literal_standalone_python_stdin_gets_special_handling(header):
    assert server.quoted_python_input(header + "\nprint('check')\nPY") is None


def test_only_standalone_checks_can_use_the_larger_shell_budget(monkeypatch):
    monkeypatch.delenv("CODEX_TEXTGEN_MAX_HEREDOC_COMMAND_CHARS", raising=False)
    monkeypatch.setattr(server, "MAX_EXEC_COMMAND_CHARS", 8000)
    monkeypatch.setattr(server, "MAX_HEREDOC_COMMAND_CHARS", 3500)
    check = "python3 - << 'PY'\nprint('output ->', '" + "x" * 5500 + "')\nPY"
    assert server.sanitize_exec_command(check) == check
    for command in (
        check.replace("x" * 5500, "x" * 8000),
        check.replace("print(", "open('file', 'w').write("),
        check.replace("print(", "import os\nprint("),
        check.replace("print(", "import tempfile\ntempfile.mkdtemp()\nprint("),
        check.replace("<< 'PY'", "<< 'PY' > result"),
        check + "\ntouch flag",
        check.replace("python3 -", "cat > result.txt"),
    ):
        assert server.contains_local_interface_marker(server.sanitize_exec_command(command))
    monkeypatch.setattr(server, "RUNTIME_GUARD_CONFIG", server.GuardConfig(profile="max_safety"))
    assert server.contains_local_interface_marker(server.sanitize_exec_command(check))
    monkeypatch.setattr(server, "RUNTIME_GUARD_CONFIG", server.GuardConfig())
    monkeypatch.setattr(server.ProxyHandler, "native_tools", False)
    assert server.contains_local_interface_marker(server.sanitize_exec_command(check))


def test_python_check_distinguishes_literal_output_from_code(monkeypatch):
    monkeypatch.delenv("CODEX_TEXTGEN_MAX_HEREDOC_COMMAND_CHARS", raising=False)
    monkeypatch.setattr(server, "MAX_HEREDOC_COMMAND_CHARS", 3500)
    monkeypatch.setattr(server, "MAX_EXEC_COMMAND_CHARS", 8000)
    filler = "# " + "x" * 4000

    def script(body):
        return "python3 <<'PY'\n" + filler + "\n" + body + "\nPY"

    for body in (
        "print('input file -> output')",
        "# Example input file\nprint(6 > 5)",
        "print('sample.json')",
    ):
        command = script(body)
        assert server.sanitize_exec_command(command) == command
    for body in (
        "print(input())",
        "print(f'{input()}')",
        "print('data', file=stream)",
        "from os import unlink\nprint(unlink('sample.json'))",
        "print('out.json')\nstore('out.json')",
        "print(store('data'))",
        "print('message')\nresult.write_bytes(b'new')",
        "print('unterminated'",
        "# print('comment only')",
        "data = 'print(1)'",
    ):
        assert server.contains_local_interface_marker(server.sanitize_exec_command(script(body)))


def test_python_sample_output_respects_overrides(monkeypatch):
    cmd = "python3 - <<'PY'\nprint('sample.json')\nPY"
    monkeypatch.setattr(server, "MAX_EXEC_COMMAND_CHARS", 20_000)
    monkeypatch.setattr(server, "MAX_HEREDOC_COMMAND_CHARS", len(cmd))
    monkeypatch.setenv("CODEX_TEXTGEN_MAX_HEREDOC_COMMAND_CHARS", str(len(cmd)))
    assert server.sanitize_exec_command(cmd) == cmd
    longer = cmd.replace("sample", "example")
    assert server.contains_local_interface_marker(server.sanitize_exec_command(longer))
    monkeypatch.delenv("CODEX_TEXTGEN_MAX_HEREDOC_COMMAND_CHARS")
    custom = cmd.replace("sample.json", "x" * 17_000)
    assert server.sanitize_exec_command(custom) == custom
    assert server.contains_local_interface_marker(server.sanitize_exec_command(custom.replace("print(", "open(")))


@pytest.mark.parametrize("prefix", ["cd /app && ", "cd . && ", "cd src/tests && "])
def test_balanced_native_quoted_python_input_after_literal_cd(prefix, monkeypatch):
    # Python comments can contain apostrophes. The surrounding shell
    # must still balance its own quotes and honor the closing delimiter.
    check = "python3 - << 'PY'\n# it's a literal\nprint('result')\nPY"
    command = prefix + check
    assert server.sanitize_exec_command(command) == command
    for unsafe in (command.removesuffix("\nPY"), command + "\necho 'pending",
                   command.replace("<< 'PY'", "<< PY"), "cd $work && " + check,
                   "cd $(pwd) && " + check, "touch stamp && " + check,
                   command.replace("'result'", "open('note.json').read()")):
        assert server.contains_local_interface_marker(server.sanitize_exec_command(unsafe))
    with monkeypatch.context() as env:
        env.setenv("CODEX_TEXTGEN_MAX_HEREDOC_COMMAND_CHARS", str(len(command) - 1))
        env.setattr(server, "MAX_HEREDOC_COMMAND_CHARS", len(command) - 1)
        assert server.contains_local_interface_marker(server.sanitize_exec_command(command))
    monkeypatch.setattr(server, "RUNTIME_GUARD_CONFIG", server.GuardConfig(profile="max_safety"))
    assert server.contains_local_interface_marker(server.sanitize_exec_command(command))


def test_native_system_python_handles_literal_input_without_matching_arbitrary_paths():
    command = "/usr/bin/python3 - <<'END'\n# don't treat this as a shell quote\nprint(42)\nEND"
    for prefix in ("", "cd /app && "):
        assert server.sanitize_exec_command(prefix + command) == prefix + command
    for path in ("$dir/python3", "/tmp/python3", "/usr/bin/env python3", "/usr/bin/python3 -i"):
        assert server.contains_local_interface_marker(server.sanitize_exec_command(command.replace("/usr/bin/python3", path)))


def test_directory_python_notice_is_scoped_to_the_user_request():
    read = call({"cmd": "cd src && python3 - <<'PY'\nprint(1)\nPY"}, "exec_command", "step")
    body = request(EXEC, input=[])
    original, = answer(body, read)["output"]
    done = {"type": "function_call_output", "call_id": original["call_id"],
            "output": "Process exited with code 0\nOutput:\n1\n"}
    body["input"] = [original, done]
    notice, = answer(body, read)["output"]
    assert json.loads(notice["arguments"]) == {"cmd": server.RECOVERY_FEEDBACK["check"]}
    body["input"].extend([notice, {**done, "call_id": notice["call_id"]}])
    assert_blocked(answer(body, read))
    body["input"].append({"type": "message", "role": "user", "content": "Check again"})
    fresh, = answer(body, read)["output"]
    assert json.loads(fresh["arguments"]) == read["function"]["arguments"]
    body["input"].extend([fresh, {**done, "call_id": fresh["call_id"]}])
    assert json.loads(answer(body, read)["output"][0]["arguments"]) == {"cmd": server.RECOVERY_FEEDBACK["check"]}


@pytest.mark.parametrize("prefix", ["/usr/bin/", "cd src && ", "cd . && /usr/bin/"])
def test_prefixed_inline_probe_can_only_receive_a_notice_after_success(prefix):
    command = prefix + "python3 - <<'PY'\nprint(' -> ', 1)\nPY"
    proposal = call({"cmd": command}, "exec_command", "check")
    original, = answer(request(EXEC), proposal)["output"]
    receipt = {"type": "function_call_output", "call_id": original["call_id"],
               "output": "Process exited with code 0\nOutput:\n -> 1\n"}
    history = [original, receipt]
    notice, = answer(request(EXEC, input=history), proposal)["output"]
    assert json.loads(notice["arguments"]) == {"cmd": server.RECOVERY_FEEDBACK["check"]}
    assert_blocked(answer(request(EXEC, input=[*history, notice, {**receipt, "call_id": notice["call_id"]}]), proposal))
    assert_blocked(answer(request(EXEC, input=[original]), proposal))
    assert_blocked(answer(request(EXEC, input=[original, {**receipt, "output": "Process exited with code 1\nOutput:\nfailed"}]), proposal))
    edit = {"type": "custom_tool_call", "call_id": "patch", "name": "apply_patch", "input": PATCH}
    result = {"type": "custom_tool_call_output", "call_id": "patch",
              "output": "Exit code: 0\nOutput:\nSuccess. Updated the following files:\nA sample.py\n"}
    assert_blocked(answer(request(EXEC, input=[*history, edit, result]), proposal))


def test_literal_cd_keeps_the_same_explicit_shell_and_heredoc_budgets(monkeypatch):
    monkeypatch.delenv("CODEX_TEXTGEN_MAX_HEREDOC_COMMAND_CHARS", raising=False)
    check = "cd src && python3 - <<'PY'\n# " + "x" * 5000 + "\nprint(4)\nPY"
    assert server.sanitize_exec_command(check) == check
    for rejected in (check.replace("print(4)", "open('out','w').write('test')\nprint(4)"),
                     check + "\necho suffix", check.replace("cd src", "cd $src"), check.replace("src", "src; touch made"),
                     check.replace("x" * 5000, "x" * 8500)):
        assert server.contains_local_interface_marker(server.sanitize_exec_command(rejected))
    monkeypatch.setenv("CODEX_TEXTGEN_MAX_HEREDOC_COMMAND_CHARS", "3500")
    assert server.contains_local_interface_marker(server.sanitize_exec_command(check))


def test_clipped_shell_call_is_not_executed_or_repaired(monkeypatch):
    shell = call('{"cmd":"echo partial', name="exec_command")
    body = request(EXEC, CUSTOM)
    item, = answer(body, shell, finish="length")["output"]
    assert item["name"] == "exec_command"
    assert json.loads(item["arguments"]) == {"cmd": server.BOUNDED_COMMAND_FEEDBACK}
    assert "partial" not in item["arguments"]
    assert_blocked(answer({**body, "input": [item]}, shell, finish="length"))
    assert_blocked(answer(request(CUSTOM), shell, finish="length"))
    extra = {**EXEC, "parameters": {"required": ["cmd", "other"]}}
    assert_blocked(answer(request(extra), shell, finish="length"))
    for config in (server.GuardConfig(profile="max_safety"), server.GuardConfig(run_max_tool_calls=0)):
        monkeypatch.setattr(server, "RUNTIME_GUARD_CONFIG", config)
        assert_blocked(answer(body, shell, finish="length"))
