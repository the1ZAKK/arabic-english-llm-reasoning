"""One separately authorized NEW bounded fit; never reopen an old claim.

Defaults to read-only preparation. No generation, experiment scoring, model
download or training path. Original v4.7 code, ledgers and startup records remain
immutable inputs. Real consent and time are recorded only at the laptop prompt.
"""
import argparse
from datetime import datetime,timezone
import hashlib
import json
import os
from pathlib import Path
import queue
import subprocess
import sys
import threading
import time
import uuid

import gpu_fit_v4_7 as frozen
import startup_probe_v4_7_2 as previous
import checkpoint_backend_v4_9_1 as backend
import checkpoint_fit_v4_9 as prior_fit

NAMESPACE='gpu-fit-followup-v4-9'
PREVIOUS_RELEASE='b70979f6a05beeaf08128c8c924ae28a2ded6689e389360c0a73a081618822d6'
FAILED_RELEASE='132bae821132d58a54cabdf8568687167140c2aece89d82cc1bf4ff7d5506196'
PROPOSAL='da757e5b75c1c0ee9d7b1687ed26b8c50192cfc5cb56c89fe532e484316952cf'
OPS=frozen.OPS;LIMITS=frozen.LIMITS;PREFIX=frozen.PREFIX
Ledger=frozen.Ledger;setup=frozen.setup;load=frozen.load;digest=frozen.digest;check=frozen.check


def resource(name):
    try:return __loader__.get_data(str(Path(__file__).with_name(name)))
    except (AttributeError,OSError):
        if name=='checkpoint_wheel_release.json':
            return (Path(__file__).parents[1]/'checkpoint_wheel_v4_9_1'/name).read_bytes()
        if name=='checkpoint_backend_release.json':return prior_fit.resource(name)
        if name=='startup_projection_release.json':return previous.resource(name)
        return previous.resource(name)


def capsule():
    prior,data=prior_fit.capsule()
    check(digest(prior)==FAILED_RELEASE,'failed_v4_9_release_changed')
    release=json.loads(resource('checkpoint_wheel_release.json'))
    check(release['schema']=='arabicprm-checkpoint-wheel-release-v4.9.1','wheel_release_schema')
    data=dict(data);data['checkpoint_backend_release.json']=prior_fit.resource('checkpoint_backend_release.json')
    for name,expected in release['files'].items():
        raw=data.get(name)
        if raw is None:raw=resource(name)
        check(hashlib.sha256(raw).hexdigest()==expected,'wheel_repair_source_identity_changed')
        data[name]=raw
    return release,data


def old_context(parent,current_report=None):
    context=previous.old_context(parent)
    extra=setup.outside_git(parent/'startup-projection-v4-7-2')
    context['later_startup_private']={'path_private':str(extra),
        'files':setup.environment_files(extra) if extra.exists() else None}
    summary={'status':'no_v4_7_2_probe_claim_found','model_operations':0}
    if (extra/'probe_claim.json').exists():
        c=load(extra/'probe_claim.json')
        check(c['schema']=='arabicprm-one-startup-probe-claim-v4.7.2' and
            type(c['report_id']) is str and len(c['report_id'])==32 and
            all(x in '0123456789abcdef' for x in c['report_id']),'later_startup_claim_invalid')
        report=setup.no_links(extra/'reports'/c['report_id'])
        p=load(report/'startup_plan_private.json');previous.validate_plan(p,previous.capsule()[0])
        a=load(report/'startup_approval_private.json');previous.validate_approval(a,p)
        check(c['plan_sha256']==digest(p) and c['approval_sha256']==digest(a),'later_startup_approval_changed')
        s=load(report/'share_status.json')  # Missing completion stops preparation; never retry it.
        check(s['status'] in ('libraries_cuda_startup_checked_no_model_fit',
            'startup_probe_failed_no_model_fit','startup_probe_stopped_preserve_claim') and
            s['startup_plan_sha256']==digest(p) and s['startup_release_sha256']==PREVIOUS_RELEASE and
            s['model_fit_demonstrated'] is False and s['active_experiment_budget'] is False and
            all(type(s[k]) is int and s[k]==0 for k in ('model_operations','tokenizer_loads','model_loads',
                'forward_passes','generation_requests','scoring_cells','training_steps')),
            'later_startup_not_a_completed_zero_model_probe')
        summary={'status':s['status'],'model_operations':0,'startup_plan_sha256':digest(p)}
    context['later_startup_summary']=summary
    # Preserve every pre-existing v4.9 preparation/failure report, excluding
    # only the just-created current report. A claim in this SAME namespace is
    # always a stop: versioning compatibility must never renew an allowance.
    root=setup.outside_git(parent/NAMESPACE)
    check(not (root/'execution_claim.json').exists(),'existing_followup_claim_preserved_no_retry')
    reports=root/'reports'
    history=[]
    if reports.exists():
        for report in sorted(reports.iterdir()):
            report=setup.no_links(report)
            check(report.is_dir(),'unexpected_followup_history_entry')
            if current_report is not None and report==setup.no_links(current_report):continue
            history.append({'path_private':str(report),'files':setup.environment_files(report)})
    context['v4_9_preparation_history_private']=history
    return context


