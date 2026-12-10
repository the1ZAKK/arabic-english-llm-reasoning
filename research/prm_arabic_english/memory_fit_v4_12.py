"""Preparation by default; one NEW separately authorized memory-repaired fit.

No old claim can be reopened. Reuses frozen ledger, operation orchestration,
quantization, head restoration, input formatting and forward implementation.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import io
import json
import os
from pathlib import Path
import queue
import re
import subprocess
import sys
import threading
import time
import uuid
import zipfile

sys.path.insert(0, str(Path(__file__).parent))
import memory_mmap_v4_12 as memory

NAMESPACE = 'memory-fit-v4-12'
PREVIOUS_PLAN = 'e2310a4dc2691ff74332c12c3cc49997cb43a9ecd88f45535597ca596645d642'
PREVIOUS_RELEASE = '770e00e0ce0717e45c13a774e27dd160889bcf5e8856c8be3fb52a518a04a653'
FAILED_SHARE = '098d5b2e3b014712d36a85421c97a6bbc88f8dc7bdcc184601be0f8cddb03eb7'
OPS = ('tokenizer_load', 'base_load', 'base_forward_32', 'base_forward_1024',
       'adapter_load', 'adapter_forward_32', 'adapter_forward_1024')
FILES = ('approved_base_load_v4_11.pyz', 'approved_runtime_v4_9_2.pyz',
         'memory_mmap_v4_12.py', 'memory_fit_v4_12.py', 'memory_fit_worker_v4_12.py')
check = memory.check


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=True,
        separators=(',', ':'), allow_nan=False).encode('ascii')).hexdigest()


def load(path): return json.loads(Path(path).read_bytes())


def record(path, value):
    with Path(path).open('x', encoding='utf-8') as stream:
        json.dump(value, stream, sort_keys=True, ensure_ascii=True, indent=2)
        stream.flush(); os.fsync(stream.fileno())


def resource(name):
    if name == 'approved_runtime_v4_9_2.pyz':
        # The verified v4.11 capsule already contains these exact bytes. Avoid
        # duplicating the large ancestor in the downloadable preparation ZIP.
        with zipfile.ZipFile(io.BytesIO(resource('approved_base_load_v4_11.pyz'))) as archive:
            return archive.read(name)
    try: return __loader__.get_data(str(Path(__file__).with_name(name)))
    except (OSError, AttributeError):
        root = Path(__file__).resolve().parents[2]
        if name == 'release.json': return (root/'research/memory_fit_v4_12/release.json').read_bytes()
        if name.endswith('.pyz'):
            sys.path.insert(0, str(root/'scripts'))
            import build_base_load_diagnostic_windows_v4_11 as old
            return old.payload() if name == FILES[0] else old.old.payload()
        check(name in FILES, 'unexpected_memory_fit_resource')
        return (root/'research/prm_arabic_english'/name).read_bytes()


def capsule():
    release = json.loads(resource('release.json'))
    check(release['schema'] == 'arabicprm-memory-fit-release-v4.12' and
          set(release['files']) == set(FILES), 'memory_fit_release_changed')
    data = {n: resource(n) for n in FILES}
    for name, raw in data.items():
        check(hashlib.sha256(raw).hexdigest() == release['files'][name], 'memory_fit_source_changed')
    return release, data


def proposal(release):
    return {'schema': 'arabicprm-memory-fit-plan-v4.12', 'release_sha256': digest(release),
        'scope': 'one_new_synthetic_nf4_fit_after_closed_CPU_allocation_failure',
        'previous_plan_sha256': PREVIOUS_PLAN, 'previous_release_sha256': PREVIOUS_RELEASE,
        'failed_execution_share_sha256': FAILED_SHARE, 'operations': list(OPS),
        'limits': {'maximum_reservations': 7, 'max_seconds': 1800, 'library_cuda_startups': 1,
            'tokenizer_loads': 1, 'fresh_condition_loads': 2, 'synthetic_forwards': 4,
            'lengths': [32, 1024], 'batch_size': 1, 'automatic_retries': 0, 'refunds': 0,
            'generation_requests': 0, 'scoring_cells': 0, 'training_steps': 0, 'downloads': 0},
        'memory_repair': memory.SPEC, 'weights_only': True, 'quantization': 'nf4_double_quant',
        'compute_dtype': 'float16', 'runtime': 'exact interpreter and installed manifest of closed v4.9.2 plan',
        'base_adapter_head': ['B001', 'A002', 'H002'], 'historical_training_pairing_verified': False,
        'old_claim_reopened': False, 'controlled_experiment_authorized': False,
        'requires_new_explicit_authorization': True}


def dependencies(report):
    release, data = capsule()
    for name, raw in data.items():
        check((report/'code'/name).read_bytes() == raw, 'staged_memory_fit_source_changed')
    check(digest(load(report/'code/release.json')) == digest(release), 'staged_release_changed')
    oldzip = report/'code/approved_base_load_v4_11.pyz'
    sys.path.insert(0, str(oldzip))
    import base_load_diagnostic_v4_11 as previous
    check(previous.__loader__.archive == str(oldzip), 'approved_previous_capsule_required')
    check(digest(previous.capsule()[0]) == PREVIOUS_RELEASE, 'previous_release_changed')
    fit = previous.evidence.load_controller(report/'code/approved_runtime_v4_9_2.pyz')
    return previous, fit


def retained(parent, previous, fit, *, full=True):
    old, _, _ = previous.context(parent, fit, full_environment=full)
    root = fit.setup.outside_git(parent/previous.NAMESPACE)
    before = fit.setup.environment_files(root)
    claim = load(root/'execution_claim.json'); rid = claim['report_id']
    check(type(rid) is str and re.fullmatch('[0-9a-f]{32}', rid), 'closed_base_report_identity')
    report = fit.setup.no_links(root/'reports'/rid)
    plan = load(report/'plan_private.json')
    check(digest(plan) == PREVIOUS_PLAN and plan['release_sha256'] == PREVIOUS_RELEASE,
          'closed_base_plan_changed')
    approved = load(report/'approval_private.json'); previous.validate_approval(approved, plan)
    check(claim == previous.claim_record(plan, approved, rid), 'closed_base_claim_changed')
    ledger = previous.OneLoadLedger(report/'ledger', plan)
    check(len(ledger.read()) == 1 and (ledger.path/'dispatch.json').is_file() and
          load(ledger.path/'outcome.json')['result']['status'] == 'failed', 'closed_one_load_not_failed')
    check(digest(load(report/'execution_share_status.json')) == FAILED_SHARE, 'actual_failed_execution_changed')
    graph = load(report/'load_exception_private.json')
    check(any(n['type_private'] == 'RuntimeError' and 'DefaultCPUAllocator' in n['message_private'] and
          '3087316992' in n['message_private'] for n in graph['nodes']), 'actual_CPU_allocation_evidence_required')
    check(fit.setup.environment_files(root) == before, 'closed_one_load_evidence_changed')
    return old, {'closed_v4_11_files': before}


def verify_prepared(report, previous, fit, *, full=True):
    old, snapshot = retained(report.parents[2], previous, fit, full=full)
    check(snapshot == load(report/'closed_history_snapshot_private.json'), 'closed_history_changed_since_preparation')
    return old


def approval(plan, identity, when, history_hash):
    moment = datetime.fromisoformat(when)
    check(type(identity) is str and bool(identity.strip()) and moment.tzinfo is not None and
          moment <= datetime.now(timezone.utc), 'actual_local_approval_required')
    check(re.fullmatch('[0-9a-f]{64}', history_hash or ''), 'history_snapshot_identity_required')
    return {'schema': 'arabicprm-memory-fit-approval-v4.12', 'approved': True,
        'approved_by_private': identity, 'approved_at_utc': when, 'plan_sha256': digest(plan),
        'release_sha256': plan['release_sha256'], 'limits': plan['limits'],
        'history_snapshot_sha256': history_hash, 'controlled_experiment_authorized': False}


def claim_record(plan, approved, rid):
    check(re.fullmatch('[0-9a-f]{32}', rid or '') and digest(approved) == digest(approval(plan,
        approved['approved_by_private'], approved['approved_at_utc'], approved['history_snapshot_sha256'])),
        'strict_memory_fit_approval_mismatch')
    return {'schema': 'arabicprm-memory-fit-claim-v4.12', 'report_id': rid,
            'plan_sha256': digest(plan), 'approval_sha256': digest(approved)}


def worker_startup(report, token, previous, fit, plan):
    check(digest(plan) == digest(proposal(capsule()[0])), 'memory_fit_plan_changed')
    root = fit.setup.outside_git(Path(os.environ['LOCALAPPDATA'])/'ArabicPRM'/NAMESPACE)
    report = fit.setup.no_links(report)
    check(report.parent == root/'reports', 'memory_fit_worker_boundary')
    a = load(report/'approval_private.json')
    check(a['history_snapshot_sha256'] == digest(load(report/'closed_history_snapshot_private.json')) and
          load(root/'execution_claim.json') == claim_record(plan, a, report.name), 'strict_memory_fit_claim_mismatch')
    check(type(token) is str and bool(token) and load(report/'worker_authorization_private.json') == {
        'plan_sha256': digest(plan), 'token_sha256': hashlib.sha256(token.encode()).hexdigest()}, 'memory_fit_worker_token')
    check(fit.Ledger(report/'ledger', plan).read() == [], 'new_fit_worker_requires_unspent_ledger')
    return verify_prepared(report, previous, fit, full=False)


def completion_files(report, fit):
    # Same evidence boundary as the frozen fit receipt, with this release's
    # execution-share filename excluded because it is written after sealing.
    return {k: v for k, v in fit.setup.environment_files(report).items()
            if k not in ('execution_share_status.json', 'completion_receipt_private.json')}


def seal_completion(root, report, fit, plan):
    fit.Ledger(report/'ledger', plan).complete()
    value = {'schema': 'arabicprm-memory-fit-completion-v4.12', 'plan_sha256': digest(plan),
        'release_sha256': plan['release_sha256'], 'files': completion_files(report, fit),
        'claim_sha256': fit.setup.sha(root/'execution_claim.json'),
        'all_seven_operations_completed': True, 'controlled_experiment_authorized': False}
    record(report/'completion_receipt_private.json', value)
    record(root/'completion_anchor.json', {'report_id': report.name,
        'receipt_sha256': fit.setup.sha(report/'completion_receipt_private.json'), 'plan_sha256': digest(plan)})


def verify_completion(root, report, fit, plan):
    fit.Ledger(report/'ledger', plan).complete()
    a = load(report/'approval_private.json')
    check(load(root/'execution_claim.json') == claim_record(plan, a, report.name), 'completed_memory_fit_claim_changed')
    check(load(root/'completion_anchor.json') == {'report_id': report.name,
        'receipt_sha256': fit.setup.sha(report/'completion_receipt_private.json'), 'plan_sha256': digest(plan)},
        'memory_fit_completion_anchor_changed')
    check(load(report/'completion_receipt_private.json') == {
        'schema': 'arabicprm-memory-fit-completion-v4.12', 'plan_sha256': digest(plan),
        'release_sha256': plan['release_sha256'], 'files': completion_files(report, fit),
        'claim_sha256': fit.setup.sha(root/'execution_claim.json'),
        'all_seven_operations_completed': True, 'controlled_experiment_authorized': False},
        'memory_fit_completion_evidence_changed')
    return True


def public_failure(report, previous):
    """Fixed categories and numeric allocation sizes; never paths/messages."""
    path = report/'load_exception_private.json'
    graph = load(path) if path.exists() else {'nodes': []}
    messages = [n['message_private'] for n in graph['nodes']]
    allocations = sorted({int(n) for text in messages
        for n in re.findall(r'you tried to allocate (\d{1,16}) bytes', text)})
    return {'error_types': sorted({previous.evidence.safe_type(n['type_private']) for n in graph['nodes']}),
        'cpu_allocation_failure': any('DefaultCPUAllocator' in text and 'not enough memory' in text for text in messages),
        'allocation_requested_bytes': allocations, 'reported_signals': previous.evidence.signals(messages)}


def verified_fit(report):
    """Read-only authenticated completion evidence for a later scoring binding."""
    report = Path(report)
    previous, fit = dependencies(report)
    root = fit.setup.outside_git(Path(os.environ['LOCALAPPDATA'])/'ArabicPRM'/NAMESPACE)
    check(fit.setup.no_links(report).parent == root/'reports', 'completed_memory_fit_boundary')
    plan = load(report/'plan_private.json')
    check(digest(plan) == digest(proposal(capsule()[0])), 'completed_memory_fit_plan_changed')
    old = verify_prepared(report, previous, fit)
    verify_completion(root, report, fit, plan)
    return {'receipt': load(report/'completion_receipt_private.json'),
            'model_plan': old['legacy_model_plan_private'], 'device': load(report/'device_private.json')}


def run_worker(report, old, plan, fit):
    """Same frozen reservation/grant/witness protocol; new child entrypoint only."""
    ledger = fit.Ledger(report/'ledger', plan); token = uuid.uuid4().hex+uuid.uuid4().hex
    record(report/'worker_authorization_private.json', {'plan_sha256': digest(plan),
        'token_sha256': hashlib.sha256(token.encode()).hexdigest()})
    scratch = report/'scratch'; scratch.mkdir()
    env = fit.setup.child_env(report)
    env.update(ARABICPRM_MEMORY_FIT_TOKEN=token, CUBLAS_WORKSPACE_CONFIG=':4096:8', CUDA_MODULE_LOADING='LAZY',
        CUDA_CACHE_PATH=str(scratch/'cuda-cache'), TORCH_HOME=str(scratch/'torch'),
        TRITON_CACHE_DIR=str(scratch/'triton'), XDG_CACHE_HOME=str(scratch/'xdg'), HF_HUB_DISABLE_PROGRESS_BARS='1')
    cmd = [old['runtime_private']['python_private'], '-I', '-B', str(report/'code/memory_fit_worker_v4_12.py'), str(report)]
    messages = queue.Queue(); start = time.monotonic(); done = False
    with (report/'worker_private.log').open('x', encoding='utf-8') as log:
        process = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            cwd=report, env=env, text=True, encoding='utf-8', errors='strict', bufsize=1)
        def reader():
            try:
                for line in process.stdout: messages.put(line)
            finally: messages.put(None)
        threading.Thread(target=reader, daemon=True).start()
        try:
            while time.monotonic()-start < plan['limits']['max_seconds']:
                try: line = messages.get(timeout=1)
                except queue.Empty: continue
                if line is None: break
                check(len(line) <= 1024**2, 'worker_event_too_large')
                log.write(line); log.flush()
                if not line.startswith(fit.PREFIX): continue
                event = json.loads(line[len(fit.PREFIX):]); kind = event['kind']
                if kind == 'reserve':
                    charge = ledger.reserve(event['operation'], event['payload'])
                    process.stdin.write(json.dumps({'grant': charge})+'\n'); process.stdin.flush()
                    print('Reserved:', event['operation'], flush=True)
                elif kind == 'outcome': ledger.finish(event['operation'], event['result'])
                elif kind == 'complete': ledger.complete(); done = True; break
                elif kind == 'failure': break
                else: raise ValueError('unexpected_memory_fit_worker_event')
            check(done, 'new_memory_fit_failed_interrupted_or_timeout_no_retry')
            check(process.wait(timeout=30) == 0, 'memory_fit_worker_failed')
        finally:
            if process.poll() is None:
                process.terminate()
                try: process.wait(timeout=10)
                except subprocess.TimeoutExpired: process.kill(); process.wait(timeout=10)
            process.stdin.close(); process.stdout.close()


def execute(root, report, previous, fit, plan, *, confirm=input, guard=None,
            context=verify_prepared, host=memory.windows_memory, child=run_worker):
    (guard or fit.frozen.real_guard)()
    check(digest(plan) == digest(proposal(capsule()[0])), 'memory_fit_plan_changed')
    root = fit.setup.outside_git(root); report = fit.setup.no_links(report)
    check(root.name == NAMESPACE and report.parent == root/'reports', 'memory_fit_execution_boundary')
    check(not (root/'execution_claim.json').exists(), 'closed_memory_fit_claim_no_retry')
    check(digest(load(report/'plan_private.json')) == digest(plan) and load(report/'request_PENDING.json') ==
          {'approved': False, 'plan_sha256': digest(plan), 'authorized_operations': 0}, 'prepared_plan_or_pending_changed')
    old = context(report, previous, fit)
    memory.qualify_memory(host()); fit.frozen.hardware_preflight()
    print('NEW SYNTHETIC FIT ONLY: 1 tokenizer, 2 fresh NF4 conditions, 4 forwards (32/1024, batch 1).')
    print('Maximum 7 reservations; worker deadline 1800 seconds; zero generation/scoring/training/download/retry/refund.')
    print('Host gates: 6 GiB available physical RAM and 8 GiB system commit headroom. A002/H002 lineage unverified.')
    print('Plan SHA256:', digest(plan)); print('Release SHA256:', plan['release_sha256'])
    if confirm('Type AUTHORIZE MEMORY FIT '+digest(plan)[:12]+'; anything else cancels: ') != 'AUTHORIZE MEMORY FIT '+digest(plan)[:12]:
        record(report/'cancellation.json', {'status': 'cancelled_zero_new_operations'}); return 0
    a = approval(plan, fit.frozen.actual_identity(), datetime.now(timezone.utc).isoformat(),
                 digest(load(report/'closed_history_snapshot_private.json')))
    record(root/'execution_claim.json', claim_record(plan, a, report.name)); record(report/'approval_private.json', a)
    ledger = fit.Ledger(report/'ledger', plan, create=True); success = False
    try:
        child(report, old, plan, fit); ledger.complete(); context(report, previous, fit)
        seal_completion(root, report, fit, plan); verify_completion(root, report, fit, plan); success = True
    except BaseException as exc:
        record(report/'controller_exception_private.json', previous.evidence.exception_graph(exc))
    rows = ledger.read()
    outcomes = [load(report/'ledger'/f'{i:02d}-outcome.json')['result'] if
        (report/'ledger'/f'{i:02d}-outcome.json').exists() else {'status': 'missing'} for i in range(len(rows))]
    share = {'schema': 'arabicprm-memory-fit-share-v4.12',
        'status': 'bounded_nf4_fit_demonstrated_development_only' if success else 'memory_fit_failed_preserve_claim',
        'plan_sha256': digest(plan), 'release_sha256': plan['release_sha256'],
        'reservations_consumed': len(rows), 'operations_dispatched': len(list((report/'ledger').glob('*-dispatch.json'))),
        'completed_operations': [r['operation'] for r, o in zip(rows, outcomes) if o['status'] == 'ok'],
        'model_fit_demonstrated': success, 'generation_requests': 0, 'scoring_cells': 0,
        'active_experiment_budget': False, 'old_claim_reopened': False, 'automatic_retry_allowed': False,
        'historical_training_pairing_verified': False, 'ledger_integrity': True,
        'private_exception_chain_retained': (report/'load_exception_private.json').exists(),
        'completion_seal_verified': success, **public_failure(report, previous)}
    record(report/'execution_share_status.json', share)
    print('STATUS:', share['status']); print('Share ONLY:', report/'execution_share_status.json')
    return 0 if success else 1


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--self-check', action='store_true'); p.add_argument('--execute-prepared', type=Path)
    a = p.parse_args(argv); release, data = capsule(); plan = proposal(release)
    if a.self_check:
        print('MEMORY FIT SOURCE VERIFIED; zero model operations. Plan:', digest(plan)); return 0
    check(sys.platform == 'win32' and not os.environ.get('CI') and not os.environ.get('GITHUB_ACTIONS'),
          'MEMORY FIT BLOCKED IN CI/non-Windows; zero model operations')
    root = Path(os.environ['LOCALAPPDATA'])/'ArabicPRM'/NAMESPACE
    check(not (root/'execution_claim.json').exists(), 'closed_memory_fit_claim_no_retry')
    if a.execute_prepared:
        previous, fit = dependencies(a.execute_prepared)
        old = verify_prepared(a.execute_prepared, previous, fit)
        check(Path(sys.executable).resolve() == fit.setup.no_links(old['runtime_private']['python_private']),
              'exact_approved_interpreter_required')
        return execute(root, a.execute_prepared, previous, fit, plan)
    for directory in (root, *root.parents):
        check(not directory.is_symlink() and not (directory/'.git').exists() and
              (not directory.exists() or not getattr(directory.stat(), 'st_file_attributes', 0)&0x400),
              'new_private_output_boundary_required')
    report = root/'reports'/uuid.uuid4().hex; report.mkdir(parents=True, exist_ok=False)
    code = report/'code'; code.mkdir()
    for name, raw in data.items():
        with (code/name).open('xb') as f: f.write(raw)
    record(code/'release.json', release)
    state = 'memory_preparation_stopped_zero_model_operations'; evidence = {}
    try:
        previous, fit = dependencies(report); fit.frozen.real_guard()
        host = memory.windows_memory(); evidence['host_memory'] = host
        old, snapshot = retained(root.parent, previous, fit)
        # Bind the actual installed wheel source before any future reservation;
        # parsing/AST validation needs no Torch/Transformers import.
        installed_source = fit.setup.no_links(Path(old['runtime_private']['destination_private'])/
            'Lib/site-packages/transformers/modeling_utils.py')
        memory.project(installed_source.read_bytes())
        evidence['transformers_projection_source_verified'] = True
        base = next(x for x in old['models_private']['artifacts_private'] if x['id'] == 'B001')
        layout = memory.storage_layout(Path(base['path_private'])/'pytorch_model.bin')
        check(layout['head_metadata'] == base['checkpoint'], 'retained_archive_metadata_changed')
        record(report/'storage_layout_private.json', layout)
        evidence['storage_layout'] = {k: v for k, v in layout.items() if k != 'head_metadata'}
        record(report/'closed_history_snapshot_private.json', snapshot)
        record(report/'plan_private.json', plan)
        record(report/'request_PENDING.json', {'approved': False, 'plan_sha256': digest(plan), 'authorized_operations': 0})
        memory.qualify_memory(host); fit.frozen.hardware_preflight()
        state = 'memory_fit_prepared_zero_operations_separate_authorization_required'
    except (Exception, KeyboardInterrupt) as exc:
        record(report/'preparation_exception_private.json', {'type': type(exc).__name__, 'error_private': str(exc)})
        evidence['error_code'] = str(exc) if str(exc) in ('insufficient_physical_ram_for_new_fit',
            'insufficient_windows_commit_for_new_fit') else 'private_details_require_review'
    record(report/'share_status.json', {'schema': 'arabicprm-memory-preparation-v4.12', 'status': state,
        'plan_sha256': digest(plan), 'release_sha256': plan['release_sha256'], 'new_model_operations': 0,
        'new_reservations_consumed': 0, 'active_budget_created': False, **evidence})
    print('STATUS:', state); print('Plan SHA256:', digest(plan)); print('Release SHA256:', plan['release_sha256'])
    print('Share ONLY:', report/'share_status.json')
    try: os.startfile(str(report))
    except OSError: pass
    return 0 if state.startswith('memory_fit_prepared') else 1


if __name__ == '__main__':
    try: sys.exit(main())
    except (Exception, KeyboardInterrupt) as exc:
        message = str(exc) if str(exc).startswith('MEMORY FIT BLOCKED IN CI') else 'private evidence preserved'
        print('MEMORY FIT STOPPED:', type(exc).__name__, message, '; preserve every claim/report; no retry.', file=sys.stderr)
        sys.exit(1)
