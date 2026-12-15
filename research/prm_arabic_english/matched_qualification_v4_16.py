"""New inactive matched qualification; preserve successful v4.15 and every ancestor.

FP32 scores and explicit mask-sentinel projection only; no other precision change.
Read-only preparation never imports ML or creates an approval/allowance.
"""
import argparse
import ast
from datetime import datetime, timezone
import hashlib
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

sys.path.insert(0, str(Path(__file__).parent))

NAMESPACE = 'matched-qualification-v4-16'
SUCCESS_PLAN = 'f984fc5582721590e147af50ef603512701fe97f4ca0d175d92e4f681b8a81ae'
SUCCESS_RELEASE = '97d17b09a628f43fc0733279b079fcfd555e3b737c7ba3a9bbb528b9522e3040'
SUCCESS_SHARE = '97618ccc99dad3fed5a1616dbd3a4a63f9f6df0a7a575fe3d1365ca6e6363019'
OPS = ('tokenizer_load','base_load','base_forward_32','base_forward_1024',
       'adapter_load','adapter_forward_32','adapter_forward_1024')
FILES = ('approved_attention_repair_v4_15.pyz','attention_scores_v4_15.py',
         'matched_diagnostics_v4_16.py','matched_qualification_v4_16.py',
         'matched_qualification_worker_v4_16.py','retained_success_evidence.json')

def check(ok, code):
    if not ok: raise ValueError(code)


def record(path, value):
    with Path(path).open('x', encoding='utf-8') as f:
        json.dump(value, f, sort_keys=True, ensure_ascii=True, indent=2, allow_nan=False)


def load(path): return json.loads(Path(path).read_bytes())


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=True,
        separators=(',', ':'), allow_nan=False).encode('ascii')).hexdigest()


def resource(name):
    try: return __loader__.get_data(str(Path(__file__).with_name(name)))
    except (OSError, AttributeError):
        root = Path(__file__).resolve().parents[2]
        if name == 'release.json': return (root/'research/matched_qualification_v4_16/release.json').read_bytes()
        if name == FILES[0]:
            sys.path.insert(0, str(root/'scripts'))
            import build_attention_repair_windows_v4_15 as old
            return old.payload()
        check(name in FILES, 'unexpected_forward_probe_resource')
        if name == 'retained_success_evidence.json': return (root/'research/matched_qualification_v4_16'/name).read_bytes()
        return (root/'research/prm_arabic_english'/name).read_bytes()


def capsule():
    release = json.loads(resource('release.json'))
    check(release['schema'] == 'arabicprm-matched-qualification-release-v4.16' and
          set(release['files']) == set(FILES), 'forward_probe_release_changed')
    data = {name: resource(name) for name in FILES}
    for name, raw in data.items():
        check(hashlib.sha256(raw).hexdigest() == release['files'][name], 'forward_probe_source_changed')
    return release, data


def proposal(release):
    return {'schema': 'arabicprm-matched-qualification-plan-v4.16', 'release_sha256': digest(release),
        'scope': 'matched_base_adapter_32_1024_synthetic_fit_with_unchanged_v4_15_attention',
        'successful_v4_15_plan_sha256': SUCCESS_PLAN, 'successful_v4_15_release_sha256': SUCCESS_RELEASE,
        'successful_v4_15_execution_share_sha256': SUCCESS_SHARE, 'operations': list(OPS),
        'limits': {'maximum_reservations': 7, 'max_seconds': 1800, 'library_cuda_startups': 1,
            'tokenizer_loads': 1, 'fresh_nf4_condition_loads': 2, 'base_condition_loads': 1, 'synthetic_forwards': 4,
            'sequence_lengths': [32,1024], 'batch_size': 1, 'adapted_loads': 1, 'forwards_1024': 2,
            'generation_requests': 0, 'scoring_cells': 0, 'training_steps': 0,
            'downloads': 0, 'automatic_retries': 0, 'refunds': 0},
        'attention_policy': {'spec': 'qwen2-eager-fp32-scores-mask-sentinels-v4.15',
            'source_sha256': '08742a7c82a8713bc22f632f01c97b7eca3ef0e947180e7d6c9beec4897c4ff8',
            'qk_scores_scaling_mask': 'float32_autocast_disabled',
            'mask_minimum_finite_sentinel': 'negative_infinity',
            'both_conditions_same_implementation_required': True, 'rope_changed': False,
            'probability_cast_and_value_matmul_changed': False},
        'precision': {'body': 'unchanged_nf4_double_quant_float16', 'reward_head': 'unchanged_float16',
            'weights_only': True, 'replacement_weights': False, 'clipping_or_nan_replacement': False},
        'minimum_available_ram_bytes': 6*1024**3, 'minimum_commit_headroom_bytes': 8*1024**3,
        'minimum_free_gpu_bytes': 4*1024**3, 'old_claim_reopened': False,
        'historical_A002_H002_pairing_verified': False, 'controlled_experiment_authorized': False,
        'full_fit_qualification': True, 'separate_explicit_authorization_required': True}


