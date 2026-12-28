# Qwendex Failure Modes

Use this file when diagnosing Qwendex, local-Qwen, or patched Codex behavior.

## Critical Patterns

- Slow tool turns can include Python CLI compilation on both sides of
  each tool call. For a pinned runtime check `qwendex runtime status --json`
  and the installed generation's manifest. An incompatible interpreter
  compiles the CLI in memory. Rebuild the generation with the target
  interpreter if necessary. Leave the hook registrations in place.
  Test cache selection, invalidation and hook parity with
  `python3 -m pytest -q tests/smoke/test_qwendex_runtime_generations.py -k hook_cache`.
- When an inline Python syntax check repeats, a mode literal such as
  `compile(sample, '<check>', 'exec')` can appear alongside a greater-than
  sign in the input. In the balanced profile a completed repeat may
  receive a notice. Keep explicit execution, writes and incomplete
  results blocked. Run
  `python3 -m pytest -q tests/smoke/test_local_qwen_native_tools.py -k compile_mode`.

- Local-off routes to Qwen: routing contract failure; block release.
- Receipt schema or digest invalid: provenance failure; block release.
- For `LOCAL_MODEL_TOOL_CALL_TOO_LARGE`, check the reason before
  shortening a command. A heredoc that mentions a text or data file
  can trip the file restriction even below the size limit. Inspect
  the file directly or use the declared patch tool for edits.
- `LOCAL_MODEL_TOOL_CALL_TRUNCATED`: generated command was cut off; rerun the
  smallest stage with bounded output.
- `LOCAL_MODEL_TOOL_MARKUP_SUPPRESSED`: raw tool markup leaked toward the user;
  tighten bridge/parser handling.
- `LOCAL_MODEL_LOOP_DETECTED`: model repeated after artifact creation; stop and
  inspect bridge state before retrying.
- Visible XML/tool-call markup in stdout/transcripts: rendering or bridge
  corruption; block release.
- Dev ledger outside `.qwendex-dev/state`: state isolation failure; block dev
  release verification.
- Codex version unsupported by patch manifest: patched-TUI claim is blocked
  until anchors are refreshed.
- Bare `qdex` resolves to a shell function that injects `-C`: native argv
  parity failure; remove the shadow before diagnosing the installed launcher.
- One immutable Manager launch candidate exists but its root turn is empty:
  `turn_unattached`; bind only through the canonical resolver at the first
  trusted root event, never by newest row or repository.
- A live launch policy hash changes after an Agent Manager toggle: current-
  launch policy drift; hooks must use the preflight-exported effective policy
  and leave the toggle for the next launch.
- Missing or ambiguous Manager attachment: advisory association gap; Stop must
  exit without guessing a decision or mutating unrelated lifecycle state, and
  the root final response remains available.

## Debug Order

1. Run `qwendex-dev doctor`.
2. Run `qwendex-dev verify --tier quick`.
3. Inspect `.qwendex-dev/results/meta/dev_status.json`.
4. For bridge issues, run `scripts/run_local_qwen_codex.sh --check`.
5. For parser/receipt issues, run `scripts/llm harness-gate --json` and
   `scripts/llm harness-eval --all --json`.
6. For Codex TUI issues, run `qwendex-dev codex-source preflight`.

Fix code-gated contracts before changing prompts.

## When a local single-agent request still receives worker advice

Check the final argument list and the tool definitions that reach the
model. A local `qdex exec --oss --no-subagents` request should disable
multi-agent V2 and omit delegation hints. The regular Manager route
still uses V2. A later `--subagents` before the option barrier selects
the regular route. The local launcher's `--minimal` mode keeps its
explicit developer instructions and sandbox choice.

From the repository root, run the focused checks.

```bash
python3 -m pytest -q tests/smoke/test_qdex_delegation_policy.py tests/smoke/test_qwendex_cli.py tests/smoke/test_local_qwen_bridge_v2_package.py -k 'single_agent or local_launcher'
```

## When a local edit ends without a change

Check the files and the grader even when the CLI exits successfully. A
rejection rendered as assistant text can finish a turn with exit code zero.
Use the bridge `/status` endpoint to check `native_tools` and the runtime guard
profile. The native path needs structured Chat tool calls from the backend.
The client must declare the patch tool for the bridge to forward it.
Use `CODEX_TEXTGEN_NATIVE_TOOLS=true` with
`scripts/run_codex_textgen_bridge.sh` for that path. Backends that emit
compact text calls use the compact path.

Run `python3 -m pytest -q tests/smoke/test_local_qwen_native_tools.py`
to check the request schema, streamed output, tool results and bounded
recovery without starting a model. Include
`tests/smoke/test_local_qwen_runtime_guard.py` to check initial exploration,
later read loops, duplicate edits and call budgets.

