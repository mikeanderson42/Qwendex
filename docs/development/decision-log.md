# Qwendex Development Decision Log

## Count distinct pages for a selected MCP reader

The action guard groups repeated function names. A reader can reach that
limit by opening different pages in a single table. Allow an operator to
classify one existing selector as read-only. Check its declaration on
every request before using the balanced read rules for proposals and
replayed calls. Preserve the stricter profile, explicit thresholds, call
caps and collision handling. Never infer this property from page names,
the model's arguments or a client annotation.

## Limit setup for generated agent hooks

Tool events start a fresh CLI process. Build only the agent parser for
the exact generated hook command, share its arguments with the full CLI
and keep the same dispatch and policy checks. Use the full parser for
custom options, other events and help. Load HTTP request support when a
local probe needs it. Compare the parsed arguments for every generated
event and exercise the actual hook output in the smoke suite.

Explain the next permitted step when rejecting an unsupported read-only
command. Put delegation and verification advice in the Manager guidance.
Keep the worker limits, read-only rules and reasoning settings independent
of that advice.

## Preserve client ownership of an optional MCP function

Some Chat backends accept only flat function names. Let operators select
one directly declared function by namespace and name in native mode.
Keep the setting empty by default. Require a unique declaration, an
object schema and a matching client tool selection. Never discover or
execute servers in the bridge. Restore the namespace for the response
and preserve call IDs across streaming and replay. Keep colliding flat
calls distinct in history. A forced choice that cannot be resolved must
not leave another tool available to the model.

## Explain a second, different local restriction

A shorter command can fit the size budget and still contain a heredoc
that mentions a data file. A generic size hint cannot explain that rule.
In balanced native mode allow the fixed file notice immediately after a
confirmed generic notice. Require the matching successful command result
and no pending calls. Reuse the existing two-notice and tool budgets.
Keep both commands blocked and let the client apply any subsequent edit.
If the next action instead uses the recommended patch tool with invalid
syntax, return the fixed format hint within the same two-notice limit.

The second notice can also help when a model fixes a malformed patch
and then tries a restricted verification command. Require a confirmed
patch-format notice and the successful result of the corrected custom
patch before returning file guidance. A proposed patch alone is insufficient.

In a scripted CLI replay, the old path ended before the file was written.
The revised path returned two notices, accepted a declared patch and
returned the saved contents on a separate read. This checks the protocol.
A model can still repeat the same rejected action or make an incorrect
edit. The local catalog gives direct reading and verification guidance.

## Allow a separate High budget on compatible templates

The local bridge previously mapped both High and XHigh to the same template
value. Operators can set `CODEX_TEXTGEN_REASONING_BUDGET_HIGH` or pass
`--reasoning-budget-high` with a positive token count to enable a separate
High effort. The bridge then advertises High in its status, forwards the
requested tier and applies the normal output reserve. Profiles that omit
the setting retain their existing High to XHigh mapping. Explicit XHigh
requests keep their existing budget.

## Cache CLI compilation for installed hooks

Every pre-tool and post-tool hook starts a separate interpreter. Build
one source-hash-checked CLI cache from the staged Python source before
sealing the runtime tree. Include its digest in the generation manifest.
Exclude incoming bytecode and keep the generated cache in the immutable
generation. The cache contains code only. Each invocation still reads
the event, resolves policy, runs the hook and records its normal result.

The CLI and standalone recovery builder invoke the same isolated Python
compiler with relative inputs. This keeps the caller's already loaded
objects out of the bytecode serialization. Both build routes must return
the same generation for identical inputs on the same interpreter.

Only the pinned `agent hook` command selects the loader. It uses the
generation's CLI source and a single cache path. Python checks the
format and source hash, with in-memory compilation on a miss. Regular
commands and source checkouts continue to run the CLI directly.

## Recognize syntax checks when suppressing a repeat

The words `exec` and `eval` can be literal mode arguments to Python's
`compile`. For a completed, repeated inline check, count only exact
mode literals before offering the existing fixed notice. Apply the same
receipt, ordering and budget rules. Do not replay the duplicate or
extend its command-size allowance.

## Target Codex 0.180.0 for the Qwendex 0.6.14 development build

Pin `rust-v0.180.0` at `cc8ab2ea5654c15673ca3095fee461c88429a0c3`,
the normalized lockfile, source patch and the existing sandboxed V8
152.2.0 assets. The renamed helper import belongs to the upstream source.
Preserve it on both sides of the new patch and keep the 0.179.0 anchor.
Both versions retain the existing worker inheritance and depth controls.
Each runtime generation requires the matching code-mode host. The previous
generation remains available for rollback. A local build grants no new
production certification or publication status.

## Honor explicit single-agent selection in local execution

Codex 0.180.0 gives the multi-agent V2 feature priority over the
`--no-subagents` preference. On a fresh `qdex exec --oss` request
that explicitly selects a single agent, turn V2 off for that process
and omit worker hints. The last selection before `--` wins. Keep the
owner's instructions, output preferences, ordinary admission checks,
Manager preflight and lifecycle records. The session marker only
controls advice. Recompute it for each launch.

The standalone local Codex launcher now explicitly selects one agent
in `--minimal` mode. Interactive sessions, hosted requests and ordinary
Manager launches retain their current policy.

## Preserve client edits and tool turns in the native Responses bridge

With `--native-tools`, the bridge exposes a client-declared custom
`apply_patch` as a Chat function with one required string. It restores the
raw patch and call ID in the Responses output and links the client result
on replay. Codex still applies the patch and owns path checks, permissions
and approval. Unsupported and ambiguous declarations stay unavailable.
Native dispatch uses structured calls and exact names. Compact text parsing
remains available for backends configured for that protocol.

Keep the initial developer instructions in the system message. Group
assistant commentary and parallel tool calls into a single Chat turn.
Match results by call ID, including replies that arrive after another
batch has started. Keep confirmed pairs when the next turn disables tools.
Drop unmatched results and calls with missing or ambiguous IDs. Keep any
commentary and warn about unconfirmed results without copying tool text
into instructions. Stop at a new user request. After a native tool result,
the next turn continues from that result. Repeating the
tail of the task as a new user message obscured the actual request and the
last tool result. Retain explicit recovery instructions for missing results,
interface errors and loop decisions. A success receipt for a single update
hunk with identical before and after text carries a warning to verify the
file. The original result and patch remain available.

If the client repeats that exact single unchanged hunk, keep the
duplicate edit blocked. In balanced native mode, a unique successful
receipt for the latest patch permits one fixed correction through a
declared, permitted shell. Charge the notice to the same tool budgets.
Further repeats, ambiguous results and duplicate changes still stop.

Start the rolling read window at the first non-read action. A branch
checkout often happens before the client reads the source. In balanced
native mode, count revisits to a read in that window. Eight revisits in
the last fifteen calls trigger the default stop. The compact path,
the stricter profile and explicit read thresholds or windows still count
every read. Custom patches count toward budgets and duplicate checks.
Allow a fresh single-file check after a confirmed patch when the history
shows the original read finished before that patch started. A file can
be missing before an edit. A finished shell test or notice in between
does not invalidate that order. Pending or contradictory receipts
cannot establish the sequence.

For native goal sessions, Codex declares a group of functions under
the Responses namespace `goals`. Expose only its declared `create_goal`,
`get_goal` and `update_goal` functions to a flat chat backend. Preserve
the client schema and return the namespace on both streamed and
completed calls. A restricted choice applies to the namespace and
the name together. A same-named standalone tool takes precedence
when both are available. Omit duplicate members and other namespaces.
The client owns the goal lifecycle.

The balanced native profile allows a bounded, literal text-file write.
After suppressing an incomplete patch or a clipped or oversized shell
command, the bridge can return a fixed feedback command. A second
notice requires a successful notice result and evidence of progress.
A fresh read or inline check with a successful, nonempty result qualifies.
After a command warning, a new confirmed patch also qualifies if a
subsequent command reaches the output limit. In that case suggest short
checks and completion of the requested delivery.

When the warning is the last tool and all previous calls have settled,
switching to a patch can also qualify. If the patch hits its output
limit, suggest checking the diff and finishing the work. If the client
acknowledges the exact text-file warning and then produces a malformed
patch, explain the required delimiters and added-line prefixes once.
Never forward the partial edit. The same cap of two notices
applies across all these cases. Both notices require a separately
permitted shell and consume the normal call budgets. The rejected
command or edit never runs. On native replay the model receives the
notice result and call ID with empty arguments. Exact copies of the
bridge's own notice commands are rejected. Hard stops,
marker suppression and the stricter profile retain their existing roles.
When replaying tool results, count emitted diagnostic lines once per result.
Quoted constants in source code previously caused a false stop and removed
the rest of the file from the model's context. Outgoing assistant text and
command arguments still receive the original marker checks.

An inline script that mentions a text or data filename can trigger
the heredoc restriction even when the command fits both size limits.
Explain that restriction in a fixed notice. Suggest a direct read or
a declared patch tool. The notice shares the existing suppression
budget with size, clipping and malformed patch feedback.

In a completed Python heredoc, a greater-than comparison can resemble
shell redirection. For duplicate feedback only, recognize a printed
check with direct `open("path").read()` calls on literal paths. Require
matching arguments and ordered, successful tool results. Skip the
duplicate and return one fixed notice. This does not change the shell
limits, the file restrictions, or eligibility to run a check again
after an edit.

The balanced guard also gives one retry hint for an immediate duplicate
of a completed Git overview after a literal directory change. Check the
original command, working directory and matching successful process result.
This rule runs after the existing stop checks. It leaves general shell
classification and the rolling read window unchanged.

When a balanced native client attempts the same literal directory setup
and listing after a confirmed success, suppress the command and allow a
single fixed notice. Require the same directory in both parts, a matching
working directory and a unique successful receipt. If the client repeats
it again, stop. Every notice, including a duplicate read in a parallel
batch, must fit both the run budget and the remaining turn budget.

Numbering a temporary script can hide an otherwise identical loop.
In balanced native mode with the default read policy, check consecutive
Python probes named `/tmp/checkN.py` or `/tmp/probeN.py`. After three
matching, successful, sequential checks, replace the next numbered
probe with one fixed notice. Require the same quoted program, invocation,
working directory, options and nonempty output. An immediate repeat stops.
Keep the original mutation keys and all existing call limits. Never use
the comparison to authorize a command or treat an edit as complete.

The same failure can recur when a secondary program runs the test.
After six consecutive numbered scratch checks with the same diagnostic,
replace the seventh with a fixed correction. Require successful outer
commands, a nonzero child status, a frame naming the temporary source,
and a terminal exception. Compare the program literally. Allow the
number to change only in its temporary path, companion executable and
matching stack frames. Changed output or an intervening tool breaks
the sequence. This signal records a repeated failure and never credits a
successful test. All ordinary invocation keys and budgets still apply.

The same six-result window covers a direct printed Python check with
an explicit shell exit report. Require nonempty matching output followed
by a single successful status. A prior conflicting status or traceback
cannot establish success. For recurring errors, keep unrelated paths such
as library frames literal so a change in the environment breaks the match.

A completed inline Python check may need to run again after a successful
edit. Match the original command, working directory and ordered tool results.
An independent completed check can intervene. Overlapping calls do not
establish whether a check saw an edit. Each receipt needs a unique
call of the matching type, an exit status and an output section.
The balanced guard suppresses an unchanged repeat and gives the model a
chance to use the previous result. The default native notice directs the
model to make the requested change or answer from the evidence. A second
unchanged attempt stops. A redirect in the shell header and file
operations in the script remain subject to the write checks. Quoted
program input is separate from subsequent shell syntax. In balanced native
mode a standalone print check can use the shell command budget unless an
explicit heredoc limit applies. Recognize quoted Python input with or
without a lone dash. For quote parsing and sizing printed checks in
balanced native mode, also recognize one literal `cd` followed by `&&`
and the interpreter, including Python under `/usr/bin/`. Keep the
full command length for limits and the original command for history.
A literal print of a sample filename is distinct
from a file write. This is a loop and size heuristic. The
client still controls command permissions and execution.

