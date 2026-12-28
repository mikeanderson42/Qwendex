"""Service ownership and console behavior; no host services or inference."""
from dataclasses import replace
import importlib.util
import json
from pathlib import Path
import subprocess
import sys

import pytest

ROOT = Path(__file__).resolve().parents[2]


def load_stack():
    spec = importlib.util.spec_from_file_location('llmstack_native_test', ROOT / 'scripts/local_llm_stack.py')
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def native_cfg(s, tmp_path, manager='systemd-user'):
    cfg = s.load_config(ROOT / 'config/local_llm_stack/stack_manager.sample.json')
    service = replace(cfg.services[0], manager=manager, manager_target='example-model.service' if manager == 'systemd-user' else 'example-model', command='')
    return replace(cfg, services=[service], user_state_file=tmp_path / 'state.json', backend_profiles=[s.BackendProfile('native', 'Example native model', 'ninfer', 'example-model', context_tokens=262144, vision=True)], active_backend_profile='native', default_backend_profile='native')


@pytest.mark.parametrize('manager', ['systemd-user', 'docker'])
def test_native_start_stop_controls_owner_and_proves_endpoint_closure(monkeypatch, tmp_path, manager):
    s = load_stack()
    cfg = native_cfg(s, tmp_path, manager)
    active = False
    calls = []

    def run(args, **kwargs):
        nonlocal active
        calls.append(args)
        if 'show' in args:
            out = 'LoadState=loaded\nActiveState=' + ('active' if active else 'inactive') + '\nSubState=running\n'
        elif 'inspect' in args:
            out = json.dumps({'Running': active, 'Status': 'running' if active else 'exited'})
        elif 'start' in args:
            active = True
            out = ''
        elif 'stop' in args:
            active = False
            out = ''
        else:
            raise AssertionError(args)
        return subprocess.CompletedProcess(args, 0, out, '')

    monkeypatch.setattr(s, 'run', run)
    monkeypatch.setattr(s, 'tmux_session_state', lambda cfg: s.TmuxSessionState('unused', False, {}))
    monkeypatch.setattr(s, 'http_health', lambda url, port: s.HealthCheckResult('healthy' if active else 'stopped', active, active, url, models=['example-model'] if active else []))
    monkeypatch.setattr(s, 'wait_for_port_closed', lambda port, **kw: not active)
    monkeypatch.setattr(s, 'ensure_session', lambda cfg: pytest.fail('native service must not create tmux'))
    assert s.start_services(cfg, 'all')[0].ok
    assert active
    assert s.service_runtime_state(cfg.services[0], s.TmuxSessionState('unused', False, {})).runtime_state == 'healthy'
    assert s.start_services(cfg, 'all')[0].ok
    assert sum('start' in args for args in calls) == 1
    assert s.stop_services(cfg, 'all')[0].ok
    assert not active


def test_failed_stop_prevents_restart(monkeypatch, tmp_path):
    s = load_stack()
    cfg = native_cfg(s, tmp_path)
    monkeypatch.setattr(s, 'stop_services', lambda cfg, target: [s.ActionResult(False, 'failed stop')])
    monkeypatch.setattr(s, 'start_services', lambda *a, **kw: pytest.fail('must not start after failed stop'))
    assert not s.restart_services(cfg, 'all')[0].ok


def test_stop_does_not_claim_success_if_manager_still_active(monkeypatch, tmp_path):
    s = load_stack()
    cfg = native_cfg(s, tmp_path)
    monkeypatch.setattr(s, 'native_service_state', lambda service: {'state': 'active'})
    monkeypatch.setattr(s, 'run', lambda args, **kw: subprocess.CompletedProcess(args, 0, '', ''))
    monkeypatch.setattr(s, 'wait_for_port_closed', lambda *a, **kw: False)
    assert not s.native_service_action(cfg.services[0], 'stop').ok


