from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import shutil
import sqlite3
import subprocess
import sys
from pathlib import Path

import pytest
import tomllib

ROOT = Path(__file__).resolve().parents[2]


def load_runtime():
    path = ROOT / "scripts" / "qwendex_runtime.py"
    spec = importlib.util.spec_from_file_location("qwendex_runtime_generation_test", path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


RUNTIME = load_runtime()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    digest.update(path.read_bytes())
    return digest.hexdigest()


def run(*args: str, cwd: Path) -> str:
    result = subprocess.run(
        list(args),
        cwd=cwd,
        text=True,
        capture_output=True,
        check=True,
        timeout=60,
    )
    return result.stdout.strip()


def copy_candidate_source(destination: Path) -> None:
    shutil.copytree(
        ROOT,
        destination,
        ignore=shutil.ignore_patterns(
            ".git",
            ".qwendex-dev",
            ".pytest_cache",
            ".ruff_cache",
            "__pycache__",
            "*.pyc",
            "results",
        ),
    )
    run("git", "init", "-b", "candidate", cwd=destination)
    run("git", "add", ".", cwd=destination)
    run(
        "git",
        "-c",
        "user.name=Qwendex Test",
        "-c",
        "user.email=qwendex-test@example.invalid",
        "commit",
        "-m",
        "candidate fixture",
        cwd=destination,
    )


def write_pinned_codex_fixture(dev_root: Path) -> tuple[Path, Path]:
    binary_root = dev_root / ".qwendex-dev" / "codex-build" / "bin"
    binary_root.mkdir(parents=True)
    codex = binary_root / "codex"
    codex.write_text(
        "#!/usr/bin/env bash\n"
        "if [[ \"${1:-}\" == \"--version\" ]]; then\n"
        "  printf 'codex-cli 0.180.0\\n'\n"
        "  exit 0\n"
        "fi\n"
        "exit 0\n",
        encoding="utf-8",
    )
    codex.chmod(0o755)
    host = binary_root / "codex-code-mode-host"
    host.write_text("#!/usr/bin/env bash\nexit 0\n", encoding="utf-8")
    host.chmod(0o755)
    receipt = {
        "schema_version": "qwendex.dev.codex_build.v1",
        "status": "pass",
        "source_head": "1" * 40,
        "source_ref": "rust-v0.180.0",
        "source_patch_sha256": "2" * 64,
        "binary_sha256": sha256_file(codex),
        "binary_version": "codex-cli 0.180.0",
        "code_mode_host": {"binary_sha256": sha256_file(host)},
    }
    receipt_path = dev_root / ".qwendex-dev" / "results" / "meta" / "codex_build.json"
    receipt_path.parent.mkdir(parents=True)
    receipt_path.write_text(json.dumps(receipt, sort_keys=True) + "\n", encoding="utf-8")
    codex_home = dev_root / ".qwendex-dev" / "codex_home"
    codex_home.mkdir(parents=True)
    (codex_home / "config.toml").write_text(
        'approval_policy = "never"\nsandbox_mode = "workspace-write"\n',
        encoding="utf-8",
    )
    return codex, host


def build_candidate(source: Path, runtime_root: Path, codex: Path, host: Path) -> dict:
    return RUNTIME.build_generation(
        source_root=source,
        runtime_root=runtime_root,
        dev_root=source,
        codex_bin=codex,
        code_mode_host=host,
    )


def promotion_evidence(generation: dict, runtime_root: Path, tmp_path: Path) -> tuple[Path, Path]:
    generation_id = generation["generation_id"]
    generation_dir = runtime_root / "generations" / generation_id
    manifest = json.loads((generation_dir / "generation.json").read_text(encoding="utf-8"))
    capability = {
        "schema": "qwendex.runtime_capability_receipt.v1",
        "status": "pass",
        "generation_id": generation_id,
        "runtime_generation_digest": manifest["contract_sha256"],
        "runtime_tree_digest": manifest["artifact_digests"]["runtime_tree"],
        "manifest_digest": manifest["manifest_sha256"],
        "policy_digest": manifest["config_digest"],
        "selector_digest": "1" * 64,
        "selector_target_digest": sha256_file(generation_dir / "tree" / "scripts" / "qdex"),
        "checks": {"manager_preflight_pass": True},
        "trust": {
            "structural_only": True,
            "live_process_verified": False,
            "provider_attestation_verified": False,
        },
        "launch_contract": {
            "permission_mode": "read-only",
            "sandbox": "read-only",
            "worker_cap": 4,
            "max_depth": 2,
            "native_reservation_mode": "strict",
            "children_can_spawn": False,
            "argv_has_prompt": False,
            "argv_has_plan": False,
        },
    }
    capability["receipt_digest"] = RUNTIME.digest_json(capability)
    capability_path = tmp_path / "qwendex_capability_receipt.json"
    capability_path.write_text(json.dumps(capability, sort_keys=True) + "\n", encoding="utf-8")
    acceptance = {
        "schema_version": "qwendex.manager_accept_offline.v1",
        "acceptance_profile": "offline",
        "result": "pass",
        "final_status": "STOP_MANAGER_ACCEPT_OFFLINE_ACCEPTED",
        "run_id": "promotion-fixture",
        "source_commit": manifest["source"]["commit"],
        "source_tree": manifest["source"]["tree"],
        "runtime_generation": generation_id,
        "runtime_contract_digest": manifest["contract_sha256"],
        "hook_generation": manifest["hook_generation"],
        "config_digest": sha256_file(generation_dir / "tree" / "config" / "qwendex" / "qwendex.json"),
        "schema_digest": manifest["schema_digest"],
        "patch_digest": manifest["codex"]["patch_sha256"],
        "binary_digest": manifest["codex"]["binary_sha256"],
        "privacy_status": "pass",
        "privacy_result": {"status": "pass"},
        "test_results": {
            "pytest_exit_code": 0,
            "tests_collected": 5,
            "tests_passed": 5,
            "tests_skipped": 0,
            "tests_failed": 0,
            "routing_failed": 0,
            "event_permutations_failed": 0,
            "state_migration_failed": 0,
            "soak_failed": 0,
            "performance_failed": 0,
        },
    }
    acceptance_path = tmp_path / "manager_accept_offline_summary.json"
    acceptance_path.write_text(json.dumps(acceptance, sort_keys=True) + "\n", encoding="utf-8")
    return capability_path, acceptance_path


def test_known_good_promotion_requires_generation_bound_evidence(tmp_path, monkeypatch):
    source = tmp_path / "candidate"
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    copy_candidate_source(source)
    codex, host = write_pinned_codex_fixture(source)
    runtime_root = source / ".qwendex-dev" / "runtime"
    first = build_candidate(source, runtime_root, codex, host)
    RUNTIME.activate_generation(runtime_root, first["generation_id"])
    (source / "README.md").write_text(
        (source / "README.md").read_text(encoding="utf-8") + "\nPromotion fixture.\n",
        encoding="utf-8",
    )
    generation = build_candidate(source, runtime_root, codex, host)
    generation_id = generation["generation_id"]
    RUNTIME.activate_generation(runtime_root, generation_id)
    capability_path, acceptance_path = promotion_evidence(generation, runtime_root, tmp_path)

    invalid_acceptance = json.loads(acceptance_path.read_text(encoding="utf-8"))
    invalid_acceptance["runtime_generation"] = "rtg-11111111111111111111"
    acceptance_path.write_text(json.dumps(invalid_acceptance, sort_keys=True) + "\n", encoding="utf-8")
    with pytest.raises(RUNTIME.RuntimeContractError, match="runtime_generation_mismatch"):
        RUNTIME.promote_generation(
            runtime_root,
            generation_id,
            capability_receipt_path=capability_path,
            acceptance_summary_path=acceptance_path,
        )
    assert RUNTIME.read_selection(runtime_root)["known_good"] != generation_id

    def promote():
        return RUNTIME.promote_generation(
            runtime_root,
            generation_id,
            capability_receipt_path=capability_path,
            acceptance_summary_path=acceptance_path,
        )

    _, acceptance_path = promotion_evidence(generation, runtime_root, tmp_path)
    valid = json.loads(acceptance_path.read_text(encoding="utf-8"))
    counts = valid["test_results"]
    original = RUNTIME.read_selection(runtime_root)
    for overrides in (
        {"test_results": {}},
        {"test_results": {**counts, "tests_failed": False}},
        {"test_results": {**counts, "tests_passed": 0}},
        {"test_results": {**counts, "routing_failed": "0"}},
        {"test_results": {key: value for key, value in counts.items() if key != "soak_failed"}},
        {"schema_version": "qwendex.manager_accept_live.v1"},
        {"final_status": "STOP_MANAGER_ACCEPT_LIVE_ACCEPTED"},
    ):
        acceptance_path.write_text(json.dumps({**valid, **overrides}), encoding="utf-8")
        with pytest.raises(RUNTIME.RuntimeContractError, match="acceptance_"):
            promote()
        assert RUNTIME.read_selection(runtime_root) == original

    acceptance_path.write_text(json.dumps(valid), encoding="utf-8")
    write = RUNTIME.atomic_write_json

    def fail_receipt(path, *args, **kwargs):
        if path.name == "qwendex_known_good_promotion.json":
            raise OSError("receipt write failed")
        write(path, *args, **kwargs)

    with monkeypatch.context() as patch:
        patch.setattr(RUNTIME, "atomic_write_json", fail_receipt)
        with pytest.raises(OSError, match="receipt write failed"):
            promote()
    assert RUNTIME.read_selection(runtime_root) == original
    promoted = promote()
    assert promoted["selection"]["current"] == generation_id
    assert promoted["selection"]["known_good"] == generation_id
    assert promoted["selection"]["previous"] == first["generation_id"]
    promotion_receipt = Path(promoted["promotion_receipt"])
    assert promotion_receipt.is_file()
    assert json.loads(promotion_receipt.read_text(encoding="utf-8"))["generation_id"] == generation_id


def test_runtime_generations_are_immutable_atomic_and_recoverable(tmp_path, monkeypatch):
    source = tmp_path / "candidate"
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    copy_candidate_source(source)
    codex, host = write_pinned_codex_fixture(source)
    runtime_root = source / ".qwendex-dev" / "runtime"

    first = build_candidate(source, runtime_root, codex, host)
    first_id = first["generation_id"]
    first_dir = runtime_root / "generations" / first_id
    first_qwendex_sha = sha256_file(first_dir / "tree" / "scripts" / "qwendex_cli.py")
    first_hook = (first_dir / "codex_home" / "hooks.json").read_text(encoding="utf-8")
    assert first["status"] == "validated"
    assert first["contract"]["state_schema_version"] == 3
    first_config_path = first_dir / "codex_home" / "config.toml"
    first_config_bytes = first_config_path.read_bytes()
    first_config = tomllib.loads(first_config_bytes.decode("utf-8"))
    assert first_config["tui"]["status_line"] == [
        "model-with-reasoning",
        "current-dir",
        "qwendex-manager",
    ]
    first_baseline_path = first_dir / "codex_home" / "qwendex-config-baseline.toml"
    first_baseline_bytes = first_baseline_path.read_bytes()
    assert (
        first["contract"]["codex_home_config_baseline_sha256"]
        == sha256_file(first_baseline_path)
    )
    assert first["artifact_digests"]["codex_home_config_baseline"] == sha256_file(
        first_baseline_path
    )
    assert first_id in first_hook
    assert RUNTIME.validate_generation(runtime_root, first_id)["valid"] is True

    first_baseline_path.chmod(0o644)
    first_baseline_path.write_text(
        'approval_policy = "never"\nsandbox_mode = "workspace-write"\n',
        encoding="utf-8",
    )
    invalid_config = RUNTIME.validate_generation(runtime_root, first_id)
    assert invalid_config["valid"] is False
    assert "runtime Codex config baseline is writable" in invalid_config["errors"]
    assert "runtime Codex config baseline digest mismatch" in invalid_config["errors"]
    assert (
        "runtime Codex config baseline is missing the Qwendex TUI status line"
        in invalid_config["errors"]
    )
    first_baseline_path.write_bytes(first_baseline_bytes)
    first_baseline_path.chmod(0o444)
    assert RUNTIME.validate_generation(runtime_root, first_id)["valid"] is True
    first_config_path.write_text(
        'approval_policy = "never"\nsandbox_mode = "workspace-write"\n',
        encoding="utf-8",
    )
    assert RUNTIME.validate_generation(runtime_root, first_id)["valid"] is True
    first_config_path.write_bytes(first_config_bytes)

    selected = RUNTIME.activate_generation(runtime_root, first_id)
    assert selected["current"] == first_id
    assert (runtime_root / "current").resolve() == first_dir.resolve()

    with (source / "README.md").open("a", encoding="utf-8") as handle:
        handle.write("\nRuntime generation two fixture.\n")
    second = build_candidate(source, runtime_root, codex, host)
    second_id = second["generation_id"]
    assert second_id != first_id
    assert sha256_file(first_dir / "tree" / "scripts" / "qwendex_cli.py") == first_qwendex_sha
    assert first_id in (first_dir / "codex_home" / "hooks.json").read_text(encoding="utf-8")

    for failure_point in ("before_selector_replace", "after_selector_replace"):
        monkeypatch.setenv("QWENDEX_RUNTIME_FAIL_ACTIVATION_AT", failure_point)
        with pytest.raises(RUNTIME.RuntimeContractError, match="fault injection"):
            RUNTIME.activate_generation(runtime_root, second_id)
        after_failure = RUNTIME.read_selection(runtime_root, allow_missing=False)
        assert after_failure["current"] == first_id
        assert (runtime_root / "current").resolve() == first_dir.resolve()
    monkeypatch.delenv("QWENDEX_RUNTIME_FAIL_ACTIVATION_AT")

    selected = RUNTIME.activate_generation(runtime_root, second_id)
    assert selected["current"] == second_id
    assert selected["known_good"] == first_id
    rolled_back = RUNTIME.rollback_generation(runtime_root)
    assert rolled_back["current"] == first_id
    history_length = len(rolled_back["history"])
    assert RUNTIME.rollback_generation(runtime_root)["history"] == rolled_back["history"]
    assert len(RUNTIME.read_selection(runtime_root)["history"]) == history_length

    with (source / "README.md").open("a", encoding="utf-8") as handle:
        handle.write("\nUnreferenced runtime generation fixture.\n")
    third = build_candidate(source, runtime_root, codex, host)
    third_id = third["generation_id"]
    pruned = RUNTIME.prune_generations(
        runtime_root,
        state_db=source / ".qwendex-dev" / "state" / "missing.sqlite",
    )
    assert pruned["removed"] == [third_id]
    assert first_id in pruned["retained"]
    assert second_id in pruned["retained"]
    assert not (runtime_root / "generations" / third_id).exists()


def test_runtime_generation_eval_uses_writable_results_root(tmp_path, monkeypatch):
    source = tmp_path / "candidate"
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    copy_candidate_source(source)
    codex, host = write_pinned_codex_fixture(source)
    runtime_root = source / ".qwendex-dev" / "runtime"
    generation = build_candidate(source, runtime_root, codex, host)
    generation_dir = runtime_root / "generations" / generation["generation_id"]
    tree = generation_dir / "tree"
    writable_root = tmp_path / "writable"
    results_root = writable_root / "results"

    environment = {
        key: value
        for key, value in os.environ.items()
        if key != "CODEX_AGENT_USE" and not key.startswith("QWENDEX_")
    }
    environment.update(generation["runtime_env"])
    environment.update(
        {
            "QWENDEX_STATE_DB": str(writable_root / "state.sqlite"),
            "QWENDEX_LEDGER_DB": str(writable_root / "ledger.sqlite"),
            "QWENDEX_RESULTS_ROOT": str(results_root),
        }
    )
    result = subprocess.run(
        [
            str(tree / "scripts" / "qwendex"),
            "eval",
            "--case",
            "exact_marker",
            "--json",
        ],
        cwd=tree,
        env=environment,
        text=True,
        capture_output=True,
        check=False,
        timeout=60,
    )

    assert result.returncode == 0, result.stderr or result.stdout
    payload = json.loads(result.stdout)
    assert payload["status"] == "pass"
    assert payload["data"]["metrics"]["total_cases"] == 1
    receipts = [Path(path) for path in payload["artifacts"]]
    assert len(receipts) == 1
    assert receipts[0].is_relative_to(results_root)
    assert receipts[0].is_file()
    assert not (tree / "results").exists()


def test_generation_codex_config_replaces_a_stale_status_line(tmp_path):
    dev_root = tmp_path / "dev"
    seed = dev_root / ".qwendex-dev" / "codex_home" / "config.toml"
    seed.parent.mkdir(parents=True)
    seed.write_text(
        'approval_policy = "never"\n'
        "\n[tui]\n"
        'status_line = ["model", "current-dir"]\n'
        "\n[tui.keymap.global]\n"
        'qwendex_toggle_manager = "alt-m"\n',
        encoding="utf-8",
    )

    text = RUNTIME.generation_codex_config_text(dev_root)
    config = tomllib.loads(text)

    assert config["tui"]["status_line"] == [
        "model-with-reasoning",
        "current-dir",
        "qwendex-manager",
    ]
    assert config["tui"]["keymap"]["global"]["qwendex_toggle_manager"] == "alt-m"


def test_generation_codex_config_replaces_a_multiline_status_line(tmp_path):
    dev_root = tmp_path / "dev"
    seed = dev_root / ".qwendex-dev" / "codex_home" / "config.toml"
    seed.parent.mkdir(parents=True)
    seed.write_text(
        'approval_policy = "never"\n'
        "\n[tui]\n"
        '"status_line" = [\n'
        '  "model",\n'
        '  "current-dir", # stale fixture\n'
        "]\n"
        'notifications = "native"\n',
        encoding="utf-8",
    )

    text = RUNTIME.generation_codex_config_text(dev_root)
    config = tomllib.loads(text)

    assert config["tui"]["status_line"] == [
        "model-with-reasoning",
        "current-dir",
        "qwendex-manager",
    ]
    assert config["tui"]["notifications"] == "native"


def test_generation_codex_config_adds_status_line_before_a_patched_binary_exists(tmp_path):
    dev_root = tmp_path / "dev"
    seed = dev_root / ".qwendex-dev" / "codex_home" / "config.toml"
    seed.parent.mkdir(parents=True)
    seed.write_text(
        'approval_policy = "never"\n'
        'sandbox_mode = "workspace-write"\n',
        encoding="utf-8",
    )

    assert not (dev_root / ".qwendex-dev" / "codex-build").exists()
    config = tomllib.loads(RUNTIME.generation_codex_config_text(dev_root))

    assert config["tui"]["status_line"] == [
        "model-with-reasoning",
        "current-dir",
        "qwendex-manager",
    ]


def test_runtime_generation_excludes_operator_qdex_permission_config(tmp_path, monkeypatch):
    source = tmp_path / "candidate"
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    copy_candidate_source(source)
    codex, host = write_pinned_codex_fixture(source)
    runtime_root = source / ".qwendex-dev" / "runtime"
    operator_config = home / ".config" / "qwendex" / "qdex.json"
    operator_config.parent.mkdir(parents=True)
    operator_config.write_text('{"permission_mode": "yolo"}\n', encoding="utf-8")

    first = build_candidate(source, runtime_root, codex, host)
    entries = {item["path"] for item in first["tree_manifest"]}
    assert ".config/qwendex/qdex.json" not in entries
    assert not any(path.endswith("/qdex.json") for path in entries)
    assert str(operator_config) not in json.dumps(first, sort_keys=True)

    operator_config.write_text('{"permission_mode": "workspace-write"}\n', encoding="utf-8")
    second = build_candidate(source, runtime_root, codex, host)
    assert second["generation_id"] == first["generation_id"]
    assert second["config_digest"] == first["config_digest"]


def test_qdex_top_level_discards_an_inherited_stale_runtime_pin(tmp_path, monkeypatch):
    source = tmp_path / "candidate"
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    copy_candidate_source(source)
    qdex = source / "scripts" / "qdex"
    marker = "pinned_runtime_generation_id=\"${QWENDEX_RUNTIME_GENERATION_ID:-}\"\n"
    test_exit = (
        'if [[ "${QDEX_SELECTOR_TEST:-0}" == "1" ]]; then\n'
        '  printf \'%s\\n\' "${QWENDEX_RUNTIME_GENERATION_ID:-}"\n'
        "  exit 0\n"
        "fi\n\n"
    )
    qdex.write_text(
        qdex.read_text(encoding="utf-8").replace(marker, test_exit + marker, 1),
        encoding="utf-8",
    )
    codex, host = write_pinned_codex_fixture(source)
    runtime_root = source / ".qwendex-dev" / "runtime"
    generation = build_candidate(source, runtime_root, codex, host)
    RUNTIME.activate_generation(runtime_root, generation["generation_id"])

    stale_tree = tmp_path / "stale-runtime" / "tree"
    environment = {
        **os.environ,
        "QWENDEX_DEV_ROOT": str(source),
        "QWENDEX_RUNTIME_PINNED": "1",
        "QWENDEX_RUNTIME_TREE": str(stale_tree),
        "QWENDEX_RUNTIME_GENERATION_ID": "rtg-stale",
        "QWENDEX_CODEX_HOME": str(tmp_path / "stale-home"),
        "QWENDEX_CODEX_RUNTIME": str(tmp_path / "stale-codex"),
        "QDEX_SELECTOR_TEST": "1",
    }
    result = subprocess.run(
        [str(ROOT / "scripts" / "qdex")],
        cwd=source,
        env=environment,
        text=True,
        capture_output=True,
        check=False,
        timeout=30,
    )

    assert result.returncode == 0, result.stderr or result.stdout
    assert result.stdout.strip() == generation["generation_id"]

    generation_dir = runtime_root / "generations" / generation["generation_id"]
    live_config = generation_dir / "codex_home" / "config.toml"
    live_config.write_text(
        'approval_policy = "never"\nsandbox_mode = "workspace-write"\n',
        encoding="utf-8",
    )
    after_normal_live_edit = subprocess.run(
        [str(ROOT / "scripts" / "qdex")],
        cwd=source,
        env=environment,
        text=True,
        capture_output=True,
        check=False,
        timeout=30,
    )
    assert after_normal_live_edit.returncode == 0, (
        after_normal_live_edit.stderr or after_normal_live_edit.stdout
    )
    assert after_normal_live_edit.stdout.strip() == generation["generation_id"]

    baseline = generation_dir / "codex_home" / "qwendex-config-baseline.toml"
    baseline.chmod(0o644)
    baseline.write_text(
        'approval_policy = "never"\n',
        encoding="utf-8",
    )
    baseline.chmod(0o444)
    rejected = subprocess.run(
        [str(ROOT / "scripts" / "qdex")],
        cwd=source,
        env=environment,
        text=True,
        capture_output=True,
        check=False,
        timeout=30,
    )

    assert rejected.returncode == 127
    assert "Codex config baseline digest drifted" in rejected.stderr


def test_qdex_top_level_rejects_tampered_non_wrapper_tree_file(tmp_path, monkeypatch):
    source = tmp_path / "candidate"
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    copy_candidate_source(source)
    codex, host = write_pinned_codex_fixture(source)
    runtime_root = source / ".qwendex-dev" / "runtime"
    generation = build_candidate(source, runtime_root, codex, host)
    RUNTIME.activate_generation(runtime_root, generation["generation_id"])

    generation_dir = runtime_root / "generations" / generation["generation_id"]
    helper = generation_dir / "tree" / "scripts" / "qwendex_cli.py"
    assert helper.is_file()
    helper.chmod(0o644)
    helper.write_text(helper.read_text(encoding="utf-8") + "\n# tampered\n", encoding="utf-8")
    result = subprocess.run(
        [str(ROOT / "scripts" / "qdex")],
        cwd=source,
        env={**os.environ, "QWENDEX_DEV_ROOT": str(source)},
        text=True,
        capture_output=True,
        check=False,
        timeout=30,
    )

    assert result.returncode == 127
    assert "selected generation source size drifted: scripts/qwendex_cli.py" in result.stderr


def test_runtime_seals_only_its_own_hook_cache(tmp_path, monkeypatch):
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    source = tmp_path / "candidate"
    copy_candidate_source(source)
    codex, host = write_pinned_codex_fixture(source)
    runtime_root = source / ".qwendex-dev" / "runtime"
    # The source tree may already contain caches produced by another Python.
    other = source / "scripts" / "__pycache__" / "other.pyc"
    other.parent.mkdir()
    other.write_bytes(b"unused")
    run("git", "add", "-f", "scripts/__pycache__/other.pyc", cwd=source)
    first = build_candidate(source, runtime_root, codex, host)
    tree = Path(first["runtime_env"]["QWENDEX_RUNTIME_TREE"])
    entries = [r for r in first["tree_manifest"] if r["path"].endswith(".pyc")]
    assert len(entries) == 1
    cache = tree / "scripts/__pycache__/qwendex_cli.hook.pyc"
    assert entries[0]["path"] == str(cache.relative_to(tree))
    assert entries[0]["sha256"] == sha256_file(cache)
    assert list(tree.rglob("*.pyc")) == [cache]
    assert cache.read_bytes()[:8] == importlib.util.MAGIC_NUMBER + b"\x03\x00\x00\x00"
    assert bytes(str(tmp_path), "utf-8") not in cache.read_bytes()
    assert not cache.stat().st_mode & 0o222
    assert build_candidate(source, runtime_root, codex, host)["generation_id"] == first["generation_id"]
    RUNTIME.activate_generation(runtime_root, first["generation_id"])
    cache.chmod(0o644)
    cache.write_bytes(cache.read_bytes() + b"changed")
    assert not RUNTIME.validate_generation(runtime_root, first["generation_id"], execute_smoke=False)["valid"]
    result = subprocess.run(
        [str(ROOT / "scripts" / "qdex")], cwd=source, env={**os.environ, "QWENDEX_DEV_ROOT": str(source)},
        text=True, capture_output=True, check=False, timeout=30,
    )
    assert result.returncode == 127
    assert "selected generation source size drifted: scripts/__pycache__/qwendex_cli.hook.pyc" in result.stderr


def test_runtime_hook_cache_matches_cli_and_recovery_builds(tmp_path, monkeypatch):
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    source = tmp_path / "candidate"
    copy_candidate_source(source)
    codex, host = write_pinned_codex_fixture(source)
    runtime_root = source / ".qwendex-dev" / "runtime"
    command = [
        "build", "--source-root", str(source), "--runtime-root", str(runtime_root),
        "--codex-bin", str(codex), "--code-mode-host", str(host), "--json",
    ]
    env = {
        "HOME": str(home), "QWENDEX_DEV_ROOT": str(source), "QWENDEX_ROOT": str(source),
        "PATH": str(Path(sys.executable).parent) + os.pathsep + os.environ["PATH"],
        "PYTHONDONTWRITEBYTECODE": "1",
    }

    def build(prefix):
        result = subprocess.run(
            [*prefix, *command], cwd=home, env=env, text=True, capture_output=True, timeout=30,
        )
        assert result.returncode == 0, result.stderr or result.stdout
        return json.loads(result.stdout)["data"]["runtime_generation"]

    cli = build([str(source / "scripts/qwendex"), "runtime"])
    recovery = build([sys.executable, str(source / "scripts/qwendex_runtime.py")])
    assert cli["generation_id"] == recovery["generation_id"]
    assert cli["tree_manifest"] == recovery["tree_manifest"]


def test_generation_hook_cache_uses_exact_source_and_matches_direct_hook(tmp_path, monkeypatch):
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    source = tmp_path / "candidate"
    copy_candidate_source(source)
    codex, host = write_pinned_codex_fixture(source)
    generation = build_candidate(source, source / ".qwendex-dev/runtime", codex, host)
    tree = Path(generation["runtime_env"]["QWENDEX_RUNTIME_TREE"])
    scripts = tree / "scripts"
    cache = scripts / "__pycache__/qwendex_cli.hook.pyc"
    env = {
        **generation["runtime_env"], "HOME": str(home),
        "PATH": str(Path(sys.executable).parent) + os.pathsep + os.environ["PATH"],
        "QWENDEX_MANAGER_MODE": "manager", "QWENDEX_AGENT_USE": "Manager",
        "PYTHONDONTWRITEBYTECODE": "1", "PYTHONVERBOSE": "1",
    }
    (home / "qwendex_cli.py").write_text("raise AssertionError('wrong CLI')\n", encoding="utf-8")

    def invoke(command, name, extra):
        event = {"session_id": "sample", "turn_id": "a", "cwd": str(home), "tool_name": "exec_command", **extra}
        return subprocess.run(
            [*command, "agent", "hook", name, "--codex-hook-output"],
            cwd=home, env=env, text=True, input=json.dumps(event), capture_output=True, check=True, timeout=15,
        )

    for name, event in (
        ("PreToolUse", {"tool_input": {"cmd": "pwd"}}),
        ("PostToolUse", {"tool_use_id": "call-1"}),
        ("PreToolUse", {"agent_id": "incomplete"}),
    ):
        baseline = invoke([sys.executable, str(scripts / "qwendex_cli.py")], name, event)
        result = invoke([str(scripts / "qwendex")], name, event)
        assert result.stdout == baseline.stdout
        assert any("code object from" in v and "qwendex_cli." in v and ".pyc" in v for v in result.stderr.splitlines())
        assert bool(json.loads(result.stdout)) == bool(event.get("agent_id"))
    original = cache.read_bytes()
    cache.chmod(0o644)
    for damaged in (b"not bytecode", original[:16], original[:16] + b"?"):
        cache.write_bytes(damaged)
        assert invoke([str(scripts / "qwendex")], name, event).stdout == baseline.stdout
        assert cache.read_bytes() == damaged
    # Exercise source-hash invalidation in the loader independently of the
    # normal launch boundary, which would already reject a changed tree.
    cache.write_bytes(original)
    cli = scripts / "qwendex_cli.py"
    cli.chmod(0o644)
    cli.write_text("def main():\n    print('fresh source')\n    return 0\n", encoding="utf-8")
    assert invoke([str(scripts / "qwendex")], name, event).stdout == "fresh source\n"
    assert cache.read_bytes() == original


def test_activation_preserves_an_older_valid_rollback_when_current_is_invalid(
    tmp_path,
    monkeypatch,
):
    source = tmp_path / "candidate"
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    copy_candidate_source(source)
    codex, host = write_pinned_codex_fixture(source)
    runtime_root = source / ".qwendex-dev" / "runtime"

    first = build_candidate(source, runtime_root, codex, host)
    RUNTIME.activate_generation(runtime_root, first["generation_id"])
    with (source / "README.md").open("a", encoding="utf-8") as handle:
        handle.write("\nSecond rollback fixture.\n")
    second = build_candidate(source, runtime_root, codex, host)
    RUNTIME.activate_generation(runtime_root, second["generation_id"])
    second_baseline = (
        runtime_root
        / "generations"
        / second["generation_id"]
        / "codex_home"
        / "qwendex-config-baseline.toml"
    )
    second_baseline.chmod(0o644)
    second_baseline.write_text(
        'approval_policy = "never"\nsandbox_mode = "workspace-write"\n',
        encoding="utf-8",
    )
    assert RUNTIME.validate_generation(runtime_root, second["generation_id"])["valid"] is False

    with (source / "README.md").open("a", encoding="utf-8") as handle:
        handle.write("\nThird rollback fixture.\n")
    third = build_candidate(source, runtime_root, codex, host)
    selected = RUNTIME.activate_generation(runtime_root, third["generation_id"])

    assert selected["current"] == third["generation_id"]
    assert selected["previous"] == second["generation_id"]
    assert selected["known_good"] == first["generation_id"]
    assert RUNTIME.rollback_generation(runtime_root)["current"] == first["generation_id"]


def test_safe_prune_reads_live_decision_and_child_generation_refs(tmp_path):
    state_db = tmp_path / "state.sqlite"
    with sqlite3.connect(state_db) as conn:
        conn.executescript(
            """
            CREATE TABLE qwendex_manager_decisions (
              runtime_generation TEXT NOT NULL,
              final_status TEXT NOT NULL
            );
            CREATE TABLE qwendex_agent_sessions (
              runtime_generation TEXT NOT NULL,
              status TEXT NOT NULL
            );
            INSERT INTO qwendex_manager_decisions VALUES ('rtg-11111111111111111111', 'preflight_ready');
            INSERT INTO qwendex_manager_decisions VALUES ('rtg-22222222222222222222', 'closed');
            INSERT INTO qwendex_agent_sessions VALUES ('rtg-33333333333333333333', 'active');
            INSERT INTO qwendex_agent_sessions VALUES ('rtg-44444444444444444444', 'completed');
            """
        )
    refs, errors = RUNTIME.manager_active_generation_refs(state_db)
    assert errors == []
    assert refs == {"rtg-11111111111111111111", "rtg-33333333333333333333"}


def test_runtime_lock_wait_is_bounded(tmp_path):
    runtime_root = tmp_path / "runtime"
    with RUNTIME.RuntimeLock(runtime_root):
        with pytest.raises(RUNTIME.RuntimeContractError, match="remained busy"):
            with RUNTIME.RuntimeLock(runtime_root, timeout_seconds=0.05):
                raise AssertionError("nested lock unexpectedly acquired")


def test_runtime_shares_auth_but_copies_version_cache_and_installation_identity(
    tmp_path, monkeypatch
):
    home = tmp_path / "home"
    normal_home = home / ".codex"
    normal_home.mkdir(parents=True)
    authentication = normal_home / "auth.json"
    version = normal_home / "version.json"
    installation = normal_home / "installation_id"
    authentication.write_text('{"auth":"fixture"}\n', encoding="utf-8")
    version.write_text('{"latest":"0.147.0"}\n', encoding="utf-8")
    installation.write_text("installation-fixture\n", encoding="utf-8")
    monkeypatch.setenv("HOME", str(home))

    codex_home = tmp_path / "generation" / "codex_home"
    codex_home.mkdir(parents=True)
    RUNTIME.link_identity_files(codex_home)

    assert (codex_home / "auth.json").is_symlink()
    assert (codex_home / "auth.json").resolve() == authentication.resolve()
    assert not (codex_home / "version.json").is_symlink()
    assert (codex_home / "version.json").read_bytes() == version.read_bytes()
    assert not (codex_home / "installation_id").is_symlink()
    assert (codex_home / "installation_id").read_bytes() == installation.read_bytes()
    (codex_home / "version.json").write_text('{"latest":"fixture-new"}\n', encoding="utf-8")
    assert version.read_text(encoding="utf-8") == '{"latest":"0.147.0"}\n'


def test_corrupt_selector_fails_closed(tmp_path):
    runtime_root = tmp_path / "runtime"
    runtime_root.mkdir()
    (runtime_root / "current.json").write_text('{"schema_version":"wrong"}\n', encoding="utf-8")
    with pytest.raises(RUNTIME.RuntimeContractError, match="unsupported runtime selection schema"):
        RUNTIME.read_selection(runtime_root, allow_missing=False)