def verify_original(context):
    previous.verify_original(context)
    extra=context['later_startup_private'];path=Path(extra['path_private'])
    current=setup.environment_files(path) if path.exists() else None
    check(current==extra['files'],'later_startup_records_changed')
    for row in context['v4_9_preparation_history_private']:
        check(setup.environment_files(Path(row['path_private']))==row['files'],
              'v4_9_preparation_history_changed')


def make_plan(context,release):
    model_plan=load(Path(context['report_directory_private'])/'plan_private.json')
    backend.validate_model_plan(model_plan)
    check(digest(model_plan)==previous.EXPECTED_FAILED_PLAN,'parent_failed_model_plan_changed')
    return {'schema':'arabicprm-checkpoint-fit-plan-v4.9.1','scope':'one_new_synthetic_fit_after_closed_failure',
        'release_sha256':digest(release),'legacy_model_plan_private':model_plan,
        'runtime_private':model_plan['runtime_private'],'models_private':model_plan['models_private'],
        'context_private':context,'parent_failed_plan_sha256':previous.EXPECTED_FAILED_PLAN,
        'parent_failed_release_sha256':backend.OLD_RELEASE,'limits':dict(LIMITS),'operations':list(OPS),
        'startup_checks':1,'startup_projection':dict(backend.projection.SPEC),
        'new_allowance_requires_separate_consent':True,'old_claim_reopened':False,
        'controlled_proposal_sha256':PROPOSAL,'controlled_experiment_authorized':False,
        'generation_requests_authorized':0,'scoring_cells_authorized':0,'training_authorized':False}


def validate_plan(plan,release):
    check(plan['schema']=='arabicprm-checkpoint-fit-plan-v4.9.1' and
        plan['scope']=='one_new_synthetic_fit_after_closed_failure' and
        plan['release_sha256']==digest(release) and digest(plan['limits'])==digest(LIMITS) and
        plan['operations']==list(OPS) and type(plan['startup_checks']) is int and plan['startup_checks']==1,
        'new_fit_scope_or_limits_changed')
    check(plan['parent_failed_plan_sha256']==previous.EXPECTED_FAILED_PLAN and
        plan['parent_failed_release_sha256']==backend.OLD_RELEASE and
        digest(plan['legacy_model_plan_private'])==previous.EXPECTED_FAILED_PLAN and
        plan['runtime_private']==plan['legacy_model_plan_private']['runtime_private'] and
        plan['models_private']==plan['legacy_model_plan_private']['models_private'],
        'new_fit_parent_or_model_identity_changed')
    backend.validate_model_plan(plan['legacy_model_plan_private'])
    check(plan['startup_projection']==backend.projection.SPEC and
        plan['new_allowance_requires_separate_consent'] is True and plan['old_claim_reopened'] is False and
        plan['controlled_proposal_sha256']==PROPOSAL and plan['controlled_experiment_authorized'] is False and
        type(plan['generation_requests_authorized']) is int and plan['generation_requests_authorized']==0 and
        type(plan['scoring_cells_authorized']) is int and plan['scoring_cells_authorized']==0 and
        plan['training_authorized'] is False,'new_fit_cannot_authorize_controlled_experiment')


