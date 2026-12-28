import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MODULE_PATH = ROOT / "scripts/local_qwen_runtime_guard.py"


def load_guard_module():
    spec = importlib.util.spec_from_file_location("local_qwen_runtime_guard_test", MODULE_PATH)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def user_message(text="Do the task."):
    return {"type": "message", "role": "user", "content": text}


def call(call_id, name="exec_command", arguments=None):
    return {
        "type": "function_call",
        "call_id": call_id,
        "name": name,
        "arguments": arguments if arguments is not None else {"cmd": "git status --short"},
    }


def output(call_id, text="ok\n"):
    return {"type": "function_call_output", "call_id": call_id, "output": text}


def test_balanced_profile_matches_qwen_thresholds():
    guard = load_guard_module()

    config = guard.GuardConfig(profile="balanced")

    assert config.consecutive_identical_tool_call_threshold == 5
    assert config.turn_tool_call_cap == 100
    assert config.global_duplicate_tool_call_threshold == 6
    assert config.alternating_tool_call_pattern_cycles == 3
    assert config.read_loop_threshold == 8
    assert config.read_loop_window == 15
    assert config.action_stagnation_threshold == 8
    assert config.shell_command_stagnation_threshold == 8


def test_consecutive_identical_tool_calls_fire_at_qwen_threshold():
    guard = load_guard_module()
    runtime_guard = guard.RuntimeGuard(guard.GuardConfig(profile="balanced"))
    repeated = {"cmd": "python3 -m pytest tests/smoke/test_example.py -q"}

    below = runtime_guard.evaluate_history(
        [user_message(), *[call(f"call_{index}", arguments=repeated) for index in range(4)]]
    )
    at_threshold = runtime_guard.evaluate_history(
        [user_message(), *[call(f"call_{index}", arguments=repeated) for index in range(5)]]
    )

    assert below.action == guard.GuardAction.ALLOW
    assert at_threshold.action == guard.GuardAction.STOP
    assert at_threshold.loop_type == guard.LoopType.CONSECUTIVE_IDENTICAL_TOOL_CALLS
    assert at_threshold.observed == 5


def test_turn_tool_call_cap_fires_only_after_cap_is_exceeded():
    guard = load_guard_module()
    runtime_guard = guard.RuntimeGuard(guard.GuardConfig(profile="balanced", turn_tool_call_cap=4))

    at_cap = runtime_guard.evaluate_history(
        [user_message(), *[call(f"call_{index}", arguments={"cmd": f"printf '%s\\n' {index}"}) for index in range(4)]]
    )
    over_cap = runtime_guard.evaluate_history(
        [user_message(), *[call(f"call_{index}", arguments={"cmd": f"printf '%s\\n' {index}"}) for index in range(5)]]
    )

    assert at_cap.action == guard.GuardAction.ALLOW
    assert over_cap.action == guard.GuardAction.STOP
    assert over_cap.loop_type == guard.LoopType.TURN_TOOL_CALL_CAP


def test_run_tool_call_budget_blocks_history_and_next_proposed_call():
    guard = load_guard_module()
    runtime_guard = guard.RuntimeGuard(
        guard.GuardConfig(profile="balanced", run_max_tool_calls=2, turn_tool_call_cap=100)
    )
    history_at_budget = [
        user_message(),
        call("call_1", arguments={"cmd": "printf one"}),
        call("call_2", arguments={"cmd": "printf two"}),
    ]

    at_budget = runtime_guard.evaluate_history(history_at_budget)
    over_budget = runtime_guard.evaluate_history(
        [*history_at_budget, call("call_3", arguments={"cmd": "printf three"})]
    )
    proposed = runtime_guard.evaluate_proposed_budget(
        history_at_budget,
        call("call_3", arguments={"cmd": "printf three"}),
    )

    assert at_budget.action == guard.GuardAction.ALLOW
    assert over_budget.action == guard.GuardAction.STOP
    assert over_budget.loop_type == guard.LoopType.TURN_TOOL_CALL_CAP
    assert over_budget.metadata == {"budget": "run_max_tool_calls"}
    assert proposed.action == guard.GuardAction.STOP
    assert proposed.metadata == {"budget": "run_max_tool_calls"}


def test_global_duplicate_tool_call_fires_when_interleaved():
    guard = load_guard_module()
    runtime_guard = guard.RuntimeGuard(
        guard.GuardConfig(profile="balanced", global_duplicate_tool_call_threshold=4)
    )
    duplicate = {"cmd": "sed -n '1,120p' README.md"}
    items = [user_message()]
    for index in range(4):
        items.append(call(f"call_dup_{index}", arguments=duplicate))
        items.append(call(f"call_other_{index}", arguments={"cmd": f"printf '%s\\n' other-{index}"}))

    decision = runtime_guard.evaluate_history(items)

    assert decision.action == guard.GuardAction.STOP
    assert decision.loop_type == guard.LoopType.GLOBAL_TOOL_CALL_DUPLICATE
    assert decision.observed == 4