def old_module(code):
    path = code/FILES[0]; sys.path.insert(0, str(path))
    import attention_repair_v4_15 as old
    check(getattr(old.__loader__, 'archive', None) == str(path), 'verified_forward_capsule_required')
    check(digest(old.capsule()[0]) == SUCCESS_RELEASE, 'closed_forward_release_changed')
    return old


def stage(report, release, data):
    code = report/'code'; code.mkdir()
    for name, raw in data.items():
        with (code/name).open('xb') as f: f.write(raw)
    record(code/'release.json', release)
    old = old_module(code)
    legacy = code/'legacy'; legacy.mkdir()
    old.stage(legacy, *old.capsule())


def dependencies(report):
    release, data = capsule(); code = report/'code'
    check({p.name for p in code.iterdir()} == set(FILES)|{'release.json', 'legacy'}, 'unexpected_attention_probe_code')
    for name, raw in data.items(): check((code/name).read_bytes() == raw, 'staged_attention_source_changed')
    check(digest(load(code/'release.json')) == digest(release), 'staged_attention_release_changed')
    old = old_module(code)
    probe, chain, fit = old.dependencies(code/'legacy')
    return old, (probe, *chain), fit


def ledger_class(fit):
    """The original hash-bound ledger algorithm, with a new seven-slot enum.

    No frozen module/global is mutated and no legacy schema is accepted. The
    identity/mirror/witness/outcome checks are compiled unchanged at this boundary.
    """
    raw = fit.frozen.__loader__.get_data(fit.frozen.__file__)
    check(hashlib.sha256(raw).hexdigest() == '5dcd01d6ad90fba6d9150a3ddc6b3fe33812331b8ba83a3a863a77e4d5cc0e95',
          'frozen_ledger_source_changed')
    node = next(n for n in ast.parse(raw).body if isinstance(n, ast.ClassDef) and n.name == 'Ledger')
    namespace = dict(fit.frozen.__dict__); namespace['OPS'] = OPS
    exec(compile(ast.Module(body=[node], type_ignores=[]), fit.frozen.__file__, 'exec'), namespace)
    return namespace['Ledger']