def approval(plan,identity,when):
    a=frozen.approval(plan,identity,when)
    a.update(schema='arabicprm-new-followup-fit-approval-v4.9.1',
        scope=plan['scope'],parent_failed_plan_sha256=plan['parent_failed_plan_sha256'],
        old_claim_reopened=False,new_reservations_maximum=7)
    return a


def validate_approval(a,plan):
    check(digest(a)==digest(approval(plan,a['approved_by_private'],a['approved_at_utc'])),
          'new_fit_approval_identity_or_scope_invalid')


def claim(root,report,plan,approved):
    validate_approval(approved,plan)
    check(root.name==NAMESPACE and report.parent==root/'reports' and report.is_dir() and
          len(report.name)==32 and all(c in '0123456789abcdef' for c in report.name),
          'new_fit_claim_boundary_invalid')
    setup.write_new(root/'execution_claim.json',{'schema':'arabicprm-new-followup-fit-claim-v4.9.1',
        'plan_sha256':digest(plan),'approval_sha256':digest(approved),'report_id':report.name,
        'parent_failed_plan_sha256':plan['parent_failed_plan_sha256']})
    setup.write_new(report/'approval_private.json',approved)
    Ledger(report/'ledger',plan,create=True)


def fit_files(report):
    # Completion seals precede share_status and the receipt itself. Include all
    # worker bytes/logs, code, device report, claims and immutable ledger files.
    return {name:value for name,value in setup.environment_files(report).items()
        if name not in ('share_status.json','completion_receipt_private.json')}


def seal_completion(root,report,plan):
    Ledger(report/'ledger',plan).complete()
    evidence={'schema':'arabicprm-fit-completion-evidence-v4.9.1','plan_sha256':digest(plan),
        'release_sha256':plan['release_sha256'],'files':fit_files(report),
        'new_claim_sha256':setup.sha(root/'execution_claim.json'),'all_seven_operations_completed':True,
        'controlled_experiment_authorized':False,'historical_training_pairing_verified':False}
    setup.write_new(report/'completion_receipt_private.json',evidence)
    setup.write_new(root/'completion_anchor.json',{'report_id':report.name,
        'receipt_sha256':setup.sha(report/'completion_receipt_private.json'),'plan_sha256':digest(plan)})
    return evidence


def verified_fit(report):
    """Read and verify a real completed NEW claim; a share JSON is insufficient."""
    report=setup.no_links(Path(report));root=report.parent.parent
    expected=setup.outside_git(Path(os.environ['LOCALAPPDATA'])/'ArabicPRM'/NAMESPACE)
    check(root==expected,'completed_fit_root_invalid')
    plan=load(report/'plan_private.json');release,_=capsule();validate_plan(plan,release)
    a=load(report/'approval_private.json');validate_approval(a,plan)
    check(load(root/'execution_claim.json')=={'schema':'arabicprm-new-followup-fit-claim-v4.9.1',
        'plan_sha256':digest(plan),'approval_sha256':digest(a),'report_id':report.name,
        'parent_failed_plan_sha256':plan['parent_failed_plan_sha256']},'completed_fit_claim_changed')
    evidence=load(report/'completion_receipt_private.json')
    check(load(root/'completion_anchor.json')=={'report_id':report.name,
        'receipt_sha256':setup.sha(report/'completion_receipt_private.json'),'plan_sha256':digest(plan)},
        'completed_fit_anchor_changed')
    check(evidence=={'schema':'arabicprm-fit-completion-evidence-v4.9.1','plan_sha256':digest(plan),
        'release_sha256':plan['release_sha256'],'files':fit_files(report),
        'new_claim_sha256':setup.sha(root/'execution_claim.json'),'all_seven_operations_completed':True,
        'controlled_experiment_authorized':False,'historical_training_pairing_verified':False},
        'completed_fit_evidence_changed')
    Ledger(report/'ledger',plan).complete()
    verify_original(plan['context_private'])
    frozen.verify_models(plan['models_private']);frozen.verify_environment(plan['runtime_private'])
    return {'evidence':evidence,'model_plan':plan['legacy_model_plan_private'],
            'device':load(report/'device_private.json')}