def test_alternating_tool_call_pattern_matches_qwen_cycles():
    guard = load_guard_module()
    runtime_guard = guard.RuntimeGuard(
        guard.GuardConfig(profile="balanced", alternating_tool_call_pattern_cycles=3)
    )
    commands = [
        "git status --short",
        "git diff --stat",
        "git status --short",
        "git diff --stat",
        "git status --short",
        "git diff --stat",
    ]

    decision = runtime_guard.evaluate_history(
        [user_message(), *[call(f"call_{index}", arguments={"cmd": cmd}) for index, cmd in enumerate(commands)]]
    )

    assert decision.action == guard.GuardAction.STOP
    assert decision.loop_type == guard.LoopType.ALTERNATING_TOOL_CALL_PATTERN


def test_read_loop_has_qwen_cold_start_exemption():
    guard = load_guard_module()
    runtime_guard = guard.RuntimeGuard(guard.GuardConfig(profile="balanced"))
    reads = [
        call(f"read_{index}", arguments={"cmd": f"sed -n '{index},{index + 1}p' README.md"})
        for index in range(8)
    ]
    after_progress = [
        call("write_1", arguments={"cmd": "python3 -c \"open('tmp/progress.txt','w').write('x')\""}),
        *reads,
    ]

    cold_start = runtime_guard.evaluate_history([user_message(), *reads])
    active_loop = runtime_guard.evaluate_history([user_message(), *after_progress])

    assert cold_start.action == guard.GuardAction.ALLOW
    assert active_loop.action == guard.GuardAction.STOP
    assert active_loop.loop_type == guard.LoopType.READ_FILE_LOOP


def test_cold_reads_do_not_charge_the_first_write_or_the_active_window():
    guard = load_guard_module()
    runtime = guard.RuntimeGuard(guard.GuardConfig())

    def read(index):
        return call(f"read_{index}", arguments={"cmd": f"cat chapter-{index}.txt"})

    for count in (7, 8, 14, 20):
        history = [user_message(), *(read(i) for i in range(count))]
        write = call("first_write", arguments={"cmd": "printf 'ok' > report.txt"})
        assert runtime.evaluate_proposed_call(history, write).action == guard.GuardAction.ALLOW
        history.append(write)
        assert runtime.evaluate_history(history).action == guard.GuardAction.ALLOW
        history.extend(read(i) for i in range(30, 34))
        history.append(call("progress", arguments={"cmd": "printf 'more' >> report.txt"}))
        history.extend(read(i) for i in range(34, 37))
        assert runtime.evaluate_history(history).action == guard.GuardAction.ALLOW
        eighth = read(37)
        for decision in (
            runtime.evaluate_proposed_call(history, eighth),
            runtime.evaluate_history([*history, eighth]),
        ):
            assert decision.loop_type == guard.LoopType.READ_FILE_LOOP
            assert decision.observed == 8


def test_patch_calls_count_for_budgets_and_duplicate_mutations_on_replay():
    guard = load_guard_module()
    runtime = guard.RuntimeGuard(guard.GuardConfig(run_max_tool_calls=1))
    text = "*** Begin Patch\n*** Add File: result.txt\n+done\n*** End Patch\n"
    applied = {"type": "custom_tool_call", "name": "apply_patch", "input": text, "call_id": "patch_1"}
    history = [user_message(), applied, {"type": "custom_tool_call_output", "call_id": "patch_1", "output": "Done"}]
    assert runtime.evaluate_proposed_call(history, call("next")).metadata["budget"] == "run_max_tool_calls"
    runtime = guard.RuntimeGuard(guard.GuardConfig())
    proposed = call("patch_2", name="apply_patch", arguments={"input": text})
    assert runtime.evaluate_proposed_call(history, proposed).loop_type == guard.LoopType.DUPLICATE_MUTATING_COMMAND
    assert runtime.evaluate_proposed_call([*history, user_message()], proposed).action == guard.GuardAction.ALLOW
    for variant in (text.rstrip("\n"), text.replace("\n", "\r\n")):
        retry = call("retry", name="apply_patch", arguments={"input": variant})
        assert runtime.evaluate_proposed_call(history, retry).loop_type == guard.LoopType.DUPLICATE_MUTATING_COMMAND
    different = [{**applied, "input": text.replace("result", f"result{i}")} for i in range(9)]
    assert runtime.evaluate_history([user_message(), *different]).action == guard.GuardAction.ALLOW


