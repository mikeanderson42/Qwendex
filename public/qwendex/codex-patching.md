# Codex TUI Patching

Qwendex standalone CLI functions, checks, routing, and receipts work with stock
Codex. The supported canonical patch adds native delegation capacity, depth,
wait, root-only management, no recursive child management, and explicitly
read-only child behavior. The installed Codex npm package ships a stripped
native binary, so Qwendex treats the integration as a versioned source patch
instead of mutating the binary in place.

With stock Codex, the standalone Qwendex CLI, checks, routing, receipts, and
offline evals remain supported. Native patched behavior requires the canonical
Linux/Codex `0.179.0` patch, its matching `codex-code-mode-host`, and one
validated runtime generation. Managed hooks remain optional observability.
Unknown versions or anchor drift fail closed for patch/build claims, not for
ordinary root prompts, tools, publication, or final responses.

Qdex pins embedded local execution with `--no-daemon` and inline rendering
with `--no-alt-screen`. Shared background-server and remote TUI sessions are
outside the supported Qwendex control contract: they do not share the launch
environment or the sealed binary pair. Resume and fork retain embedded mode.

## Contract

Qwendex owns a stable runtime contract:

- `QWENDEX_CODEX_STATUS_FILE` points at a tiny JSON status file. Qdex assigns
  a distinct file to each launch; a shared generation-level file is only a
  compatibility/default surface, never per-session authority.
- `QWENDEX_MODELS_CACHE_FILE` selects the model-cache filename for the patched
  runtime, allowing each supported Codex build to avoid mixed-version cache
  overwrites while retaining one isolated `CODEX_HOME`.
- `qwendex codex-status --write "$QWENDEX_CODEX_STATUS_FILE" --json` refreshes
  the footer text.
- `qwendex manager mode --toggle --json` cycles Agent Manager duty levels.
- `qwendex manager kaveman --toggle --json` toggles terse Kaveman output mode.
- `qwendex manager local --toggle --json` toggles local intent between
  `Local: [Ready]`/`[Unavailable]` and `Local: [Off]`.
- The Codex status-line item ID is `qwendex-manager`.
- Runtime generation construction canonicalizes this item into
  `[tui].status_line`, includes an immutable config-baseline digest in the
  sealed contract, and rejects a candidate if the item is absent or the
  baseline drifts. The stable selector repeats that check before each new
  launch. Codex keeps a separate writable live config for its normal persisted
  UI choices, while Qdex supplies the canonical status line as a trailing
  launch override.
- If the reserved hosted `codex_apps` server cannot refresh but its
  account-scoped cache has tool definitions, the patched runtime reports that
  server as degraded-ready, emits a warning, retains the cached catalog, and
  respects the Codex startup policy for background reconnects.
  Authentication-required, empty-cache,
  cancelled, and non-Apps failures retain their normal startup classification.

The intended footer text is:

```text
{Qwendex} Agent Manager: [Manager Mode] | Kaveman: [N] | Local: [Ready] (Alt+M/K/L)
```

The launched Codex process, toggle commands, private control record, and status
file must share one launch environment. `codex-status --json` exposes
`status_authority` so aggregate/default status is not mistaken for an open
session. If the footer shows defaults such as `Auto` or `Kaveman: [N]` after a
toggle, run:

```bash
scripts/qwendex codex-status --json
```

The JSON includes `data.state_db` and status-file diagnostics that identify a
stale or cross-environment status file.

## Preflight

Run preflight before opening a patched Codex build:

```bash
scripts/qwendex codex-patch preflight --json
```

To assert a source checkout is already patched, pass the Codex source root:

```bash
scripts/qwendex codex-patch preflight --source /path/to/codex --require-applied --json
```

Preflight detects the installed Codex CLI version, checks it against the Qwendex
patch manifest, and verifies source anchors when a checkout is supplied. If the
Codex version changes, preflight blocks until the manifest is updated for the new
source layout.

## Apply

When the installed Codex version is supported, Qwendex can patch a matching
source checkout:

```bash
scripts/qwendex codex-patch apply --source /path/to/codex --json
```

The apply step is idempotent. It first checks the version manifest and source
anchors, writes only the known TUI, keymap, model-cache, hook-identity, and V2
policy edits, then reruns the source preflight state check. For a dry run:

```bash
scripts/qwendex codex-patch apply --source /path/to/codex --dry-run --json
```

Unknown Codex versions or moved anchors block the patch instead of guessing.
Applying the patch to a fresh pinned checkout must reproduce the canonical
binary full-index Git diff digest after the isolated build normalizes
`Cargo.lock`. Marker presence and equivalent Rust formatting are not
substitutes for that byte-for-byte build boundary.
After applying, rebuild/install Codex from that checkout and run:

```bash
scripts/qwendex codex-patch preflight --source /path/to/codex --require-applied --json
```

The default patched hotkeys are `Alt+M` for Agent Manager, `Alt+K` for Kaveman,
and `Alt+L` for Local routing. They can be rebound through Codex
`[tui.keymap.global]` as `qwendex_toggle_manager`, `qwendex_toggle_kaveman`,
and `qwendex_toggle_local`.

Qwendex does not vendor the external Caveman package. Its Kaveman control is a
session control bit plus directive for terse output. The patched TUI reads the
directive from that launch's `QWENDEX_CODEX_STATUS_FILE` and appends it to the
next root turn's developer instructions; the accepted root/child turn remains
frozen. Projects that want the upstream Git package can install it separately from
<https://github.com/juliusbrussee/caveman>.

## Source Locations