Two different inline Python checks can complete before either is
repeated. In balanced native mode with default read settings, identify
each skipped check by a short digest of its existing loop key in the
replacement call ID. This keeps a correction for one check from
consuming the other check’s first correction. Require separate serial
success receipts and keep ambiguous or repeated notices blocked.
When a shell operation such as a branch change intervenes, the prior
check may be stale. In that case the only permitted replacement is a
fixed notice that directs the client to verify current state. This
never reruns the check or credits an edit. The client retains control
of permissions and all call limits still apply.

For balanced native loop detection, count each tagged read notice
against the original command in that user turn. Different reads
generate the same fixed feedback. Counting the feedback text made
unrelated reads look identical and could end a productive turn.
Every notice still consumes a slot. A fifth consecutive request or a
sixth request across the turn for the same tagged read still triggers
the default limit. Preserve the separate one-time hint for a Git overview
after a directory change. Keep the raw history for execution and receipt
checks and retain the existing behavior for unrecognized notices.

Use the balanced native client's output budget for single-file reads and
Git diffs. A line cutoff silently hid part of short text files, and piping
a diff through a pager could mask its exit status. The multi-file dump
guard, compact path and stricter profile retain their separate checks.

Verify the contract with `python3 -m pytest -q tests/smoke/test_local_qwen_native_tools.py tests/smoke/test_local_qwen_runtime_guard.py`.

## 2026-12-19 — Qwendex 0.6.13 and Codex 0.179.0

Pin npm `@openai/codex@0.179.0` and the official `rust-v0.179.0` commit
`def35dcf1e9d26e96d542cbe87d9db15d088cb6b`. Build Codex and its code-mode
host together with Rust 1.99.1 and sandboxed Rusty V8 152.2.0. Keep the
embedded Qdex launch and inherited worker settings. Reuse the account-scoped
Apps cache decision across startup events and the summary, preserve cancellation
and authentication errors, and honor the upstream reconnect policy.

Use `gpt-6.1-terra` for new Qdex generations. The previous default opens a
migration prompt in Codex 0.179.0. Preserve the existing `max` effort and
explicit model selection. Use `developer_instructions` in both generated
homes and retire the deprecated V1 feature switch.

Account for Codex V2 follow-ups at the root tool call. A worker can run a
second turn without a second startup hook. Reuse the original read-only
identity, check capacity under the spawn lock, and retain separate results
for distinct worker turns. Keep ordinary planning advisory and enforce
strict reservation at tool admission for owner integrations.

## 2026-12-11 — Local Codex 0.177.3 build

Pin the official `rust-v0.177.3` commit
`58a34cdec07973026e933ce8ee6d436df11d22b9` for the development runtime.
Reuse the 0.177.1 patch contract with one Apps cache snapshot lookup before
the startup cancellation checks. Keep the Rust 1.99.1 and sandboxed Rusty V8
152.2.0 pins for the matching Codex and code-mode host pair.

## 2026-12-11 — Codex 0.177.1

Pin the official `rust-v0.177.1` commit
`68bee04c62461278e97c4b88a9b04770aaa8539b` and npm `@openai/codex@0.177.1`.
Apply the existing Qdex depth and model capability checks across both V2 and
V3 tool planning arms. Keep the native worker spawn schema and parser fixed
by suppressing upstream per-worker environment and service-tier options.
Carry the versioned model cache, embedded `--no-daemon` launch, Rust 1.99.1,
and sandboxed Rusty V8 152.2.0 contract forward with the rebuilt binary pair.

## 2026-12-07 — Codex 0.174 and Manager/Kaveman

Target official `rust-v0.174.0` at `2d42293d1d32079068f1e4ed8aa70fdbf146ec01`.
Preserve local embedded execution and the inherited V2/V3 child configuration.
Hosted lifecycle events retain upstream dispatch. Qwendex reads the shared root
session ID for accepted-turn output policy. A private control mutation cannot
fall back to repository preferences.

Keep reasoning-summary presentation and workspace docking as native Codex
options. Retain the upstream default for worker-to-user messaging and the
local hook boundary for Manager. Limit Cargo build concurrency to two jobs
by default for operators sharing the machine with inference.

## Codex 0.171.0 Source Compatibility

Pin the official `rust-v0.171.0` commit
`ccf9be8cc458bd6b8336fe84d68d8893f2691a5e` and npm
`@openai/codex@0.171.0`. Carry cached Apps readiness through the environment-scoped
MCP startup keys, preserving name projection, cancellation, and authentication
errors. Use the shared worker instruction helper to preserve root developer
instructions across worker configuration and host invocation.

Build the Codex and code-mode host pair with upstream Rust 1.99.1 and keep
the previously verified sandboxed Rusty V8 152.2.0 pins. Preserve earlier
Codex manifests and Qdex's embedded `--no-daemon` launch.

## Codex 0.169.1 Source Compatibility

Pin the official stable `rust-v0.169.1` commit
`c376cf7396eff83ce4c6ac61b9553df142e7a0be`, also published as npm
`@openai/codex@0.169.1`. The disk model catalog now owns cache initialization,
so select the Qwendex filename there. Upstream gates the eager MCP startup
batch before collecting its workers. Report cached Apps readiness for a
transient failure on a fresh or reused pending connection. Preserve cancellation,
authentication errors, and the upstream publication order. Carry the existing
sandboxed Rusty V8 152.2.0 artifact pins and historical patch manifests forward.
This compatibility update follows the untagged `main` workflow.

## Codex 0.167.1 Source Compatibility

GitHub's latest stable release and npm's latest tag both identify Codex
`0.167.1`; the official `rust-v0.167.1` tag resolves to commit
`0a94398fa60c4fac0e7659e4213a0a36e613dd46`. Target that release while
retaining historical manifests. Upstream split child preparation from message
delivery and moved the wait primitives. Apply the inherited-worker policy at
the shared preparation boundary, retain the public child-creation API, and
adapt wait handling without modifying the shared upstream outcome type. Qdex
continues to use embedded `--no-daemon` execution.


## Codex 0.164.0 Shared-Spawn Rebase

Decision: use official stable `rust-v0.164.0` at
`6aaac694803004a63c6f393d153c96d22521a6b9` for the current compatibility
build. GitHub's stable release and npm's latest tag both resolve to `0.164.0`.
Pin its normalized Cargo lock, complete source diff, and independently
verified Codex-published sandboxed Rusty V8 `152.2.0` archive, binding, and
checksum manifest. Historical source manifests and V8 receipts keep their pins.

Rebase sealed V2 workers onto upstream's shared `thread_spawn.rs` preparation
path, removing role/model/reasoning override fields while preserving captured
settings, environments, parent/root identity, and the bounded depth-two
exception. Retain upstream's native-tools veto and wait-duration telemetry
alongside immediate no-running-worker waits. Manager, Kaveman, and Local keep
their existing status source, hotkeys, and accepted-turn boundaries.

Generated dev wrappers honor an explicit stock Codex override so initial
upgrade preflight and builds cannot silently select an older installation.
Compatibility updates remain untagged source changes at package version
`0.6.10`; a public package release requires its separate release contracts.

## Codex 0.159.3 Upgrade

Decision: advance the untagged Qwendex source contract to official
`rust-v0.159.3` at `01fc69f4026735edfdf6789820549727a4867b11`, the
GitHub and npm stable target. Keep the older manifests and published
`v0.6.10` tag as history. Pin this source's normalized Cargo lock and complete
Qwendex patch digest, and retain the verified Rusty V8 150.4.0 sandbox pair.

The upstream TUI adds optional account security reminders and changes other
presentation paths. The Qwendex patch still applies with unique anchors and
passes its idempotence and Rust formatting checks. Preserve embedded Qdex
execution with `--no-daemon`, the private Manager/Kaveman/Local status and
hotkeys, V2 worker boundaries, and the matching code-mode host. Activate the
verified binary pair only for new runtime generations; existing sessions keep
their selected generation.

## Codex 0.158.0 Upgrade

Decision: support the official `rust-v0.158.0` source commit
`064c6b8c737f5b41d171fdda80bd9ef10ad06eb3`, matching the GitHub stable
release and npm latest tag. Retain historical manifests and pin the normalized
Cargo lock and complete Qwendex source patch independently. Codex still pins
V8 150.4.0, so keep the verified sandboxed archive and binding contract.

Upstream wrapped V2 direct message tools in an optional block. Place the
Qwendex non-root management-tool guard before that block while preserving the
new upstream option. Use `AgentControl::list` to check for running workers in
the wait handler; the prior registration and list methods are no longer on the
shared API. Keep Qdex on embedded execution with `--no-daemon` and
retain its private Manager, Kaveman, and Local controls. The verified Codex and
code-mode-host pair feeds new immutable generations; existing sessions retain
their selected generation. This is an untagged source update to package 0.6.10.

## Codex 0.157.1 Upgrade

Decision: support official `rust-v0.157.1` at
`36650394c5b38c2990ccf2a3457165ca3e9d9726`, verified against the official
GitHub latest stable release and npm latest tag. Keep prior manifests intact
and retain the sandboxed Rusty V8 150.4.0 artifact contract.

Rebase inherited worker policy onto upstream's shared child-config helper and
LiveAgent metadata. V2 workers retain the root model, provider, reasoning, and
developer contract for fresh starts, forks, and reloads; native V1 role behavior
stays unchanged. Keep the fixed spawn schema when the model catalog supplies
alternate parameters. Preserve catalog descriptions and management-tool
execution checks.

Qdex explicitly supplies `--no-daemon` alongside `--no-alt-screen`. Its supported
native integration remains embedded and local: a shared background server can
select a different binary and cannot inherit each launch's private controls.
The same verified Codex/code-mode-host pair feeds new immutable generations.
Continue the single-build upgrade workflow and keep package version 0.6.10
until a separate tagged release is prepared.

Release labels must follow the actual remote tag contents: published
`v0.6.10` resolves to `63174442bd2226c1c35d225b14e3993709de42a8` and pins
Codex `0.150.0`. Later compatibility work is an untagged source update, even
when the package metadata still says 0.6.10.

## Codex 0.155.0 Upgrade

Decision: support official `rust-v0.155.0` at
`f0a1b8f0849d90960bc406b848f32e5a129b0457`. Rebase the versioned patch and
normalized Cargo lock while retaining Codex's sandboxed Rusty V8 150.4.0
archive/binding contract. Preserve upstream SubagentStart dispatch for both
startup and full-history forks when attaching Qwendex task and parent identity.
The Local launcher already sets `model_reasoning_summary="none"` explicitly,
so the new upstream TUI default requires no bridge adjustment.

Finalize source compatibility and provenance before the single binary-pair
build. Select the exact target stock binary for source patch/preflight, then
clear the temporary dev-binary override for validation and activation. Reuse
that verified pair for runtime generations; existing sessions retain theirs.
Keep the package version at 0.6.10 until a separate tagged release is prepared.

Reason: this is a supported Codex source update. Publishing the verified
source change does not require a new Qwendex package release or repeated
compilation, and unrelated operator edits remain outside the upgrade branch.

## Local Execution and Native Manager Functionality Audit

Bounded Local assignments now use root-executed Auto routing with local
preference and a read-only sandbox. Unavailable Local routes fall back to the
primary seat. Read-only native workers return Local suggestions to the root;
their existing tool restrictions remain in force.