def test_proposed_duplicate_read_gets_one_recovery_then_stops():
    guard = load_guard_module()
    runtime_guard = guard.RuntimeGuard(guard.GuardConfig(profile="max_safety"))
    read_args = {"cmd": "head -40 README.md"}
    history = [
        user_message("Read the README."),
        call("call_1", arguments=read_args),
        output("call_1", "# README\n"),
    ]

    first = runtime_guard.evaluate_proposed_call(history, call("call_2", arguments=read_args))
    second = runtime_guard.evaluate_proposed_call(
        [
            *history,
            call("call_duplicate_recovery_1", arguments={"cmd": "printf DUPLICATE_READ_ALREADY_DONE"}),
            output("call_duplicate_recovery_1", "DUPLICATE_READ_ALREADY_DONE\n"),
        ],
        call("call_3", arguments=read_args),
    )

    assert first.action == guard.GuardAction.RECOVER
    assert first.loop_type == guard.LoopType.DUPLICATE_READ_COMMAND
    assert second.action == guard.GuardAction.STOP
    assert second.loop_type == guard.LoopType.STALE_RECOVERY_LOOP


def test_repeated_git_inspection_after_cd_skips_one_completed_read():
    guard = load_guard_module()
    runtime = guard.RuntimeGuard(guard.GuardConfig())
    for commands in (
        "git status --short --branch && git diff --stat | head -220",
        "git diff --stat && git status --short --branch | head -220",
        "git status --short",
    ):
        args = {"cmd": f"cd /app && {commands}", "workdir": "/work"}
        first = call("one", arguments=json.dumps(args))
        retry = call("two", arguments=args)
        history = [user_message(), first, output("one", "Process exited with code 0\nOutput:\n## main")]
        assert runtime.evaluate_proposed_call([user_message()], first).action == guard.GuardAction.ALLOW
        decision = runtime.evaluate_proposed_call(history, retry)
        assert decision.action == guard.GuardAction.RECOVER
        assert decision.loop_type == guard.LoopType.DUPLICATE_READ_COMMAND
        skipped = [
            call("skip", arguments={"cmd": "printf DUPLICATE_READ_ALREADY_DONE"}),
            output("skip", "DUPLICATE_READ_ALREADY_DONE: reuse output"),
        ]
        assert runtime.evaluate_history(history + skipped).action == guard.GuardAction.ALLOW
        assert runtime.evaluate_proposed_call(history + skipped + history[1:], retry).action == guard.GuardAction.ALLOW
        assert runtime.evaluate_proposed_call(history + skipped + history, retry).action == guard.GuardAction.RECOVER
        for change in ({"workdir": "/other"}, {"cmd": args["cmd"].replace("/app", "/src")}):
            different = call("two", arguments={**args, **change})
            assert runtime.evaluate_proposed_call(history, different).action == guard.GuardAction.ALLOW
        for tail in (
            [],
            [output("other", "Process exited with code 0")],
            [output("one", "Process exited with code 1\nOutput:\nProcess exited with code 0")],
            [output("one", "Process exited with code 0\nOutput:\nfatal: not a git repository")],
            [history[-1], call("edit", arguments={"cmd": "touch stamp"})],
            [history[-1], skipped[0], first],  # A second call in the batch has no result yet.
        ):
            assert runtime.evaluate_proposed_call(history[:2] + tail, retry).action == guard.GuardAction.ALLOW


def test_git_inspection_feedback_excludes_shell_syntax_and_mutations():
    guard = load_guard_module()
    runtime = guard.RuntimeGuard(guard.GuardConfig())
    cmd = "cd /app && git status --short"
    for unsafe in (
        "cd $repo && git status --short", "cd $(pwd) && git status --short", "cd /app && cat notes",
        cmd + " | head -4 > out", cmd + " && touch stamp", cmd + "; git commit -am update",
        cmd.replace(" && ", "\n&& "), cmd + "\n", cmd + " | head -2; pwd",
    ):
        for original, new in ((unsafe, unsafe), (cmd, unsafe), (unsafe, cmd)):
            history = [call("one", arguments={"cmd": original}), output("one", "Process exited with code 0")]
            retry = call("two", arguments={"cmd": new})
            assert runtime.evaluate_proposed_call(history, retry).action != guard.GuardAction.RECOVER
    write = call("edit", arguments={"cmd": cmd + " && touch stamp"})
    assert runtime.evaluate_proposed_call([write], write).loop_type == guard.LoopType.DUPLICATE_MUTATING_COMMAND


def test_git_inspection_feedback_respects_hard_limits_and_read_accounting():
    guard = load_guard_module()
    check = call("one", arguments={"cmd": "cd /app && git diff --stat | head -220"})
    history = [check, output("one", "Process exited with code 0")]
    for setting in ("run_max_tool_calls", "turn_tool_call_cap"):
        runtime = guard.RuntimeGuard(guard.GuardConfig(**{setting: 1}))
        assert runtime.evaluate_proposed_call(history, check).loop_type == guard.LoopType.TURN_TOOL_CALL_CAP
    runtime = guard.RuntimeGuard(guard.GuardConfig())
    assert runtime.evaluate_proposed_call(history * 4, check).loop_type == guard.LoopType.CONSECUTIVE_IDENTICAL_TOOL_CALLS
    mixed = [item for i in range(5) for item in (call(str(i), arguments={"cmd": f"echo {i}"}), *history)]
    assert runtime.evaluate_proposed_call(mixed, check).loop_type == guard.LoopType.GLOBAL_TOOL_CALL_DUPLICATE
    reads = [call(str(i), arguments={"cmd": f"cd /app/{i} && git status --short"}) for i in range(8)]
    assert runtime.evaluate_history([call("write", arguments={"cmd": "touch file"}), *reads]).action == guard.GuardAction.ALLOW
    strict = guard.RuntimeGuard(guard.GuardConfig(profile="max_safety"))
    assert strict.evaluate_proposed_call(history, check).action == guard.GuardAction.ALLOW