def retained(parent, old, previous, fit, *, full=True):
    root = fit.setup.outside_git(parent/old.NAMESPACE); before = fit.setup.environment_files(root)
    claim = load(root/'execution_claim.json'); rid = claim['report_id']
    check(type(rid) is str and re.fullmatch('[0-9a-f]{32}',rid), 'successful_report_identity')
    report = fit.setup.no_links(root/'reports'/rid); plan = load(report/'plan_private.json')
    check(digest(plan)==SUCCESS_PLAN and plan['release_sha256']==SUCCESS_RELEASE, 'successful_v4_15_identity_changed')
    approved = load(report/'approval_private.json')
    check(claim==old.claim_record(plan,approved,rid), 'successful_v4_15_claim_changed')
    check(approved['history_snapshot_sha256']==digest(load(report/'closed_history_snapshot_private.json')), 'successful_history_approval_changed')
    ledger=old.ledger_class(fit)(report/'ledger',plan);ledger.complete()
    rows=ledger.read();check(len(rows)==3 and [r['operation'] for r in rows]==list(old.OPS), 'successful_three_operations_required')
    outcomes=[load(report/'ledger'/f'{i:02d}-outcome.json')['result'] for i in range(3)]
    check(all(o['status']=='ok' for o in outcomes), 'actual_successful_outcomes_required')
    check(digest(load(report/'execution_share_status.json'))==SUCCESS_SHARE, 'actual_successful_share_changed')
    receipt=load(report/'completion_receipt_private.json');anchor=load(root/'completion_anchor.json')
    check(receipt['schema']=='arabicprm-base32-probe-completion-v4.15' and receipt['plan_sha256']==SUCCESS_PLAN and
          receipt['claim_sha256']==fit.setup.sha(root/'execution_claim.json'), 'successful_receipt_binding_changed')
    check(anchor=={'report_id':rid,'receipt_sha256':fit.setup.sha(report/'completion_receipt_private.json')}, 'successful_completion_anchor_changed')
    present=fit.setup.environment_files(report)
    check({k:v for k,v in present.items() if k not in ('completion_receipt_private.json','execution_share_status.json')}==receipt['files'],
          'successful_receipt_files_changed')
    verify_attention_trace(load(report/'attention_arithmetic_private.json'))
    probe,memory,ancestor=previous
    model_plan,snapshot,_=old.retained(parent,probe,(memory,ancestor),fit,full=full)
    check(snapshot==load(report/'closed_history_snapshot_private.json'), 'successful_parent_history_changed')
    check(fit.setup.environment_files(root)==before, 'successful_records_modified_during_preparation')
    return model_plan, {'successful_v4_15_files':before}, outcomes[0]['details_private']


def verify_attention_trace(row):
    check(row['schema']=='arabicprm-attention-arithmetic-private-v4.15' and
          row['spec']=='qwen2-eager-fp32-scores-mask-sentinels-v4.15' and
          row['approved_installed_source_sha256']=='08742a7c82a8713bc22f632f01c97b7eca3ef0e947180e7d6c9beec4897c4ff8' and
          row['checkpoints_modified'] is False and row['clipping_or_nan_replacement'] is False,
          'successful_attention_policy_changed')
    for role in ('query_post_rope','key_post_rope','value','fp32_unscaled_scores',
                 'fp32_scaled_scores_before_mask','probabilities_after_original_cast','attention_context'):
        events=[e for e in row['events'] if e['tensor_role']==role]
        check(len(events)==28 and {e['layer_index'] for e in events}==set(range(28)) and
              all(e['all_finite'] is True for e in events), 'incomplete_or_nonfinite_attention_evidence')
        expected='torch.float32' if role.startswith('fp32_') else 'torch.float16'
        check(all(e['dtype']==expected for e in events), 'attention_arithmetic_dtype_changed')
    for e in row['events']:
        if e['tensor_role']=='probabilities_after_original_cast':
            check(e.get('nonzero_probabilities_at_blocked_positions',0)==0 and
                  e.get('fully_blocked_query_rows_in_mask',0)==0,'causal_mask_blocking_changed')


def verify_prepared(report, old, previous, fit, *, full=True):
    model_plan, snapshot, tokenizer = retained(report.parents[2], old, previous, fit, full=full)
    check(snapshot == load(report/'closed_history_snapshot_private.json'), 'closed_forward_history_changed')
    return model_plan, tokenizer


def audit_heads(model_plan, fit):
    import forward_diagnostics_v4_13 as diagnostics
    rows = {}
    for identifier, prefix in (('B001', 'v_head.summary.'), ('H002', 'summary.')):
        item = next(a for a in model_plan['models_private']['artifacts_private'] if a['id'] == identifier)
        buffers = fit.frozen.slices.verified_head_buffers(item['checkpoint_file_private'],
            item['checkpoint_file_sha256'], item['checkpoint'], prefix)
        rows[identifier] = diagnostics.head_byte_audit(buffers)
    return rows