Exec captures the accepted turn's Kaveman output policy and passes it directly
to isolated model execution, including primary fallback. The Local launcher
accepts `--developer-instructions` before `--exec`, preserving prompt quoting
and avoiding reliance on hook trust in minimal mode. Writable primary exec
preserves user-configured developer instructions. Enabling Local waits for
the next accepted prompt; turning it off also vetoes new local executions
immediately. Session controls override saved settings and environment defaults.
An explicit Agent Use launch selector initializes the private mode control;
later mode selections supersede that selector while native capacity stays
pinned. This prevents an environment-selected Manager launch from showing a
false restart requirement after a Kaveman or Local toggle.

Native Codex checks with scripted Responses exercised custom worker reads,
blocked child writes, root writes, four-worker capacity, Off mode, and strict
pre-spawn rejection. Codex V2's separator-free `collaborationspawn_agent`
hook name now reaches the existing reservation gate; exact collaboration
aliases also preserve worker lifecycle communication. Previously strict
rejection arrived only at the context-only child-start hook, after spawning.
These checks prove execution paths and admission behavior;
Kaveman remains a model instruction that permits requested detail, with no
hard output-length gate. Advisory bookkeeping continues to leave root tools
and ordinary work available.

## Codex 0.154.0 and Live Session Controls

Decision: support official `rust-v0.154.0` at
`6b9826e3aa83b1a5947db50f4332cb9c65f1b340`, preserving the pinned sandboxed
Rusty V8 150.4.0 pair and binding the new source patch, Cargo lock, Codex binary,
and code-mode host. Hotkeys now enter upstream's shared app shortcut handler.

Kaveman emits an explicit enabled or disabled policy for each accepted turn,
allows requested detail and necessary evidence, and always preserves existing
developer instructions when the native TUI appends its directive. Local
assistance is accepted with the next root prompt and uses the existing guarded
`qwendex exec` path; native workers inherit the Codex provider. Execution also
checks the current Local switch, so Off prevents a new local request. Capacity
changes still require a new Qdex launch; output/local policy drift does not.

Standalone advisory workers may use root-chosen task names after matching the
existing launch identity. Registration retains strict-owner admission,
serialized capacity, replay checks, and read-only defaults. A bound native
worker of type `default` can use its registered verifier lane without gaining
write or recursive-spawn permission. Manager launch fallback is capped at four
workers. Immutable runtime selection remains the update boundary: active
sessions keep their original generation.

Reason: the upstream input refactor moved a patch anchor, while the current
control and registration paths could show settings that did not take effect
or reject useful root-authorized worker inspection. These corrections connect
the supported workflow without introducing a new execution backend or making
advisory planning an operator authorization gate.


## Codex 0.153.1 Source-Bound Rebase

Decision: advance the current patched-Qdex target to official Codex
`rust-v0.153.1` at `985641272869835d01d025ed2a218fbbce35fa9f`, binding its
full-index Qwendex patch digest and normalized Cargo.lock digest into the
existing runtime contract. The rebase retains the verified Codex-published
Rusty V8 `150.4.0` sandbox pair and preserves the Manager footer, hotkeys,
bounded V2 worker policy, no-child wait, and cached Apps recovery boundaries.

Reason: Codex 0.153.1 changes keymap validation, V2 spawn service-tier input,
and test harness shapes. Version-specific anchors and a fresh source build keep
the integration fail-closed while stock Codex remains the independent Off-mode
recovery path.

## Codex 0.150 Source-Bound Rebase

Decision: publish Qwendex `0.6.10` against official Codex `rust-v0.150.0` and
bind its source commit, canonical full-index patch digest, normalized
Cargo.lock digest, binary pair, and versioned models-cache file into one
runtime contract. The rebase preserves the Qwendex footer, hotkeys, bounded
V2 worker policy, no-child wait behavior, child-tool surface, and Codex Apps
degraded-ready recovery while adapting to the 0.150 V2 handler and MCP
startup-runtime APIs.

The 0.150 source patch keeps the Rusty V8 sandbox pair at the Codex-published
`150.4.0` archive/binding release and records the same verified artifact
digests. Upstream tests whose native role/model/reasoning/service-tier or
unbounded-depth expectations conflict with the Qwendex contract are marked
ignored with an explicit reason; focused Qwendex tests prove the sealed spawn
schema and cached Apps startup behavior instead.

Reason: the Codex release changes both public handler signatures and internal
MCP startup state. A version-specific fail-closed rebase, measured source and
lock digests, and fresh source compilation preserve the supported Qdex boundary
without changing direct stock-Codex use.

## Isolated Manager Acceptance State

Decision: offline Manager acceptance and its metadata-only soak remove any
ambient `QWENDEX_MANAGER_SESSION_STATE_FILE` before constructing an isolated
fixture environment. The bounded SQLite-busy probe therefore exercises the
fixture state database rather than an inherited live Qdex session-control file.

Reason: a Manager-launched acceptance command can inherit the parent session
state path. Without clearing it, mode changes bypass the isolated SQLite
transaction, turning a required bounded-lock check into a false success and
blocking otherwise valid generation-bound acceptance evidence.

## Authenticated Nested Spawn and Read-Only Flag Closure

Decision: a depth-one nested spawn is admitted only when the child identity is
already registered as an active/reserved read-only Qwendex session. The
`nested_spawn_approved` hook field is not an authority by itself, and a
declared writable profile cannot be upgraded by a read-only ledger row. The
`qdex` read-only wrapper rejects writable sandbox overrides in long, short,
and compact `-s` forms; an explicit `max_depth: 0` also overrides any nested
fallback rather than being treated as missing.

Reason: model-controlled hook fields and CLI last-flag-wins behavior must not
silently widen the Manager's bounded child policy. An external owner remains
the sole-writer authority, while generic Qwendex enforces
the authenticated read-only/depth boundary and shared-cap posture.

## Manager Shared Worker Pool Clamp

Decision: Manager mode resolves to a maximum of four native worker lanes across
active goals and repositories. A legacy or local Manager profile may advertise
a larger `max_subagents` value for auditability, but the resolved policy keeps
that value advisory, records `manager_pool_clamped`, and exposes the enforced
capacity and source.

Reason: the external owner is the control point for decomposition, routing,
synthesis, and escalation. A single shared pool prevents concurrent Manager
turns from multiplying child usage while preserving adaptive child model selection and
the existing single-writer/depth guards. Non-manager compatibility profiles
retain the historical product ceiling.

## Path-Free Native Reservation Projection

Decision: Manager status exposes a pure
`qwendex.native_reservation_projection.v1` containing the observed launch
ledger, session/turn/runtime identities, bounded capacity, and native
reservation rows. It strips repository paths and hashes native task names. The
projection is always marked `shadow_only` or a typed blocker and never claims
provider trust or signed acknowledgment. A turn-local observed slot and the
Qwendex generation-identifier digest are explicitly non-authoritative; the
runtime-contract digest remains a separate field for owner binding.

Reason: downstream owner supervisors need a stable, generic observation seam to
bind their own authenticated reservation contracts, but Qwendex must remain
product-generic and must not embed private owner paths or promote local SQLite
bookkeeping into execution authority. The existing Manager ledger remains the
canonical source; no second ledger or live strict-mode default is introduced.

## Downstream Global Worker Cap

Decision: Qwendex accepts an optional `QWENDEX_GLOBAL_WORKER_CAP` environment
bound. The effective Manager worker/thread capacity is the lower of that bound
and the configured mode capacity; the resolved value is included in the agent
policy hash and exported as `QWENDEX_EFFECTIVE_GLOBAL_WORKER_CAP`.

Reason: downstream supervisors can enforce one shared worker
pool across repositories without adding private downstream paths or coupling
Qwendex to a product-specific control plane. Standalone Qwendex sessions keep
their configured capacity when the bound is absent. The `scripts/qdex`
owner-supervisor wrapper rejects malformed explicit bounds instead of silently
widening the shared pool.

The wrapper also rejects a caller-supplied writable sandbox or yolo bypass when
the resolved permission mode is `read-only`; the injected read-only sandbox is
therefore fail-closed even when Codex would otherwise apply a later flag.

The Python policy resolver applies the same boundary for direct CLI and hook
callers: a malformed explicit cap blocks policy resolution and exposes zero
native capacity, rather than falling back to the standalone mode capacity.

Owner-local integrations may additionally set
`QWENDEX_NATIVE_RESERVATION_MODE=strict`. In that mode root spawn admission
and `SubagentStart` block when the exact reservation, Manager identity, or
capacity proof is unavailable. The default standalone mode remains advisory so
existing Qwendex sessions keep their current lifecycle behavior. The `qdex`
owner-supervisor wrapper now requires that strict mode whenever
`QWENDEX_GLOBAL_WORKER_CAP` is supplied, preventing a downstream shared-cap
launch from silently continuing after reservation bookkeeping fails.

## Manager Read-Only Depth-Two Policy

Decision: Manager mode may authorize a depth-one read-only specialist to spawn
depth-two read-only leaves, while leaves and write-capable specialists remain
unable to spawn. Qdex permission posture now accepts an explicit `read-only`
mode and forces the Codex execution sandbox to match it.

Reason: bounded specialist fan-out can save context without turning every child
into a manager or weakening the root single-writer boundary. The policy is
explicit in the JSON agent-policy projection, checked at the pre-tool hook, and
covered by positive/negative smoke tests; the default modes and default Qdex
permission remain unchanged.

## Strict Reservation Hook Trust

Decision: Manager launch health includes verified hook metadata in its trust
predicate whenever `QWENDEX_NATIVE_RESERVATION_MODE=strict`. Compatibility
launches without strict reservation remain advisory and expose the observed
`hook_trusted` value without treating it as execution authority.

Reason: owner approval-bound launches depend on Qwendex pre-tool reservation
enforcement; accepting a strict launch with missing hooks would leave the
shared-cap and single-writer policy unenforced. Keeping the gate strict-only
preserves existing standalone compatibility behavior while making downstream
authenticated launches fail closed until the hook surface is actually
verified.

## Codex 0.147 Sandboxed V8 Release Pair

Decision: retrieve Codex 0.147's matching sandboxed Rusty V8 archive and
generated binding from the official Codex release into Qwendex's ignored,
isolated build directory; permit only the pinned Linux target and exact HTTPS
release URL, independently pin the archive, binding, and manifest digests, and
then require the downloaded manifest to agree before Cargo sees the pair. Bind
the URL and artifact digests in the build receipt.

Reason: Codex 0.147 enables the sandboxed Rusty V8 feature, while the upstream
`rusty_v8` 150.4.0 Linux release does not provide the corresponding prebuilt
archive. The matching `openai/codex` release does provide the verified archive
and generated binding that its CI uses. Reusing a non-sandbox archive would
silently weaken or mismatch the runtime; compiling the crate's incomplete V8
source payload is heavier and less aligned with Codex's own release contract.
The verified release pair avoids both outcomes without changing host packages
or publishing local build material.

## Worktree Over Generated Copy

Decision: `~/qwendex-dev` is a git worktree.

Reason: native git status, diff, staging, and branch history make it safer for a
product-development lane than a generated rsync copy.

## Dev Runtime Isolation

Decision: mutable dev state lives under `.qwendex-dev/`.

Reason: development receipts, ledgers, Codex home, source builds, and snapshots
must not mix with normal user harness state or public release artifacts.

## Exploration Telemetry Data Plane

Decision: exploration-performance telemetry uses a separate local SQLite
database, is disabled by default, accepts only privacy-minimized metadata after
an existing hook decision passes, and exposes aggregate-only CLI summaries.

Reason: high-frequency measurement must not contend with the correctness-critical
Manager ledger, and event input may contain prompts, commands, paths, outputs,
or credentials. Qwendex derives only repository-scope and locally HMACed
correlation digests, bounded classes/counts/timings, and in-memory output sizes.
It never persists raw event content or exports a telemetry stream. A blocked
hook produces no event and telemetry failure cannot alter Manager safety.

The Phase 1 benchmark is intentionally synthetic and isolated. Its timing and
privacy scan validate instrumentation only; search, startup, validation, model,
and end-to-end performance claims require a later paired evaluation.