def consent(root,report,plan,release,data,*,confirm=input,identity=frozen.actual_identity,
            guard=frozen.real_guard,worker=None,verifier=None,preflight=None):
    guard();validate_plan(plan,release)
    check(not (root/'execution_claim.json').exists(),'existing_followup_claim_preserved_no_retry')
    print('NEW SEPARATE AUTHORIZATION — one bounded synthetic fit. This is NOT an old allowance resume.')
    print('Old fit/startup claims remain closed and unchanged; no old attempt is refunded or reset.')
    print('NEW maximum: 7 reservations: 1 tokenizer load, 2 fresh NF4 condition loads, 4 synthetic forwards.')
    print('Forward lengths 32 and 1024 for each condition; batch 1; 30-minute operation timeout.')
    print('One library/CUDA startup check; exact in-memory non-Gaudi projection; all subprocess/network denials retained.')
    print('A002/H002: development only, historical training pairing UNVERIFIED; original files unchanged.')
    print('ZERO generation, controlled scoring, training, downloads, retries, refunds or scheduling.')
    print('Plan SHA256:',digest(plan));print('Release SHA256:',digest(release))
    print('Private plan:',report/'plan_private.json')
    token='AUTHORIZE NEW FIT '+digest(plan)[:12]
    try:answer=confirm('Type '+token+' to grant ONLY this new bounded fit; anything else cancels: ')
    except (EOFError,KeyboardInterrupt):answer=''
    if answer.strip()!=token:return status(report,plan,'cancelled_zero_new_model_operations')
    verify=verifier or (lambda:(verify_original(plan['context_private']),
        frozen.verify_environment(plan['runtime_private']),frozen.verify_models(plan['models_private'])))
    verify()
    (preflight or frozen.hardware_preflight)()
    approved=approval(plan,identity(),datetime.now(timezone.utc).isoformat())
    claim(root,report,plan,approved)
    frozen.stage(report,data);setup.write_new(report/'code/checkpoint_wheel_release.json',release)
    try:
        (worker or run_worker)(report,plan)
        Ledger(report/'ledger',plan).complete();verify()
        seal_completion(root,report,plan)
        return status(report,plan,'new_bounded_nf4_fit_demonstrated_development_only')
    except (Exception,KeyboardInterrupt) as exc:
        setup.write_new(report/'failure_private.json',{'type':type(exc).__name__,'error_private':str(exc)})
        return status(report,plan,'new_fit_failed_or_interrupted_preserve_both_claims',
                      error=safe_error(exc))


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--offer-new-fit',action='store_true');p.add_argument('--self-check',action='store_true')
    args=p.parse_args(argv);release,data=capsule()
    if args.self_check:
        print('CHECKPOINT FIT CAPSULE VERIFIED:',digest(release),'; zero model operations.');return 0
    frozen.real_guard()
    parent=setup.outside_git(Path(os.environ['LOCALAPPDATA'])/'ArabicPRM')
    root=setup.outside_git(parent/NAMESPACE);root.mkdir(exist_ok=True)
    if (root/'execution_claim.json').exists():
        old=load(root/'execution_claim.json')
        if old.get('schema')!='arabicprm-new-followup-fit-claim-v4.9.1':
            print('Existing v4.9 claim preserved. Compatibility repair cannot reopen or replace it.')
            return 1
        report=root/'reports'/old['report_id']
        check(report.parent==root/'reports' and type(old['report_id']) is str and
              len(old['report_id'])==32 and all(c in '0123456789abcdef' for c in old['report_id']),
              'existing_claim_report_boundary')
        report=setup.no_links(report)
        plan=load(report/'plan_private.json');validate_plan(plan,release)
        approved=load(report/'approval_private.json');validate_approval(approved,plan)
        check(old=={'schema':'arabicprm-new-followup-fit-claim-v4.9.1',
            'plan_sha256':digest(plan),'approval_sha256':digest(approved),'report_id':report.name,
            'parent_failed_plan_sha256':plan['parent_failed_plan_sha256']},'existing_claim_changed')
        Ledger(report/'ledger',plan).read()
        verify_original(plan['context_private'])
        if (root/'completion_anchor.json').exists() or (report/'completion_receipt_private.json').exists():
            verified_fit(report)
        print('EXISTING NEW FIT CLAIM: report-only; NO operation is repeated.')
        print('Share ONLY:',report/'share_status.json');return 0
    reports=root/'reports';reports.mkdir(exist_ok=True)
    report=reports/uuid.uuid4().hex;report.mkdir(exist_ok=False);plan=None
    try:
        context=old_context(parent,current_report=report)
        frozen.verify_environment(context['runtime_private'])
        original=load(Path(context['report_directory_private'])/'plan_private.json')
        frozen.verify_models(original['models_private'])
        setup.write_new(report/'projection_preparation_private.json',
            backend.projection.inspect_installed(context['runtime_private']))
        setup.write_new(report/'hardware_preflight_private.json',frozen.hardware_preflight())
        plan=make_plan(context,release);validate_plan(plan,release)
        setup.write_new(report/'plan_private.json',plan)
        setup.write_new(report/'request_PENDING.json',{'plan_sha256':digest(plan),'approved':False,
            'approved_by':None,'approved_at_utc':None,'new_model_reservations_authorized':0,
            'proposed_limits':dict(LIMITS),'controlled_experiment_authorized':False})
        result=(consent(root,report,plan,release,data) if args.offer_new_fit else
                status(report,plan,'preparation_complete_zero_new_model_operations'))
        return 0 if result['status'] in ('preparation_complete_zero_new_model_operations',
            'cancelled_zero_new_model_operations','new_bounded_nf4_fit_demonstrated_development_only') else 1
    except (Exception,KeyboardInterrupt) as exc:
        if not (report/'share_status.json').exists():
            setup.write_new(report/'preparation_failure_private.json',{'type':type(exc).__name__,'error_private':str(exc)})
            status(report,plan,'preparation_stopped_zero_new_model_operations',error=safe_error(exc))
        return 1