def test_start_all_skips_optional_services_but_starts_explicit_dependency_chain(monkeypatch, tmp_path):
    s = load_stack()
    cfg = native_cfg(s, tmp_path)
    model = cfg.services[0]
    proxy = replace(model, name='proxy', autostart=False, depends_on=['textgen'])
    bridge = replace(model, name='bridge', autostart=False, depends_on=['proxy'])
    cfg = replace(cfg, services=[model, proxy, bridge])
    calls = []
    monkeypatch.setattr(s, 'start_one', lambda cfg, name, **kw: calls.append(name) or s.ActionResult(True, name))
    s.start_services(cfg, 'all')
    assert calls == ['textgen']
    calls.clear()
    s.start_services(cfg, 'bridge')
    assert calls == ['textgen', 'proxy', 'bridge']


def test_reload_stops_old_profile_before_persisting_and_starting_new(monkeypatch, tmp_path):
    s = load_stack()
    cfg = native_cfg(s, tmp_path)
    new = replace(cfg.backend_profiles[0], name='next', service_overrides={'textgen': {'manager_target': 'next-model.service'}})
    cfg = replace(cfg, backend_profiles=[*cfg.backend_profiles, new])
    order = []
    monkeypatch.setattr(s, 'stop_services', lambda old, target: order.append(('stop', old.services[0].manager_target)) or [s.ActionResult(True, 'stopped')])
    monkeypatch.setattr(s, 'set_backend_profile', lambda old, name: order.append(('select', name)) or s.ActionResult(True, 'selected'))
    monkeypatch.setattr(s, 'load_config', lambda path: s.apply_backend_profile(replace(cfg, active_backend_profile='next')))
    monkeypatch.setattr(s, 'start_services', lambda new, target, **kw: order.append(('start', new.services[0].manager_target)) or [s.ActionResult(True, 'started')])
    assert all(r.ok for r in s.reload_backend_profile(cfg, 'next'))
    assert order == [('stop', 'example-model.service'), ('select', 'next'), ('start', 'next-model.service')]


def test_native_tuning_rejected_before_stop_or_selector_mutation(monkeypatch, tmp_path):
    s = load_stack()
    cfg = native_cfg(s, tmp_path)
    monkeypatch.setattr(s, 'stop_services', lambda *a: pytest.fail('must not stop for unsupported override'))
    with pytest.raises(s.StackError, match='native service profile'):
        s.reload_backend_profile_custom(cfg, 'native', s.CustomTextgenOverride({'LLAMACPP_PARALLEL': '4'}))


def test_invalid_manager_target_rejected_before_subprocess(monkeypatch, tmp_path):
    s = load_stack()
    cfg = native_cfg(s, tmp_path)
    monkeypatch.setattr(s, 'run', lambda *a, **kw: pytest.fail('unsafe target reached subprocess'))
    for target in ('--all', 'other.service;id', '../../other.service'):
        with pytest.raises(s.StackError):
            s.native_service_state(replace(cfg.services[0], manager_target=target))


def test_dashboard_fits_phone_width_and_never_invents_a_loaded_model(monkeypatch, tmp_path):
    s = load_stack()
    cfg = native_cfg(s, tmp_path)
    health = s.HealthCheckResult('stopped', False, False, 'http://example')
    state = s.ServiceRuntimeState(cfg.services[0], health, s.TmuxWindowState('unused', False, False, False), 'stopped')
    for width in (40, 60, 80):
        rendered = s.render_dashboard(cfg, [state], {}, width=width)
        assert all(len(line) <= width for line in rendered.splitlines())
        assert '\x1b' not in rendered
        assert 'Loaded    none' in rendered
        assert 'Default' in rendered and 'systemd' in rendered
    assert not s.service_model_summary(cfg, state)['models_are_loaded']