## Optimization Lab And Search Evidence Compaction

Decision: v0.6.0 uses a frozen, isolated paired-evaluation lab before any
optimization claim. Its first candidate, `search_evidence_compaction_v1`, is
default-off, uses current-worktree live ripgrep rather than an index/cache, and
keeps full raw evidence only in ignored local artifacts. The metadata telemetry
database remains content-free. A controlled search-evidence runner may reject
or hold a candidate, but cannot promote it without separate live-model and
Manager-binding evidence.

Reason: byte reduction alone can conceal missing relevant regions, stale or
untracked-file misses, privacy leaks, Manager regressions, or model-context
cost. Separating the candidate from normal search behavior retains a reversible
experimental boundary while reproducible gates establish the next measured
frontier.

Update: sealed paired-evaluation manifests exclude mutable local SQLite state
and telemetry databases. Their durable JSON/CSV receipts remain covered, while
the databases stay ignored local implementation detail.

Reason: SQLite may checkpoint after a controlled arm closes. Hashing that
mutable state makes an otherwise complete evidence set nondeterministic without
adding a public claim or a stable verification input.

Update: controlled search-evidence environment locks explicitly record Codex as
`not_required_controlled_runner` when no runtime is installed. Live-agent
evidence still requires an available, digest-bound Codex runtime.

Reason: controlled pairing exercises deterministic retrieval, isolation, and
receipt integrity without launching Codex. Requiring a runtime there would make
the portable CI evidence contract depend on an unrelated host install.

## Search Evidence Compaction V2 Recall Contract

Decision: retain `search_evidence_compaction_v2` as an explicit, default-off
experimental candidate. V2 uses definition-aware, cross-file coverage with a
snapshot-bound cursor, explicit completeness states, stale-cursor rejection,
and conservative baseline fallback. Full raw search and live-agent traces stay
only in ignored artifacts; telemetry remains metadata-only.

Reason: v1 reduced bytes but omitted a required broad-definition region. V2
must prove recall through direct inclusion, deterministic cursor retrieval, or
fallback before it can claim any efficiency benefit. Controlled regression and
repair evidence can establish that contract, but a live sample with invalid
pairs cannot reject or promote the candidate. V2 remains held until a frozen
live workload completes enough valid paired tasks; it must never become the
default as a consequence of this decision.

## Live Optimization Runtime Supervisor

Decision: live optimization-lab sessions use a private,
`qwendex.live_runtime_profile.v1` progress-aware supervisor rather than one
opaque `communicate()` wall-clock timeout. Calibration first replays the frozen
legacy wall with profiling only. A subsequent paired run accepts one
canonicalized, hash-bound policy with separate startup/preflight,
first-model-activity, inactivity, hard-wall, graceful-termination,
process-group cleanup, and pipe-draining ceilings. Both arms must use the same
policy identity; raw byte arrival, warnings, and noisy descendants do not reset
the inactivity clock.

Reason: the prior held-out pilot had structured activity but no trustworthy
timestamps or process-state samples at its 180-second boundary. Treating that
absence as either model success or candidate failure would be unsound. The
profile stores only ignored, metadata-only diagnostics—safe phase offsets,
event counts, PID/PGID process state/CPU/RSS buckets, pipe byte counts, timeout
class, and sanitized Manager counts—and excludes prompts, commands, queries,
task paths, tool content, stdout/stderr, transcripts, credentials, and tokens.
The larger hard wall is an evidence-gathering ceiling, not a performance claim
or permission to enable Search V2 by default.

Update: native parent JSONL can become quiet while a child agent continues
performing real work during a collaboration wait. For a fresh metadata-capture
arm, the supervisor therefore consumes only completed allowlisted tool and
subagent lifecycle categories from that arm's isolated performance database
after the Codex root starts. It records fixed counts only; raw hook fields and
identifiers remain excluded. A pending lifecycle entry, including a native
wait, never resets inactivity. Because concurrent hook transactions can commit
out of row-ID order, the private reader keeps an arm-local safe state map
instead of assuming a monotonic database cursor, so an in-place `pending` to
`completed` transition is not lost. It never records identifiers or payloads.
The timing reader cannot change any hook or Manager safety decision.

Update: when an emitted hook exposes an accepted collaboration wait, Qwendex
derives only a fixed `timeout_ms` bucket and carries its count into the ignored
runtime profile. The local telemetry database stores no raw tool input or
number, public aggregates omit the bucket, and the observation cannot reset
inactivity or change a budget. Native collaboration lifecycle items can omit
arguments and have no correlated hook input; an empty bucket is therefore
explicitly `not_observed`, not a default timeout or proof that the native wait
should have completed. Distinguishing an explicit long wait from an upstream
pre-deadline stall remains a separately scoped Codex observability/handler
frontier.

## Patched Codex Contract

Decision: Qwendex patches Codex source by versioned anchors, not by mutating the
installed binary.

Reason: npm-installed Codex ships a native binary; source patching is auditable,
repeatable, and can block safely when Codex versions change.

## Codex Code-Mode Companion

Decision: the patched Codex build installs and receipts both `codex` and the
sibling `codex-code-mode-host`, and the dev wrapper blocks before launch if the
selected dev runtime is missing that executable companion.

Reason: Codex 0.144.0 enables code mode by default and resolves its host beside
the running executable. Installing only `codex` allows the TUI to start but
leaves execution and goal tools unusable, which can also prevent Manager Mode
from recording or closing its decision ledger.

## Codex 0.143.0 Launcher Target

Decision: Qwendex `0.1.0-rc.5` targets Codex CLI `0.143.0` and
`rust-v0.143.0` as the default patched launcher source while retaining older
0.142.x patch manifests for compatibility checks.

Reason: the operator runtime moved to Codex 0.143.0, so the default dev
launcher, manifest preflight, docs, and release validation must agree on the
same supported Codex source tag.

Update for `0.4.0`: the default patched launcher source is Codex CLI
`0.144.0` / `rust-v0.144.0`. Older `0.142.x` and `0.143.0` manifests remain
available for compatibility checks, but release-facing patched TUI claims now
target the installed `0.144.0` runtime.

## Kaveman Control Boundary

Decision: Qwendex exposes Kaveman as persisted mode state and a terse-output
directive that the patched Codex TUI injects into developer instructions, not
as a vendored external Git package.

Reason: the harness needs a connected footer/CLI/TUI control with low
maintenance cost; projects that want the upstream Caveman package can install it
separately.

Update for `0.3.2`: Kaveman is also part of the resolved `AgentPolicy` as an
`output_policy`. Enabling it changes the policy hash, hook context, manager
workflow receipts, and exported launch environment, so terse-output mode is not
only a visual status flag.

## Manager Session Reconciliation

Decision: status, doctor, and Codex status refreshes reconcile stale read-only
manager lanes automatically, but stale writer lanes remain blocked until the
operator integrates or explicitly stops them.

Reason: stale read-only audit lanes should not keep Manager Mode healthy after a
TUI refresh, while writer lanes may represent unintegrated changes and must
stay visible.

## AgentPolicy Facade Boundary

Decision: Qwendex computes `AgentPolicy` in the CLI facade from explicit
`--agent-use`, `QWENDEX_AGENT_USE`, or `CODEX_AGENT_USE` selectors, falling
back to the selected Agent Manager mode when no explicit selector is present.
It then exposes the policy hash and subprocess env exports through `agent`,
`manager`, `check`, `doctor`, and `codex-status`. The CLI also owns native
`agent hook` gate evaluation for prompt context, subagent final-report
contracts, Manager stop gates, and pre-tool denials. Native Codex tool-registry
filtering and automatic/global hook installation remain labeled integration
boundaries until a patched Codex build proves them end to end.

Reason: the current Qwendex product surface is the Python CLI and SQLite
manager ledger. Enforcing the selector and gates there gives operators a
connected, testable policy surface without making false claims about stock
Codex runtime tool filtering.

## Selected Manager Mode As Policy Source

Decision: when no explicit `--agent-use`, `QWENDEX_AGENT_USE`, or
`CODEX_AGENT_USE` selector is present, Qwendex resolves `AgentPolicy` from the
persisted Agent Manager mode selected by `scripts/qwendex manager mode ...` or
the patched TUI `Alt+M` shortcut.

Reason: the visible Agent Manager footer and backend enforcement must agree.
Manager Mode should activate manager stop gates, and Off mode should block
automatic subagent spawning, without requiring a separate environment variable
that can drift from the UI state.

## Agent Write Safety

Decision: the first Agent Management release uses a single-writer strategy for
the base worktree. Qwendex records write ownership in
`qwendex_agent_file_locks`, blocks a second active writer through the native
`PreToolUse` gate, and releases locks when the owner reaches a terminal status,
is closed, is tombstoned, or is reconciled by safe stale repair.

Reason: multiple writer agents need either worktree isolation or more mature
merge/conflict handling. A conservative single-writer rule is simpler to
explain, easier to verify, and prevents accidental same-worktree corruption
while leaving worktree-per-writer as a later enhancement.

## Fail-Closed Managed Shell Hooks

Decision: managed `PreToolUse` events for read-only profiles accept shell
execution only when a quote-aware parser proves that every command-list or
pipeline segment is in the public inspection allowlist. Unknown commands,
interpreters, wrappers, expansion, redirects, unquoted globs, and unparseable
syntax are denied. Git, ripgrep, and find receive command-specific option gates
that exclude output files, external helpers, preprocessors, execution actions,
and deletion. For write-capable profiles, any managed shell command outside the
same inspection allowlist is presumed to write and must provide agent identity
and explicit target paths before the existing lock gate runs.

Reason: recognizing a short blacklist of write-shaped strings cannot establish
that a shell command is read-only. Common mutators, interpreter snippets, shell
wrappers, option-driven output, and expansion can all bypass such a detector.
A deliberately small positive grammar keeps read-only exploration useful while
making ambiguity a blocking result. Presuming ambiguous writer commands to
write also prevents an endless mutation blacklist from becoming a lock bypass.
The contract remains a managed-hook classifier layered with, not a replacement
for, the host sandbox and stock runtime tool permissions.

## Agent Raw Output Preservation

Decision: Manager Mode stores child final output as ignored local artifacts
under `.qwendex/runs/`, records raw and compact artifact paths on the existing
agent ledger row, and exposes compact outcomes through context pack and compact
plan commands.

Reason: the root agent needs durable evidence without flooding its working
context with raw logs or rewritten worker transcripts. Keeping raw output local
and ignored preserves reviewability while maintaining the public/private
artifact boundary.

For immutable runtime generations, the selected source tree remains sealed
read-only. Qdex therefore pins hook and implementation paths to that tree while
exporting the Manager artifact root as the writable operator-local
`$QWENDEX_DEV_ROOT/.qwendex`. This keeps per-session raw and compact lifecycle
artifacts mutable without weakening generation integrity or writing into a
downstream project worktree.

## Immutable Runtime Generation Boundary

Decision: Qdex selects a validated, read-only runtime generation for each new
process. A generation binds the Qwendex source snapshot, managed hooks, Codex
`0.144.0` patch and binary pair, public config/schema, and Manager state schema.
Candidate build and validation occur beside the selected generation; atomic
selector replacement is the only activation step. Active processes retain
their inherited generation, safe prune preserves selected/known-good/ledger-
referenced generations, and a sync-installed standard-library recovery copy
performs status, activation, and rollback without Qdex.

Reason: the pre-v0.5.7 Manager runtime identity hashed mutable
`qwendex_cli.py`, so an accepted self-edit changed the active identity and the
next hook rejected the session. v0.5.7's path identity stopped that rejection
but still allowed later hooks to execute changed bytes. Side-by-side immutable
trees are required to keep source, hooks, binaries, and config coherent across
self-hosted edits and interrupted activation.

## Manager Production Acceptance And Claim Ceiling