# The protocol below is reused from v4.7 with only the NEW child entrypoint.
# The old worker/controller files themselves are never changed.
def run_worker(report, plan):
    ledger = Ledger(report / 'ledger', plan)
    token = uuid.uuid4().hex + uuid.uuid4().hex
    setup.write_new(report / 'worker_authorization_private.json',
        {'plan_sha256': digest(plan), 'token_sha256': hashlib.sha256(token.encode()).hexdigest()})
    env = setup.child_env(report)
    scratch = report / 'scratch'; scratch.mkdir()
    env.update(ARABICPRM_FIT_TOKEN=token, CUBLAS_WORKSPACE_CONFIG=':4096:8',
               CUDA_MODULE_LOADING='LAZY', CUDA_CACHE_PATH=str(scratch / 'cuda-cache'),
               TORCH_HOME=str(scratch / 'torch'), TRITON_CACHE_DIR=str(scratch / 'triton'),
               XDG_CACHE_HOME=str(scratch / 'xdg'), HF_HUB_DISABLE_PROGRESS_BARS='1')
    cmd = [plan['runtime_private']['python_private'], '-I', '-B',
           str(report / 'code/checkpoint_fit_worker_v4_9_1.py'), str(report)]
    messages = queue.Queue(); start = time.monotonic(); done = False
    with (report / 'worker_private.log').open('x', encoding='utf-8') as log:
        process = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT, cwd=report, env=env, text=True, encoding='utf-8', errors='strict', bufsize=1)
        def reader():
            try:
                for line in process.stdout:
                    messages.put(line)
            finally:
                messages.put(None)
        threading.Thread(target=reader, daemon=True).start()
        try:
            while time.monotonic() - start < LIMITS['max_seconds']:
                try:
                    line = messages.get(timeout=1)
                except queue.Empty:
                    continue
                if line is None:
                    break
                log.write(line); log.flush()
                check(len(line) <= 1024 * 1024, 'worker_event_too_large')
                if not line.startswith(PREFIX):
                    continue
                event = json.loads(line[len(PREFIX):]); kind = event['kind']
                if kind == 'reserve':
                    charge = ledger.reserve(event['operation'], event['payload'])
                    process.stdin.write(json.dumps({'grant': charge}) + '\n'); process.stdin.flush()
                    print('Reserved:', event['operation'], flush=True)
                elif kind == 'outcome':
                    ledger.finish(event['operation'], event['result'])
                elif kind == 'complete':
                    rows = ledger.read()
                    check(len(rows) == len(OPS) and all(load(ledger.path / f'{i:02d}-outcome.json')['result']['status'] == 'ok'
                          for i in range(len(OPS))), 'incomplete_fit_claimed_success')
                    done = True
                elif kind == 'failure':
                    break
                else:
                    raise ValueError('unexpected_worker_event')
            if not done:
                raise ValueError('fit_interrupted_failed_or_timeout_no_automatic_retry')
            check(process.wait(timeout=30) == 0, 'fit_worker_failed')
        finally:
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    process.kill(); process.wait(timeout=10)
            process.stdin.close(); process.stdout.close()


