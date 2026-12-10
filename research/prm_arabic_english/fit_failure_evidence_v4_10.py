"""Read CLOSED fit evidence; preserve causes for a future authorized load.

No generation, model import/loading, scoring, approval, reservation or retry CLI.
"""
import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import re
import sys
import traceback
import uuid
import zipfile

PLAN='bf6eb9ef078346e0d0216b11f5628f2af7125e007d725ab8da63992233429fe5'
RELEASE='27ff7bfc1b1b61288d740dca2d0e1c210015921904de4250faed6fd876d33f88'
CAPSULE='ec8f69159bbe6d16d88cdf4f4c3d8c97f8138477d298d7b0147b7628ff5a2783'
NAMESPACE='fit-retained-error-review-v4-10'
CLOSED_NAMES=frozenset(('gpu-fit-initial','gpu-fit-followup-v4-9','gpu-fit-followup-v4-9-2'))
SAFE_TYPES=frozenset(('OSError','RuntimeError','PermissionError','ValueError','UnicodeDecodeError',
    'UnpicklingError','EOFError','FileNotFoundError','ImportError','ModuleNotFoundError',
    'AttributeError','TypeError','KeyError','OutOfMemoryError','KeyboardInterrupt','ExceptionGroup'))
MARKERS={
    'generic_transformers_checkpoint_wrapper':('unable to load weights from pytorch checkpoint file',),
    'weights_only_restriction_reported':('weights only load failed','weightsunpickler error','unsupported global:'),
    'archive_parse_error_reported':('failed finding central directory','invalid header or archive is corrupted'),
    'cuda_oom_reported':('cuda out of memory','cuda error: out of memory'),
    'process_denial_reported':('startup_process_creation_denied_no_launch','network/process creation blocked during synthetic fit'),
    'network_denial_reported':('startup_network_access_denied',),
    'write_denial_reported':('write outside new fit report blocked','verified capsule is read-only'),
    'file_missing_reported':('no such file or directory','the system cannot find the file specified'),
}


def check(value,message):
    if not value:raise ValueError(message)


def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,ensure_ascii=True,
        separators=(',',':'),allow_nan=False).encode('ascii')).hexdigest()


def safe_type(value):return value if value in SAFE_TYPES else 'other_private_type'


def signals(messages):
    text='\n'.join(str(s) for s in messages).lower()
    return sorted(name for name,patterns in MARKERS.items() if any(p in text for p in patterns))


def exception_graph(exc,limit=16):
    """Private bounded cause AND context graph, including suppressed contexts."""
    pending=[exc];seen={};nodes=[];truncated=False
    while pending:
        current=pending.pop(0)
        if id(current) in seen:continue
        if len(nodes)>=limit:truncated=True;break
        index=len(nodes);seen[id(current)]=index
        frames=[{'filename_private':f.filename,'line':f.lineno,'function':f.name}
            for f in traceback.extract_tb(current.__traceback__,limit=32)]
        node={'id':index,'type_private':type(current).__name__,'message_private':str(current)[:8192],
            'suppress_context':bool(current.__suppress_context__),'frames_private':frames}
        nodes.append(node)
        for name in ('__cause__','__context__'):
            child=getattr(current,name,None)
            if isinstance(child,BaseException):pending.append(child);node[name+'_object_id_private']=id(child)
        for child in getattr(current,'exceptions',()):
            if isinstance(child,BaseException):
                pending.append(child);node.setdefault('group_object_ids_private',[]).append(id(child))
    for node in nodes:
        for name in ('__cause__','__context__'):
            key=name+'_object_id_private'
            if key in node:node[name]=seen.get(node.pop(key),'not_captured_due_to_limit')
        if 'group_object_ids_private' in node:
            node['group_children']=[seen.get(key,'not_captured_due_to_limit')
                for key in node.pop('group_object_ids_private')]
    return {'kind':'bounded_private_exception_graph_v4_10','nodes':nodes,'truncated':truncated,
        'raw_python_exception_objects_not_serialized':True}


def observe_one_authorized_load(call,report):
    """Optional future worker hook; CALLER must already reserve the operation.

    Calls exactly once. No model operation or CLI uses this hook in this release.
    It never repairs, retries or weakens weights_only/process/network guards.
    """
    report=Path(report)
    check(report.is_dir() and not any(p.name in CLOSED_NAMES for p in (report,*report.parents)),
          'new_authorized_report_required_never_write_closed_history')
    try:return call()
    except BaseException as exc:
        try:
            evidence=exception_graph(exc)
            with (report/'load_exception_private.json').open('x',encoding='utf-8') as stream:
                json.dump(evidence,stream,ensure_ascii=True,sort_keys=True,indent=2)
        except Exception as recording:
            if hasattr(exc,'add_note'):exc.add_note('Private cause capture failed: '+type(recording).__name__)
        raise