def approval(plan, identity, when, history):
    moment = datetime.fromisoformat(when)
    check(type(identity) is str and bool(identity.strip()) and moment.tzinfo is not None and
          moment <= datetime.now(timezone.utc) and re.fullmatch('[0-9a-f]{64}', history or ''), 'actual_probe_approval_required')
    return {'schema': 'arabicprm-matched-qualification-approval-v4.16', 'approved': True,
        'approved_by_private': identity, 'approved_at_utc': when, 'plan_sha256': digest(plan),
        'release_sha256': plan['release_sha256'], 'limits': plan['limits'],
        'history_snapshot_sha256': history, 'controlled_experiment_authorized': False}


def claim_record(plan, approved, rid):
    check(re.fullmatch('[0-9a-f]{32}', rid or '') and digest(approved) == digest(approval(plan,
        approved['approved_by_private'], approved['approved_at_utc'], approved['history_snapshot_sha256'])),
        'strict_forward_probe_approval_mismatch')
    return {'schema': 'arabicprm-matched-qualification-claim-v4.16', 'report_id': rid,
        'plan_sha256': digest(plan), 'approval_sha256': digest(approved)}


def worker_startup(report, token, old, previous, fit, plan):
    check(digest(plan) == digest(proposal(capsule()[0])), 'forward_probe_plan_changed')
    root = fit.setup.outside_git(Path(os.environ['LOCALAPPDATA'])/'ArabicPRM'/NAMESPACE)
    report = fit.setup.no_links(report); check(report.parent == root/'reports', 'forward_probe_worker_boundary')
    a = load(report/'approval_private.json')
    check(a['history_snapshot_sha256'] == digest(load(report/'closed_history_snapshot_private.json')) and
        load(root/'execution_claim.json') == claim_record(plan, a, report.name), 'strict_forward_probe_claim_mismatch')
    check(type(token) is str and bool(token) and load(report/'worker_authorization_private.json') == {
        'plan_sha256': digest(plan), 'token_sha256': hashlib.sha256(token.encode()).hexdigest()}, 'forward_probe_worker_token')
    check(ledger_class(fit)(report/'ledger', plan).read() == [], 'new_probe_requires_unspent_ledger')
    return verify_prepared(report, old, previous, fit, full=False)


def run_worker(report, model_plan, plan, fit):
    """Reuse frozen grant/witness protocol, seven operations, one fresh worker."""
    ledger = ledger_class(fit)(report/'ledger', plan); token = uuid.uuid4().hex+uuid.uuid4().hex
    record(report/'worker_authorization_private.json', {'plan_sha256': digest(plan),
        'token_sha256': hashlib.sha256(token.encode()).hexdigest()})
    scratch = report/'scratch'; scratch.mkdir()
    env = fit.setup.child_env(report)
    env.update(ARABICPRM_MATCHED_QUALIFICATION_TOKEN=token, CUBLAS_WORKSPACE_CONFIG=':4096:8', CUDA_MODULE_LOADING='LAZY',
        CUDA_CACHE_PATH=str(scratch/'cuda-cache'), TORCH_HOME=str(scratch/'torch'),
        TRITON_CACHE_DIR=str(scratch/'triton'), XDG_CACHE_HOME=str(scratch/'xdg'))
    cmd = [model_plan['runtime_private']['python_private'], '-I', '-B', str(report/'code/matched_qualification_worker_v4_16.py'), str(report)]
    messages = queue.Queue(); done = False; start = time.monotonic()
    with (report/'worker_private.log').open('x', encoding='utf-8') as log:
        child = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            cwd=report, env=env, text=True, encoding='utf-8', errors='strict', bufsize=1)
        def reader():
            try:
                for line in child.stdout: messages.put(line)
            finally: messages.put(None)
        threading.Thread(target=reader, daemon=True).start()
        try:
            while time.monotonic()-start < plan['limits']['max_seconds']:
                try: line = messages.get(timeout=1)
                except queue.Empty: continue
                if line is None: break
                check(len(line) <= 1024**2, 'probe_worker_event_too_large'); log.write(line); log.flush()
                if not line.startswith(fit.PREFIX): continue
                event = json.loads(line[len(fit.PREFIX):]); kind = event['kind']
                if kind == 'reserve':
                    grant = ledger.reserve(event['operation'], event['payload'])
                    child.stdin.write(json.dumps({'grant': grant})+'\n'); child.stdin.flush()
                    print('Reserved:', event['operation'], flush=True)
                elif kind == 'outcome': ledger.finish(event['operation'], event['result'])
                elif kind == 'complete': ledger.complete(); done = True; break
                elif kind == 'failure': break
                else: raise ValueError('unexpected_probe_worker_event')
            check(done, 'forward_probe_failed_interrupted_or_timeout_no_retry')
            remaining = max(0.01, plan['limits']['max_seconds']-(time.monotonic()-start))
            check(child.wait(timeout=min(30, remaining)) == 0, 'forward_probe_worker_failed')
        finally:
            if child.poll() is None:
                child.terminate()
                try: child.wait(timeout=10)
                except subprocess.TimeoutExpired: child.kill(); child.wait(timeout=10)
            child.stdin.close(); child.stdout.close()