If a client repeatedly asks for smaller ranges of one file, compare the
actual tool result with the requested range. The local launcher's
`--check` displays the tool output token limit. An explicit
`LOCAL_QWEN_TOOL_OUTPUT_TOKEN_LIMIT` controls that size independently of
the number of calls allowed by the bridge. A repeated Git status check
after a directory change can receive a hint to inspect the prior result.
Always check the submitted files and any required commit separately.
For a native balanced client, verify that a single text-file read can
return the end of a file longer than 220 lines when it fits in the
client budget. A failing Git diff must also retain its exit status.

For unexpected stops, inspect the bridge's `/status` response. In balanced
native mode, `read_loop_basis` defaults to `repeated_reads`. The compact path,
`max_safety` and explicit `CODEX_TEXTGEN_READ_LOOP_THRESHOLD` or
`CODEX_TEXTGEN_READ_LOOP_WINDOW` settings report `all_reads`. For a stale
read after a patch, check that the original read result arrived before
the edit, the client confirmed the patch, and the command and working
directory match. Confirm the next result includes the new text.

`CODEX_TEXTGEN_TURN_TOOL_CALL_CAP` sets the per-turn ceiling, shown as
`turn_tool_call_cap`. A lower run budget can still stop work earlier.
Check for an unsubmitted change when a task hits either ceiling.

## When a server can read a file but cannot edit it

A Responses endpoint can accept function calls while silently dropping
custom tools. Check for a declared custom `apply_patch`, a raw patch with
the same call ID on the way back to the client and a matching result on
the next turn. Keep assistant commentary with its tool calls so all results
follow that message. In a disposable workspace, verify the file contents after
the edit. A success receipt alone can also describe a context-only hunk.
If an identical hunk follows, check for a single fixed correction and
verify that the client received no second edit. The balanced native
bridge requires an unambiguous success for the prior patch and an
available shell. A repeat with an actual text change stays blocked.
Run `python3 -m pytest -q tests/smoke/test_local_qwen_native_tools.py -k 'repeated_no_change or repeated_write_still'`.

For a check that stops after an edit, compare its complete command and
working directory with the last successful check. Inspect the order of
the check result, patch and patch result. A quoted Python program can
contain `>` in a printed string. A redirect in the shell header still
needs write protection. Check the response finish reason as well. A
clipped tool call cannot execute. When the client permits a shell, the
balanced native path can return a fixed notice so the model can submit
a complete patch or a smaller command. Check the call IDs, exit
headers and output sections in order. A second notice requires a
confirmed first notice and either a completed new inspection or a
switch directly from a shell warning to an output-clipped patch.
An immediate repeat of the same failure stops, as does a third
suppression within the request. A forced patch-only request retains
its original restriction. After a cut-off patch, inspect the diff to
distinguish earlier successful changes from work that never ran.

If a client stops after repeating a different inline check, compare
the replacement call IDs, their results and the order of intervening
shell calls. A tagged notice applies to the check it replaced. An
untagged notice or overlapping work cannot establish two independent
completed checks. After a branch change the earlier result may be
stale. Check the current tree before relying on that result.
Run `python3 -m pytest -q tests/smoke/test_local_qwen_native_tools.py -k 'intervening or interleaved or short_text_heredoc'`.

If an identical Python file analysis stops at a comparison, check
the earlier exit status, call ID and intervening tools. A direct
`open("path").read()` can qualify for one fixed notice on a duplicate.
Writes, incomplete results and a second retry must remain blocked.
Run `python3 -m pytest -q tests/smoke/test_local_qwen_native_tools.py -k 'repeated_python_file or python_file_notice'`.

For a duplicate stop during a long edit, check whether the repeated
command is the fixed read warning. With default native settings the
loop guard uses a tagged notice to count the original read. Missing
identifiers or old sessions with untagged notices can prevent
attribution. Confirm that a repeated single-file inspection
received the new contents after a patch and a finished test.
Run `python3 -m pytest -q tests/smoke/test_local_qwen_native_tools.py -k 'different_duplicate or native_check_after'`.

When a client spends its turn on numbered temporary Python checks,
compare the program, interpreter, directory, arguments and previous
output. A changed program or an intervening action breaks the sequence.
The native balanced guard can skip a fourth identical probe after three
ordered successful receipts. A changed working directory, mismatched
file paths, overlapping calls, a missing result or a failed check cannot
establish that sequence.

For recurring child errors, check the shell and child statuses separately.
Six completed wrappers can all report the same child failure. Compare the
temporary paths in the commands and tracebacks, the program text and
the actual output. Changing a flag, program, case argument or diagnostic
should prevent a match. The bridge can skip the next unchanged experiment
and ask the client to address the failure. A direct printed Python check
with a terminal success report uses this same six-result window. Empty
results and inconsistent status lines do not qualify. Run the numbered checks in
`tests/smoke/test_local_qwen_runtime_guard.py` with
`-k 'numbered or probe_feedback'`.
