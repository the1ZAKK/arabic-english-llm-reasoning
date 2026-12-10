"""Prepare one separately authorized base-load cause diagnostic, never scoring.

Default is read-only preparation. The failed seven-operation claim is CLOSED.
The new optional operation is ONE base condition load including startup and
original-head restore; no tokenizer, adapter, forward, generation or retry.
"""
import argparse
import base64
from datetime import datetime,timezone
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import uuid

# -I omits a plain script's directory; stage imports must still resolve to this
# verified capsule, as in the original worker bootstrap.
sys.path.insert(0,str(Path(__file__).parent))
import fit_failure_evidence_v4_10 as evidence

NAMESPACE='base-load-cause-v4-11'
CLOSED_SNAPSHOT='55f0b09fb8d0ca495f2a8f812c9bd6a8bdd545b24f839ff50f6b1e7d2b5a22a6'
BASE='4ed8712eb1589725bc27a74a0161ef48404bdb131ef752b567fe555dde028870'
OPERATION='one_base_condition_load_with_startup'
LIMITS={'new_reservations':1,'base_condition_loads':1,'max_seconds':600,
    'tokenizer_loads':0,'adapted_condition_loads':0,'forwards':0,'generation_requests':0,
    'scoring_cells':0,'training_steps':0,'model_downloads':0,'automatic_retries':0}
FILES=('approved_runtime_v4_9_2.pyz','fit_failure_evidence_v4_10.py','base_load_diagnostic_v4_11.py')
digest=evidence.digest;check=evidence.check


def resource(name):
    try:return __loader__.get_data(str(Path(__file__).with_name(name)))
    except (AttributeError,OSError):
        root=Path(__file__).resolve().parents[2]
        if name=='release.json':return (root/'research/base_load_v4_11/release.json').read_bytes()
        if name=='approved_runtime_v4_9_2.pyz':
            path=root/'research/checkpoint_claim_v4_9_2/prepare_arabicprm_checkpoint_fit_windows_v4_9_2.cmd'
            raw=path.read_bytes()
            check(hashlib.sha256(raw).hexdigest()=='6b302e80e1534ec87f3983c3b6011d663a3a61ffcaf4497ac163c871bad3a533','frozen_capsule_launcher_changed')
            return base64.b64decode(b''.join(line.split()[-1] for line in raw.splitlines()
                if line.startswith(b'rem ARABICPRM-CLAIM-CAPSULE ')),validate=True)
        check(name in FILES,'unexpected_resource')
        return (root/'research/prm_arabic_english'/name).read_bytes()


def capsule():
    release=json.loads(resource('release.json'))
    check(release['schema']=='arabicprm-one-base-load-release-v4.11' and
        set(release['files'])==set(FILES),'release_contract_changed')
    data={n:resource(n) for n in FILES}
    for name,raw in data.items():check(hashlib.sha256(raw).hexdigest()==release['files'][name],'release_source_changed')
    evidence.verify_source(data['approved_runtime_v4_9_2.pyz'])
    return release,data


def proposal(release):
    return {'schema':'arabicprm-one-base-load-plan-v4.11',
        'scope':'one_new_base_condition_load_for_private_exception_capture_not_old_fit_resume',
        'release_sha256':digest(release),'failed_plan_sha256':evidence.PLAN,
        'failed_release_sha256':evidence.RELEASE,'closed_snapshot_sha256':CLOSED_SNAPSHOT,
        'base_bundle_sha256':BASE,'operation':OPERATION,'limits':dict(LIMITS),
        'loader':'unchanged checkpoint_backend_v4_9_1.Engine.load_condition(False)',
        'runtime':'exact interpreter and installed-file manifest bound by the failed plan',
        'original_base_head_restore_included':True,'historical_A002_H002_pairing_verified':False,
        'process_and_network_allowed':False,'weights_only':True,'old_claim_reopened':False,
        'controlled_experiment_authorized':False,'separate_local_approval_required':True}


def approval(plan,identity,when):
    check(type(identity) is str and bool(identity.strip()),'actual_identity_required')
    moment=datetime.fromisoformat(when)
    check(moment.tzinfo is not None and moment<=datetime.now(timezone.utc),'actual_approval_time_required')
    return {'schema':'arabicprm-one-base-load-approval-v4.11','approved':True,
        'approved_by_private':identity,'approved_at_utc':when,'plan_sha256':digest(plan),
        'release_sha256':plan['release_sha256'],'limits':dict(LIMITS),
        'scope':plan['scope'],'old_claim_reopened':False,'controlled_experiment_authorized':False}