def test_gpu_summary_prefers_model_capable_card_over_first_display_gpu(monkeypatch):
    s = load_stack()
    output = 'Display GPU, 6144, 900, 5244, 10\nCompute GPU, 24576, 22970, 1606, 0\n'
    monkeypatch.setattr(s, 'run', lambda args, **kw: subprocess.CompletedProcess(args, 0, output, ''))
    assert s.current_gpu_summary()['name'] == 'Compute GPU'


def test_noninteractive_ui_renders_once_without_input(monkeypatch, tmp_path, capsys):
    s = load_stack()
    cfg = native_cfg(s, tmp_path)
    monkeypatch.setattr(s.sys.stdin, 'isatty', lambda: False)
    monkeypatch.setattr(s, 'dashboard_text', lambda cfg: 'one snapshot')
    monkeypatch.setattr('builtins.input', lambda *a: pytest.fail('non-TTY must not ask for input'))
    s.ui(cfg)
    assert capsys.readouterr().out == 'one snapshot\n'


def test_eof_exits_console_without_traceback(monkeypatch, tmp_path):
    s = load_stack()
    cfg = native_cfg(s, tmp_path)
    monkeypatch.setattr(s, 'load_config', lambda path: cfg)
    monkeypatch.setattr(s, 'ui', lambda cfg: (_ for _ in ()).throw(EOFError()))
    assert s.main(['ui']) == 0


@pytest.mark.parametrize(('error', 'expected'), [(KeyboardInterrupt, 130), (EOFError, 1)])
def test_interrupted_service_action_is_not_success(monkeypatch, tmp_path, capsys, error, expected):
    s = load_stack()
    cfg = native_cfg(s, tmp_path)
    monkeypatch.setattr(s, 'load_config', lambda path: cfg)

    def interrupted(*args, **kwargs):
        raise error

    monkeypatch.setattr(s, 'start_services', interrupted)
    assert s.main(['start', 'textgen']) == expected
    captured = capsys.readouterr()
    assert 'interrupted' in captured.err and 'Console closed' not in captured.out


def test_selector_changes_cannot_orphan_a_running_native_host(monkeypatch, tmp_path):
    s = load_stack()
    cfg = native_cfg(s, tmp_path)
    cfg = replace(cfg, backend_profiles=[*cfg.backend_profiles, replace(cfg.backend_profiles[0], name='next')])
    state = s.ServiceRuntimeState(cfg.services[0], s.HealthCheckResult('healthy', True, True, 'http://example', models=['native']), s.TmuxWindowState('unused', False, False, False), 'healthy', manager_state={'state': 'active'})
    monkeypatch.setattr(s, 'collect_runtime', lambda cfg: (None, [state]))
    assert not s.set_backend_profile(cfg, 'next').ok
    assert not s.set_default_backend_profile(cfg, 'next', also_active=True).ok
    assert not cfg.user_state_file.exists()
    assert s.set_default_backend_profile(cfg, 'next').ok
    saved = json.loads(cfg.user_state_file.read_text())
    assert saved['default_backend_profile'] == 'next'
    assert saved['active_backend_profile'] == 'native'


def test_provider_launch_starts_explicit_optional_requirement(monkeypatch, tmp_path):
    s = load_stack()
    cfg = native_cfg(s, tmp_path)
    provider = s.ProviderProfile('example', 'Example client', 'local', launch_command='example-client', requires_services=['bridge'], auto_start_services=True)
    cfg = replace(cfg, provider_profiles=[provider])
    missing = iter([['bridge'], []])
    targets = []
    monkeypatch.setattr(s, 'services_missing_for_provider', lambda *a: next(missing))
    monkeypatch.setattr(s, 'start_services', lambda cfg, target, **kw: targets.append(target) or [s.ActionResult(True, 'started')])
    monkeypatch.setattr(s, 'ensure_named_session', lambda *a, **kw: s.ActionResult(True, 'ready'))
    assert s.launch_provider(cfg, 'example', tmp_path).ok
    assert targets == ['bridge']