def test_new_user_request_resets_duplicate_read_recovery_marker():
    guard = load_guard_module()
    runtime_guard = guard.RuntimeGuard(guard.GuardConfig(profile="max_safety"))
    read_args = {"cmd": "head -40 README.md"}
    history = [
        user_message("Old request."),
        call("old_read", arguments=read_args),
        output("old_read", "# README\n"),
        output("old_recovery", "DUPLICATE_READ_ALREADY_DONE\n"),
        user_message("New request."),
    ]

    decision = runtime_guard.evaluate_proposed_call(
        history,
        call("new_read", arguments=read_args),
    )

    assert decision.action == guard.GuardAction.ALLOW


def test_proposed_duplicate_terminal_upsert_gets_finalize_recovery():
    guard = load_guard_module()
    runtime_guard = guard.RuntimeGuard(guard.GuardConfig(profile="balanced"))
    cmd = (
        f"python3 {ROOT}/scripts/local_harness_document_section_upsert.py "
        "--dir . --file docs/example.md "
        "--section-title 'Compatibility Notes' --body-b64 Zm9v "
        "--item-number 3 --total-items 3 --done-marker ITEM_3_DONE "
        "--already-marker ITEM_3_ALREADY_PRESENT"
    )
    history = [
        user_message("Work through each of the three items."),
        call("call_item_3", arguments={"cmd": cmd}),
        output(
            "call_item_3",
            (
                "ITEM_3_ALREADY_PRESENT docs/example.md "
                "bytes=13444 action=already_present next_item=None\n"
            ),
        ),
    ]

    decision = runtime_guard.evaluate_proposed_call(
        history,
        call("call_repeat_item_3", arguments={"cmd": cmd}),
    )

    assert decision.action == guard.GuardAction.RECOVER
    assert decision.loop_type == guard.LoopType.DUPLICATE_COMPLETED_COMMAND


def test_new_user_request_resets_guard_history():
    guard = load_guard_module()
    runtime_guard = guard.RuntimeGuard(guard.GuardConfig(profile="balanced"))
    repeated = {"cmd": "git status --short"}

    decision = runtime_guard.evaluate_history(
        [
            user_message("Old request."),
            *[call(f"old_{index}", arguments=repeated) for index in range(5)],
            user_message("New request."),
            call("new_1", arguments=repeated),
        ]
    )

    assert decision.action == guard.GuardAction.ALLOW


def test_actual_diagnostics_are_distinct_from_marker_strings_in_source():
    guard = load_guard_module()
    strict = guard.RuntimeGuard(guard.GuardConfig(profile="max_safety"))
    definition = 'status = "LOCAL_MODEL_LOOP_DETECTED"\nflag = "DUPLICATE_READ_ALREADY_DONE"'
    source = [user_message(), output("read", definition)]
    assert strict.evaluate_history(source).action == guard.GuardAction.ALLOW
    assert strict.evaluate_proposed_call(source, call("next")).action == guard.GuardAction.ALLOW
    for marker in guard.LOCAL_MODEL_INTERFACE_MARKERS:
        for text in (
            marker,
            f"{marker}: failure",
            f"Wall time: 1 second\nOutput:\n{marker}: failure",
            '{"output":"' + marker + ': failed"}',
            [{"type": "input_text", "text": f"{marker}: failed"}],
        ):
            hit = output("failed", text)
            assert strict.evaluate_history([user_message(), hit]).loop_type == guard.LoopType.REPEATED_INTERFACE_MARKER
            assert strict.evaluate_history([hit, user_message()]).action == guard.GuardAction.ALLOW