def validate_approval(value,plan):
    check(digest(value)==digest(approval(plan,value['approved_by_private'],value['approved_at_utc'])),'approval_scope_or_identity_changed')


def claim_record(plan,approved,rid):
    validate_approval(approved,plan)
    check(type(rid) is str and re.fullmatch('[0-9a-f]{32}',rid),'report_identity_invalid')
    return {'schema':'arabicprm-one-base-load-claim-v4.11','report_id':rid,
        'plan_sha256':digest(plan),'approval_sha256':digest(approved),'operation':OPERATION}


def record(path,value):
    # Exact old create-only, fsynced writer. No reset or overwrite API.
    with Path(path).open('x',encoding='utf-8') as stream:
        json.dump(value,stream,ensure_ascii=True,sort_keys=True,indent=2)
        stream.flush();os.fsync(stream.fileno())


class OneLoadLedger:
    def __init__(self,path,plan,create=False):
        self.path=Path(path);self.plan=plan
        if create:
            self.path.mkdir(exist_ok=False);(self.path/'mirror').mkdir()
            record(self.path/'identity.json',{'plan_sha256':digest(plan),'operations':[OPERATION]})

    def read(self):
        read=lambda p:json.loads(p.read_bytes())
        check(read(self.path/'identity.json')=={'plan_sha256':digest(self.plan),'operations':[OPERATION]},'one_load_ledger_identity')
        a=self.path/'00-charge.json';b=self.path/'mirror/00-charge.json'
        allowed={'identity.json','mirror'};rows=[]
        if a.exists() or b.exists():
            check(a.exists() and b.exists(),'one_load_partial_charge')
            row=read(a)
            check(digest(row)==digest(read(b))==digest({'operation':OPERATION,'plan_sha256':digest(self.plan),'maximum_reservations':1}),'one_load_charge_changed')
            rows=[row];allowed.add(a.name)
            for name in ('dispatch.json','outcome.json'):
                p=self.path/name
                if p.exists():
                    check(read(p)['charge_sha256']==digest(row),'one_load_witness_changed');allowed.add(name)
                    check(set(read(p))==({'charge_sha256'} if name=='dispatch.json' else {'charge_sha256','result'}),
                          'one_load_witness_schema_changed')
                    if name=='outcome.json':
                        check((self.path/'dispatch.json').exists() and read(p)['result']['status'] in ('ok','failed'),'one_load_outcome_invalid')
        check({p.name for p in self.path.iterdir()}==allowed and
            {p.name for p in (self.path/'mirror').iterdir()}==({'00-charge.json'} if rows else set()),'unexpected_one_load_ledger_file')
        return rows

    def reserve(self):
        check(not self.read(),'one_load_allowance_spent_no_retry')
        value={'operation':OPERATION,'plan_sha256':digest(self.plan),'maximum_reservations':1}
        record(self.path/'00-charge.json',value);record(self.path/'mirror/00-charge.json',value)
        return digest(value)

    def dispatch(self):
        rows=self.read();check(len(rows)==1,'one_load_reservation_required')
        record(self.path/'dispatch.json',{'charge_sha256':digest(rows[0])})

    def finish(self,result):
        rows=self.read();check(len(rows)==1 and (self.path/'dispatch.json').exists() and result['status'] in ('ok','failed'),'one_load_reservation_required')
        record(self.path/'outcome.json',{'charge_sha256':digest(rows[0]),'result':result})


def callers(report):
    """Retained library/function names only; no paths, args or identities."""
    known=set(sys.stdlib_module_names)|{'torch','transformers','accelerate','bitsandbytes','numpy',
        'sympy','mpmath','safetensors','huggingface_hub','tokenizers','tqdm','psutil','filelock','packaging'}
    result=[]
    for p in sorted((Path(report)/'denied_actions_private').glob('*.json')):
        row=json.loads(p.read_bytes());event=row.get('event')
        if event not in ('socket.bind','subprocess.Popen'):continue
        frames=[]
        for f in row.get('frames_private',[]):
            module=f.get('module_private','');fn=f.get('function_private','');line=f.get('line')
            safe=bool(re.fullmatch('[A-Za-z_][A-Za-z0-9_.]{0,160}',module)) and module.split('.')[0] in known
            frames.append({'module':module if safe else 'private_other_module',
                'function':fn if safe and re.fullmatch('[A-Za-z_][A-Za-z0-9_]{0,120}',fn) else 'private_function',
                'line':line if safe and type(line) is int and 0<line<1000000 else None})
        result.append({'event':event,'recorded_frames':frames})
    return result