Decision: `manager accept` has offline, live, and production profiles with
explicit run IDs and exact source/config/schema/runtime binding. Production
runs self-hosting before repeated live trials and adds a clean pinned-Codex
build, v0.5.7 upgrade, shell rollback, normal-Codex isolation, security,
persistence, routing, fault, soak, and performance evidence. Historical or
unbound artifacts remain visible but cannot satisfy the current gate.

Reason: a single successful live delegation or an ambiguous newest artifact is
not production evidence. The public claim is limited to the tested Linux and
Codex `0.144.0` canonical patch. Stock Codex continues to support Off-mode
recovery and non-native Qwendex CLI functions but is not an equivalent enforced
Manager runtime. Candidate version `0.6.0-rc.1` is prepared without tagging or
publishing.

## Managed Agent Hook Config

Decision: Qwendex generates managed hook wiring through
`scripts/qwendex agent hook-config` and writes it only through an explicit
operator action: either `--write ... --approve` for an arbitrary path or
`--install --codex-home ...` for a Codex home. Existing files require `--force`.
The hook commands call the same native `agent hook` evaluator used by tests and
CLI smoke flows.

Reason: hook files should be easy to install for hardened local setups, but
runtime policy must remain authoritative and testable even if hooks are
disabled or scoped to a different Codex home. Missing hooks in Manager Mode are
now a launch-time block unless the operator sets an explicit unhooked override,
which is recorded in the manager decision ledger.

Update: managed hook commands use `agent hook ... --codex-hook-output` for
Codex lifecycle execution. Manual `agent hook ... --json` remains the stable
Qwendex diagnostic envelope, while `--codex-hook-output` emits only fields
accepted by Codex's per-event hook stdout schemas. Hook verification treats
stale Qwendex lifecycle commands without `--codex-hook-output` as incompatible,
even if every managed event is present.

Update: when a generated development runtime is available, default managed hook
commands target `$QWENDEX_DEV_ROOT/scripts/qwendex`, the same runtime used by
Qdex preflight. Verification rejects a source/dev command split before launch
and names the mismatched lifecycle events, so an operator can explicitly
reinstall the managed entries instead of entering a session that will fail at
its first hook.

## Manager Preflight Session Contract

Decision: normal `qdex` launches in Manager Mode must run
`scripts/qwendex manager preflight` before launching Codex. Preflight writes a
`manager_decision` ledger record and receipt with policy hash, hook status,
local/cloud availability, prompt digest or interactive-unknown marker, selected
route, routing reason, verifier requirement, validation plan, and STOP status.
The `qdex` wrapper exports the manager session id, ledger id, launcher-derived
root ownership id, and policy hash to Codex only after the preflight record
exists. Manager Stop gates require that ledger and close either a managed-lane
completion or a direct-work exception with validation evidence.

Update: the immutable launch hash seals Local enabled state and the
launch-relevant local routing and eligibility configuration. Prompt admission
uses the recorded launch availability rather than re-reading or probing the
global Local setting. Manager and Local changes that need a different native
snapshot are restart-required. Kaveman instead accepts a fresh policy only at a
new root prompt, then freezes it for that root turn and its children.

Reason: Manager Mode is an execution contract, not only a selected label. The
operator should not be able to start write-capable direct Codex work in Manager
Mode without a recorded route decision, hook posture, verifier expectation, and
finalization path. Interactive prompts can still start before the task text is
known, but that path is explicitly recorded as
`interactive_prompt_unknown_prelaunch`.

## Session-Scoped TUI Controls And Turn Snapshots

Decision: every Qdex launch creates private manager-control and Codex-status
files under its launch metadata root. The repository manager setting remains a
default for new launches, never the canonical state of an open TUI. Generated
managed-hook commands must inherit the dynamic launch environment rather than
embedding `QWENDEX_CODEX_STATUS_FILE`; verification rejects a static status-file
override. Qdex also places its pinned runtime scripts first on `PATH` so the
patched TUI hotkeys invoke the same generation as the running process.

Mode and Local controls remain constrained by immutable native launch capacity
and routing state. Status therefore presents requested mode separately from
the active effective mode and names a restart requirement. Kaveman is
turn-scoped: a root `UserPromptSubmit` atomically records the policy hash, and
root/child hooks use that accepted snapshot until the next root prompt.

Reason: a shared `codex_status.json` and global Manager settings were
last-writer-wins under concurrent Qdex sessions, and a live Kaveman toggle could
otherwise leave an active root and its child hooks with mismatched policy. The
private control record, status authority fields, and accepted-turn snapshot
make concurrent state and transition boundaries observable without changing
permissions, routing authority, or Manager's advisory role.

## Launcher-Derived Manager Root Ownership

Decision: Codex root hook events remain identity-less as defined by the native
hook schema. In Manager Mode, Qwendex derives a stable root owner only from the
matching `qdex` preflight ledger, rejects stale or mismatched launch exports,
and gives opaque root writes a repository-wide per-tool lease. `PostToolUse`
releases the exact tool lease and Manager `Stop` releases the launch family.
Native subagents remain strict:
their top-level runtime id must be actively registered for the same repository
and current manager task, with paths resolved from hook metadata or registered
scope. Goal and plan bookkeeping is outside the filesystem lock plane.

Reason: requiring a root `agent_id` contradicts Codex's hook contract, and
putting `agent_id=main` in prompt or tool input cannot populate or authenticate
the lifecycle envelope. A trusted launcher identity preserves the single-writer
boundary without blocking the root on every tool, while short per-tool leases
release promptly after successful tools. Codex does not emit `PostToolUse` for
an aborted tool, so that lease intentionally remains blocking until `Stop`;
after an abrupt process exit, a later launcher reclaims it only when the
recorded PID and process-start identity are no longer live.

## Agent Team Planning

Decision: Qwendex exposes deterministic team routing through
`scripts/qwendex agent plan --prompt ...`. The planner returns direct-work
exceptions for trivial/Lite cases and concrete `manager assign` commands for
selected built-in profiles in Medium, Heavy, and Manager modes.

Reason: profile metadata alone does not enforce delegation. A visible planning
surface makes routing decisions inspectable, smoke-testable, and connected to
the existing manager ledger without requiring Codex-native spawning to be
available in stock builds.

## Agent Metrics

Decision: Qwendex exposes read-only Agent Management observability through
`scripts/qwendex agent metrics --json`, derived from the same SQLite ledger,
file-lock table, managed hook map, and built-in profile registry used by the
runtime gates.

Reason: release checks need compact numbers for active lanes, terminal lanes,
required incomplete work, final-contract compliance, raw-output artifacts, and
active writers. Metrics should summarize proven state without claiming release
acceptance by themselves.

## Release Verification State Isolation

Decision: `qwendex-dev verify --tier release` resets and uses
`.qwendex-dev/state/release_verify_qwendex.sqlite` for strict release checks,
and writes its Codex status evidence to the release run's metadata directory
rather than the shared operator status file.

Reason: release readiness should validate the source checkout and packaged
contracts, not fail because an operator previously toggled Manager Mode in the
normal dev state without an active lane. Release verification must also not
rewrite the live TUI/status surface while producing receipts.

## Local Qwen Authority

Decision: local Qwen is useful but never release authority.

Reason: Qwendex is built around receipts, guard markers, and GPT review gates;
release, security, architecture, and public claims require GPT/Codex review.

## Public Source And Release Evidence Boundary

Decision: the public Qwendex release artifact is the exact tagged git tree.
Operator recovery history, downstream assistant workflows, absolute machine
paths, local model inventory, runtime state, and locally built Codex binaries
do not belong in tracked Qwendex files or attached release assets.

Reason: GitHub source archives include every tracked blob. Labeling a file as
developer instructions does not make its private or downstream-specific content
non-public. Qwendex must keep reusable product rules tracked and move
operator-local context to ignored overlays or the owning downstream repo.

## Immutable Release Gate

Decision: release evidence is generated in a unique per-run directory. Every
local receipt is bound to the run, stable command/gate identity, exact commit and
tree, strict mode where required, generation time, and canonical payload digest.
Publish readiness additionally requires a clean default branch, trusted
configured origin, annotated local tag, source-bound remote CI attestation,
isolated Codex build proof, tracked-artifact scan, all-file guard-marker scan,
and an unchanged-source recheck. A fixed latest-summary path is not authoritative
because later commands can overwrite the files it references.

Reason: a green mutable summary can otherwise outlive or drift away from the
commands and source it claims to validate. Candidate branches may produce
candidate evidence, but only the clean tagged default-branch commit can be
`publish-ready`.

## Remote Pull Request Gate

Decision: GitHub Actions runs full Python compile/lint, tracked JSON syntax and
published-config schema validation, Bash syntax, the full pytest suite, strict
public surface checks, the artifact contract against actual HEAD, and the
documented same-root installation path on pushes and pull requests. A
successful run emits a commit/tree/ref-bound CI
attestation for the local publish gate. Release publication remains a deliberate
operator action.

Reason: local receipts and remote review are complementary. A public release
branch with no remote checks provides no independent evidence that the pushed
tree matches a passing build.

## Release Command Approval Provenance

Decision: the managed pre-tool gate recognizes direct and path-qualified
release commands through common shell wrappers, substitutions, pipelines, and
newline-separated commands. Publication approval is accepted only when
`QWENDEX_RELEASE_APPROVED` already exists in the managed hook process
environment. Inline assignments, `env`, `export`, and agent-controlled event
JSON cannot create that authority.

Reason: parsing command text as both the requested action and its authorization
lets an agent self-approve publication. Static recognition still cannot prove
arbitrary interpreter-generated commands, so credentials, network policy, and
the execution sandbox remain the ultimate publication boundary.

## Repository-Scoped Manager State

Decision: new manager sessions, decisions, active limits, and file locks record
the canonical target repository. Stop gates join agents by both manager task id
and repository. Operational health is scoped, while full-ledger validation debt
is counted truthfully with bounded samples and explicit legacy-unscoped counts.
Legacy rows are not silently migrated or marked validated; active unscoped
write locks remain conservative blockers until an owning session is explicitly
re-registered or reviewed.

Reason: a shared dev SQLite file previously allowed unrelated downstream agent
history to block or satisfy Qwendex gates, hid debt behind status limits, and
made independent repositories contend for one writer slot. Scope metadata
preserves one inspectable ledger without treating cross-project state as proof
for the current run.

## Interactive Manager Attachment And Receipts

Decision: each root `UserPromptSubmit` attaches the real prompt to a turn
decision under the exported preflight launch ledger, ignoring Codex's generic
thread `session_id`, and returns the deterministic plan plus runtime-id
registration instructions. Later Codex `turn_id` values create additive child
decision rows and distinct `agent_task_id` validation scopes without changing
the parent process environment.
Manager decision receipts use `qwendex.manager_decision.v1`, a self-digest, and
atomic replacement so the normal receipt verifier and concurrent readers see a
complete artifact.

Reason: interactive `qdex` launches do not know the prompt during preflight.
Without hook-time attachment the persisted direct-work exception could diverge
from an actual manager task, and without a digest the newest manager receipt
caused `qwendex receipt latest` to fail its own verification contract.

## Stable Manager Runtime Identity

Decision: Qdex preflight and managed hooks bind a Manager runtime identity to
the canonical resolved location of `qwendex_cli.py`, represented as a path
digest. They do not bind it to that mutable file's content digest. Default
generated hooks use the same dedicated runtime that Qdex preflight uses. An
attached session may legitimately edit Qwendex itself; later hook processes
must keep using the same runtime location rather than rejecting that in-place
edit as a runtime substitution. The launch PID/start ticks/nonce/key,
repository, Codex-home, state/ledger locations, policy, and verified-hook
checks remain fail-closed.

Reason: a file-content identity changes after a valid Qwendex self-edit. That
made the next hook report `runtime_mismatch` and blocked every remaining tool,
including the checks needed to finish the edit. A resolved runtime-location
identity still rejects a different launcher/runtime path while preserving the
expected managed-session workflow.