def test_repeated_inline_check_needs_a_new_result_after_a_confirmed_patch():
    guard = load_guard_module()
    runtime = guard.RuntimeGuard(guard.GuardConfig())
    edit = {
        "type": "custom_tool_call", "call_id": "patch", "name": "apply_patch",
        "input": "*** Begin Patch\n*** Update File: example.py\n@@\n-a\n+b\n*** End Patch",
    }
    receipt = {
        "type": "custom_tool_call_output", "call_id": "patch",
        "output": "Exit code: 0\nWall time: 0 seconds\nOutput:\nSuccess. Updated the following files:\nM example.py\n",
    }
    ok = output("one", "Process exited with code 0\nOutput:\n1")
    for statement in ("print(1)", "print('result ->', 1)"):
        cmd = f"python3 - << 'PY'\n{statement}\nPY"
        check = call("one", arguments={"cmd": cmd})
        retry = call("two", arguments=json.dumps({"cmd": cmd}))
        history = [check, ok]
        read = call("read", arguments={"cmd": "sed -n '1,15p' example.py"})
        skipped = [
            call("skip", arguments={"cmd": guard.DUPLICATE_READ_FEEDBACK}),
            output("skip", "Output:\nDUPLICATE_READ_ALREADY_DONE: skipped"),
        ]
        for trail in (history, history + [read], skipped + history):
            assert runtime.evaluate_proposed_call(trail, retry).action == guard.GuardAction.RECOVER
        stale = runtime.evaluate_proposed_call(history + skipped, retry)
        assert stale.loop_type == guard.LoopType.STALE_RECOVERY_LOOP
        fresh = history + [edit, receipt]
        assert runtime.evaluate_proposed_call(fresh, retry).action == guard.GuardAction.ALLOW
        other = call("other", arguments={"cmd": "python3 - << 'PY'\nprint('other ->', 2)\nPY"})
        done = output("other", "Process exited with code 0\nOutput:\nother -> 2")
        for earlier in (history, history + [read]):
            assert runtime.evaluate_proposed_call(earlier + [other, done], retry).action == guard.GuardAction.RECOVER
            for extra in ([other, done, edit, receipt], [edit, receipt, other, done]):
                assert runtime.evaluate_proposed_call(earlier + extra, retry).action == guard.GuardAction.ALLOW
        assert runtime.evaluate_proposed_call(fresh, edit).loop_type == guard.LoopType.DUPLICATE_MUTATING_COMMAND
        for setting in ("turn_tool_call_cap", "run_max_tool_calls"):
            limit = guard.RuntimeGuard(guard.GuardConfig(**{setting: 2}))
            assert limit.evaluate_proposed_call(fresh, retry).loop_type == guard.LoopType.TURN_TOOL_CALL_CAP
    # Ambiguous, unsuccessful, concurrent and mismatched results must never
    # exempt an apparent write from the original duplicate-command stop.
    for wrong in (
        [check, ok, edit, receipt, other],
        [check, ok, edit, receipt, other, output("other", "Process exited with code 1")],
        [check, ok, edit, receipt, call("other", arguments={"cmd": "printf '->' >> out"}), done],
        [edit, check, ok, receipt],
        [edit, check, receipt, ok],
        [check, edit, ok, receipt],
        [check, ok, edit],
        [check, ok, edit, {**receipt, "call_id": "other"}],
        [check, ok, edit, {**receipt, "output": "Exit code: 1\nOutput:\nError"}],
        [check, output("one", "Process exited with code 1\nOutput:\nProcess exited with code 0"), edit, receipt],
        [check, output("other", "Process exited with code 0"), edit, receipt],
    ):
        assert runtime.evaluate_proposed_call(wrong, retry).loop_type == guard.LoopType.DUPLICATE_MUTATING_COMMAND
    strict = guard.RuntimeGuard(guard.GuardConfig(profile="max_safety"))
    assert strict.evaluate_proposed_call(fresh, retry).loop_type == guard.LoopType.DUPLICATE_MUTATING_COMMAND


def test_print_probe_rules_do_not_exempt_real_writes_or_mixed_commands():
    guard = load_guard_module()
    runtime = guard.RuntimeGuard(guard.GuardConfig())
    for cmd in (
        "python3 - << 'PY'\nimport tempfile\nprint('->', tempfile.mkdtemp())\nPY",
        "python3 - << 'PY'\nfrom tempfile import NamedTemporaryFile as tmp\nprint('->', tmp())\nPY",
        "python3 - << 'PY' > out\nprint('->')\nPY",
        "python3 - << 'PY'\nprint('->', file=open('out', 'w'))\nPY",
        "python3 - << 'PY'\nprint('->')\nPY\ntouch file",
        "python3 - << 'PY'\nprint('->')\nPY\ntouch file\ncat <<'PY'\nPY",
        "python3 - << PY\nprint('->')\nPY",
        "python3 - << 'PY'\nprint('->')\nMISSING",
    ):
        first = call("first", arguments={"cmd": cmd})
        history = [first, output("first", "Process exited with code 0\nOutput:\nOK")]
        assert runtime.evaluate_proposed_call(history, first).loop_type == guard.LoopType.DUPLICATE_MUTATING_COMMAND


def scratch_probe(index, code="print('two  spaces')", *, workdir="/app", name="check"):
    path = f"/tmp/{name}{index}.py"
    cmd = f"cat > {path} <<'PY'\n{code}\nPY\n/usr/bin/python3 {path}"
    return call(str(index), arguments={"cmd": cmd, "workdir": workdir})


def successful_probes(**kwargs):
    history = [user_message()]
    for n in range(8, 11):
        receipt = f"Wall time: {n}.01 seconds\nProcess exited with code 0\nOutput:\ntwo  spaces\n"
        history.extend((scratch_probe(n, **kwargs), output(str(n), receipt)))
    return history


