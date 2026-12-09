"""Single new-claim fit worker. Never run from CI or without real local consent."""
import hashlib
import json
import os
from pathlib import Path
import sys
import warnings


def main():
    if os.environ.get('CI') or os.environ.get('GITHUB_ACTIONS') or sys.platform!='win32':
        raise SystemExit('New checkpoint fit worker is Windows-only and BLOCKED IN CI')
    if len(sys.argv)!=2 or not os.environ.get('ARABICPRM_FIT_TOKEN'):
        raise SystemExit('Use the NEW separately consented bounded-fit launcher')
    report=Path(sys.argv[1]).absolute();sys.dont_write_bytecode=True
    sys.path.insert(0,str(report/'code'))
    import checkpoint_fit_v4_9_1 as fit
    import checkpoint_backend_v4_9_1 as backend
    import gpu_fit_worker_v4_7 as protocol
    fit.frozen.real_guard()
    release,_=fit.capsule();plan=fit.load(report/'plan_private.json');fit.validate_plan(plan,release)
    approved=fit.load(report/'approval_private.json');fit.validate_approval(approved,plan)
    root=fit.setup.outside_git(Path(os.environ['LOCALAPPDATA'])/'ArabicPRM'/fit.NAMESPACE)
    fit.check(report.parent.parent==root,'new_worker_claim_boundary')
    fit.check(fit.load(root/'execution_claim.json')=={'schema':'arabicprm-new-followup-fit-claim-v4.9',
        'plan_sha256':fit.digest(plan),'approval_sha256':fit.digest(approved),'report_id':report.name,
        'parent_failed_plan_sha256':plan['parent_failed_plan_sha256']},'new_worker_claim_mismatch')
    token=os.environ.pop('ARABICPRM_FIT_TOKEN')
    fit.check(fit.load(report/'worker_authorization_private.json')=={
        'plan_sha256':fit.digest(plan),'token_sha256':hashlib.sha256(token.encode()).hexdigest()},
        'new_worker_session_invalid')
    fit.verify_original(plan['context_private'])
    fit.frozen.verify_models(plan['models_private'])
    fit.setup.write_new(report/'worker_started.json',{'plan_sha256':fit.digest(plan)})
    backend.install_runtime_guard(report)
    def capture(message,category,filename,lineno,file=None,line=None):
        print('FIT WARNING '+json.dumps({'category':category.__name__,'message':str(message)},
              ensure_ascii=True),flush=True)
    warnings.showwarning=capture;warnings.simplefilter('always')
    engine=backend.Engine(plan['legacy_model_plan_private'])
    ledger=fit.Ledger(report/'ledger',plan)
    def request(op,payload):
        protocol.event('reserve',operation=op,payload=payload)
        line=sys.stdin.readline(4096)
        fit.check(line and len(line)<4096,'new_parent_grant_missing')
        grant=json.loads(line);fit.check(set(grant)=={'grant'},'new_parent_grant_invalid')
        return grant['grant']
    try:
        engine.imports_and_device()
        fit.check(fit.load(report/'gaudi_projection_completed.json')=={'spec':backend.projection.SPEC},
                  'new_fit_gaudi_projection_not_completed')
        fit.setup.write_new(report/'device_private.json',engine.device)
        # The exact old orchestration reserves and witnesses every operation
        # before calling this versioned Engine's shared strict loader/forwards.
        protocol.execute(engine,ledger,request=request)
        engine.close()
        fit.frozen.verify_models(plan['models_private'])
        protocol.event('complete');return 0
    except BaseException as exc:
        protocol.event('failure',error_type=type(exc).__name__,error_private=str(exc));return 1
    finally:
        engine.close()


if __name__=='__main__':sys.exit(main())