## Reproducible Codex Build Inputs

Decision: the Codex `0.144.0` build contract explicitly runs `cargo metadata`
with an empty Cargo home to normalize the release workspace package versions in
`Cargo.lock`, then pins that deterministic lock digest and a `git diff
--full-index` Qwendex patch digest. The only permitted lockfile change is that
normalization; all Qwendex source changes remain confined to the declared TUI
and model-cache files. Before a dev Codex binary exists,
`qwendex-dev codex-source patch` and `preflight` use the verified main Codex
binary for version detection, then the build produces the dedicated binary.

Reason: the prior metadata probe used `--no-deps`, so it never performed the
normalization represented by the pinned lock digest. Its patch hash also used
abbreviated Git object IDs, which varied by checkout configuration despite
identical source files. Fresh release builds then failed before compilation
while old local receipts masked the drift. The explicit metadata step and
full-index diff restore a reproducible, fail-closed build boundary and keep
unexpected lockfile mutation blocked.

## Published Configuration Schema Gate

Decision: Qwendex validates `qwendex.json` and `qwendex.sample.json` with the
exactly pinned `jsonschema` 4.26.0 `Draft202012Validator`. The published schema
must itself pass the Draft 2020-12 meta-schema, use its canonical schema ID and
local fragment references only, and agree with both configs on the schema
version. Config product versions must be SemVer values that match each other
and the current `RELEASE.md` heading. The full dev gate and both supported CI
Python versions run this validator, and remote release evidence requires the
named CI schema check. The `learning` object rejects undeclared keys; the prior
`auto_harvest` and `auto_stage_safe_proposals` placeholders remain absent until
they have connected runtime behavior and proof.

Reason: JSON syntax alone cannot detect a valid-looking configuration that has
drifted from its published contract. Pinning the implementation and checking
schema, semantic, release-version, and bounded-reference invariants makes the
same failure reproducible locally, on Python 3.11, and in publication evidence.

## Live Codex Binary And Home Isolation Binding

Decision: live Codex acceptance hashes the launcher and Codex executable before
and after execution, requires every successful command event to identify the
requested `printf TOOL_OK` command, rejects non-JSON stdout, and hashes a
controlled HOME/CODEX_HOME/XDG decoy tree. Release validation requires the live
executable digest and size to equal the validated Codex build receipt from the
same source-bound run.

Reason: a tool transcript alone does not prove which executable produced it,
and checking only an explicit CODEX_HOME misses regressions that fall back to
HOME or XDG state. Binding both executable identity and all normal-home roots
closes those substitution and isolation gaps without retaining raw transcripts.

## Canonical Responses Bridge Status Contract

Decision: `/status` is the canonical local-Qwen Responses bridge readiness
endpoint and returns `qwendex.responses_bridge.status.v1` with `status: ok`.
Launcher and stack startup validate that payload rather than accepting any HTTP
200. `/__tabby_proxy_status` remains an identical legacy alias.

Reason: a configured status URL is not useful evidence if arbitrary content or
a different service can satisfy it. A small versioned contract makes bridge
identity and readiness testable while preserving existing local integrations.

## Canonical Local Context Budget

Decision: the public 32k backend profile, Qwendex local seats, launcher
fallback, and sample environment share a 32768-token context window and a
28672-token auto-compact limit. Runtime and published-config validation reject
any effective compact limit at or above its seat context. Capability catalogs
may describe a model's larger theoretical maximum, but remain explicitly
non-authoritative for the active runtime.

Reason: advertising 65k in the seat policy while the default and operator
backend serve 32k makes direct local execution fail its own bridge preflight;
an isolated sandbox seat also inherited a 56k compact limit above its 32k
window. One conservative runtime budget keeps clean installs and the current
operator stack aligned without increasing model memory pressure.

## Local Endpoint And Target-Repository Binding

Decision: the local Codex launcher derives one canonical bridge base from the
routing contract, exports exactly `<base>/v1` as `CODEX_OSS_BASE_URL`, and
blocks a conflicting inherited endpoint. `qdex --repo` uses the selected
repository as the manager scope, execution directory, Codex add-dir, and MCP
trusted root while retaining the generated isolated `CODEX_HOME` unless the
operator explicitly opts into preserving a caller home.

Reason: probing one endpoint and executing against another invalidates live
evidence. Likewise, launching Qwendex for a downstream repository must not make
the Qwendex product checkout an implicit manager, execution, local-harness, or
MCP capability root. This routing boundary does not claim filesystem
confinement for the deliberately unsandboxed `qdex` process.

## Learning And Descriptive-Config Boundary

Decision: the built-in mock learning dry-run is a non-mutating contract check.
External SkillOpt remains required for status, harvest, and run actions.
`learn adopt --approve` performs only a proposal-path allowlist preflight and
never applies files. The unused top-level `mcp_tools` catalog and Qwen-seat
`prompt_template` key are removed from built-in and published configuration;
the MCP server's callable tool list and the launcher/runtime instruction sources
remain authoritative instead.

Reason: an approval-shaped command must not imply a mutation that does not
exist, and descriptive config keys with no runtime reader violate the
connectedness contract. Removing them prevents users from editing inert values
or relying on nonexistent MCP status, receipt, eval, and learning tools.

## Codex-Compatible Launch And Versioned Model Cache

Decision: the generated environment resolves bare `codex` to the Qwendex
wrapper and retains `codex-main` as the upstream escape hatch. `qdex` owns only
its explicit repository/preflight-rendering options, defaults manager scope to
`$PWD`, preserves native Codex arguments, and treats help/version as stateless
inspection. The patched Codex model manager honors
`QWENDEX_MODELS_CACHE_FILE`; Qwendex exports a filename containing the pinned
Codex version while leaving the rest of the isolated home shared. Packaged
release binaries are stripped with their pre/post sizes receipted.

Reason: a launcher presented as the Codex entrypoint cannot consume native
`exec --json`, split `-C` from its value, redirect non-git work to the Qwendex
source tree, or mutate Manager state during `--version`. A single unversioned
model cache also lets older live clients repeatedly replace a newer catalog,
making newly available models appear and disappear. Versioning only that cache
preserves authentication, history, hooks, and sessions while removing the
cross-version writer race; stripping closes the avoidable native build-size
overhead.

## Codex-Native Qdex Working Directory

Decision: plain `qdex` inherits the caller's working directory without adding a
synthetic `-C`. Codex-native `-C`/`--cd` is the canonical explicit-directory
form: Qdex observes its value only to align Manager, MCP, and trust scope, then
passes the original option and value through unchanged. The older Qdex-only
`--repo` option remains a compatibility alias and may inject `-C` for existing
callers.

Reason: Qdex is presented as a Codex-compatible entrypoint. Its default argv
should therefore match `codex` rather than contain a redundant wrapper-created
directory option, while the control-plane scope must still follow an explicit
native Codex working root end to end.

For Manager launches, the same verified preflight authorizes Codex's explicit
hook-trust bypass. This avoids a redundant interactive review dialog while
keeping non-Manager launches on Codex's normal trust behavior.
The canonical target is also passed as a per-launch trusted project; this trust
is bounded to the same explicit Qdex repository and prevents an automation
primer's first Enter from being consumed by Codex onboarding.

## Qdex Permission Resolution And Snapshot

Decision: the public and sample Qwendex config declare
`qdex.permission_mode: workspace-write`. Qdex resolves permission mode in this
order: its explicit CLI option, `QWENDEX_QDEX_PERMISSION_MODE`, the ignored
operator-local Qdex JSON, the published config, then a hard
`workspace-write` fallback. Only explicit `yolo` adds Codex's approval/sandbox
bypass flag, and it adds it exactly once. Invalid explicit CLI, environment,
or operator-local values fail before Codex begins. A Manager preflight records
the resolved mode and source in its decision and receipt; hook-time identity
comparison blocks a session if that snapshot changes.

Reason: published source must be safe and reproducible while an operator still
needs a deliberate local Yolo choice. Treating the operator file as runtime
input would leak machine policy into generated source or release artifacts;
treating permission as a mutable environment value after preflight would let an
active session change authority without a new launch receipt.

## Prompt-Aware Manager Health

Decision: Manager health is based on the attached turn rather than idle worker
capacity. A Manager Mode session with no attached prompt is healthy `standby`,
and an attached direct/trivial turn is healthy without a lane. An attached
complex turn blocks only when its required lanes are missing or unresolved.
Stale writer sessions block in every health mode until integration or explicit
operator closure.

Reason: a persistent requirement for an idle worker made an otherwise safe
Manager control plane report false failures. Conversely, missing required work
or an abandoned writer is an actual lifecycle risk and must not downgrade to an
advisory warning merely because a status command is non-release.

## Upstream Codex, Qdex, And Internal Runtime Trust Boundary

Decision: ordinary `codex` remains the upstream installation and retains the
caller's normal `CODEX_HOME`. Sourcing Qwendex exports neither a replacement
`codex` command nor `CODEX_HOME`. `qdex` is the public, intentionally
permissive launcher: it selects Qwendex's isolated home, runs exactly one
Manager preflight when required, and invokes an ignored internal runtime that
chooses the supported patched binary or emits a labelled upstream-fallback
diagnostic. `codex-main` remains an explicit captured-upstream alias.

Manager trust uses one canonical validator for prompt hooks, root writes, Stop,
and `manager launch-status`. The binding includes live PID/start ticks,
repository, preflight ledger/session, derived root identity, isolated Codex
home, hook trust, decision state/route, and current policy. An invalid root
`UserPromptSubmit` blocks before model work. An invalid Stop is allowed to
terminate without attaching to or mutating a Manager decision.

Reason: repository and state paths identify a scope, not a launching process.
A direct internal-runtime process must not acquire Qdex authority merely by
sharing that scope, and Stop cannot safely repair missing identity by guessing
the latest repository decision. Keeping upstream Codex outside this boundary
also preserves a recovery path when Qwendex runtime or Manager state is broken.

## Installed Qdex Upgrade Trust Anchor

Decision: `qwendex-dev sync` never accepts the deprecated generated
`$QWENDEX_DEV_ROOT/bin/codex` path as `QWENDEX_MAIN_CODEX_BIN`. This applies
even when that value is inherited explicitly from an older generated
environment or wrapper. Sync instead rediscovers upstream Codex from `PATH`,
regenerates the ignored internal runtime, and reinstalls the public
`~/.local/bin/qdex` launcher. The release smoke invokes that installed launcher
from a different repository with native `-C` syntax.

Reason: an upgrade can execute new source through an older generated wrapper.
Environment inheritance must not let a removed Qwendex wrapper masquerade as
the upstream recovery binary, because sync would delete the wrapper after
embedding its path and leave installed Qdex unable to start.

## Immutable Native Manager Delegation Runtime

Decision: Agent Manager duty is orthogonal to model reasoning. Every non-Off
Qdex launch runs prompt-aware preflight and seals one content-hashed policy;
Lite and Medium treat missing managed hooks as advisory, while Heavy and
Manager fail closed. A deterministic classifier and planner select bounded
read-only worker lanes, the root remains the sole default writer, exact Codex
V2 task/parent identities bind native workers to planned ledger rows, and Stop
closes only after required final reports and post-edit validation. Global mode
changes mark a live session drifted and restart-required without changing its
authority. Ultra retains native proactive delegation while Qwendex retains the
cap, lifecycle, root-only management, and duplicate-start controls.

The supported Codex patch exposes exact SubagentStart task and parent identity,
hides management tools from V2 children, and makes V2 ignore the legacy
`agents.max_threads` setting in favor of its own ceiling. Qdex stores status and
preflight handoff files per launch, so concurrent repositories cannot overwrite
one another's authority metadata. Stock Codex remains an explicit Off-mode
recovery boundary and does not carry these Manager guarantees.