def test_numbered_python_probes_send_one_notice_then_require_a_new_action():
    guard = load_guard_module()
    runtime = guard.RuntimeGuard(guard.GuardConfig(track_repeated_reads=True))
    history = successful_probes()
    assert runtime.evaluate_proposed_call(history[:-2], scratch_probe(10)).action == guard.GuardAction.ALLOW
    proposed = scratch_probe(11)
    decision = runtime.evaluate_proposed_call(history, proposed)
    assert decision.action == guard.GuardAction.RECOVER
    assert decision.metadata["completion"] == "scratch"
    feedback = guard.RECOVERY_FEEDBACK["scratch"]
    history += [call("hint", arguments={"cmd": feedback}), output("hint", "Process exited with code 0\nOutput:\nSkipped")]
    for n in (11, 12):
        assert runtime.evaluate_proposed_call(history, scratch_probe(n)).loop_type == guard.LoopType.STALE_RECOVERY_LOOP
    assert runtime.evaluate_proposed_call(history, scratch_probe(22)).action == guard.GuardAction.ALLOW
    assert runtime.evaluate_proposed_call(history, scratch_probe(11, "print(4)")).action == guard.GuardAction.ALLOW
    for unresolved in (history[:-1], history[:-1] + [output("hint", "Process exited with code 1\nOutput:\nFailed")]):
        assert runtime.evaluate_proposed_call(unresolved, proposed).loop_type == guard.LoopType.DUPLICATE_MUTATING_COMMAND
        assert runtime.evaluate_proposed_call(unresolved, scratch_probe(22)).action == guard.GuardAction.ALLOW
    overlap = history[:-3] + [history[-2], history[-3], history[-1]]
    assert runtime.evaluate_proposed_call(overlap, proposed).action == guard.GuardAction.ALLOW
    patch = call("edit", "apply_patch", {"input": "change"})
    assert runtime.evaluate_proposed_call(history, patch).action == guard.GuardAction.ALLOW
    assert runtime.evaluate_proposed_call(history + [patch], proposed).action == guard.GuardAction.ALLOW
    assert runtime.evaluate_proposed_call(history + [user_message()], proposed).action == guard.GuardAction.ALLOW


def test_numbered_checks_keep_literal_identity_and_ordinary_command_policy():
    guard = load_guard_module()
    runtime = guard.RuntimeGuard(guard.GuardConfig(track_repeated_reads=True))
    history = successful_probes()
    for changed in (
        scratch_probe(11, code="print('two spaces')"),
        scratch_probe(11, workdir="/other"),
        scratch_probe(11, name="probe"),
        scratch_probe(22),
    ):
        assert runtime.evaluate_proposed_call(history, changed).action == guard.GuardAction.ALLOW
    assert runtime.evaluate_proposed_call(history, scratch_probe(10)).loop_type == guard.LoopType.DUPLICATE_MUTATING_COMMAND
    for options in ({"track_repeated_reads": False}, {"track_repeated_reads": True, "profile": "max_safety"}):
        other = guard.RuntimeGuard(guard.GuardConfig(**options))
        assert other.evaluate_proposed_call(history, scratch_probe(11)).action == guard.GuardAction.ALLOW
    for opts in ({"turn_tool_call_cap": 3}, {"run_max_tool_calls": 3}):
        limited = guard.RuntimeGuard(guard.GuardConfig(track_repeated_reads=True, **opts))
        assert limited.evaluate_proposed_call(history, scratch_probe(11)).action == guard.GuardAction.STOP


def diagnostic_probe(n, *, compiled=False, change=lambda text: text):
    if compiled:
        exe = f"/tmp/lab/t{n}"
        path = f"{exe}.c"
        program = "int main(void) { return 0; }"
        run = f"cc -o {exe} {path} && {exe}\npython3 {path}; echo exit:$?"
        diag = f'  File "{path}", line 1\nSyntaxError: invalid syntax\nexit:1'
    else:
        path = f"/tmp/probe_worker{n}.py"
        program = "print('start')\nraise KeyboardInterrupt"
        run = (
            "python3 - <<'RUN'\nimport subprocess\n"
            f"p = subprocess.Popen(['python3', '{path}'], stdout=subprocess.PIPE, stderr=subprocess.STDOUT)\n"
            "out, _ = p.communicate(timeout=5)\nprint('exit', p.returncode)\nprint(out.decode())\nRUN"
        )
        diag = f'exit -2\nstart\nTraceback (most recent call last):\n  File "{path}", line 2, in <module>\nKeyboardInterrupt'
    cmd = f"cat > {path} <<'PY'\n{program}\nPY\n{run}"
    report = f"Process exited with code 0\nOutput:\n{diag}\n"
    return call(str(n), arguments={"cmd": change(cmd), "workdir": "/app"}), output(str(n), change(report))