def context(parent,fit,*,full_environment=True):
    public,private=evidence.retained(parent/fit.NAMESPACE,fit)
    check(public['closed_snapshot_sha256']==CLOSED_SNAPSHOT,'closed_failed_evidence_changed')
    report=Path(private['failed_report_private']);old=fit.load(report/'plan_private.json')
    base=next(a for a in old['models_private']['artifacts_private'] if a['id']=='B001')
    check(base['sha256']==BASE,'original_base_identity_changed')
    if full_environment:fit.frozen.verify_environment(old['runtime_private'])
    fit.frozen.verify_models(old['models_private'])
    return old,public,callers(report)


def stage(report,data,release):
    code=report/'code';code.mkdir()
    for name,raw in data.items():
        with (code/name).open('xb') as stream:stream.write(raw)
    record(code/'release.json',release)


def load_old(report):
    release,data=capsule()
    for name,raw in data.items():check((report/'code'/name).read_bytes()==raw,'staged_source_changed')
    return evidence.load_controller(report/'code/approved_runtime_v4_9_2.pyz')


def worker_startup(report,token,fit,plan):
    root=fit.setup.outside_git(Path(os.environ['LOCALAPPDATA'])/'ArabicPRM'/NAMESPACE)
    report=fit.setup.no_links(report)
    check(report.parent==root/'reports' and report.is_dir(),'worker_report_boundary')
    check(digest(fit.load(report/'plan_private.json'))==digest(plan) and
        digest(fit.load(report/'code/release.json'))==digest(capsule()[0]),'worker_plan_or_release_changed')
    a=fit.load(report/'approval_private.json');validate_approval(a,plan)
    check(fit.load(root/'execution_claim.json')==claim_record(plan,a,report.name),'strict_one_load_claim_mismatch')
    check(type(token) is str and bool(token) and fit.load(report/'worker_authorization_private.json')=={
        'plan_sha256':digest(plan),'token_sha256':hashlib.sha256(token.encode()).hexdigest()},'worker_session_changed')
    ledger=OneLoadLedger(report/'ledger',plan)
    check(len(ledger.read())==1 and (ledger.path/'dispatch.json').is_file() and
        not (ledger.path/'outcome.json').exists(),'worker_requires_one_uncompleted_reservation')


def validate_result(result,plan):
    check(result['plan_sha256']==digest(plan) and result['operation']==OPERATION and
        result['status'] in ('ok','failed'),'worker_terminal_result_mismatch')
    keys={'plan_sha256','operation','status'}
    check((result['status']=='ok' and set(result)==keys|{'details_private'} and
           type(result['details_private']) is dict) or
          (result['status']=='failed' and set(result)==keys|{'error_type','error_private'} and
           type(result['error_type']) is str and type(result['error_private']) is str),
          'worker_terminal_schema_mismatch')


def worker(report,fit,plan):
    fit.frozen.real_guard();token=os.environ.pop('ARABICPRM_ONE_BASE_TOKEN','')
    worker_startup(report,token,fit,plan)
    old,_,_=context(report.parents[2],fit,full_environment=False)
    fit.backend.install_runtime_guard(report)  # Unchanged Gaudi, process/network/write guards.
    engine=None
    result={'plan_sha256':digest(plan),'operation':OPERATION,'status':'failed'}
    try:
        def one():
            nonlocal engine
            engine=fit.backend.Engine(old['legacy_model_plan_private'])
            record(report/'startup_stage.json',{'stage':'runtime_import_and_device'})
            engine.imports_and_device();record(report/'device_private.json',engine.device)
            record(report/'base_stage.json',{'stage':'unchanged_base_condition_load'})
            return engine.load_condition(False)
        details=evidence.observe_one_authorized_load(one,report)
        engine.close();fit.frozen.verify_models(old['models_private'])
        result.update(status='ok',details_private=details)
    except BaseException as exc:
        result.update(error_type=type(exc).__name__,error_private=str(exc))
        if not (report/'load_exception_private.json').exists():
            record(report/'load_exception_private.json',evidence.exception_graph(exc))
        try:
            if engine is not None:engine.close()
        except BaseException as close_error:
            record(report/'cleanup_exception_private.json',evidence.exception_graph(close_error))
    record(report/'worker_result_private.json',result)
    return 0 if result['status']=='ok' else 1