The native Ultra proactive source is sealed before both `codex-status` and
Manager preflight hashing. Qdex omits its custom mode hint only after those two
surfaces agree on the same Ultra-aware policy hash; disagreement fails the
launch boundary.

The release Codex-build allowlist names the complete canonical patch surface,
including the core configuration, hook runtime, tool-spec, and hook-schema
files used by Manager delegation. A successful build is not release evidence
when that surface is absent from or exceeds the source-bound allowlist.

Reason: mutable launch policy, prompt-free planning, guessed native identities,
shared preflight files, and child-visible management tools each permit a live
session to diverge from the policy the operator approved. Sealing authority,
keeping planning deterministic and privacy-minimized, and requiring lifecycle
evidence makes delegation auditable without conflating reasoning effort with
the decision to delegate.

## Native Wait Bounds And Deterministic Patch Bytes

Decision: Qdex maps the sealed `AgentPolicy.wait_timeout_ms` into final Codex
V2 minimum, default, and maximum wait settings after caller configuration. The
Manager maximum is 60 seconds and the non-Off product ceiling is 120 seconds;
Off sets all three values to zero. A fresh pinned Codex source apply must also
reproduce the canonical binary full-index patch digest after isolated
`Cargo.lock` normalization. Patch templates therefore preserve the exact
canonical byte form even when an alternate Rust layout would be semantically
equivalent.

Reason: a repeated production live trial reached its 900-second outer timeout
inside one native wait after every receiver had already terminated. The
Manager ledger was healthy, but its lifecycle budget had not been connected to
Codex's independently configurable wait ceiling. The same production run found
that two formatting-only patch-template changes produced a noncanonical fresh
source digest and correctly blocked installation. Binding native waits to the
sealed policy and restoring byte-identical patch output closes both gaps
without changing the canonical Codex patch or binary contract.

## Install Acceptance Runtime Authority

Decision: fresh-install and upgrade acceptance resolve the selected generation
through the sync-installed shell recovery command's canonical runtime status
validator. They require the selected generation to be integrity-valid with
`status: validated` and a sealed manifest whose result is `pass`; the harness
does not maintain a parallel manifest-validity flag.

Reason: production install acceptance built and activated a valid generation
but then consulted a removed `generation.json.validated` boolean. The stale
harness predicate falsely reported that no selected generation existed after a
successful fresh build. Reusing the same standard-library validator as runtime
status and rollback keeps install evidence aligned with the activation trust
boundary and prevents schema drift between product and acceptance code.

## Legacy Upgrade Fixture Bootstrap

Decision: the isolated v0.5.7 upgrade fixture bootstraps that release's pinned
user dependencies with `qwendex_install_deps --install --no-system --json`
before its first sync and preflight. It then follows the v0.5.7 public workflow
by explicitly installing and verifying managed hooks against the generated
isolated `QWENDEX_CODEX_HOME` (the legacy environment variable that Qdex maps
to `CODEX_HOME`). The candidate still performs no system package writes, and
upgrade evidence records each legacy bootstrap command.

Reason: an empty isolated home is not an already installed v0.5.7 environment.
Checking it before running the old installer falsely blocked on the expected
absence of the legacy user-scoped Python pins. Running the public installer
creates the realistic old baseline whose state, preflight, candidate migration,
and rollback the acceptance gate is intended to validate. Hook installation is
equally part of that baseline: v0.5.7 intentionally blocks Manager launches
without verified lifecycle hooks and does not install them implicitly on sync.
After candidate sync, an empty isolated Manager state is healthy when status is
`standby`; acceptance additionally requires Manager mode, no errors, and ready
single-writer safety instead of treating the absence of sessions as a failure.

## Normal Codex Version-Cache Isolation

Decision: validated Qwendex generations and the dev seed home share only the
authentication file by symlink. They copy `version.json` and `installation_id`
into the isolated Codex home. Normal-home acceptance hashes stable upstream
control files (`config.toml`, `hooks.json`, and `installation_id`); full
isolated decoy trees still include and protect their version caches and all
sentinel files.

Reason: Codex may rewrite `~/.codex/version.json` during an ordinary concurrent
version check. Sharing that volatile cache let a Qwendex runtime affect the
normal home and also made a long isolation comparison fail because an unrelated
normal Codex process refreshed it. A generation-local copy removes the write
path, while excluding the volatile host cache from the cross-process snapshot
preserves a deterministic control-file claim. Authentication remains shared
intentionally so the isolated runtime can use the operator's login.

## Bounded Verifier Revalidation And Empty-Wait Termination

Decision: when a required verifier returns failed or pending evidence and the
Manager root subsequently changes the workspace, the root may issue exactly one
`followup_task` to that same verifier for a final-state check. The existing
agent and ledger identity is reused; a duplicate verification lane is not
spawned. If the revalidation does not pass, the turn remains blocked with the
remaining risk disclosed. Qdex root guidance requires `list_agents` before a
wait and after a timeout. The canonical Codex patch makes `wait_agent` return
immediately when no child is pending or running and explicitly forbids an empty
retry loop.

Reason: a production live verifier correctly found a defect, then terminated
with pending validation. After the root repaired and tested the defect, strict
duplicate-lane admission prevented a replacement worker, while the model
repeated mailbox waits for agents that did not exist until the 900-second outer
trial expired. Reusing the native follow-up turn preserves independent
final-state verification without weakening the verifier gate or duplicating a
lane. The native no-running-agent check closes the control-flow hole at the
runtime boundary while retaining the sealed 10/30/60-second Manager wait
budget.

## Corrective Rc.2 Publication Boundary

Decision: publish `v0.6.0-rc.2` as an immutable successor to the already
published `v0.6.0-rc.1` tag. Rc.2 corrects the public Qdex permission default
metadata, wording, and defensive dry-run fallback while retaining the
workspace-write default, explicit operator-local Yolo opt-in, release-status
isolation, Manager standby semantics, and stock-Codex support boundary.

Reason: the rc.1 runtime behavior was correct and source-bound release gates
passed, but post-publication audit found a missing schema default and a
contradictory configuration-guide sentence. A successor tag preserves public
history and supplies a complete source artifact without force-moving rc.1.

## Manager State Schema v3 Permission Provenance

Decision: Manager state schema v3 records Qdex permission mode and source on
each decision. The version advances from v2 so existing databases receive the
additive columns transactionally, with the standard SQLite backup before the
first migration. Immutable runtime manifests bind the same state-schema
version as the embedded CLI.

Reason: permission provenance was added to Manager decision writes without a
schema-version advance. A database already marked v2 could therefore pass
status and dry preflight yet fail a normal Qdex launch on the missing column.
Versioning the additive migration and sealing the matching version into the
runtime generation keeps live launch, dry-run, and upgrade behavior aligned.

## Codex 0.144.4 Canonical Patch Contract

Decision: Qwendex supports Codex `0.144.4` through the official
`rust-v0.144.4` source commit, the unchanged verified source-patch footprint,
and release-pinned full-index patch and normalized Cargo.lock digests. The
Qwendex release advances to `0.6.0-rc.3` and retains the existing stock-Codex
Off-mode boundary.

Reason: the supported version must bind the actual source, patch, lockfile,
binary, installer, and public compatibility claim. Source preflight confirmed
the existing patch anchors and replacements apply cleanly to `0.144.4`; the
new digests make a later changed checkout or source patch fail closed rather
than silently claiming compatibility. Direct CLI smoke fixtures also remove
launch-snapshotted Qdex permission values from their inherited environment, so
the release contract is tested against its published configuration unless a
fixture explicitly supplies an override.

## Advisory Agent Management Boundary

Decision: Agent Management exists to help Codex use bounded subagents outside
Ultra and to expose useful delegation state. Qdex retains the native
`multi_agent_v2` surface, capacity/depth/wait limits, root-only collaboration
management, no recursive child management, explicitly read-only child lanes,
Local routing, and the operator-selected Codex sandbox/Yolo posture. Manager
planning, preflight, hooks, identities, ledgers, lane assignments, reports,
validation evidence, write metadata, and health are advisory observability.
They must not authorize or block a user prompt, root tool, file write,
publish/release command, or root final response.

This decision supersedes the enforcement portions of AgentPolicy Facade
Boundary, Selected Manager Mode As Policy Source, Manager Session
Reconciliation, Manager Preflight Session Contract, Launcher-Derived Manager
Root Ownership, Release Command Approval Provenance, Immutable Native Manager
Delegation Runtime, Prompt-Aware Manager Health, and Bounded Verifier
Revalidation. Their historical records and compatible state/receipt fields are
retained. Missing or stale hooks, identities, lanes, reports, validation, or
lifecycle rows produce diagnostics only. No `QWENDEX_RELEASE_APPROVED` or
`QWENDEX_MANAGER_ALLOW_UNHOOKED` process variable is part of the supported
workflow; explicit user intent and Codex/host permissions remain authoritative.

Reason: the prior fail-closed Manager layer duplicated Codex authority and could
reject an explicitly authorized publication, a valid continuation prompt, or a
final response because advisory lifecycle metadata was incomplete. That
impeded the operator rather than improving context and token efficiency. The
superseding boundary keeps the useful delegation enhancements and observability
while removing Qwendex as a second prompt, tool, release, or response gate.

## Advisory Agent Management Publication

Decision: publish the Advisory Agent Management Boundary as
`v0.6.0-rc.4`. Keep `v0.6.0-rc.3` immutable as the preceding Codex `0.144.4`
compatibility prerelease.

Reason: the advisory boundary is required for normal prompt, tool, and release
operation; it cannot be represented by rewriting the already published rc.3
tag. A successor prerelease makes the supported source, CLI/config version,
documentation, tag, and GitHub release agree.

## Stable Advisory Agent Management Publication

Decision: promote the required Advisory Agent Management boundary to the
stable `v0.6.1` release. Retain `v0.6.0-rc.4` and earlier tags/releases as
immutable history.

Reason: this behavior is required for normal Qwendex operation, and the
operator selected a stable current release rather than an ongoing prerelease
channel. Version, CLI/config metadata, documentation, the tag, and GitHub
release must therefore converge on `0.6.1`.

## Codex 0.144.6 Compatibility Refresh

Decision: advance the supported patched-Codex contract to Codex `0.144.6`
using the official `rust-v0.144.6` source commit, a verified full-index
Qwendex patch digest, and the normalized Cargo.lock digest produced by the
isolated release build. Publish this compatibility refresh as Qwendex `0.6.2`.

Reason: Codex version-specific native integration must bind the installer,
source tag, source commit, patch footprint, binary pair, validation receipts,
and public claims to one tested version. A patch release keeps the stable
Qwendex API while preventing an upgraded stock CLI from silently running
against an unsupported patched-runtime contract.

## Codex 0.145 Privacy And Native-Role Boundary

Decision: publish the Codex `0.145.0` compatibility refresh as Qwendex
`0.6.4`, but keep its experimental retained-history and memories facilities
disabled for every Qdex launch. The generated isolated Codex home and the
trailing immutable Qdex configuration both set `history.persistence = "none"`,
disable the `memories` feature, and disable memory generation, use, and
dedicated tools. Qdex rejects memory feature activation, Codex profiles, and
native `[agents]` role/default controls; it also rejects project-native role
surfaces and app-server/remote access. The canonical V2 patch omits native
role/model/reasoning/service-tier spawn inputs and ignores native `[agents]`
model/reasoning defaults, while the two legacy thread-cap aliases stay accepted
because Qdex always supplies the authoritative explicit V2 cap.
The release validator records this as a version-aware canonical patch footprint:
the upstream-owned `config/mod.rs` compatibility path is not required for
`0.145.0`, while the three Qwendex V2 role/default hardening paths are.

