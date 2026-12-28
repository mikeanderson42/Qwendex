# Connect a local model

Start with the [quickstart](quickstart.md). Qwendex ships client and bridge
code. You supply the model, inference server and any provider credentials.

## Choose who handles the prompt

| Workflow | Model connection | What to check |
| --- | --- | --- |
| `codex` | Your usual Codex provider | The provider and model in Codex |
| `qdex` | Your main Codex model, with Qwendex controls | The selected model and Manager mode. Turning Local on does not switch the main model. |
| `scripts/qwendex exec --seat auto --prefer-local` | An eligible local seat when available, otherwise the configured primary seat | Check the execution receipt. Use prompts that may go to either provider. |
| Dedicated local Codex | Responses bridge → Chat Completions server | Verify the target and model ID before starting work. |
| Native Chat clients such as OpenCode or Hermes | Directly to a compatible Chat Completions server | Configure the server URL, model and tool format in that client. |

The bridge matters when the model server understands Chat tool calls but
does not implement all the Responses tools that Codex sends. Even a server
that answers `/v1/responses` can ignore a custom patch tool. With native
tools enabled, the bridge presents a declared patch tool as a function,
converts its output back to the Codex format and pairs results by call ID.
Codex owns file edits and approvals. A successful model listing or a text
reply alone cannot verify that path.

## Try a dedicated local session

Use two terminals at the repository root. This example assumes a trusted
loopback server on port `8000` that serves the alias `qwen-local`, supports
a 32,768-token context and accepts native function tools. A compatible
llama.cpp server can expose this alias directly. A local LiteLLM proxy can
also map it to the served model. Replace the host and alias to match your
setup. Both base URLs below omit `/v1`.

In the first terminal, confirm the alias is present, then launch the bridge.

```bash
curl -fsS http://127.0.0.1:8000/v1/models
LOCAL_QWEN_MODEL=qwen-local \
CODEX_TEXTGEN_TARGET_BASE=http://127.0.0.1:8000 \
CODEX_TEXTGEN_CONTEXT_LIMIT_TOKENS=32768 \
CODEX_TEXTGEN_NATIVE_TOOLS=true \
scripts/run_codex_textgen_bridge.sh
```

In the second terminal, check the bridge target and try a read-only request.

```bash
curl -fsS http://127.0.0.1:1234/status
curl -fsS http://127.0.0.1:1234/v1/models
LOCAL_QWEN_MODEL=qwen-local LOCAL_QWEN_BASE=http://127.0.0.1:1234 \
scripts/run_local_qwen_codex.sh --minimal --ephemeral --sandbox read-only \
  --exec 'Reply exactly QWENDEX_OK'
```

For a tool check, use an expendable project containing a text file. Ask the
client to read it, change one line under `workspace-write`, read it back and
report the result. Inspect the actual diff. To use the installed Qdex launcher
with this running bridge in a project, point Codex's local provider at the
**bridge** URL, including `/v1`.

```bash
CODEX_OSS_BASE_URL=http://127.0.0.1:1234/v1 \
qdex --qdex-permission-mode read-only -C /path/to/project \
  --oss --local-provider lmstudio -m qwen-local
```

Here `lmstudio` selects Codex's compatible local provider. The HTTP server on
port `1234` is the Qwendex bridge. The dedicated script checks bridge health,
context and guard settings before launch. When invoking `qdex` directly,
check those settings yourself. Review enabled tools and integrations as
well. Selecting a loopback model does not block network access by tools.

For repeated use, start with the
[sample environment](../../config/local_llm_stack/local_harness.env.sample)
and save your own values in the ignored `config/local_llm_stack/local_harness.env`.
It is sourced by the launcher, so use only trusted shell settings. Native
tools are opt-in. Keep the default compact tool format for backends that
require it. See [LLMStack](llmstack.md) for managed services.

## Use one MCP function

If your Codex client already exposes a trusted MCP function, the native
bridge can present it to a Chat model. For example, if your server is
named `tables` and its function is `preview`, set these values before
starting the bridge.

```bash
export CODEX_TEXTGEN_NATIVE_TOOLS=true
export CODEX_TEXTGEN_NATIVE_MCP_TOOL=mcp__tables.preview
scripts/run_codex_textgen_bridge.sh
```

Codex must declare that function in the current request. The Chat model
sees `mcp__tables__preview`. The bridge restores the namespace and call ID
for Codex to handle execution and approvals. It skips deferred or ambiguous
declarations. This setting does not install a server or expose its other
methods. Use a non-sensitive sample and check the client tool result
before relying on the integration. Clear the selector and restart the
bridge to disable it.