def run_child(report,old,plan):
    token=uuid.uuid4().hex+uuid.uuid4().hex
    record(report/'worker_authorization_private.json',{'plan_sha256':digest(plan),
        'token_sha256':hashlib.sha256(token.encode()).hexdigest()})
    scratch=report/'scratch';scratch.mkdir()
    # Exact old offline child environment plus paths inside this new report.
    import checkpoint_fit_v4_9_2 as fit
    env=fit.setup.child_env(report)
    env.update(ARABICPRM_ONE_BASE_TOKEN=token,CUBLAS_WORKSPACE_CONFIG=':4096:8',CUDA_MODULE_LOADING='LAZY',
        CUDA_CACHE_PATH=str(scratch/'cuda-cache'),TORCH_HOME=str(scratch/'torch'),
        TRITON_CACHE_DIR=str(scratch/'triton'),XDG_CACHE_HOME=str(scratch/'xdg'),HF_HUB_DISABLE_PROGRESS_BARS='1')
    cmd=[old['runtime_private']['python_private'],'-I','-B',str(report/'code/base_load_diagnostic_v4_11.py'),
        '--worker',str(report)]
    with (report/'worker_private.log').open('x',encoding='utf-8') as log:
        print('One startup/base-load reservation dispatched; private log retained. Timeout: 600 seconds.',flush=True)
        child=subprocess.Popen(cmd,cwd=report,env=env,stdout=log,stderr=subprocess.STDOUT)
        try:code=child.wait(timeout=LIMITS['max_seconds'])
        finally:
            if child.poll() is None:
                child.terminate()
                try:child.wait(timeout=10)
                except subprocess.TimeoutExpired:child.kill();child.wait(timeout=10)
    result=fit.load(report/'worker_result_private.json')
    validate_result(result,plan)
    check((code==0)==(result['status']=='ok'),'worker_terminal_exit_mismatch')
    return result