def test_api_only_profile_does_not_start_a_disconnected_webui(monkeypatch, tmp_path):
    s = load_stack()
    cfg = native_cfg(s, tmp_path)
    cfg = replace(cfg, chat_interfaces={'open-webui': {'available': False, 'notes': 'API-only fallback'}})
    monkeypatch.setattr(s, 'start_services', lambda *a, **kw: pytest.fail('must not start a disconnected frontend'))
    result = s.launch_open_webui(cfg)
    assert not result.ok and result.message == 'API-only fallback'


def test_native_attach_follows_owner_logs_without_tmux(monkeypatch, tmp_path):
    s = load_stack()
    cfg = native_cfg(s, tmp_path)
    monkeypatch.setattr(s, 'native_service_state', lambda service: {'state': 'active'})
    calls = []
    monkeypatch.setattr(s, 'run', lambda args, **kw: calls.append(args))
    monkeypatch.setattr(s, 'ensure_session', lambda cfg: pytest.fail('must not create a tmux window'))
    s.attach_service(cfg, 'textgen')
    assert calls[0][:4] == ['journalctl', '--user', '-u', 'example-model.service']
    assert '-f' in calls[0]


def test_native_webui_launch_uses_selected_backend_and_separate_browser_url(monkeypatch, tmp_path):
    s = load_stack()
    cfg = native_cfg(s, tmp_path)
    cfg = replace(cfg, services=[*cfg.services, replace(cfg.services[0], name='open-webui')], chat_interfaces={'open-webui': {'backend_profile': 'native', 'backend_url': 'http://127.0.0.1:8092/v1', 'url': 'http://127.0.0.1:7070', 'browser_url': 'http://127.0.0.1:7070/?models=example-model'}})
    targets = []
    opened = []
    monkeypatch.setattr(s, 'textgen_loaded_model_state', lambda cfg: (True, 'example-model'))
    monkeypatch.setattr(s, 'run', lambda args, **kw: subprocess.CompletedProcess(args, 1, '', ''))
    monkeypatch.setattr(s, 'start_services', lambda cfg, target, **kw: targets.append(target) or [s.ActionResult(True, 'started')])
    monkeypatch.setattr(s, 'open_url_detached', lambda url: opened.append(url) or 'opened')
    assert s.launch_open_webui(cfg).ok
    assert targets == ['open-webui']
    assert opened == ['http://127.0.0.1:7070/?models=example-model']


def test_profile_specific_frontend_can_be_disabled_without_altering_base_config(tmp_path):
    s = load_stack()
    cfg = native_cfg(s, tmp_path)
    fallback = replace(cfg.backend_profiles[0], name='fallback', chat_interfaces={'open-webui': {'available': False}}, service_overrides={'open-webui': {'autostart': False}})
    cfg = replace(cfg, services=[*cfg.services, replace(cfg.services[0], name='open-webui')], chat_interfaces={'open-webui': {'url': 'http://example'}}, backend_profiles=[*cfg.backend_profiles, fallback], active_backend_profile='fallback')
    effective = s.apply_backend_profile(cfg)
    assert not effective.chat_interfaces['open-webui']['available']
    assert not s.service_by_name(effective, 'open-webui').autostart
    assert 'available' not in cfg.chat_interfaces['open-webui']


def test_normal_dashboard_and_actions_fit_80_by_24(tmp_path):
    s = load_stack()
    cfg = native_cfg(s, tmp_path)
    services = [cfg.services[0], replace(cfg.services[0], name='search'), replace(cfg.services[0], name='open-webui'), replace(cfg.services[0], name='proxy', autostart=False)]
    states = [s.ServiceRuntimeState(service, s.HealthCheckResult('healthy', True, True, 'http://example', models=['example-model']), s.TmuxWindowState('unused', False, False, False), 'healthy' if service.autostart else 'stopped') for service in services]
    rendered = s.render_dashboard(cfg, states, {}, width=80)
    assert len(rendered.splitlines()) + 7 <= 24
    assert 'proxy' not in rendered