Reason: Codex's default history and memories settings can retain model-visible
state outside Qwendex receipts, and role files can add instructions or alter
subagent model/reasoning configuration outside the reviewed Manager lifecycle.
Neither has a Qwendex retention, deletion, provenance, or receipt contract.
The supported Qdex surface therefore remains the existing AgentPolicy,
root-only lifecycle patch, and bounded V2 capacity. This is a Qdex launch
boundary only: direct stock-Codex use retains its own independent configuration
and storage behavior.

## Codex 0.145 Memory Feature Closure

Decision: publish Qwendex `0.6.5` as a boundary-completion patch. In addition
to the primary `memories` feature, Qdex now seals Codex 0.145's
`external_agent_memory_import` and `chronicle` features in both the generated
home and trailing launch configuration. The legacy `telepathy` alias and all
equivalent caller feature/config activation attempts are rejected before the
internal runtime starts.

Reason: external-agent import can copy project-scoped memory, while Chronicle
collects passive screen-context memory. Neither has the Qwendex retention,
deletion, provenance, or receipt contract required for a supported launch.
Leaving these default-off upstream features merely unmentioned would allow a
caller to activate an unreviewed state path. The patch preserves the existing
root-only V2 and deferred native-role boundary without changing direct
stock-Codex behavior.

## Codex 0.145 Qdex Launch And TUI Compatibility

Decision: make an immutable baseline of the generated Codex `config.toml` an
explicit input to each runtime generation, canonicalize the `qwendex-manager`
item into its `[tui].status_line`, bind the baseline digest into the generation
contract, and reject candidates whose baseline drifts or omits the item. Keep
the live `config.toml` as a separate writable copy because Codex legitimately
persists notice, model-selection, and TUI edits there. Qdex appends the
canonical status-line value after caller options so neither those edits nor a
trusted project's config can silently hide the supported footer.

Codex 0.145 project-role discovery is now treated as passive input rather than
a launch blocker. Trusted repositories may contain `[agents]` declarations or
`.codex/agents` files, but Qdex still rejects explicit role/profile activation
and the canonical V2 patch still omits role/model/reasoning/service-tier spawn
inputs and ignores native V2 child defaults. Qwendex AgentPolicy therefore
remains the active lifecycle contract.

Reason: the 0.145 release generation copied a seed config created before the
patched binary existed, so its Rust status item was present but unreachable in
the live TUI. The same release rejected whole repositories merely because the
new upstream loader discovered role definitions, even though Qwendex's V2
schema could not select those roles. Binding and validating the actual Codex
config closes the first connectedness gap; tolerating inert project metadata
restores pre-upgrade launch behavior without expanding the reviewed child
lifecycle or weakening the retained-state boundary.

The stable selector rechecks the immutable baseline and its digest, plus the
live config's basic TOML safety, before each new launch. During migration,
activation retains the newest older generation that still passes the current
validator as `known_good`; an invalid current generation remains recorded as
`previous` for diagnosis but cannot replace a usable rollback target.

Release: Qwendex `v0.6.6` publishes this compatibility repair against the
existing Codex `0.145.0` source pin. Its patch footprint also updates the
configured-role integration assertion so the release tests the same passive
role/V2-hidden-schema boundary enforced by production code. The patch also
forces model/reasoning override exposure off in the native V2 schema, refreshes
the generated Codex config schema, and retains both running-child timeout and
no-child immediate-return coverage. Direct CLI smoke subprocesses clear all
ambient `QWENDEX_*` runtime variables before applying explicit fixture
overrides, so a surrounding managed Qdex launch cannot redirect their state,
ledger, repository identity, or release evidence.

## Codex Apps Cached Degraded Startup

Decision: for Codex `0.145.0`, classify a failed startup of the reserved hosted
`codex_apps` server as degraded-ready only when the matching account-scoped
shared cache contains at least one tool definition. Emit a warning before the
ready update, retain the cached catalog, preserve the original failure outcome,
and continue the existing background reconnect behavior. Do not broaden this
classification to authentication-required or cancelled startup, an empty
cache, bearer-token custom servers, or any non-Apps MCP server.

Reason: the hosted plugin service can transiently return server-side errors
after the local plugin runtime has initialized successfully. Codex already
retains cached definitions and retries in the background, so reporting a hard
startup failure contradicts the usable local state and alarms operators without
improving recovery. Reporting unconditional readiness would be equally
misleading because live app actions may still fail. The narrow degraded-ready
classification exposes both truths: cached discovery is usable, while hosted
execution is impaired and reconnecting.

Release: Qwendex `v0.6.7` extends the canonical Codex patch and isolated build
allowlist with the MCP connection manager and deterministic event-level tests.
The public contract explicitly states that Qwendex does not prevent or repair
hosted outages, and uncached or unrelated MCP failures remain fail-visible.

## Immutable Runtime Eval Output Boundary

Decision: `scripts/qwendex eval` resolves its default receipt destination
through the same merged Qwendex configuration used by other receipt-producing
commands. An explicit `--results-root` remains authoritative; otherwise the
configured `receipts.dir`, including `QWENDEX_RESULTS_ROOT`, is used.

Reason: runtime generation trees are deliberately sealed read-only while their
launcher exports writable state, ledger, and results paths under
`.qwendex-dev`. Eval previously bypassed that connected configuration and used
the harness module's source-tree default, causing a permission failure only
after activation. A sealed-generation smoke test now proves a no-flag eval
receipt lands outside the immutable tree.

Release: Qwendex `v0.6.8` publishes this CLI-only hotfix while retaining the
v0.6.7 Codex Apps patch and Codex `0.145.0` binary contract unchanged.

## Codex 0.147 Source-Bound Rebase

Decision: publish Qwendex `0.6.9` against official Codex `rust-v0.147.0` and
bind its source commit, canonical full-index patch digest, normalized
Cargo.lock digest, binary pair, and versioned models-cache file into one
runtime contract. The rebase preserves the Qwendex footer, hotkeys, root-only
V2 management, fixed child policy, no-child wait behavior, and narrow Codex
Apps degraded-ready recovery. It adds the 0.147 Apps-cache client seam to the
allowlist and source-patch footprint.

The patcher records exact multi-site cardinalities for the two keymap conflict
validators and four timeout assertions introduced by the 0.147 layout. Anchor
or cardinality drift therefore fails before a write rather than silently
duplicating a source edit. The upstream `config/mod.rs` compatibility behavior
remains unpatched, but every rebased Qwendex V2 and Apps path is required by
the release build gate.

Reason: source pins alone cannot prove a safe compatibility update when
upstream moves implementation or test fixtures. A version-specific
fail-closed patch, measured provenance, and a newly built immutable generation
preserve the supported Qdex boundary without changing direct stock-Codex use.

## Strict External Worker-Cap Clamp

Decision: when `QWENDEX_GLOBAL_WORKER_CAP` is supplied with strict native
reservation mode, `scripts/qdex` clamps both the worker and native-thread
settings derived from the status payload to that external cap (workers plus the
root thread). A stale or over-advertised status response cannot widen an
owner-managed shared pool.

Reason: the status command is an advisory input to the launcher, while the
external cap is the authoritative cross-plane boundary. The clamp preserves
standalone Qwendex capacity when no external cap is present and keeps the
generic Qwendex policy reusable for downstream owners.

## No-Model Manager Capability Receipt

Decision: expose `scripts/qwendex capability --json` as a bounded structural
probe for the selected runtime generation. The probe validates the selected
generation manifest and structural contract, plus the actual `qdex` wrapper,
then runs Manager preflight in an isolated temporary state directory with
read-only permission, a strict four-worker cap, and depth two. It writes an
owner-private,
digest-bound `qwendex.runtime_capability_receipt.v1` under the runtime root.

The receipt is explicitly structural evidence only: it never launches Codex,
opens a prompt, contacts a model/provider, or asserts process identity. An owner
may consume it to clear `qwendex_planner_policy_unbound` when the generation,
selector, policy posture, and receipt digest still match; signed runtime and
provider attestation remain separate blockers.

Reason: the manager/child routing policy already existed, but the owner-local
adapter could only observe manifests and therefore could not distinguish a
declared policy from the launch contract actually prepared for Qdex. A
no-model receipt closes that integration seam without turning local
bookkeeping into a trust claim.

## Unactivated Runtime Candidate Capability Probe

Decision: `scripts/qwendex capability --generation <id> --json` may inspect a
validated runtime candidate directly, without changing `current.json`. When no
explicit output is supplied, the receipt is stored inside the candidate
generation rather than replacing the active-generation capability receipt.

Reason: downstream supervisors need to qualify a rebuilt wrapper before any
activation or live-session restart. Keeping candidate evidence generation-local
preserves the active selector and prevents an owner from mistaking an unactivated
structural receipt for the runtime currently serving new launches.

## Evidence-Gated Known-Good Promotion

Decision: `scripts/qwendex runtime promote --generation <id>` may mark the
currently selected, validated generation as `known_good` only when an explicit
generation-bound capability receipt and a passing Manager acceptance summary
match its contract, source, hook, Codex, and artifact digests. The command
records a private promotion receipt and never changes `current` or `previous`.

Reason: activation intentionally preserves the prior rollback target and is not
an evidence decision. A same-generation activation is a no-op, so there was no
safe lifecycle operation for an owner to fold fresh structural and acceptance
evidence into the rollback selector. Promotion is fail-closed and remains a
rollback/readiness marker only; the capability receipt stays structural-only,
and live process identity or provider attestation must still be supplied by the
downstream operator.

## 2026-08-16 Owner-Managed Candidate Qualification

Decision: build and qualify the current source worktree as candidate generation
`rtg-65afe60c2ded700d104a`, but do not activate it. The candidate manifest is
validated, and its generation-local capability receipt reports all structural
Manager checks passing: read-only permission, strict native reservation, the
four-worker cap, depth two, leaf non-spawn, prompt-free argv, and the private
wrapper/cap guards. The receipt remains structural-only: no provider/runtime
attestation or live process identity is asserted.

Reason: the active selector still points at the older blocked generation
`rtg-4ece5aef9bbb1f846695`. Candidate qualification gives an owner a concrete,
digest-bound artifact to review without changing the running Qwendex lane or
silently promoting a dirty source tree. Activation remains a separately
authorized operation after trusted runtime/provider evidence and the owner
supervisor acknowledgment exist.

## Recoverable Duplicate-Read Tool Calls Stay Tool Turns

Decision: when the local runtime guard returns `RECOVER` for a duplicate
read-only `exec_command`, the Responses bridge emits a static, harmless
`DUPLICATE_READ_ALREADY_DONE` `exec_command` function call instead of a
terminal assistant rejection message. `STOP` decisions remain rejected, and
the original duplicate command is never re-emitted.

Reason: Codex needs a tool-result turn to continue safely from the prior read
or select a distinct action. Rendering recovery as ordinary assistant text
ended otherwise valid tool workflows and made structured grounding fail before
the model could complete its task. The marker command has no user-derived
arguments, writes nothing, and preserves duplicate-read suppression.


## 2026-11-09: Native LLMStack service control and compact console

LLMStack now dispatches explicitly configured services to tmux, user systemd,
or an existing Docker container, with manager observation, endpoint readiness,
and verified stop outcomes. Optional services remain on demand; provider launches
start their required dependency chains. Profile reload stops the previous owner
before persisting a new selection, and selector-only changes cannot abandon a
live backend. Native tuning stays with the external host configuration.

The default console is a narrow-terminal dashboard with everyday lifecycle/chat
controls; advanced provider/project tools remain available. Public code contains
only generic manager contracts. Machine service names, model catalogs, installed
runtimes, cleanup receipts and host routing remain operator-local.

## Runtime promotion and interrupted stack commands

Require matching acceptance profiles, completed test counts and explicit
failure counts before promoting a runtime. Restore the prior selection if
the promotion receipt cannot be written. Operators can still exit the console
with Ctrl+C or EOF. Standalone service actions report interruption as a
nonzero exit so callers can check the actual service state.
