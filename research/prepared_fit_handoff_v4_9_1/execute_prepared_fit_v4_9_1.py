"""Invoke the unchanged v4.9.1 controller with the owner's exact prepared plan.

No plan regeneration or download. Default CLI requires an explicit mode; model
execution remains behind the controller's final local typed confirmation.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import struct
import sys
import uuid

PLAN_SHA='6147edb6e3c842f67a01463d0b23c061f1c5fa60ba370bba650583ef8e09c60a'
RELEASE_SHA='c5e93b9872b13053b217c8dc20813081b4cf2538a3256184b69c510910fa2628'
CAPSULE_SHA='3779eb9651eb38bc83292bba740cafae91878a3eb55e71511287b6b705e372f3'
READY_REPORT_SHA='3cfc7a365eaedd8965a6e7f9b8784147fc9a25d8890903df556613635cd83453'


def check(value,message):
    if not value:raise ValueError(message)


def guard():
    check(not os.environ.get('CI') and not os.environ.get('GITHUB_ACTIONS'),
          'PREPARED PLAN EXECUTION BLOCKED IN CI; zero model operations')
    check(sys.platform=='win32','Windows laptop only')
    import ctypes
    check(not ctypes.windll.shell32.IsUserAnAdmin(),'Use non-Administrator PowerShell')


def load_controller(capsule):
    capsule=Path(capsule).absolute()
    check(not str(capsule).startswith(('\\\\','//')),'Local capsule required')
    check(all(not p.is_symlink() and not getattr(p.lstat(),'st_file_attributes',0)&0x400
        for p in [capsule,*capsule.parents]),'Capsule reparse/symlink rejected')
    check(hashlib.sha256(capsule.read_bytes()).hexdigest()==CAPSULE_SHA,'Existing capsule bytes differ; stop')
    check('checkpoint_fit_v4_9_1' not in sys.modules,'Controller already imported; stop')
    sys.path.insert(0,str(capsule))
    import checkpoint_fit_v4_9_1 as fit
    check(fit.__loader__.archive==str(capsule),'Controller must come from the verified capsule')
    release,data=fit.capsule()
    check(fit.digest(release)==RELEASE_SHA,'Approved release changed; stop')
    return fit,release,data


def inspect_prepared(fit,release):
    root=fit.setup.outside_git(Path(os.environ['LOCALAPPDATA'])/'ArabicPRM'/fit.NAMESPACE)
    check(not (root/'execution_claim.json').exists(),'Existing follow-up claim preserved; no retry or new allowance')
    matches=[]
    for p in sorted((root/'reports').glob('*/plan_private.json')):
        p=fit.setup.no_links(p)
        value=fit.load(p)
        if fit.digest(value)==PLAN_SHA:matches.append((p.parent,value))
    check(len(matches)==1,'Exactly one existing approved prepared plan required; no regeneration')
    source,plan=matches[0];fit.validate_plan(plan,release)
    check(fit.setup.sha(source/'share_status.json')==READY_REPORT_SHA,'Reviewed preparation report changed; stop')
    share=fit.load(source/'share_status.json')
    check(share['plan_sha256']==PLAN_SHA and share['release_sha256']==RELEASE_SHA and
        share['status']=='preparation_complete_zero_new_model_operations' and
        all(share[k] is True for k in ('installed_source_matches_approved_wheel',
            'installed_source_matches_installation_manifest','ledger_integrity','preparation_is_model_free')) and
        all(share[k] is False for k in ('active_experiment_budget','experiment_authorized',
            'installed_packages_modified','old_claim_reopened','model_fit_demonstrated')) and
        all(type(share[k]) is int and share[k]==0 for k in ('reservations_consumed','operations_dispatched',
            'generation_requests','benchmark_scoring_cells')),'Reviewed preparation state or scope differs')
    expected={'plan_sha256':PLAN_SHA,'approved':False,'approved_by':None,'approved_at_utc':None,
        'new_model_reservations_authorized':0,'proposed_limits':dict(fit.LIMITS),'controlled_experiment_authorized':False}
    check(fit.load(source/'request_PENDING.json')==expected,'Pending request changed; do not activate it')
    runtime=plan['runtime_private']
    executable=fit.setup.no_links(runtime['python_private']);destination=fit.setup.no_links(runtime['destination_private'])
    check(executable==destination/'Scripts/python.exe','Approved interpreter location differs')
    manifest=fit.setup.no_links(runtime['installed_manifest_path_private'])
    check(fit.setup.sha(manifest)==runtime['installed_manifest_sha256'],'Original installation manifest changed')
    check(fit.load(manifest)['Scripts/python.exe']=={'sha256':fit.setup.sha(executable),'bytes':executable.stat().st_size},
          'Approved interpreter bytes changed')
    for name,expected_sha in runtime['base_identity_private']['bootstrap_files_sha256'].items():
        check(fit.setup.sha(fit.setup.no_links(name))==expected_sha,'Approved base Python/bootstrap bytes changed')
    return root,source,plan,fit.setup.environment_files(source)


def verify(fit,source,plan,snapshot):
    check(fit.digest(plan)==PLAN_SHA and plan['release_sha256']==RELEASE_SHA,'Approved plan identity changed')
    check(fit.setup.environment_files(source)==snapshot,'Prepared report files changed; stop')
    fit.verify_original(plan['context_private'])
    fit.frozen.verify_environment(plan['runtime_private'])
    fit.frozen.verify_models(plan['models_private'])
    check(fit.backend.projection.inspect_installed(plan['runtime_private'])==
        fit.load(source/'projection_preparation_private.json'),'Installed-source evidence changed')


def execute(fit,release,data,*,confirm=input,consent=None):
    root,source,plan,snapshot=inspect_prepared(fit,release)
    check(Path(sys.executable).absolute()==Path(plan['runtime_private']['python_private']).absolute() and
        sys.version_info[:3]==(3,11,9) and struct.calcsize('P')==8,'Use the exact approved Python 3.11.9 x64 interpreter')
    verify(fit,source,plan,snapshot)
    # New output directory only. Exact original plan bytes are preserved, not regenerated.
    report=root/'reports'/uuid.uuid4().hex;report.mkdir(exist_ok=False)
    for name in ('plan_private.json','projection_preparation_private.json'):
        with (report/name).open('xb') as f:f.write((source/name).read_bytes())
    fit.setup.write_new(report/'prepared_origin_private.json',{'prepared_report_private':str(source),
        'prepared_files':snapshot,'plan_sha256':PLAN_SHA,'release_sha256':RELEASE_SHA,
        'handoff_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()})
    with (report/'execution_handoff_private.py').open('xb') as f:f.write(Path(__file__).read_bytes())
    print('Approved plan:',PLAN_SHA);print('Unchanged core release:',RELEASE_SHA)
    print('NEW execution report:',report)
    try:
        result=(consent or fit.consent)(root,report,plan,release,data,confirm=confirm,
            verifier=lambda:verify(fit,source,plan,snapshot))
        if result['model_fit_demonstrated']:
            fit.verified_fit(report)
            return 0
        return 2 if result['status']=='cancelled_zero_new_model_operations' else 1
    except (Exception,KeyboardInterrupt) as exc:
        if not (report/'share_status.json').exists():
            fit.setup.write_new(report/'handoff_failure_private.json',{'type':type(exc).__name__,'error_private':str(exc)})
            fit.status(report,plan,'execution_stopped_preserve_records',error=fit.safe_error(exc))
        raise


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    g=p.add_mutually_exclusive_group(required=True);g.add_argument('--inspect-only',action='store_true');g.add_argument('--execute-approved-plan',action='store_true')
    p.add_argument('--capsule',type=Path,required=True);args=p.parse_args(argv)
    guard();fit,release,data=load_controller(args.capsule)
    if args.inspect_only:
        _,source,plan,snapshot=inspect_prepared(fit,release)
        print(json.dumps({'python_private':plan['runtime_private']['python_private'],
            'prepared_report_private':str(source),'plan_sha256':PLAN_SHA,'release_sha256':RELEASE_SHA}))
        return 0
    return execute(fit,release,data)


if __name__=='__main__':
    try:raise SystemExit(main())
    except (Exception,KeyboardInterrupt) as exc:
        print('STOPPED; preserve all records; no automatic retry:',str(exc),file=sys.stderr);raise SystemExit(1)