def stage_summary(report):
    rows=[]
    for condition in ('base','adapter'):
        for length in (32,1024):
            path=report/'conditions'/condition/('forward_'+str(length))/'forward_stages_private.json'
            value=load(path) if path.exists() else None
            validation=value.get('validation') if value else None
            rows.append({'condition':condition,'tokens':length,'available':value is not None,
                'validation_passed':bool(validation and validation.get('frozen_validation_passes') is True)})
    return {'forward_checks':rows,'attention_policy':'qwen2-eager-fp32-scores-mask-sentinels-v4.15',
            'historical_A002_H002_pairing_verified':False,'detailed_evidence_private':True}


def validate_complete(report, ledger):
    ledger.complete();rows=ledger.read();check(len(rows)==7,'seven_matched_operations_required')
    outcomes=[load(report/'ledger'/f'{i:02d}-outcome.json')['result'] for i in range(7)]
    check(all(o['status']=='ok' for o in outcomes),'all_seven_successful_outcomes_required')
    token=outcomes[0]['details_private']['input_ids_sha256']
    for index,condition,length in ((2,'base',32),(3,'base',1024),(5,'adapter',32),(6,'adapter',1024)):
        details=outcomes[index]['details_private']
        check(details['length']==length and details['batch_size']==1 and details['condition']==condition and
              details['input_ids_sha256']==token[str(length)] and details['rewards_finite_and_in_unit_interval'] is True and
              details['attention_policy']=='qwen2-eager-fp32-scores-mask-sentinels-v4.15','matched_forward_contract_changed')
        directory=report/'conditions'/condition/('forward_'+str(length))
        check(load(directory/'forward_stages_private.json')['validation']['frozen_validation_passes'] is True,
              'matched_forward_diagnostics_failed')
        verify_attention_trace(load(directory/'attention_arithmetic_private.json'))
    for index,condition,role in ((1,'base','base_nf4'),(4,'adapter','adapter_nf4')):
        check(outcomes[index]['details_private']['condition']==role and
              outcomes[index]['details_private']['head_restored_strictly'] is True,'matched_head_load_contract_changed')
        for name,field in (('head_restoration_private.json','exact_expected_conversion'),
                           ('head_after_final_cast_private.json','exact_expected_fp16_conversion')):
            value=load(report/'conditions'/condition/name)
            check(value[field]=={'summary.weight':True,'summary.bias':True},'matched_head_conversion_changed')


