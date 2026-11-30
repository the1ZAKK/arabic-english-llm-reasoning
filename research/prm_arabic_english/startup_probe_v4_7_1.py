"""Separate model-free startup diagnosis. Never renew or execute the fit claim."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import uuid

import gpu_fit_v4_7 as frozen
import startup_policy_v4_7_1 as policy

OLD_RELEASE = 'f6640391d1f69c7abbac0d7020fa47f854eff48cb16456ca684e8fe40351ddac'
EXPECTED_FAILED_PLAN = 'd585f2866eb5874270c6b0146ec4ab468073c1f0f739be5ec03b59890fac31ff'
LIMITS = {'model_operations': 0, 'model_file_reads': 0, 'tokenizer_loads': 0,
    'model_loads': 0, 'forward_passes': 0, 'generation_requests': 0,
    'scoring_cells': 0, 'training_steps': 0, 'maximum_import_probes': 1,
    'timeout_seconds': 120, 'automatic_retries': 0, 'downloads': 0,
    'allowed_library_subprocesses': 0, 'allowed_network_operations': 0}
SAFE_ERROR_TYPES = frozenset(('RuntimeError', 'ValueError', 'PermissionError', 'ImportError',
    'ModuleNotFoundError', 'AttributeError', 'KeyError', 'OSError', 'FileNotFoundError',
    'OutOfMemoryError', 'TypeError', 'KeyboardInterrupt'))
SAFE_ERROR_CODES = frozenset(('actual_interpreter_mismatch', 'actual_package_versions_mismatch',
    'native_cuda_library_mismatch', 'actual_gpu_profile_mismatch', 'ram_metadata_unavailable',
    'insufficient_available_ram', 'insufficient_free_gpu_memory', 'startup_network_access_denied',
    'startup_model_file_access_denied', 'startup_process_creation_denied_no_launch',
    'startup_denial_evidence_limit_reached'))


def resource(name):
    try:
        return __loader__.get_data(str(Path(__file__).with_name(name)))
    except (AttributeError, OSError):
        if name == 'startup_release.json':
            return (Path(__file__).parents[1] / 'gpu_fit_startup_v4_7_1' / name).read_bytes()
        if name == 'fit_release.json':
            return frozen.resource(name)
        return frozen.resource(name)


def capsule():
    old_release, old_data, _ = frozen.capsule()
    frozen.check(frozen.digest(old_release) == OLD_RELEASE, 'approved_v47_release_changed')
    current = json.loads(resource('startup_release.json'))
    frozen.check(current['schema'] == 'arabicprm-model-free-startup-release-v4.7.1', 'startup_release_schema')
    data = dict(old_data)
    data['fit_release.json'] = resource('fit_release.json')
    for name, expected in current['files'].items():
        raw = data.get(name)
        if raw is None:
            raw = resource(name)
        frozen.check(hashlib.sha256(raw).hexdigest() == expected, 'startup_source_identity_changed')
        data[name] = raw
    return current, data, old_release


def old_context(root):
    """Read hashes/JSON only. No checkpoint file, library or model is opened."""
    fit = frozen.setup.outside_git(root / 'gpu-fit-initial')
    claim = frozen.load(fit / 'execution_claim.json')
    frozen.check(claim['schema'] == 'arabicprm-one-shot-fit-claim-v4.7' and
        claim['plan_sha256'] == EXPECTED_FAILED_PLAN and
        type(claim['report_id']) is str and len(claim['report_id']) == 32 and
        all(c in '0123456789abcdef' for c in claim['report_id']), 'unexpected_old_fit_claim')
    report = frozen.setup.no_links(fit / 'reports' / claim['report_id'])
    plan = frozen.load(report / 'plan_private.json')
    release, _, _ = frozen.capsule()
    frozen.validate_plan(plan, release)
    frozen.check(frozen.digest(plan) == EXPECTED_FAILED_PLAN and plan['release_sha256'] == OLD_RELEASE,
                 'old_fit_plan_changed')
    approved = frozen.load(report / 'approval_private.json')
    frozen.validate_approval(approved, plan)
    frozen.check(claim['approval_sha256'] == frozen.digest(approved), 'old_fit_approval_changed')
    status = frozen.load(report / 'share_status.json')
    frozen.check(status['status'] == 'fit_failed_or_interrupted_preserve_claim' and
        status['reservations_consumed'] == status['operations_dispatched'] == 0 and
        status['ledger_integrity'] is True and status['plan_sha256'] == EXPECTED_FAILED_PLAN and
        status['release_sha256'] == OLD_RELEASE and not frozen.Ledger(report / 'ledger', plan).read(),
        'old_fit_state_not_the_reported_zero_dispatch_failure')
    snapshot = {'claim_sha256': frozen.setup.sha(fit / 'execution_claim.json'),
                'report_files': frozen.setup.environment_files(report)}
    return {'fit_directory_private': str(fit), 'report_directory_private': str(report),
            'snapshot_private': snapshot, 'snapshot_sha256': frozen.digest(snapshot),
            'runtime_private': plan['runtime_private']}


def verify_original(context):
    fit = Path(context['fit_directory_private']); report = Path(context['report_directory_private'])
    current = {'claim_sha256': frozen.setup.sha(fit / 'execution_claim.json'),
               'report_files': frozen.setup.environment_files(report)}
    frozen.check(current == context['snapshot_private'], 'original_fit_records_changed')


def make_plan(context, release):
    return {'schema': 'arabicprm-model-free-startup-plan-v4.7.1',
        'scope': 'one_library_cuda_metadata_probe_no_models', 'limits': dict(LIMITS),
        'release_sha256': frozen.digest(release), 'old_fit_plan_sha256': EXPECTED_FAILED_PLAN,
        'old_fit_release_sha256': OLD_RELEASE, 'context_private': context,
        'inference_approval_created': False, 'fit_allowance_replacement_authorized': False,
        'policy': 'deny_processes_with_permission_error_keep_network_and_write_denials'}


def validate_plan(plan, release):
    frozen.check(plan['schema'] == 'arabicprm-model-free-startup-plan-v4.7.1' and
        plan['scope'] == 'one_library_cuda_metadata_probe_no_models' and
        frozen.digest(plan['limits']) == frozen.digest(LIMITS) and
        plan['release_sha256'] == frozen.digest(release) and plan['old_fit_plan_sha256'] == EXPECTED_FAILED_PLAN and
        plan['old_fit_release_sha256'] == OLD_RELEASE and plan['inference_approval_created'] is False and
        plan['fit_allowance_replacement_authorized'] is False and
        plan['policy'] == 'deny_processes_with_permission_error_keep_network_and_write_denials',
        'startup_scope_or_identity_changed')


def approval(plan, identity, when):
    # Reuse the same identity/time validation, with a DISTINCT zero-model schema.
    frozen.approval({'release_sha256': plan['release_sha256']}, identity, when)
    return {'schema': 'arabicprm-model-free-startup-approval-v4.7.1',
        'scope': plan['scope'], 'plan_sha256': frozen.digest(plan),
        'release_sha256': plan['release_sha256'], 'limits': dict(LIMITS),
        'approved': True, 'approved_by_private': identity, 'approved_at_utc': when}


def validate_approval(value, plan):
    frozen.check(frozen.digest(value) == frozen.digest(approval(plan, value['approved_by_private'],
        value['approved_at_utc'])), 'startup_approval_invalid')


def summarize(report, plan, state, *, error=None, failure=None):
    denied = []
    for path in sorted((report / 'denied_actions_private').glob('*.json')):
        denied.append(policy.public_event(frozen.load(path)))
    failure = failure or {}
    failure_type = failure.get('error_type')
    failure_code = failure.get('error_private')
    result = {'schema': 'arabicprm-model-free-startup-share-v4.7.1', 'status': state,
        'startup_plan_sha256': frozen.digest(plan) if plan else None,
        'startup_release_sha256': plan['release_sha256'] if plan else None,
        'old_fit_plan_sha256': EXPECTED_FAILED_PLAN, 'old_fit_release_sha256': OLD_RELEASE,
        'model_operations': 0, 'tokenizer_loads': 0, 'model_loads': 0, 'forward_passes': 0,
        'generation_requests': 0, 'scoring_cells': 0, 'training_steps': 0,
        'active_experiment_budget': False, 'model_fit_demonstrated': False,
        'fit_allowance_replacement_authorized': False, 'automatic_retry_allowed': False,
        'old_fit_records_preserved': None if plan is None else error != 'original_fit_records_changed',
        'denied_actions': denied, 'error_code': failure_code if failure_code in SAFE_ERROR_CODES else error,
        'probe_error_type': failure_type if failure_type in SAFE_ERROR_TYPES else None}
    frozen.setup.write_new(report / 'share_status.json', result)
    print('STATUS:', state); print('Share ONLY:', report / 'share_status.json')
    if os.name == 'nt' and not os.environ.get('CI') and not os.environ.get('GITHUB_ACTIONS'):
        try:
            os.startfile(str(report))
        except OSError:
            pass
    return result


def run_probe(report, plan):
    token = uuid.uuid4().hex + uuid.uuid4().hex
    frozen.setup.write_new(report / 'probe_authorization_private.json',
        {'plan_sha256': frozen.digest(plan), 'token_sha256': hashlib.sha256(token.encode()).hexdigest()})
    scratch = report / 'scratch'; scratch.mkdir()
    env = frozen.setup.child_env(report)
    env.update(ARABICPRM_STARTUP_PROBE_TOKEN=token, CUBLAS_WORKSPACE_CONFIG=':4096:8',
        CUDA_MODULE_LOADING='LAZY', CUDA_CACHE_PATH=str(scratch / 'cuda-cache'),
        TORCH_HOME=str(scratch / 'torch'), TRITON_CACHE_DIR=str(scratch / 'triton'),
        XDG_CACHE_HOME=str(scratch / 'xdg'))
    cmd = [plan['context_private']['runtime_private']['python_private'], '-I', '-B',
           str(report / 'code/startup_probe_worker_v4_7_1.py'), str(report)]
    with (report / 'probe_log_private.txt').open('xb') as log:
        result = subprocess.run(cmd, cwd=report, env=env, stdout=log, stderr=subprocess.STDOUT,
                                timeout=LIMITS['timeout_seconds'], check=False)
    frozen.check(result.returncode in (0, 1), 'startup_worker_crashed')
    return frozen.load(report / 'probe_result_private.json')


def consent(root, report, plan, release, data, *, confirm=input, identity=frozen.actual_identity,
            guard=frozen.real_guard, probe=run_probe, verify=None):
    guard(); validate_plan(plan, release)
    claim = root / 'probe_claim.json'
    frozen.check(not claim.exists(), 'existing_startup_probe_claim_preserved')
    print('SEPARATE MODEL-FREE STARTUP PROBE — no tokenizer, weights, forward pass or fit retry.')
    print('One pinned-library/CUDA metadata probe; maximum 120 seconds. All library subprocesses and network denied.')
    print('The original zero-dispatch fit claim, approval and ledger remain unchanged.')
    print('Plan SHA256:', frozen.digest(plan)); print('Release SHA256:', frozen.digest(release))
    print('Private plan for review:', report / 'startup_plan_private.json')
    text = 'AUTHORIZE STARTUP ' + frozen.digest(plan)[:12]
    try:
        answer = confirm('Type ' + text + ' to authorize ONLY this one model-free probe; anything else cancels: ')
    except (EOFError, KeyboardInterrupt):
        answer = ''
    if answer.strip() != text:
        return summarize(report, plan, 'cancelled_zero_import_probes')
    if verify is None:
        verify = lambda: (verify_original(plan['context_private']),
                         frozen.verify_environment(plan['context_private']['runtime_private']))
    verify()
    approved = approval(plan, identity(), datetime.now(timezone.utc).isoformat())
    frozen.setup.write_new(claim, {'schema': 'arabicprm-one-startup-probe-claim-v4.7.1',
        'plan_sha256': frozen.digest(plan), 'approval_sha256': frozen.digest(approved), 'report_id': report.name})
    frozen.setup.write_new(report / 'startup_approval_private.json', approved)
    frozen.stage(report, data)
    frozen.setup.write_new(report / 'code/startup_release.json', release)
    try:
        result = probe(report, plan)
        frozen.check(result.get('model_operations') == 0 and result['status'] in ('ok', 'blocked_or_failed'),
                     'startup_probe_result_scope_invalid')
        verify()
        state = ('libraries_cuda_startup_checked_no_model_fit' if result['status'] == 'ok' else
                 'startup_probe_failed_no_model_fit')
        return summarize(report, plan, state, failure=result)
    except (Exception, KeyboardInterrupt) as exc:
        frozen.setup.write_new(report / 'probe_failure_private.json', {'type': type(exc).__name__, 'error_private': str(exc)})
        return summarize(report, plan, 'startup_probe_stopped_preserve_claim',
                         error='original_fit_records_changed' if str(exc) == 'original_fit_records_changed' else 'private_details_require_review')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--offer-probe', action='store_true')
    parser.add_argument('--self-check', action='store_true')
    args = parser.parse_args(argv)
    release, data, _ = capsule()
    if args.self_check:
        print('STARTUP CAPSULE VERIFIED:', frozen.digest(release), '; zero imports/model operations.')
        return 0
    frozen.real_guard()
    parent = frozen.setup.outside_git(Path(os.environ['LOCALAPPDATA']) / 'ArabicPRM')
    root = frozen.setup.outside_git(parent / 'startup-diagnostic-v4-7-1'); root.mkdir(exist_ok=True)
    if (root / 'probe_claim.json').exists():
        print('Existing startup probe claim preserved. No automatic rerun. Review its existing reports.')
        return 1
    reports = root / 'reports'; reports.mkdir(exist_ok=True)
    report = reports / uuid.uuid4().hex; report.mkdir(exist_ok=False)
    plan = None
    try:
        context = old_context(parent)
        print('Verifying installed bytes; original fit records are read-only.', flush=True)
        frozen.verify_environment(context['runtime_private'])
        plan = make_plan(context, release); validate_plan(plan, release)
        frozen.setup.write_new(report / 'startup_plan_private.json', plan)
        frozen.setup.write_new(report / 'startup_request_PENDING.json',
            {'scope': plan['scope'], 'plan_sha256': frozen.digest(plan), 'limits': LIMITS,
             'approved': False, 'approved_by': None, 'approved_at_utc': None})
        if not args.offer_probe:
            summarize(report, plan, 'prepared_zero_import_probes_no_approval')
            return 0
        result = consent(root, report, plan, release, data)
        return 0 if result['status'] in ('libraries_cuda_startup_checked_no_model_fit',
                                       'startup_probe_failed_no_model_fit') else 1
    except (Exception, KeyboardInterrupt) as exc:
        if not (report / 'share_status.json').exists():
            frozen.setup.write_new(report / 'preparation_failure_private.json', {'type': type(exc).__name__, 'error_private': str(exc)})
            summarize(report, plan, 'startup_preparation_stopped_zero_imports', error='private_details_require_review')
        return 1


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (Exception, KeyboardInterrupt) as exc:
        print('MODEL-FREE STARTUP STOPPED:', str(exc), file=sys.stderr)
        sys.exit(1)