If the server guarantees that the function only reads data, you can
allow longer scans of distinct pages. Start the bridge with this selector
in place of the one above.

```bash
export CODEX_TEXTGEN_NATIVE_MCP_TOOL=read-only:mcp__tables.preview
```

The prefix tells the balanced loop guard to treat each new set of
arguments as a separate read. Repeated pages and the overall call budget
still count. This setting describes the function to the guard. It cannot
prevent a server from making changes. Leave the prefix off for a writer,
a mixed-purpose tool or a server you have not checked. The default action
limit still applies under `max_safety` or when you set a custom read-loop
threshold, read window or action threshold.

## Check a local file edit

The [default catalog](../../config/local_llm_stack/qwen_local_model_catalog.json)
used by the dedicated launcher encourages the model to group independent
reads, split large operations and check each saved result. If you supply
your own catalog, review its `base_instructions` when upgrading.

In a disposable, writable project, ask the model to read a small CSV,
create a second table with one calculated column, then open the saved
table and check the numbers. Confirm the original stayed unchanged.

The bridge can reject a heredoc that mentions a data file even for a
read. Shortening the command alone may hit the same rule. Use a direct
read such as `head`, use the declared patch tool for a small edit and
check the output separately. In balanced native mode the bridge can
explain the file restriction after a confirmed general notice or a
successful edit following a patch-format notice. Both
notices count toward the tool budget. A clean CLI exit alone does not
prove that the file was saved.

## Use local assistance with a primary model

From the repository root, inspect the configured policy and a proposed route.

```bash
scripts/qwendex seat qwen --json
scripts/qwendex route --seat auto --task-class exec --prefer-local --json
```

The preview does not reserve a provider. Execution rechecks availability,
local routing and task eligibility. To try a low-risk prompt and inspect
the route that actually ran, use

```bash
QWENDEX_QDEX_PERMISSION_MODE=read-only \
scripts/qwendex exec --seat auto --prefer-local --json -- 'Reply exactly QWENDEX_OK'
scripts/qwendex receipt latest --json
```

Keep private prompts, logs, receipts and model paths out of public issues.
The primary session retains review and publication decisions.

## What we measured

These are selected development runs on isolated tasks. The comparisons use
different protocols. Read each group separately. Times are elapsed seconds
summed across attempts, with no adjustment for startup or tool overhead.

### Local coding with Muse Glimmer 1.5 30B

We used a UD-Q4_K_XL quantization, Medium effort, no adapter and two seeds
per task. The two repository fixes covered a launcher setting and a guard
for repeated reads. The third task involved streamed JSON in HTTPX.

| Client | Repository fixes | HTTPX | Total passed | Total seconds |
| --- | ---: | ---: | ---: | ---: |
| Qdex via the bridge | 4/4 in 124.92 s | 2/2 in 328.49 s | 6/6 | 453.41 |
| OpenCode via Chat | 4/4 in 100.84 s | 2/2 in 151.66 s | 6/6 | 252.50 |

OpenCode was faster on these tasks. Most of the gap came from HTTPX.
These were matched development runs under the earlier scoring protocol.
In a **separate** HTTPX repair check with stricter validation, Qdex at
Medium passed 108 new checks and 1,404 regression checks in 149.78 seconds.
An XHigh attempt on the same seed timed out at 295 seconds. A subsequent
High build passed 107 of 108 new checks. More reasoning did not guarantee
a correct result within the budget.

### Did the bridge change tool behavior?

One read, edit and verify probe per client and route gave the following
results on a local server.

| Client | Direct Responses connection | Through the bridge |
| --- | --- | --- |
| Stock Codex | Read only, no edit | Applied and verified the edit |
| Qdex | Read only, no edit | Applied and verified the edit |

The direct connection skipped custom tools in this setup. This check
isolates a compatibility problem on that path. Other Responses servers
may implement the full tool contract.

### Hosted comparison

With GPT-6.2 Sol at Max effort, we tested one first attempt on each of two
repository fixes and one structured records audit. We checked the outputs,
scope and regression tests independently of the model's final answer.

| Native client | Launcher fix | Guard fix | Audit | Total passed |
| --- | ---: | ---: | ---: | ---: |
| Qdex on Codex 0.180.0 | 59.30 s | 33.81 s | 32.31 s | 3/3 |
| Stock Codex 0.179.0 | 69.52 s | 51.44 s | 29.76 s | 3/3 |

The client builds differed and each task ran once. Neither timing nor
success rates establish a general advantage. These are private fixture
checks, separate from public leaderboards and the [release verification
gates](verification.md). For reproducible checks in this repository, see
the [test bench](testbench.md) and the [native tool tests](../../tests/smoke/test_local_qwen_native_tools.py).