def execute(root, report, old, previous, fit, plan, *, confirm=input, guard=None, context=verify_prepared,
            host=None, child=run_worker):
    (guard or fit.frozen.real_guard)()
    check(digest(plan) == digest(proposal(capsule()[0])), 'forward_probe_scope_changed')
    root = fit.setup.outside_git(root); report = fit.setup.no_links(report)
    check(root.name == NAMESPACE and report.parent == root/'reports' and not (root/'execution_claim.json').exists(),
          'closed_probe_claim_preserved_no_retry')
    check(digest(load(report/'plan_private.json')) == digest(plan) and load(report/'request_PENDING.json') == {
        'approved': False, 'plan_sha256': digest(plan), 'authorized_operations': 0}, 'prepared_probe_changed')
    model_plan, _ = context(report, old, previous, fit)
    check(all(load(report/'head_bytes_private.json')[k]['source_all_finite'] and
              load(report/'head_bytes_private.json')[k]['fp16_conversion_all_finite'] for k in ('B001','H002')), 'head_numerical_decision_required_no_gpu_probe')
    previous[1].memory.qualify_memory((host or previous[1].memory.windows_memory)()); fit.frozen.hardware_preflight()
    print('MATCHED FIT ONLY: one startup/tokenizer, base B001/original head, adapted A002/H002, 32/1024 tokens each, batch1.')
    print('Maximum7 reservations /1800 seconds. Identical v4.15 FP32 score policy; original NF4/FP16 body/head.')
    print('ZERO generation, benchmark scoring, training, downloads, retries or refunds. Historical A002/H002 pairing UNVERIFIED.')
    print('Plan SHA256:', digest(plan)); print('Release SHA256:', plan['release_sha256'])
    if confirm('Type AUTHORIZE MATCHED FIT '+digest(plan)[:12]+'; anything else cancels: ') != 'AUTHORIZE MATCHED FIT '+digest(plan)[:12]:
        record(report/'cancellation.json', {'status': 'cancelled_zero_new_operations'}); return 0
    a = approval(plan, fit.frozen.actual_identity(), datetime.now(timezone.utc).isoformat(),
        digest(load(report/'closed_history_snapshot_private.json')))
    record(root/'execution_claim.json', claim_record(plan, a, report.name)); record(report/'approval_private.json', a)
    ledger = ledger_class(fit)(report/'ledger', plan, create=True); success = False
    try:
        child(report, model_plan, plan, fit); validate_complete(report,ledger); context(report, old, previous, fit); success = True
        files = fit.setup.environment_files(report)
        record(report/'completion_receipt_private.json', {'schema': 'arabicprm-matched-fit-completion-v4.16',
            'files': files, 'plan_sha256': digest(plan), 'claim_sha256': fit.setup.sha(root/'execution_claim.json')})
        record(root/'completion_anchor.json', {'report_id': report.name,
            'receipt_sha256': fit.setup.sha(report/'completion_receipt_private.json')})
    except BaseException as exc:
        record(report/'controller_exception_private.json', previous[2].evidence.exception_graph(exc)); success = False
    rows = ledger.read()
    record(report/'execution_share_status.json', {'schema': 'arabicprm-matched-qualification-share-v4.16',
        'status': 'matched_base_adapter_32_1024_validated_development_only' if success else 'matched_fit_failed_preserve_all_claims',
        'plan_sha256': digest(plan), 'release_sha256': plan['release_sha256'], 'reservations_consumed': len(rows),
        'operations_dispatched': len(list((report/'ledger').glob('*-dispatch.json'))), 'ledger_integrity': True,
        'full_fit_demonstrated': success, 'generation_requests': 0, 'scoring_cells': 0, 'old_claim_reopened': False,
        'active_experiment_budget': False, 'automatic_retry_allowed': False, **stage_summary(report)})
    print('Share ONLY:', report/'execution_share_status.json')
    return 0 if success else 1


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__); p.add_argument('--self-check', action='store_true')
    p.add_argument('--execute-prepared', type=Path); a = p.parse_args(argv)
    release, data = capsule(); plan = proposal(release)
    if a.self_check:
        print('MATCHED QUALIFICATION SOURCE VERIFIED; zero model operations. Plan:', digest(plan)); return 0
    check(sys.platform == 'win32' and not os.environ.get('CI') and not os.environ.get('GITHUB_ACTIONS'),
        'MATCHED QUALIFICATION BLOCKED IN CI/non-Windows; zero model operations')
    root = Path(os.environ['LOCALAPPDATA'])/'ArabicPRM'/NAMESPACE
    check(not (root/'execution_claim.json').exists(), 'closed_probe_claim_preserved_no_retry')
    if a.execute_prepared:
        old, previous, fit = dependencies(a.execute_prepared)
        model_plan, _ = verify_prepared(a.execute_prepared, old, previous, fit)
        check(Path(sys.executable).resolve() == fit.setup.no_links(model_plan['runtime_private']['python_private']),
            'exact_approved_interpreter_required')
        return execute(root, a.execute_prepared, old, previous, fit, plan)
    for d in (root, *root.parents):
        check(not d.is_symlink() and not (d/'.git').exists() and
            (not d.exists() or not getattr(d.stat(), 'st_file_attributes', 0)&0x400), 'private_probe_output_boundary')
    report = root/'reports'/uuid.uuid4().hex; report.mkdir(parents=True, exist_ok=False)
    stage(report, release, data); state = 'readonly_diagnosis_stopped_zero_model_operations'; evidence = {}
    try:
        old, previous, fit = dependencies(report); fit.frozen.real_guard()
        model_plan, snapshot, _ = retained(root.parent, old, previous, fit)
        record(report/'closed_history_snapshot_private.json', snapshot)
        heads = audit_heads(model_plan, fit); record(report/'head_bytes_private.json', heads)
        evidence['head_byte_audits'] = {k: {'source_all_finite': v['source_all_finite'],
            'current_fp16_conversion_all_finite': v['fp16_conversion_all_finite']} for k, v in heads.items()}
        record(report/'plan_private.json', plan)
        record(report/'request_PENDING.json', {'approved': False, 'plan_sha256': digest(plan), 'authorized_operations': 0})
        check(all(heads[k]['source_all_finite'] and heads[k]['fp16_conversion_all_finite'] for k in ('B001','H002')),
            'head_numerical_decision_required_no_gpu_probe')
        host = previous[1].memory.windows_memory(); evidence['host_memory'] = host
        previous[1].memory.qualify_memory(host); fit.frozen.hardware_preflight()
        state = 'readonly_matched_qualification_prepared_not_authorized'
    except (Exception, KeyboardInterrupt) as exc:
        record(report/'preparation_exception_private.json', {'type': type(exc).__name__, 'error_private': str(exc)})
        evidence['error_code'] = str(exc) if str(exc) in ('head_numerical_decision_required_no_gpu_probe',
            'insufficient_physical_ram_for_new_fit', 'insufficient_windows_commit_for_new_fit') else 'private_details_require_review'
    record(report/'share_status.json', {'schema': 'arabicprm-forward-readonly-share-v4.16', 'status': state,
        'plan_sha256': digest(plan), 'release_sha256': plan['release_sha256'], 'successful_v4_15_spent_reservations': 3,
        'new_model_operations': 0, 'new_reservations_consumed': 0, 'active_budget_created': False,
        'old_claim_reopened': False, 'successful_base32_evidence_verified': state.startswith('readonly_matched_qualification_prepared'),
        'full_matched_fit_demonstrated': False, 'historical_A002_H002_pairing_verified': False, **evidence})
    print('STATUS:', state); print('Plan SHA256:', digest(plan)); print('Release SHA256:', plan['release_sha256'])
    print('Share ONLY:', report/'share_status.json')
    try: os.startfile(str(report))
    except OSError: pass
    return 0 if state.startswith('readonly_matched_qualification_prepared') else 1


if __name__ == '__main__':
    try: sys.exit(main())
    except (Exception, KeyboardInterrupt) as exc:
        text = str(exc) if str(exc).startswith('MATCHED QUALIFICATION BLOCKED IN CI') else 'private evidence preserved'
        print('MATCHED QUALIFICATION STOPPED:', type(exc).__name__, text, file=sys.stderr); sys.exit(1)
