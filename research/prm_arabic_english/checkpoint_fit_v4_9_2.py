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
import checkpoint_fit_v4_9_1 as closed_fit
import checkpoint_claim_contract_v4_9_2 as contract

NAMESPACE='gpu-fit-followup-v4-9-2'
CLOSED_PLAN='6147edb6e3c842f67a01463d0b23c061f1c5fa60ba370bba650583ef8e09c60a'
CLOSED_RELEASE='c5e93b9872b13053b217c8dc20813081b4cf2538a3256184b69c510910fa2628'
PROPOSAL='da757e5b75c1c0ee9d7b1687ed26b8c50192cfc5cb56c89fe532e484316952cf'
OPS=frozen.OPS;LIMITS=frozen.LIMITS;PREFIX=frozen.PREFIX
Ledger=frozen.Ledger;setup=frozen.setup;load=frozen.load;digest=frozen.digest;check=frozen.check


def resource(name):
    try:return __loader__.get_data(str(Path(__file__).with_name(name)))
    except (AttributeError,OSError):
        if name=='checkpoint_claim_release.json':
            return (Path(__file__).parents[1]/'checkpoint_claim_v4_9_2'/name).read_bytes()
        return closed_fit.resource(name)


def capsule():
    prior,data=closed_fit.capsule()
    check(digest(prior)==CLOSED_RELEASE,'closed_v4_9_1_release_changed')
    release=json.loads(resource('checkpoint_claim_release.json'))
    check(release['schema']=='arabicprm-checkpoint-claim-release-v4.9.2','claim_release_schema')
    data=dict(data);data['checkpoint_wheel_release.json']=closed_fit.resource('checkpoint_wheel_release.json')
    for name,expected in release['files'].items():
        raw=data.get(name)
        if raw is None:raw=resource(name)
        check(hashlib.sha256(raw).hexdigest()==expected,'claim_repair_source_identity_changed')
        data[name]=raw
    return release,data


def failure_marker(log):
    """Return a fixed safe code only; never disclose paths or log text."""
    log=setup.no_links(log)
    check(log.is_file() and log.stat().st_size<=16*1024*1024,'closed_worker_log_unavailable')
    with log.open(encoding='utf-8',errors='strict') as stream:
        found=any(line.strip() in ('ValueError: new_worker_claim_mismatch',
            'new_worker_claim_mismatch') for line in stream)
    check(found,'closed_worker_claim_mismatch_not_observed')
    return 'new_worker_claim_mismatch'


def old_context(parent,current_report=None):
    # Bind the actual CLOSED failed attempt; never reopen its claim or ledger.
    root=setup.outside_git(parent/closed_fit.NAMESPACE)
    old=load(root/'execution_claim.json')
    rid=old.get('report_id')
    check(type(rid) is str and len(rid)==32 and all(c in '0123456789abcdef' for c in rid),
          'closed_claim_report_boundary')
    report=setup.no_links(root/'reports'/rid)
    plan=load(report/'plan_private.json');closed_fit.validate_plan(plan,closed_fit.capsule()[0])
    check(digest(plan)==CLOSED_PLAN and plan['release_sha256']==CLOSED_RELEASE,'closed_fit_identity_changed')
    approved=load(report/'approval_private.json');closed_fit.validate_approval(approved,plan)
    check(old=={'schema':'arabicprm-new-followup-fit-claim-v4.9.1',
        'plan_sha256':digest(plan),'approval_sha256':digest(approved),'report_id':rid,
        'parent_failed_plan_sha256':plan['parent_failed_plan_sha256']},'closed_claim_changed')
    check(Ledger(report/'ledger',plan).read()==[],'closed_failure_has_spent_reservations')
    share=load(report/'share_status.json')
    check(share['schema']=='arabicprm-followup-fit-share-v4.9.1' and
        share['status']=='new_fit_failed_or_interrupted_preserve_both_claims' and
        share['plan_sha256']==CLOSED_PLAN and share['release_sha256']==CLOSED_RELEASE and
        all(type(share[k]) is int and share[k]==0 for k in ('reservations_consumed',
            'operations_dispatched','generation_requests','benchmark_scoring_cells')) and
        all(share[k] is True for k in ('ledger_integrity','installed_source_matches_approved_wheel',
            'installed_source_matches_installation_manifest')) and
        all(share[k] is False for k in ('model_fit_demonstrated','old_claim_reopened',
            'experiment_authorized','active_experiment_budget','installed_packages_modified')),
        'closed_failure_not_the_reported_zero_operation_attempt')
    check(not any((report/n).exists() for n in ('worker_started.json','device_private.json',
        'completion_receipt_private.json')) and not (root/'completion_anchor.json').exists(),
        'closed_failure_has_later_execution_evidence')
    marker=failure_marker(report/'worker_private.log')
    context=dict(plan['context_private']);closed_fit.verify_original(context)
    context['closed_v4_9_1_private']={'root_private':str(root),'files':setup.environment_files(root),
        'plan_sha256':CLOSED_PLAN,'release_sha256':CLOSED_RELEASE,'failure_code':marker}
    current=setup.outside_git(parent/NAMESPACE)
    check(not (current/'execution_claim.json').exists(),'existing_followup_claim_preserved_no_retry')
    history=[]
    if (current/'reports').exists():
        for prior in sorted((current/'reports').iterdir()):
            prior=setup.no_links(prior);check(prior.is_dir(),'unexpected_followup_history_entry')
            if current_report is not None and prior==setup.no_links(current_report):continue
            history.append({'path_private':str(prior),'files':setup.environment_files(prior)})
    context['v4_9_2_preparation_history_private']=history
    return context


