"""One separately consented library/device probe, with no model-operation path."""
import hashlib
import os
from pathlib import Path
import sys


def main():
    if os.environ.get('CI') or os.environ.get('GITHUB_ACTIONS') or sys.platform != 'win32':
        raise SystemExit('Real startup library probe is Windows-only and blocked in CI')
    if len(sys.argv) != 2 or not os.environ.get('ARABICPRM_STARTUP_PROBE_TOKEN'):
        raise SystemExit('Use the separately consented MODEL-FREE startup launcher')
    report = Path(sys.argv[1]).absolute(); sys.dont_write_bytecode = True
    sys.path.insert(0, str(report / 'code'))
    import startup_probe_v4_7_2 as probe
    import startup_policy_v4_7_1 as policy
    import startup_projection_v4_7_2 as projection
    import gpu_fit_worker_v4_7 as old_worker
    fit = probe.frozen
    fit.real_guard()
    release, _, _ = probe.capsule()
    plan = fit.load(report / 'startup_plan_private.json'); probe.validate_plan(plan, release)
    approved = fit.load(report / 'startup_approval_private.json'); probe.validate_approval(approved, plan)
    expected_root = fit.setup.outside_git(Path(os.environ['LOCALAPPDATA']) / 'ArabicPRM/startup-projection-v4-7-2')
    fit.check(report.parent.parent == expected_root, 'startup_claim_boundary_invalid')
    fit.check(fit.load(expected_root / 'probe_claim.json') == {
        'schema': 'arabicprm-one-startup-probe-claim-v4.7.2', 'plan_sha256': fit.digest(plan),
        'approval_sha256': fit.digest(approved), 'report_id': report.name}, 'startup_claim_invalid')
    token = os.environ.pop('ARABICPRM_STARTUP_PROBE_TOKEN')
    fit.check(fit.load(report / 'probe_authorization_private.json') == {
        'plan_sha256': fit.digest(plan), 'token_sha256': hashlib.sha256(token.encode()).hexdigest()}, 'startup_session_invalid')
    probe.verify_original(plan['context_private'])
    fit.setup.write_new(report / 'probe_started.json', {'plan_sha256': fit.digest(plan)})
    # Deny process creation with an OS-compatible exception FIRST. The exact
    # immutable v4.7 network/write/link sandbox is then applied unchanged.
    policy.install(report)
    old_worker.sandbox(report)
    projection.install(report)
    engine = old_worker.Engine({'limits': dict(fit.LIMITS)})
    try:
        engine.imports_and_device()  # No operate/load/tokenize/forward call.
        fit.check(fit.load(report / 'gaudi_projection_completed.json') == {'spec': projection.SPEC},
                  'gaudi_projection_completion_missing')
        result = {'status': 'ok', 'device_private': engine.device, 'model_operations': 0}
    except BaseException as exc:
        result = {'status': 'blocked_or_failed', 'error_type': type(exc).__name__,
                  'error_private': str(exc), 'model_operations': 0}
    fit.setup.write_new(report / 'probe_result_private.json', result)
    return 0 if result['status'] == 'ok' else 1


if __name__ == '__main__':
    sys.exit(main())