def resource(name):return __loader__.get_data(str(Path(__file__).with_name(name)))


def verify_source(raw):
    check(hashlib.sha256(raw).hexdigest()==CAPSULE,'approved_source_capsule_changed')
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        release=json.loads(z.read('checkpoint_claim_release.json'))
        check(digest(release)==RELEASE,'approved_source_release_changed')
        for name,expected in release['files'].items():
            check(hashlib.sha256(z.read(name)).hexdigest()==expected,'approved_source_member_changed')
    return release


def load_controller(capsule):
    capsule=Path(capsule).absolute();verify_source(capsule.read_bytes())
    check('checkpoint_fit_v4_9_2' not in sys.modules,'controller_already_imported')
    sys.path.insert(0,str(capsule))
    import checkpoint_fit_v4_9_2 as fit
    check(fit.__loader__.archive==str(capsule) and fit.digest(fit.capsule()[0])==RELEASE,
          'verified_readonly_controller_required')
    return fit


def retained(root,fit):
    """Reuse the ACTUAL frozen approval, claim and immutable ledger validators."""
    root=fit.setup.no_links(Path(root))
    check(root.name==fit.NAMESPACE,'closed_namespace_required')
    before=fit.setup.environment_files(root)
    claim=fit.load(root/'execution_claim.json');rid=claim.get('report_id')
    check(type(rid) is str and re.fullmatch('[0-9a-f]{32}',rid),'closed_report_identity_invalid')
    report=fit.setup.no_links(root/'reports'/rid)
    plan=fit.load(report/'plan_private.json');fit.validate_plan(plan,fit.capsule()[0])
    check(fit.digest(plan)==PLAN and plan['release_sha256']==RELEASE,'closed_plan_identity_changed')
    approved=fit.load(report/'approval_private.json');fit.validate_approval(approved,plan)
    fit.contract.validate(claim,plan,approved,rid)
    rows=fit.Ledger(report/'ledger',plan).read()
    check(len(rows)==2 and [r['operation'] for r in rows]==['tokenizer_load','base_load'],
          'expected_closed_two_reservation_failure_required')
    first=fit.load(report/'ledger/00-outcome.json')['result']
    failed=fit.load(report/'ledger/01-outcome.json')['result']
    check(first['status']=='ok' and failed['status']=='failed','closed_operation_outcomes_changed')
    share=fit.load(report/'share_status.json')
    check(share['schema']=='arabicprm-followup-fit-share-v4.9.2' and
        share['status']=='new_fit_failed_or_interrupted_preserve_both_claims' and
        share['plan_sha256']==PLAN and share['release_sha256']==RELEASE and
        share['reservations_consumed']==share['operations_dispatched']==2 and
        share['ledger_integrity'] is True and share['model_fit_demonstrated'] is False and
        share['old_claim_reopened'] is False and share['active_experiment_budget'] is False,
        'closed_failure_status_changed')
    projection=fit.load(report/'projection_preparation_private.json')
    check(projection['source_sha256']==fit.backend.projection.SOURCE_SHA256 and
        projection['matches_approved_wheel'] is True and projection['matches_installation_manifest'] is True and
        share['installed_source_sha256']==projection['source_sha256'] and
        share['installed_source_matches_approved_wheel'] is True and
        share['installed_source_matches_installation_manifest'] is True,
        'retained_installed_source_evidence_changed')
    fit.verify_original(plan['context_private'])
    messages=[failed.get('error_private','')];types=[safe_type(failed.get('error_type'))]
    log=report/'worker_private.log';trace_types=[]
    if log.exists():
        check(log.stat().st_size<=16*1024**2,'retained_log_too_large')
        text=log.read_text(encoding='utf-8',errors='replace');messages.append(text)
        trace_types=[safe_type(m.rsplit('.',1)[-1]) for m in re.findall(r'(?m)^([A-Za-z_][A-Za-z0-9_.]*(?:Error|Exception)):',text)]
    denials=[]
    allowed_events={'subprocess.Popen','os.system','os.posix_spawn','os.posix_spawnp','os.spawn',
        'os.exec','os.fork','os.forkpty','os.startfile','os.startfile/2',
        'socket.connect','socket.getaddrinfo','socket.bind','socket.gethostbyname',
        'socket.gethostbyname_ex','socket.gethostbyaddr','socket.sendto','socket.sendmsg','model_file_access'}
    for path in sorted((report/'denied_actions_private').glob('*.json')):
        row=fit.load(path)
        if row.get('event') not in allowed_events:continue
        groups=[]
        for frame in row.get('frames_private',[]):
            module=frame.get('module_private','')
            for group in ('torch','transformers','bitsandbytes','platform','subprocess'):
                if (module==group or module.startswith(group+'.')) and group not in groups:groups.append(group)
        denials.append({'event':row['event'],'exception':safe_type(row.get('exception')),'caller_groups':groups})
    captured=report/'load_exception_private.json'
    graph=fit.load(captured) if captured.exists() else None
    if graph:
        for node in graph.get('nodes',[]):
            types.append(safe_type(node.get('type_private')));messages.append(node.get('message_private',''))
    codes=signals(messages)
    check(before==fit.setup.environment_files(root),'closed_evidence_changed_during_readonly_inspection')
    public={'schema':'arabicprm-retained-fit-failure-review-v4.10',
        'status':'retained_loader_signals_found_needs_review' if denials or
            any(x!='generic_transformers_checkpoint_wrapper' for x in codes) or
            any(t!='OSError' for t in trace_types) or graph else 'underlying_exception_not_retained_in_available_artifacts',
        'failed_plan_sha256':PLAN,'failed_release_sha256':RELEASE,
        'reservations_consumed':2,'operations_dispatched':2,'ledger_integrity_verified':True,
        'completed_tokenizer_loads':1,'completed_condition_loads':0,'completed_forwards':0,
        'error_types':sorted(set(types)),'traceback_error_types':sorted(set(trace_types)),
        'reported_signals':codes,'denied_actions':denials,'exception_graph_retained':bool(graph),
        'root_cause_established':False,'TensorFlow_format_established':False,
        'checkpoint_corruption_established':False,'out_of_memory_established':False,
        'closed_evidence_preserved':True,'closed_snapshot_sha256':fit.digest(before),
        'new_model_operations':0,'model_tensor_reads':0,'generation_requests':0,'scoring_cells':0,
        'claim_reopened':False,'active_budget_created':False,'automatic_retry_allowed':False}
    private={'failed_report_private':str(report),'messages_private':messages,
        'closed_input_files':before,'exception_graph_private':graph}
    return public,private


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--self-check',action='store_true')
    args=p.parse_args(argv);raw=resource('approved_runtime_v4_9_2.pyz');verify_source(raw)
    if args.self_check:
        print('READONLY FAILURE SOURCE VERIFIED; zero model operations.');return 0
    check(not os.environ.get('CI') and not os.environ.get('GITHUB_ACTIONS'),
          'READONLY FIT FAILURE INSPECTION BLOCKED IN CI; zero model operations.')
    check(sys.platform=='win32','local_windows_evidence_required')
    parent=Path(os.environ['LOCALAPPDATA'])/'ArabicPRM'
    # Existing frozen helper provides link/Git-boundary checks without ML imports.
    root=parent/NAMESPACE
    check(not str(root).startswith(('\\\\','//')),'local_private_output_required')
    for directory in (root,*root.parents):
        check(not directory.is_symlink() and not (directory/'.git').exists() and
            (not directory.exists() or not getattr(directory.stat(),'st_file_attributes',0)&0x400),
            'private_output_boundary_invalid')
    report=root/'reports'/uuid.uuid4().hex;report.mkdir(parents=True,exist_ok=False)
    source=report/'source';source.mkdir()
    capsule=source/'approved-runtime.pyz';capsule.write_bytes(raw)
    try:
        fit=load_controller(capsule)
        share,private=retained(parent/fit.NAMESPACE,fit)
    except Exception as exc:
        share={'schema':'arabicprm-retained-fit-failure-review-v4.10','status':'retained_evidence_unavailable_or_invalid',
            'error_type':safe_type(type(exc).__name__),'root_cause_established':False,
            'new_model_operations':0,'model_tensor_reads':0,'claim_reopened':False,'active_budget_created':False}
        private={'error_private':str(exc),'traceback_private':traceback.format_exc()}
    for name,value in (('share_status.json',share),('report_private.json',private)):
        with (report/name).open('x',encoding='utf-8') as stream:json.dump(value,stream,ensure_ascii=True,sort_keys=True,indent=2)
    print('STATUS:',share['status']);print('Share ONLY:',report/'share_status.json')
    print('Old claims and two spent reservations preserved. No model load or retry performed.')
    try:os.startfile(str(report))
    except OSError:pass
    return 1 if share['status']=='retained_evidence_unavailable_or_invalid' else 0


if __name__=='__main__':
    try:sys.exit(main())
    except (Exception,KeyboardInterrupt) as exc:
        print('READONLY INSPECTION STOPPED:',type(exc).__name__,file=sys.stderr);sys.exit(1)
