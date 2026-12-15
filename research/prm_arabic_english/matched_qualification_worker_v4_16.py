"""Seven matched synthetic operations; no old claim or output is resumed."""
import hashlib
import json
import os
from pathlib import Path
import sys
import warnings


def main():
    if sys.platform != 'win32' or os.environ.get('CI') or os.environ.get('GITHUB_ACTIONS'):
        raise SystemExit('MATCHED QUALIFICATION WORKER BLOCKED IN CI/non-Windows')
    if len(sys.argv) != 2 or not os.environ.get('ARABICPRM_MATCHED_QUALIFICATION_TOKEN'):
        raise SystemExit('Use the NEW separately authorized matched qualification')
    report = Path(sys.argv[1]).absolute(); sys.path.insert(0, str(report/'code'))
    import matched_qualification_v4_16 as controller
    old, previous, fit = controller.dependencies(report); fit.frozen.real_guard()
    import forward_diagnostics_v4_13 as diagnostics
    probe, memory, ancestor = previous
    import matched_diagnostics_v4_16 as matched
    plan = controller.load(report/'plan_private.json')
    model_plan, tokenizer = controller.worker_startup(report, os.environ.pop('ARABICPRM_MATCHED_QUALIFICATION_TOKEN'),
        old, previous, fit, plan)
    controller.record(report/'worker_started.json', {'plan_sha256': controller.digest(plan)})
    fit.backend.install_runtime_guard(report)
    import gpu_fit_worker_v4_7 as protocol
    def warning(message, category, filename, lineno, file=None, line=None):
        print('FIT WARNING '+json.dumps({'category': category.__name__, 'message': str(message)}, ensure_ascii=True), flush=True)
    warnings.showwarning = warning; warnings.simplefilter('always')
    parent = memory.memory.engine_class(fit.backend, report)
    engine = matched.engine_class(parent, report, tokenizer)(model_plan['legacy_model_plan_private'])
    ledger = controller.ledger_class(fit)(report/'ledger', plan)
    try:
        memory.memory.qualify_memory(memory.memory.windows_memory()); engine.imports_and_device()
        controller.check(controller.load(report/'gaudi_projection_completed.json') ==
            {'spec': fit.backend.projection.SPEC}, 'pinned_gaudi_projection_not_completed')
        controller.record(report/'device_private.json', engine.device)
        controller.record(report/'selected_model_plan_private.json',model_plan)
        for op in controller.OPS:
            payload = {'operation': op, 'synthetic_only': True}
            if '_forward_' in op: payload['input_ids_sha256'] = controller.digest(engine.inputs[int(op.rsplit('_',1)[1])])
            protocol.event('reserve', operation=op, payload=payload)
            line = sys.stdin.readline(4096); controller.check(line and len(line)<4096, 'probe_parent_grant_missing')
            grant = json.loads(line); controller.check(set(grant) == {'grant'}, 'probe_parent_grant_invalid')
            ledger.dispatch(op, grant['grant'])
            try:
                details = ancestor.evidence.observe_one_authorized_load(lambda: engine.operate(op), report)
            except BaseException as exc:
                protocol.event('outcome', operation=op, result={'status': 'failed',
                    'error_type': type(exc).__name__, 'error_private': str(exc)}); raise
            protocol.event('outcome', operation=op, result={'status': 'ok', 'details_private': details})
        engine.close(); fit.frozen.verify_models(model_plan['models_private'])
        protocol.event('complete'); return 0
    except BaseException as exc:
        if not (report/'load_exception_private.json').exists():
            controller.record(report/'load_exception_private.json', ancestor.evidence.exception_graph(exc))
        protocol.event('failure', error_type=type(exc).__name__, error_private=str(exc)); return 1
    finally:
        try: engine.close()
        except BaseException as exc:
            controller.record(report/'cleanup_exception_private.json', ancestor.evidence.exception_graph(exc))


if __name__ == '__main__': sys.exit(main())