def verify_original(context):
    closed_fit.verify_original(context)
    old=context['closed_v4_9_1_private']
    check(old['plan_sha256']==CLOSED_PLAN and old['release_sha256']==CLOSED_RELEASE and
          old['failure_code']=='new_worker_claim_mismatch','closed_failure_binding_changed')
    check(setup.environment_files(Path(old['root_private']))==old['files'],'closed_v4_9_1_records_changed')
    for row in context['v4_9_2_preparation_history_private']:
        check(setup.environment_files(Path(row['path_private']))==row['files'],'v4_9_2_preparation_history_changed')


def make_plan(context,release):
    model_plan=load(Path(context['report_directory_private'])/'plan_private.json')
    backend.validate_model_plan(model_plan)
    check(digest(model_plan)==previous.EXPECTED_FAILED_PLAN,'parent_failed_model_plan_changed')
    return {'schema':'arabicprm-checkpoint-fit-plan-v4.9.2','scope':'one_separately_authorized_fit_after_closed_v4_9_1_claim_failure',
        'release_sha256':digest(release),'legacy_model_plan_private':model_plan,
        'runtime_private':model_plan['runtime_private'],'models_private':model_plan['models_private'],
        'context_private':context,'parent_failed_plan_sha256':previous.EXPECTED_FAILED_PLAN,
        'parent_failed_release_sha256':backend.OLD_RELEASE,'limits':dict(LIMITS),'operations':list(OPS),
        'startup_checks':1,'startup_projection':dict(backend.projection.SPEC),
        'previous_closed_fit_plan_sha256':CLOSED_PLAN,'previous_closed_fit_release_sha256':CLOSED_RELEASE,
        'new_allowance_requires_separate_consent':True,'old_claim_reopened':False,
        'controlled_proposal_sha256':PROPOSAL,'controlled_experiment_authorized':False,
        'generation_requests_authorized':0,'scoring_cells_authorized':0,'training_authorized':False}