def safe_error(exc):
    allowed={'gaudi_projection_source_mismatch','gaudi_projection_installation_manifest_changed',
        'gaudi_projection_installation_manifest_mismatch','gaudi_projection_approved_lock_mismatch',
        'protected_environment_changed','runtime_evidence_changed','base_interpreter_changed',
        'insufficient_free_gpu_memory_wait_no_automatic_unload','insufficient_available_ram',
        'v4_9_preparation_history_changed','existing_followup_claim_preserved_no_retry'}
    value=str(exc)
    return value if value in allowed else 'private_details_require_review'


def status(report, plan, state, *, error=None, output=None):
    p = report / 'ledger'
    reservations = len(list(p.glob('*-charge.json'))) if p.exists() else 0
    dispatched = len(list(p.glob('*-dispatch.json'))) if p.exists() else 0
    observed = []; integrity = True
    if p.exists() and plan is not None:
        try:
            rows = Ledger(p, plan).read()
            for i, row in enumerate(rows):
                outcome = p / f'{i:02d}-outcome.json'
                result = load(outcome)['result'] if outcome.exists() else {'status': 'reserved_without_result'}
                detail = result.get('details_private', {})
                keys = ('length', 'batch_size', 'logits_shape', 'logits_dtype', 'reward_shape',
                        'rewards_finite_and_in_unit_interval', 'all_lm_logits_finite_checked',
                        'peak_allocated_bytes', 'peak_reserved_bytes',
                        'elapsed_seconds_including_shape_reward_checks', 'semantic_accuracy_measured')
                observed.append({'operation': row['operation'], 'status': result['status'],
                                 **{k: detail[k] for k in keys if k in detail}})
        except (ValueError, OSError, KeyError, TypeError):
            integrity = False
    value = {'schema': 'arabicprm-followup-fit-share-v4.9.1', 'status': state,
        'plan_sha256': digest(plan) if plan else None,
        'release_sha256': plan['release_sha256'] if plan else None,
        'reservations_consumed': reservations, 'operations_dispatched': dispatched,
        'maximum_reservations': len(OPS), 'generation_requests': 0, 'benchmark_scoring_cells': 0,
        'model_fit_demonstrated': state == 'new_bounded_nf4_fit_demonstrated_development_only',
        'historical_training_pairing_verified': False, 'development_only': True,
        'experiment_authorized': False, 'active_experiment_budget': False,
        'independent_human_annotations': 0, 'automatic_retry_allowed': False,
        'parent_failed_plan_sha256': previous.EXPECTED_FAILED_PLAN,
        'old_claim_reopened': False, 'new_allowance_not_old_budget': True,
        'scoring_backend': 'checkpoint_backend_v4_9_1.Engine', 'error_code': error, 'ledger_integrity': integrity, 'observed_operations': observed,
        'checkpoint_selection': {'adapter': 'A002', 'head': 'H002'}}
    inspection=report/'projection_preparation_private.json'
    if inspection.exists():
        detail=load(inspection)
        value['installed_source_sha256']=detail['source_sha256']
        value['installed_source_matches_approved_wheel']=detail['matches_approved_wheel']
        value['installed_source_matches_installation_manifest']=detail['matches_installation_manifest']
        value['installed_packages_modified']=False
    value['preparation_is_model_free']=state.startswith('preparation_')
    target = output or report
    setup.write_new(target / 'share_status.json', value)
    print('STATUS:', state)
    print('Share ONLY:', target / 'share_status.json')
    if os.name == 'nt' and not os.environ.get('CI') and not os.environ.get('GITHUB_ACTIONS'):
        try: os.startfile(str(target))
        except OSError: pass
    return value


if __name__=='__main__':
    try: sys.exit(main())
    except (Exception,KeyboardInterrupt) as exc:
        print('NEW FIT STOPPED:',str(exc),file=sys.stderr);sys.exit(1)