def test_numbered_diagnostics_require_six_complete_matches_then_one_correction():
    guard = load_guard_module()
    runtime = guard.RuntimeGuard(guard.GuardConfig(track_repeated_reads=True))
    for compiled in (True, False):
        probes = [diagnostic_probe(i, compiled=compiled) for i in range(7, 15)]
        history = []
        for request, result in probes[:6]:
            assert runtime.evaluate_proposed_call(history, request).action == guard.GuardAction.ALLOW
            history += [request, result]
        proposed = probes[6][0]
        decision = runtime.evaluate_proposed_call(history, proposed)
        assert decision.action == guard.GuardAction.RECOVER
        assert decision.observed == 7 and decision.metadata == {"completion": "diagnostic"}
        overlap = history[:-3] + [history[-2], history[-3], history[-1]]
        for other in (history + [user_message()], history + [call("read")], history[:-1], history + [history[-1]], overlap):
            assert runtime.evaluate_proposed_call(other, proposed).action == guard.GuardAction.ALLOW
        feedback = guard.RECOVERY_FEEDBACK["diagnostic"]
        history += [call("tip", arguments={"cmd": feedback})]
        assert runtime.evaluate_proposed_call(history, proposed).loop_type == guard.LoopType.DUPLICATE_MUTATING_COMMAND
        history += [output("tip", "Process exited with code 0\nOutput:\nSkipped")]
        for item, _ in probes[6:]:
            assert runtime.evaluate_proposed_call(history, item).loop_type == guard.LoopType.STALE_RECOVERY_LOOP
        edit = call("edit", "apply_patch", {"input": "change"})
        assert runtime.evaluate_proposed_call(history, edit).action == guard.GuardAction.ALLOW


def test_numbered_diagnostics_ignore_only_the_matching_scratch_paths():
    guard = load_guard_module()
    runtime = guard.RuntimeGuard(guard.GuardConfig(track_repeated_reads=True))
    for compiled, token, replacement in (
        (False, "timeout=5", "timeout=6"), (False, "start", "next"), (True, "return 0", "return 1"),
        (True, "cc -o", "cc -g -o"), (True, "line 1", "line 2"), (True, "exit:1", "exit:2"),
        (True, "syntax", "syntax 17"), (True, "/tmp/lab/", "/tmp/different/"),
        (False, "exit -2", "exit -3"), (False, "python3", "python3.11"),
    ):
        history = [row for n in range(1, 6) for row in diagnostic_probe(n, compiled=compiled)]
        history += diagnostic_probe(6, compiled=compiled, change=lambda text: text.replace(token, replacement))
        proposed, _ = diagnostic_probe(7, compiled=compiled)
        assert runtime.evaluate_proposed_call(history, proposed).action == guard.GuardAction.ALLOW


def test_numbered_diagnostics_require_local_paths_and_intact_error_evidence():
    guard = load_guard_module()
    runtime = guard.RuntimeGuard(guard.GuardConfig(track_repeated_reads=True))
    for token, replacement in (
        ("/tmp/", "/app/"), ("/tmp/", "/tmp/../"), ("<<'PY'", "<<PY"),
        ('File "/tmp/', 'File "/tmp/other/'), ("line 2", "not a frame"), ("code 0", "code 1"),
        ("code 0", "code 1\nProcess exited with code 0"), ("exit -2", "exit 0"),
        ("KeyboardInterrupt", "Finished"), ("start", "tokens truncated"), ("start", "a" * 16385),
        ("print('start')", "print(__file__)"), ("\nRUN", "\nRUN\ntouch output"),
    ):
        calls = [diagnostic_probe(i, change=lambda s: s.replace(token, replacement)) for i in range(1, 8)]
        history = [row for pair in calls[:6] for row in pair]
        assert runtime.evaluate_proposed_call(history, calls[-1][0]).action == guard.GuardAction.ALLOW


def test_numbered_diagnostics_preserve_existing_controls():
    guard = load_guard_module()
    history = [row for i in range(1, 7) for row in diagnostic_probe(i)]
    proposed = diagnostic_probe(7)[0]
    for opts in ({}, {"track_repeated_reads": True, "profile": "max_safety"}):
        runtime = guard.RuntimeGuard(guard.GuardConfig(**opts))
        assert runtime.evaluate_proposed_call(history, proposed).action == guard.GuardAction.ALLOW
    for opts in ({"turn_tool_call_cap": 6}, {"run_max_tool_calls": 6}):
        runtime = guard.RuntimeGuard(guard.GuardConfig(track_repeated_reads=True, **opts))
        assert runtime.evaluate_proposed_call(history, proposed).action == guard.GuardAction.STOP


def test_numbered_diagnostics_do_not_collapse_arguments_that_select_other_cases():
    guard = load_guard_module()
    runtime = guard.RuntimeGuard(guard.GuardConfig(track_repeated_reads=True))
    for selector in ("./check-case /tmp/lab/t{}", './check-case "$(basename /tmp/lab/t{})"', "do-work", "cat example"):
        calls = [
            diagnostic_probe(
                i, compiled=True,
                change=lambda s: s.replace("\npython3", f"\n{selector.format(i)}\npython3"),
            )
            for i in range(1, 8)
        ]
        history = [row for pair in calls[:6] for row in pair]
        assert runtime.evaluate_proposed_call(history, calls[-1][0]).action == guard.GuardAction.ALLOW