def validate_plan(plan,release):
    check(plan['schema']=='arabicprm-checkpoint-fit-plan-v4.9.2' and
        plan['scope']=='one_separately_authorized_fit_after_closed_v4_9_1_claim_failure' and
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
    check(plan['previous_closed_fit_plan_sha256']==CLOSED_PLAN and
        plan['previous_closed_fit_release_sha256']==CLOSED_RELEASE,'closed_fit_identity_changed')
    check(plan['startup_projection']==backend.projection.SPEC and
        plan['new_allowance_requires_separate_consent'] is True and plan['old_claim_reopened'] is False and
        plan['controlled_proposal_sha256']==PROPOSAL and plan['controlled_experiment_authorized'] is False and
        type(plan['generation_requests_authorized']) is int and plan['generation_requests_authorized']==0 and
        type(plan['scoring_cells_authorized']) is int and plan['scoring_cells_authorized']==0 and
        plan['training_authorized'] is False,'new_fit_cannot_authorize_controlled_experiment')


def approval(plan,identity,when):
    a=frozen.approval(plan,identity,when)
    a.update(schema='arabicprm-new-followup-fit-approval-v4.9.2',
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
    validate_plan(plan,capsule()[0])
    setup.write_new(root/'execution_claim.json',contract.record(plan,approved,report.name))
    setup.write_new(report/'approval_private.json',approved)
    Ledger(report/'ledger',plan,create=True)


def fit_files(report):
    # Completion seals precede share_status and the receipt itself. Include all
    # worker bytes/logs, code, device report, claims and immutable ledger files.
    return {name:value for name,value in setup.environment_files(report).items()
        if name not in ('share_status.json','completion_receipt_private.json')}


def seal_completion(root,report,plan):
    Ledger(report/'ledger',plan).complete()
    evidence={'schema':'arabicprm-fit-completion-evidence-v4.9.2','plan_sha256':digest(plan),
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
    contract.validate(load(root/'execution_claim.json'),plan,a,report.name)
    evidence=load(report/'completion_receipt_private.json')
    check(load(root/'completion_anchor.json')=={'report_id':report.name,
        'receipt_sha256':setup.sha(report/'completion_receipt_private.json'),'plan_sha256':digest(plan)},
        'completed_fit_anchor_changed')
    check(evidence=={'schema':'arabicprm-fit-completion-evidence-v4.9.2','plan_sha256':digest(plan),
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
    frozen.stage(report,data);setup.write_new(report/'code/checkpoint_claim_release.json',release)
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
    p.add_argument('--self-check',action='store_true')
    p.add_argument('--execute-prepared-plan',metavar='NEW_APPROVED_PLAN_SHA256')
    args=p.parse_args(argv);release,data=capsule()
    if args.self_check:
        print('CLAIM REPAIR CAPSULE VERIFIED:',digest(release),'; zero model operations.');return 0
    frozen.real_guard()
    parent=setup.outside_git(Path(os.environ['LOCALAPPDATA'])/'ArabicPRM')
    root=setup.outside_git(parent/NAMESPACE);root.mkdir(exist_ok=True)
    if (root/'execution_claim.json').exists():
        old=load(root/'execution_claim.json');rid=old.get('report_id')
        check(type(rid) is str and len(rid)==32 and all(c in '0123456789abcdef' for c in rid),
              'existing_claim_report_boundary')
        report=setup.no_links(root/'reports'/rid)
        plan=load(report/'plan_private.json');validate_plan(plan,release)
        approved=load(report/'approval_private.json');validate_approval(approved,plan)
        contract.validate(old,plan,approved,rid)
        Ledger(report/'ledger',plan).read();verify_original(plan['context_private'])
        if (root/'completion_anchor.json').exists() or (report/'completion_receipt_private.json').exists():
            verified_fit(report)
        print('EXISTING v4.9.2 CLAIM: report-only; NO operation repeated.')
        print('Share ONLY:',report/'share_status.json');return 0
    if args.execute_prepared_plan is not None:
        identity=args.execute_prepared_plan
        check(type(identity) is str and len(identity)==64 and
            all(c in '0123456789abcdef' for c in identity) and identity!=CLOSED_PLAN,
            'new_exact_plan_authorization_required')
        matches=[]
        for path in (root/'reports').glob('*/plan_private.json'):
            path=setup.no_links(path)
            if digest(load(path))==identity:matches.append(path.parent)
        check(len(matches)==1,'one_exact_prepared_plan_required')
        source=matches[0];plan=load(source/'plan_private.json');validate_plan(plan,release)
        check(Path(sys.executable).resolve()==setup.no_links(plan['runtime_private']['python_private']),
              'actual_approved_interpreter_required')
        share=load(source/'share_status.json')
        check(share['status']=='preparation_complete_zero_new_model_operations' and
            share['plan_sha256']==identity and share['release_sha256']==digest(release),
            'reviewed_preparation_required')
        check(load(source/'request_PENDING.json')==pending(plan),'pending_request_changed')
        snapshot=setup.environment_files(source)
        verify=lambda:(verify_original(plan['context_private']),
            check(setup.environment_files(source)==snapshot,'prepared_report_changed'),
            frozen.verify_environment(plan['runtime_private']),frozen.verify_models(plan['models_private']),
            check(backend.projection.inspect_installed(plan['runtime_private'])==
                load(source/'projection_preparation_private.json'),'installed_source_evidence_changed'))
        verify()
        report=root/'reports'/uuid.uuid4().hex;report.mkdir(exist_ok=False)
        for name in ('plan_private.json','projection_preparation_private.json'):
            with (report/name).open('xb') as stream:stream.write((source/name).read_bytes())
        setup.write_new(report/'prepared_origin_private.json',{'report_private':str(source),'files':snapshot})
        result=consent(root,report,plan,release,data,verifier=verify)
        return 0 if result['model_fit_demonstrated'] else 2 if result['status']=='cancelled_zero_new_model_operations' else 1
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
        setup.write_new(report/'request_PENDING.json',pending(plan))
        status(report,plan,'preparation_complete_zero_new_model_operations')
        return 0
    except (Exception,KeyboardInterrupt) as exc:
        if not (report/'share_status.json').exists():
            setup.write_new(report/'preparation_failure_private.json',{'type':type(exc).__name__,'error_private':str(exc)})
            status(report,plan,'preparation_stopped_zero_new_model_operations',error=safe_error(exc))
        return 1


def pending(plan):
    return {'plan_sha256':digest(plan),'approved':False,'approved_by':None,'approved_at_utc':None,
        'new_model_reservations_authorized':0,'proposed_limits':dict(LIMITS),
        'controlled_experiment_authorized':False}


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
           str(report / 'code/checkpoint_fit_worker_v4_9_2.py'), str(report)]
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
        'v4_9_preparation_history_changed','existing_followup_claim_preserved_no_retry',
        'new_worker_claim_mismatch','closed_worker_log_unavailable','closed_worker_claim_mismatch_not_observed',
        'closed_fit_identity_changed','closed_claim_changed','closed_failure_has_spent_reservations',
        'closed_failure_not_the_reported_zero_operation_attempt','closed_failure_has_later_execution_evidence',
        'closed_v4_9_1_records_changed','v4_9_2_preparation_history_changed'}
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
    value = {'schema': 'arabicprm-followup-fit-share-v4.9.2', 'status': state,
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
        'previous_closed_fit_plan_sha256':CLOSED_PLAN,'previous_closed_fit_release_sha256':CLOSED_RELEASE,
        'previous_closed_claim_preserved':True if plan else None,
        'previous_worker_claim_mismatch_observed':True if plan else None,
        'execution_requires_new_plan_authorization':True,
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