For the current Codex `0.179.0` target (`rust-v0.179.0`), the patch touches
these source areas. Earlier compatibility manifests retain their own
version-specific anchor sets:

- `codex-rs/tui/src/bottom_pane/status_line_setup.rs`
- `codex-rs/tui/src/chatwidget/status_surfaces.rs`
- `codex-rs/tui/src/bottom_pane/status_line_style.rs`
- `codex-rs/tui/src/bottom_pane/status_surface_preview.rs`
- `codex-rs/config/src/tui_keymap.rs`
- `codex-rs/tui/src/keymap.rs`
- `codex-rs/tui/src/app/input.rs`
- `codex-rs/tui/src/terminal_visualization_instructions.rs`
- `codex-rs/hooks/src/events/session_start.rs`
- `codex-rs/hooks/src/engine/failure_policy_tests.rs`
- `codex-rs/hooks/src/schema.rs`
- `codex-rs/core/src/hook_runtime.rs`
- `codex-rs/core/src/tools/spec_plan.rs`
- `codex-rs/core/src/tools/handlers/multi_agents_v2.rs`
- `codex-rs/core/src/tools/handlers/multi_agents_v2/spawn.rs`
- `codex-rs/core/src/agent/child_config.rs`
- `codex-rs/core/src/agent/host/spawn_tests.rs`
- `codex-rs/core/src/thread_spawn.rs`
- `codex-rs/core/src/tools/handlers/multi_agents_v2/wait.rs`
- `codex-rs/core/src/tools/handlers/multi_agents_spec.rs`
- `codex-rs/core/src/tools/handlers/multi_agents_spec_tests.rs`
- `codex-rs/core/src/tools/handlers/multi_agents_tests.rs`
- `codex-rs/core/src/config/agent_config_tests.rs`
- `codex-rs/core/src/tools/spec_plan_tests.rs`
- `codex-rs/core/tests/suite/agent_execution.rs`
- `codex-rs/core/tests/suite/multi_agent_resume.rs`
- `codex-rs/core/tests/suite/pending_input.rs`
- `codex-rs/core/tests/suite/spawn_agent_description.rs`
- `codex-rs/core/tests/suite/subagent_notifications.rs`
- `codex-rs/core/config.schema.json`
- `codex-rs/models-manager/src/manager.rs`
- `codex-rs/codex-mcp/src/connection_manager.rs`
- `codex-rs/codex-mcp/src/connection_manager_tests.rs`
- `codex-rs/codex-mcp/src/rmcp_client.rs`

Inspect the active manifest with:

```bash
scripts/qwendex codex-patch locations --json
```

Codex `0.179.0` shares V2 and V3 worker preparation through `thread_spawn.rs`.
Qwendex seals role, model, reasoning and service tier on that request and retains
the depth-two limit, inherited environments, and parent/root turn identity.
The shared child configuration ignores native role, model and reasoning defaults
for both versions. Qdex targets V2 worker reporting. V3 models that require
workers to send their own completion messages are outside the tested workflow.
The V2 tool gate still honors upstream's `disable_native_tools` setting, and
immediate waits with no running child retain upstream duration telemetry.

The Manager-specific edits add canonical `task_name` and parent identity to
`SubagentStart`, remove collaboration-management tools from child V2 threads,
make V2 return immediately when no child is running, and prove that Qdex's
explicit V2 session cap takes precedence over the legacy
`[agents].max_threads` alias. For the deferred 0.147 role boundary, the V2
spawn schema omits native role/model/reasoning/service-tier overrides and V2
children ignore native `[agents]` model/reasoning defaults. Passive role files
in a trusted project are therefore tolerated for launch compatibility but are
not selectable through the canonical Qwendex V2 spawn schema. The patched
Codex integration suite retains the upstream no-role V1 baseline and keeps a
configured role in its V2 fixture while asserting that V2 hides it. Stock Codex
remains a valid Off-mode recovery binary, but it does not provide those exact
Qwendex guarantees.

The same patch keeps per-child role, model, reasoning, service tier, and
environment overrides out of the native V2 spawn schema and parser. Its
integration coverage checks the worker depth limit and inherited policy across fresh and resumed
threads, passive native roles do not alter V2 children, and no-child waits
return immediately. It also exercises running-child timeout paths and
regenerates Codex's config schema for the Qwendex TUI key bindings.

The Codex Apps coverage uses an unreachable local endpoint and a populated
account-scoped cache to prove `Starting` then `Ready` startup events, a ready
aggregate summary with no failed or cancelled entry, a visible degraded-service
warning, retained cached tools, and unchanged failure classification outside
that narrow case, including reauthentication-required failures. This does not
claim that Qwendex can prevent or repair a hosted plugin-service outage.

The canonical development workflow is `qwendex-dev codex-source sync`,
`qwendex-dev codex-source patch`, Rust formatting and relevant regression
checks, `qwendex-dev codex-source preflight`, and
`qwendex-dev codex-source build`. During an upgrade, point both
`QWENDEX_MAIN_CODEX_BIN` and `QWENDEX_DEV_CODEX_BIN` at the exact target stock
binary until source preflight passes, so an older dev binary cannot select the
wrong manifest. Finalize the source, normalized lock, patch, and V8 pins before
building the binary pair once; clear the temporary dev-binary override before
validating and activating that pair. A successful build receipt records the
manifest/source digest and binary SHA-256; changing a required source edit
invalidates that evidence until the patch is reapplied and rebuilt.

Qwendex copies the validated binary pair into each immutable runtime
generation. It never replaces the pair used by an active Qdex process;
activation selects a side-by-side generation for new sessions, and rollback is
available from the sync-installed standard-library recovery command.
