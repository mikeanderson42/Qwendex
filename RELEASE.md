# v0.6.16

Qwendex 0.6.16 targets Codex `0.180.0` and its matching code-mode host.

- The local bridge can now count repeat visits when paging through a trusted read-only MCP function. [Configure the reader](https://github.com/mikeanderson42/Qwendex/blob/v0.6.16/public/qwendex/local-models.md#use-one-mcp-function).
- Generated agent hooks now skip setup for unrelated commands and load HTTP request support only when a local model probe needs it.
- Manager guidance encourages keeping small tasks together, dividing independent checks and verifying saved results against the inputs.
- A managed read-only worker that hits a command restriction gets an example of a permitted read and a way to report a missing check to the lead.

The existing permission rules, worker limits and model settings stay in effect. [See when to delegate](https://github.com/mikeanderson42/Qwendex/blob/v0.6.16/public/qwendex/manager-mode.md#when-to-delegate).

# v0.6.15

Qwendex 0.6.15 targets Codex `0.180.0` and its matching code-mode host.

- The local catalog encourages grouping independent reads, continuing
  after a large command and checking saved work against the source.
- The balanced native bridge can explain why a data-file check was
  blocked after a command-size notice or a corrected edit. The original
  commands stay blocked. The two-notice limit and tool budgets still apply.
- You can opt in to one directly declared MCP function on a native Chat
  backend. The client still handles its permissions and execution.

See [local model setup and recovery](public/qwendex/local-models.md).

# v0.6.14

Qwendex 0.6.14 targets Codex `0.180.0` and its matching code-mode host.

- Connect Codex to local Chat Completions servers that support native
  function calls. The bridge translates the declared patch tool, pairs
  concurrent replies by call ID and keeps verification after edits available.
- Keep the worker settings on Codex 0.180.0 and respect explicit single-agent
  local runs. Use distinct reasoning budgets for Medium, High and XHigh.
- Manage configured tmux, systemd user and Docker services in LLMStack.
  Interrupted service commands now report failure.
- Protect the previous rollback target when acceptance evidence is incomplete
  or writing the promotion receipt fails.

See [local model setup and measured results](public/qwendex/local-models.md).
The release contains source code. Model weights and local configuration
stay with the operator.

# v0.6.13

Qwendex 0.6.13 targets Codex `0.179.0` and its matching code-mode host.

- Start new Qdex generations on `gpt-6.1-terra` with the existing `max`
  reasoning effort. Use `qdex -m <model>` to override the default.
- Preserve the Codex reconnect policy when Qdex uses cached Apps tools.
  Startup events and the summary share one cache lookup.
- Keep the embedded Qdex launch, Manager, Kaveman and Local controls, and
  inherited worker settings on the new Codex build.
- Keep Manager follow-ups read-only and retain separate results when the
  root asks a completed worker to check again.

# v0.6.12

Qwendex 0.6.12 targets Codex `0.177.1` and its matching code-mode host.

- Preserve Qdex's embedded launch and Manager, Kaveman, and Local controls.
- Carry the bounded V2/V3 worker policy onto the updated Codex tool planner.
  Native Qdex workers inherit their environment and service tier.

# v0.6.11

Qwendex 0.6.11 targets Codex `0.174.0` and its matching code-mode host.

- Carry Manager's depth and inherited worker settings through the shared
  V2/V3 spawn path, including service tier. Keep hosted worker start hooks.
- Keep private control failures scoped to the launch. Workers receive the
  root turn's accepted Kaveman setting and their own assignment.
- Honor positional arguments after `--` during Qdex policy selection.
  Explicit Ultra reasoning retains native delegation guidance in proactive
  modes. Lite and Off keep their explicit delegation instructions.
- Build both native binaries in one Cargo invocation with two jobs by default.
  Set `CARGO_BUILD_JOBS` to adjust the limit.

# v0.6.10

The annotated source tag pins Codex 0.150.0. Later untagged source updates
through 0.171.0 retained the package version.

## Earlier Untagged Source Updates

- Codex 0.171.0 brought environment-scoped MCP startup keys and shared
  developer-instruction inheritance for workers.

- Codex `0.169.1` moved the versioned Qwendex model cache to the disk catalog
  and carried cached Apps readiness through batched MCP startup.
- Codex `0.167.1` adapted the patch to shared child creation and input waits.
- Codex `0.164.0` rebased sealed workers onto shared spawning.
- Codex `0.159.3` refreshed the TUI patch and canonical build inputs.
- Codex `0.158.0` adapted the V2 direct-message guard and wait API to upstream.
- Codex `0.157.1` rebased worker inheritance onto upstream child configuration.
- Preserved SubagentStart hooks for forked workers and documented the single-build upgrade sequence.
- Applied Kaveman and Local assistance at the next root prompt without restarting.
- Preserved configured developer instructions and registered root-selected advisory
  workers against their launch identity, within the four-worker Manager cap.

## Earlier Untagged Source Update

Codex `0.153.1` compatibility and runtime refresh.

- Rebases the canonical Qwendex TUI, AgentPolicy, V2, and Codex Apps cache
  patch against official `rust-v0.153.1`.
- Pins the official source commit, full-index Qwendex patch digest, normalized
  Cargo.lock digest, and versioned model-cache namespace as one build contract.
- Builds the sandboxed code-mode host with the independently pinned official
  Rusty V8 archive, generated binding, checksum manifest, target, and HTTPS
  release URL required by Codex `0.153.1`.
- Updates the release gate, dependency helper, manager acceptance contract,
  runtime fixtures, and public compatibility documentation to Codex `0.153.1`.
- Preserves stock Codex as the Off-mode recovery path and prior release tags as
  immutable history.

# v0.6.9

Codex `0.147.0` compatibility and runtime refresh.

- Rebases the canonical Qwendex TUI, AgentPolicy, V2, and Codex Apps cache
  patch against official `rust-v0.147.0`.
- Pins the official source commit, full-index Qwendex patch digest, normalized
  Cargo.lock digest, and versioned model-cache namespace as one build contract.
- Builds the sandboxed code-mode host with the independently pinned official
  Rusty V8 archive, generated binding, checksum manifest, target, and HTTPS
  release URL required by Codex `0.147.0`.
- Updates the release gate, dependency helper, manager acceptance contract,
  runtime fixtures, and public compatibility documentation to Codex `0.147.0`.
- Preserves stock Codex as the Off-mode recovery path and prior release tags as
  immutable history.

# v0.6.8

Immutable-runtime eval output-path hotfix for Codex `0.145.0`.

- Makes `scripts/qwendex eval` honor the configured receipts directory when
  `--results-root` is omitted, including the writable
  `QWENDEX_RESULTS_ROOT` exported by a selected immutable runtime generation.
- Preserves explicit `--results-root` precedence.
- Adds unit coverage for configured and explicit output roots and a sealed
  runtime-generation regression that writes an exact-marker receipt without
  an explicit results flag.
- Makes performance CLI fixtures discard inherited `QWENDEX_*`, `CODEX_HOME`,
  and `CODEX_AGENT_USE` state before applying their explicit test environment,
  preventing parent-session repository scope from contaminating validation.
- Retains the unchanged v0.6.7 Codex Apps degraded-startup patch and
  reproducible Codex `0.145.0` build contract.

# v0.6.7

Codex Apps degraded-startup resilience release for Codex `0.145.0`.

- Treats a failed hosted Codex Apps refresh as degraded-ready when a non-empty
  account-scoped tool cache is available, avoiding a misleading hard MCP
  startup-failure summary while retaining cached tool definitions.
- Emits a clear warning that live app actions may remain unavailable, preserves
  the original failed outcome internally, and continues the existing
  background reconnect path.
- Leaves authentication-required or cancelled startup, uncached Apps startup,
  and every non-Apps MCP failure unchanged and fail-visible.
- Adds deterministic Rust coverage with an unreachable Apps endpoint, proving
  the startup event is `Ready`, the aggregate summary has no failed server, the
  degraded warning is emitted, and cached tools remain listable.
- Extends the canonical Codex patch footprint and binds the reproducible
  full-index patch digest into the isolated release build.

# v0.6.6

Codex `0.145.0` Qdex launch and TUI compatibility repair.

- Makes an immutable baseline of the runtime's Codex config part of the
  generation digest, requires the canonical `qwendex-manager` status line
  during validation, and reasserts that status line at Qdex launch while
  leaving Codex's live config copy writable.
- Restores launch compatibility for trusted repositories that contain passive
  Codex native-role definitions. Explicit role/profile activation remains
  unavailable, and the canonical V2 patch still keeps role/model/reasoning/
  service-tier inputs outside the Qwendex child contract.
- Adds regression coverage for sealed config-baseline drift and project role
  surfaces, including a patched Codex integration assertion that V2 keeps
  configured native roles out of the `spawn_agent` schema.
- Seals native V2 tool-schema overrides to match the parser and refreshes the
  Codex config-schema and wait-path tests used by the release gate.
- Isolates direct CLI smoke subprocesses from every ambient Qwendex runtime
  variable so validation remains deterministic inside an active Qdex session.

# v0.6.5

Codex `0.145.0` memory-boundary completion release.

- Seals the upstream `external_agent_memory_import` and `chronicle` memory
  features, including Chronicle's legacy `telepathy` alias, in the generated
  home and immutable per-launch Qdex policy.
- Rejects caller feature and config activation attempts before the internal
  Codex runtime starts, preserving the existing no-retention lifecycle
  boundary.
- Clarifies that Qdex's explicit V2 cap takes precedence over Codex's legacy
  `[agents].max_threads` fallback; the V2 root-governance contract is unchanged.

# v0.6.4

Codex `0.145.0` compatibility and privacy/lifecycle boundary release.

- Pins the official `rust-v0.145.0` source commit, canonical full-index
  Qwendex patch digest, and normalized Cargo.lock digest as one reproducible
  build contract.
- Uses upstream's V2 legacy-thread-cap handling while retaining Qdex's explicit
  per-session V2 ceiling as the authoritative launch limit.
- Disables Codex history persistence and experimental memories in both the
  generated home and the immutable Qdex launch policy.
- Defers native role/profile configuration and role-driven model or reasoning
  overrides. Qdex rejects project-native role surfaces and app-server access,
  while the canonical V2 patch keeps child settings inherited from the root;
  Qwendex AgentPolicy remains the supported delegation contract.
- Retains stock Codex as the Off-mode recovery path and all prior release tags
  as immutable history.

# v0.6.3

Agent Manager, Kaveman, and Local TUI toggle acceptance release.

- Connects the native `qwendex-manager` footer and `Alt+M`, `Alt+K`, and
  `Alt+L` hotkeys to the canonical per-launch Qwendex control and status-file
  contract.
- Validates the full Agent Manager duty cycle, Kaveman active-turn snapshot
  and next-turn adoption, Local fail-closed routing, concurrent session
  isolation, and Local restart adoption.
- Makes a pending Local native-snapshot change visible as `[Ready (restart)]`
  or `[Off (restart)]` until a fresh Qdex launch adopts it.
- Rebuilds and verifies the supported Codex `0.144.6` patched binary contract;
  stock Codex remains the Off-mode recovery path.

# v0.6.2

Codex `0.144.6` compatibility refresh.

- Pins the official `rust-v0.144.6` source commit and the verified
  full-index Qwendex patch and normalized Cargo.lock digests.
- Rebuilds the supported patched Codex runtime and its matching
  `codex-code-mode-host` companion against that source-bound contract.
- Updates the installer, runtime selector, validation receipts, test fixtures,
  and public compatibility claims to require Codex `0.144.6`.
- Retains the stock-Codex Off-mode boundary and all prior release tags as
  immutable history.

# v0.6.1

Stable Advisory Agent Management release.

- Makes Manager planning, lifecycle metadata, hooks, identities, lane
  assignments, validation evidence, and health advisory observability rather
  than a second authorization layer.
- Preserves native `multi_agent_v2` capacity, depth, wait, root-only
  management, explicitly read-only child lanes, Local routing, and the
  operator-selected Codex sandbox/Yolo posture.
- Removes process-environment release approval and unhooked-override variables
  from the supported workflow; explicit user intent and Codex/host permissions
  remain authoritative.
- Supersedes the `v0.6.0-rc.4` prerelease while retaining the immutable
  `v0.6.0-rc.3` Codex `0.144.4` compatibility publication unchanged.

# v0.6.0-rc.4

Prerelease of the Advisory Agent Management boundary, superseded by `v0.6.1`.

# v0.6.0-rc.3

Codex `0.144.4` compatibility and corrective prerelease.

- Updates the canonical patched-Codex source contract to
  `rust-v0.144.4`, including its verified source commit, full-index patch
  digest, normalized Cargo.lock digest, and versioned model-cache file.
- Verifies the existing Qwendex TUI, hook-identity, root-only collaboration,
  wait behavior, and model-cache patch against the official 0.144.4 source
  checkout and rebuilds it as one source-bound runtime contract.
- Repairs the Manager state-schema upgrade from v2 when Qdex permission
  provenance columns are absent, using the existing transactional backup and
  migration path.
- Prevents a top-level Qdex launch from reusing an inherited stale runtime pin
  before the stable selector transfers into the selected immutable generation.
- Keeps direct CLI smoke fixtures isolated from an inherited operator Qdex
  permission posture, so they verify the published permission contract.
- Preserves prior release tags and historical validation records unchanged.

# v0.6.0-rc.2

Corrective Agent Manager prerelease. It preserves immutable
`v0.6.0-rc.1` publication history while correcting the published Qdex
permission-mode contract.

- Declares `workspace-write` as the JSON Schema default for
  `qdex.permission_mode` and keeps it as the public/sample configuration
  default and hard fallback.
- Corrects public Qdex launch wording: only an explicit CLI, environment, or
  ignored operator-local selection enables Yolo and adds Codex's bypass flag.
- Preserves Mike's ignored operator-local Yolo preference without copying it
  into runtime generations, receipts, or release artifacts.
- Retains the run-scoped release-status isolation, healthy Manager standby
  semantics, and stock-Codex versus patched-Manager support boundary from rc.1.
- Does not rewrite, move, or delete `v0.6.0-rc.1`.

# v0.6.0-rc.1

Manager production-hardened prerelease. The annotated `v0.6.0-rc.1` tag and
GitHub prerelease are created only after the release verification and CI gates
pass.

- Makes Qdex permission mode schema-validated and public by default:
  `workspace-write` is the published/sample posture, while Yolo requires an
  explicit CLI, environment, or ignored operator-local selection and is
  snapshotted in launch evidence.
- Keeps release verification's Codex status evidence inside each release run
  rather than replacing the shared operator status file.
- Treats idle Manager Mode and attached direct work as healthy while blocking
  stale writers and attached complex turns with missing or unresolved lanes.
- States the supported boundary precisely: Qwendex standalone CLI functions,
  checks, routing, receipts, and Off-mode recovery work with stock Codex.
  Enforced Heavy and Manager guarantees require the supported canonical patch.

- Adds immutable, side-by-side Qwendex runtime generations with validated
  source/hook/Codex-binary/config contracts, atomic activation for new
  sessions, active-session pinning, safe pruning, and shell-only rollback.
- Reproduces the historical Qdex self-edit failure and proves old-session/new-
  session continuity plus injected activation-failure recovery.
- Adds first-class offline, live, and production Manager acceptance profiles,
  a 70-case routing corpus, 100 deterministic event-fault permutations,
  migration/security/soak/performance gates, and explicit evidence history
  classification.
- Adds repeated fresh non-Ultra Manager, five-turn, Ultra-coexistence, and
  two-repository concurrency fixtures with zero-orphan lifecycle invariants.
- Adds clean install with a pinned Codex rebuild, upgrade from v0.5.7,
  standalone known-good rollback, and normal-Codex isolation acceptance.
- Limits enforced Manager claims to the supported Linux/Codex `0.144.0`
  canonical patch. Stock Codex remains the Off-mode recovery path and supports
  non-native Qwendex CLI functions.

# v0.5.7

Qdex managed-session continuity hotfix.

- Binds Manager runtime identity to the canonical Qwendex runtime location,
  rather than mutable source-file contents, so a valid in-place Qwendex edit
  does not strand its attached Manager session.
- Makes generated development hooks invoke the same dedicated Qwendex runtime
  that Qdex preflights, and rejects a source/dev hook-runtime split before a
  Manager session starts.
- Restores fresh Codex `0.144.0` build reproducibility by explicitly
  normalizing its release lockfile and hashing its patch with full Git object
  identifiers before validating the pinned inputs.
- Adds end-to-end regression coverage for a source edit between managed hooks.
- Existing Qdex sessions must exit and relaunch after upgrade; reinstall and
  verify managed hooks after `scripts/qwendex_dev_env sync`.

# v0.5.6

Installed Qdex upgrade-path repair release.

- Rejects the removed Qwendex `bin/codex` wrapper as an upstream Codex
  fallback even when an older generated environment exports that path.
- Regenerates the isolated internal runtime with the real upstream Codex and
  reinstalls `~/.local/bin/qdex` during `qwendex-dev sync`.
- Adds a cross-repository regression that launches the installed `qdex -C`
  command after migrating a legacy wrapper environment.

# v0.5.5

Qdex launch-boundary and Manager trust repair release.

- Keeps ordinary upstream `codex` resolution and the caller's normal
  `CODEX_HOME` unchanged when the Qwendex environment is sourced.
- Moves the patched/upstream fallback selector to an ignored internal runtime
  launched only by `qdex`; `qdex -C <project>` remains the canonical explicit
  directory form and native arguments pass through unchanged.
- Rejects Manager prompts before model work when the live PID/start identity,
  repository, preflight ledger, root identity, or policy binding is absent or
  mismatched.
- Allows an untrusted process to stop without attaching to or mutating a
  Manager decision, preventing repository-only Stop recovery loops.
- Adds sanitized `manager launch-status --pid ... --repo-root ... --json`
  health for generic downstream process supervisors.

# v0.5.4

Codex-native working-directory pass-through release.

- Makes plain `qdex` inherit the caller's working directory without injecting
  a redundant `-C`, matching a normal `codex` launch.
- Makes `qdex -C <project>` the canonical explicit-directory form and preserves
  the exact native option/value passed to Codex while aligning Manager and MCP
  scope to the same canonical directory.
- Retains Qdex-only `--repo` as a compatibility alias for existing automation.

# v0.5.3

Codex-compatible launcher and mixed-version runtime isolation release.

- Preserves native Codex arguments such as `exec --json`, `-C`/`--cd`,
  `--add-dir`, directory-valued prompts, and non-git working directories while
  keeping Qwendex manager scope aligned with the effective Codex directory.
- Makes help/version inspection stateless and clean, and makes the sourced
  `codex` command select the Qwendex wrapper while retaining `codex-main` as
  the upstream escape hatch.
- Carries Qwendex's verified Manager preflight into Codex's hook-trust bypass
  so persistent lanes do not stop at a redundant review dialog.
- Passes the canonical `--repo` target as a per-launch trusted Codex project so
  automated lanes cannot lose their first prompt to directory onboarding.
- Gives the patched Codex build a version-specific model-cache file so older
  live clients cannot overwrite the active model catalog in a shared home.
- Strips unneeded symbols from packaged Codex and code-mode-host binaries and
  records pre/post-package byte counts in the build receipt.

# v0.5.2

Manager root ownership and Codex code-mode runtime contract hotfix.

- Derives Manager root ownership from the repository-scoped `qdex` preflight
  ledger, matching Codex `0.144.0` lifecycle events that omit root `agent_id`.
- Uses bounded per-tool root leases, successful `PostToolUse` cleanup, Stop
  fallback, and dead-launch reclamation without stealing a live launch lease.
- Keeps native workers strict to active registration, current task, repository,
  and registered path scope while leaving non-Manager root execution unchanged.
- Upgrades Qwendex-managed hooks in place, preserves unrelated handlers, and
  classifies goal/plan bookkeeping plus bounded inspections without false write
  locks.
- Installs and validates `codex-code-mode-host` beside the patched Codex binary.

# v0.5.1

PEP 668 clean-install hotfix.

- Fixes externally managed Python detection in the dependency installer so
  CachyOS, Arch, and other PEP 668 systems receive the required pip override.
- Keeps Python dependency writes restricted to the user site while installing
  the exact pinned jsonschema, pytest, and ruff versions.
- Adds a regression that executes the embedded PEP 668 probe against a
  deterministic managed-Python marker instead of mocking away its body.

# v0.5.0

Qwendex manager, bridge, and release-integrity hardening release.

- Ships the generic local-Qwen Responses bridge v2 with bounded parsing,
  correct streaming/non-streaming responses, guard recovery, and live
  fresh-home Codex acceptance.
- Binds three separate live proofs when requested: canonical `/status` launcher
  preflight (`live_launcher`), exact parsed assistant `QWENDEX_OK`
  (`live_reliability`), and a fresh isolated Codex home completing one to three
  bounded successful `TOOL_OK` commands while a normal-home decoy remains
  unchanged (`live_codex_acceptance`). The live binary digest and size must
  match the validated Codex build receipt.
- Binds Codex to the same normalized `<bridge-base>/v1` endpoint that passed
  preflight and scopes qdex execution/add-dir/MCP trust to the selected target
  repository instead of the Qwendex source checkout.
- Scopes Manager decisions, sessions, validation debt, and file locks by
  repository and by root turn so stale cross-project state or prior verifier
  evidence cannot satisfy a new edit.
- Enforces local-off and GPT authority, active-agent limits, atomic state and
  digest-verified receipts, and fail-closed legacy-state handling.
- Builds the patched Codex `0.144.0` binary from an isolated archive plus an
  exact allowlisted patch, with bound source, lockfile, toolchain, preflight,
  and binary evidence.
- Replaces the legacy release summary with per-run receipt binding, tracked-
  artifact/privacy scans, CI and install acceptance, and strict remote/default-
  branch/annotated-tag publication gates.
- Removes downstream-specific workflows, machine-local launchers, private
  model inventory, and raw historical transcripts from the public artifact.

# v0.4.0

Codex 0.144.0 patched launcher release.

- Adds Codex CLI `0.144.0` / `rust-v0.144.0` to the supported TUI patch
  manifest.
- Updates the Qwendex dev source sync default so patched Codex rebuilds target
  the installed `0.144.0` CLI.
- Publishes release metadata as `0.4.0` while retaining older Codex patch
  manifests for compatibility checks.

# v0.3.2

Kaveman policy enforcement release.

- Promotes Kaveman into the effective AgentPolicy output policy so the policy
  hash, env exports, manager status, and codex-status payloads change when
  terse output is enabled.
- Carries the Kaveman output policy through managed prompt/subagent hooks,
  agent plans, and manager preflight workflow receipts.
- Keeps the release metadata aligned at `0.3.2` and documents the connected
  policy/workflow enforcement path.
- Adds an optional native `open-webui-local.service` fallback for the local
  stack Open WebUI launcher when `powershell.exe` is unavailable.

# v0.3.1

Manager orchestration and compatibility hardening release.

- Keeps explicit `--mode manager` preflight selection authoritative and exposes
  Qwendex model/reasoning assignments in spawn instructions and hook context.
- Injects model policy plus the Kaveman directive into managed hooks while
  keeping local token-saver context aligned with Local off/on.
- Hardens release guards for `gh release` option forms, `delete-asset`, `new`,
  and protected branch refspecs, while avoiding read-only search false
  positives in write detection.
- Keeps dev Codex patched keymaps opt-in through
  `QWENDEX_DEV_ENABLE_PATCHED_TUI_CONFIG=1`.

# v0.3.0

Manager Mode orchestration verification release.

- Publishes exact Qwendex release metadata for `0.3.0` and tag `v0.3.0`.
- Carries forward Manager Mode and agent orchestration verification, including
  manager status, active agent ledger state, and release-lane final-report
  gating.
- Preserves forced-local smoke test isolation by keeping local-Qwen availability
  tests on per-test `QWENDEX_STATE_DB` and `QWENDEX_RESULTS_ROOT` paths.

# v0.0.2-rc4

Manager hook compatibility and rc4 readiness candidate.

- Keeps managed Codex hooks on raw `--codex-hook-output` responses so Stop,
  PreToolUse, UserPromptSubmit, and subagent lifecycle hooks do not leak the
  Qwendex diagnostic envelope to Codex.
- Makes Manager Stop finalization recover from the latest compatible preflight
  ledger when qdex wrapper exports are unavailable, and keeps repeated Stop
  hooks idempotent after a decision is closed.
- Generates managed hook commands with embedded Qwendex runtime env and
  resolves Codex-home path digests so Stop hooks still reach the intended
  state DB, ledger DB, and receipt root when the host drops exported state
  variables or invokes hooks through a symlinked dev path.
- Tightens PreToolUse write detection so shell comparisons inside quoted
  commands are not mistaken for file redirects, while real redirects still
  require agent/file-lock metadata.
- Refreshes release metadata to `0.0.2-rc4` and preserves the rc3 qdex
  preflight orchestration hardening.

# v0.0.2-rc3

Manager preflight and qdex orchestration release candidate.

- Fixes managed Codex hook stdout so installed Qwendex hooks emit the raw
  Codex event schema instead of the diagnostic Qwendex CLI envelope.
- Adds the tracked `scripts/qdex` launch wrapper for selected repositories.
- Records Manager preflight decisions before Codex launch, including hook
  posture, routing reason, verifier requirement, validation plan, and STOP
  status.
- Blocks Manager launches with missing or partial Qwendex Codex hooks unless an
  explicit unhooked override is used.
- Preserves the selected Manager Mode preflight contract even when env
  agent-use selectors change the effective `AgentPolicy`.
- Tightens direct-work finalization so `Validation: not run` cannot close an
  edit path.

# v0.1.0-rc.5

Codex 0.143.0 launcher release candidate.

- Updates the default patched Codex source target to `rust-v0.143.0`.
- Adds Qwendex patch-manifest support for Codex CLI `0.143.0`.
- Keeps the dev launcher wired to prefer the rebuilt patched Codex binary.

# v0.1.0-rc.4

Agent Management release candidate.

- Adds runtime-enforced AgentPolicy selection for Lite, Medium, Heavy, and
  Manager modes.
- Adds manager-ledger aliases, lifecycle gates, bounded close/tombstone paths,
  raw-output preservation, write locks, team planning, managed hook config, and
  agent metrics.
- Keeps stock Codex tool-registry filtering and automatic/global hook
  installation labeled as integration boundaries.

# v0.1.0-rc.1

Initial Qwendex release candidate.

- Adds the public Qwendex CLI, manager mode, routing, eval, receipt, and estimate
  surfaces.
- Includes local-Qwen bridge parser recovery, runtime guard, marker suppression,
  and local stack launchers.
- Ships public docs and a sanitized max-depth validation summary.
- Keeps machine-local paths in `local_harness.env.sample` and runtime state out
  of git.