def test_numbered_checks_keep_static_trace_paths_and_detect_changes_to_them():
    guard = load_guard_module()
    runtime = guard.RuntimeGuard(guard.GuardConfig(track_repeated_reads=True))
    history = []
    for n in range(1, 7):
        history += diagnostic_probe(n, change=lambda s: s.replace(
            "  File ", '  File "/tmp/runtime/lib/worker.py", line 7\n  File '
        ))
    proposed, _ = diagnostic_probe(7)
    assert runtime.evaluate_proposed_call(history, proposed).action == guard.GuardAction.RECOVER
    history[-1]["output"] = history[-1]["output"].replace("/tmp/runtime", "/tmp/other")
    assert runtime.evaluate_proposed_call(history, proposed).action == guard.GuardAction.ALLOW


def test_numbered_checks_with_explicit_status_require_an_unambiguous_printed_result():
    guard = load_guard_module()
    runtime = guard.RuntimeGuard(guard.GuardConfig(track_repeated_reads=True))
    for program, printed, match in (
        ("print('done')", "done\nexit:0", True),
        ("print(open('file').read())", "done\nexit:0", False),
        ("print('done')", "exit:0", False),
        ("print('done')", "other\nexit:1\nexit:0", False),
        ("print('done')", "done\nexit:1", False),
        ("print('done')", "Traceback (most recent call last):\nexit:0", False),
        ("print('done')", "done\nexit:0\nlater", False),
    ):
        history = []
        for n in range(1, 8):
            path = f"/tmp/test_pool{n}.py"
            cmd = f"cat > {path} << 'PY'\n{program}\nPY\npython3 {path}; echo exit:$?"
            proposed = call(str(n), arguments={"cmd": cmd})
            if n < 7:
                history.extend((proposed, output(str(n), f"Process exited with code 0\nOutput:\n{printed}\n")))
        expected = guard.GuardAction.RECOVER if match else guard.GuardAction.ALLOW
        assert runtime.evaluate_proposed_call(history, proposed).action == expected


def test_numbered_checks_require_matching_completed_sequential_output():
    guard = load_guard_module()
    runtime = guard.RuntimeGuard(guard.GuardConfig(track_repeated_reads=True))
    history = successful_probes()
    for changed in (
        history[:-1],
        history + [history[-1]],
        history[:2] + [history[3], history[2]] + history[4:],
        history[:3] + [call("other")] + history[3:],
        history[:3] + [user_message()] + history[3:],
        history[:-1] + [output("10", "Process exited with code 0\nOutput:\nother")],
    ):
        assert runtime.evaluate_proposed_call(changed, scratch_probe(11)).action == guard.GuardAction.ALLOW
    for bad in (
        "", "Output:", "Process exited with code 1\nOutput:\nsame", "Process exited with code 0\nOutput:\n",
        "Process exited with code 1\nProcess exited with code 0\nOutput:\nsame",
        "Process exited with code 0\nOutput:\nbash: permission denied\nsame",
        "Process exited with code 0\nOutput:\nsame ... 4 tokens truncated ...",
    ):
        invalid = [dict(row, output=bad) if "output" in row else row for row in history]
        assert runtime.evaluate_proposed_call(invalid, scratch_probe(11)).action == guard.GuardAction.ALLOW


def test_numbered_scratch_pattern_excludes_other_files_and_shell_programs():
    guard = load_guard_module()
    runtime = guard.RuntimeGuard(guard.GuardConfig(track_repeated_reads=True))
    for kw in (
        {"name": "artifact"},
        {"code": "print(__file__)"},
        {"code": "print(open('status').read())"},
        {"code": "print('x')\nPY\ntouch result\ncat <<'PY'"},
        {"code": "print('x')\nwith open('log', 'a') as f: f.write('x')"},
    ):
        assert runtime.evaluate_proposed_call(successful_probes(**kw), scratch_probe(11, **kw)).action == guard.GuardAction.ALLOW


def test_probe_feedback_preserves_execution_arguments_and_delimiters():
    guard = load_guard_module()
    runtime = guard.RuntimeGuard(guard.GuardConfig(track_repeated_reads=True))
    history = successful_probes(name="probe")
    proposed = scratch_probe(11, name="probe")
    assert runtime.evaluate_proposed_call(history, proposed).action == guard.GuardAction.RECOVER
    original = proposed["arguments"]
    for args in (
        {**original, "sandbox_permissions": "require_escalated"},
        {**original, "cmd": original["cmd"].replace("python3 /tmp/probe11", "python3 /tmp/probe12")},
        {**original, "cmd": original["cmd"] + "\nls"},
        {**original, "cmd": original["cmd"].replace("<<'PY'", "<<PY")},
    ):
        changed = call("other", arguments=json.dumps(args))
        assert runtime.evaluate_proposed_call(history, changed).action == guard.GuardAction.ALLOW