def execute(root,report,fit,plan,*,confirm=input,identity=None,when=None,guard=None,child=run_child):
    (guard or fit.frozen.real_guard)()
    root=fit.setup.outside_git(root);report=fit.setup.no_links(report)
    check(digest(plan)==digest(proposal(capsule()[0])) and root.name==NAMESPACE and report.parent==root/'reports',
        'one_load_scope_changed')
    check(not (root/'execution_claim.json').exists(),'closed_one_load_claim_preserved_no_retry')
    check(digest(fit.load(report/'plan_private.json'))==digest(plan),'prepared_plan_changed')
    print('Read-only verification of frozen history, environment and checkpoint bytes; no model load yet.',flush=True)
    old,_,_=context(root.parent,fit)
    fit.frozen.hardware_preflight()
    print('NEW SEPARATE LOCAL AUTHORIZATION: ONE base NF4 condition load including startup/original head.')
    print('Maximum one reservation; 600 seconds. ZERO tokenizer, adapter, forwards, generation, scoring, training, downloads or retries.')
    print('Previous two spent reservations and every closed claim remain unchanged.')
    print('Plan SHA256:',digest(plan));print('Release SHA256:',plan['release_sha256'])
    if confirm('Type AUTHORIZE BASE LOAD '+digest(plan)[:12]+'; anything else cancels: ')!='AUTHORIZE BASE LOAD '+digest(plan)[:12]:
        record(report/'cancellation.json',{'status':'cancelled_zero_new_operations'});return 0
    a=approval(plan,identity or fit.frozen.actual_identity(),when or datetime.now(timezone.utc).isoformat())
    record(root/'execution_claim.json',claim_record(plan,a,report.name));record(report/'approval_private.json',a)
    ledger=OneLoadLedger(report/'ledger',plan,create=True);ledger.reserve();ledger.dispatch()
    try:
        result=child(report,old,plan)
        validate_result(result,plan)
        context(root.parent,fit)
    except BaseException as exc:
        record(report/'controller_exception_private.json',evidence.exception_graph(exc))
        result={'status':'failed','error_type':type(exc).__name__,'error_private':str(exc)}
    ledger.finish(result)
    graph=fit.load(report/'load_exception_private.json') if (report/'load_exception_private.json').exists() else None
    share={'schema':'arabicprm-one-base-load-share-v4.11','status':'base_load_complete_no_forward_or_score' if result['status']=='ok' else 'one_base_load_failed_preserve_claim',
        'plan_sha256':digest(plan),'release_sha256':plan['release_sha256'],'reservations_consumed':len(ledger.read()),
        'operations_dispatched':1,'condition_load_completed':result['status']=='ok','model_fit_demonstrated':False,
        'forwards':0,'generation_requests':0,'scoring_cells':0,'old_claim_reopened':False,'active_experiment_budget':False,
        'private_exception_chain_retained':bool(graph),'error_types':sorted({evidence.safe_type(n['type_private']) for n in graph['nodes']}) if graph else [],
        'controller_exception_chain_retained':(report/'controller_exception_private.json').exists(),
        'reported_signals':evidence.signals([n['message_private'] for n in graph['nodes']]) if graph else [],
        'denied_callers':callers(report),'automatic_retry_allowed':False}
    record(report/'execution_share_status.json',share)
    print('STATUS:',share['status']);print('Share ONLY:',report/'execution_share_status.json')
    return 0 if result['status']=='ok' else 1


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--self-check',action='store_true')
    p.add_argument('--execute-prepared',type=Path);p.add_argument('--worker',type=Path)
    a=p.parse_args(argv);release,data=capsule();plan=proposal(release)
    if a.self_check:
        print('ONE BASE LOAD SOURCE VERIFIED; zero model operations. Plan:',digest(plan));return 0
    check(not os.environ.get('CI') and not os.environ.get('GITHUB_ACTIONS') and sys.platform=='win32',
        'ONE BASE LOAD REAL OPERATIONS BLOCKED IN CI/non-Windows; zero model operations')
    parent=Path(os.environ['LOCALAPPDATA'])/'ArabicPRM';root=parent/NAMESPACE
    if a.worker:
        report=a.worker;fit=load_old(report);return worker(report,fit,plan)
    if a.execute_prepared:
        report=a.execute_prepared;fit=load_old(report);return execute(root,report,fit,plan)
    check(not (root/'execution_claim.json').exists(),'closed_one_load_claim_preserved_no_retry')
    for directory in (root,*root.parents):
        check(not directory.is_symlink() and not (directory/'.git').exists() and
            (not directory.exists() or not getattr(directory.stat(),'st_file_attributes',0)&0x400),
            'new_private_output_boundary_required')
    report=root/'reports'/uuid.uuid4().hex;report.mkdir(parents=True,exist_ok=False);stage(report,data,release)
    try:
        print('PREPARATION ONLY: checking frozen history, installed-file hashes and checkpoint bytes. This may take several minutes.',flush=True)
        fit=load_old(report);fit.frozen.real_guard();old,public,frames=context(parent,fit)
    except (Exception,KeyboardInterrupt) as exc:
        record(report/'preparation_exception_private.json',evidence.exception_graph(exc))
        record(report/'share_status.json',{'schema':'arabicprm-one-base-load-preparation-v4.11',
            'status':'preparation_stopped_zero_model_operations','plan_sha256':digest(plan),
            'release_sha256':plan['release_sha256'],'error_type':evidence.safe_type(type(exc).__name__),
            'new_model_operations':0,'new_reservations_consumed':0,'active_budget_created':False})
        print('PREPARATION STOPPED; preserve every file. Share ONLY:',report/'share_status.json')
        return 1
    record(report/'plan_private.json',plan)
    record(report/'request_PENDING.json',{'approved':False,'plan_sha256':digest(plan),'authorized_operations':0})
    record(report/'share_status.json',{'schema':'arabicprm-one-base-load-preparation-v4.11',
        'status':'prepared_zero_operations_separate_authorization_required','plan_sha256':digest(plan),
        'release_sha256':plan['release_sha256'],'closed_snapshot_verified':True,
        'existing_reservations_preserved':public['reservations_consumed'],'new_reservations_consumed':0,
        'new_model_operations':0,'active_budget_created':False,'denied_callers':frames,
        'root_cause_established':False,'proposed_limits':dict(LIMITS)})
    print('PREPARATION ONLY — no new authorization or model operation.')
    print('Plan SHA256:',digest(plan));print('Release SHA256:',plan['release_sha256'])
    print('Share ONLY:',report/'share_status.json')
    print('Execution requires separately approved --execute-prepared and a final affirmative local prompt.')
    try:os.startfile(str(report))
    except OSError:pass
    return 0


if __name__=='__main__':
    try:sys.exit(main())
    except (Exception,KeyboardInterrupt) as exc:
        print('ONE BASE LOAD STOPPED:',type(exc).__name__,str(exc) if str(exc).startswith('ONE BASE LOAD') else 'private evidence preserved',file=sys.stderr)
        sys.exit(1)
