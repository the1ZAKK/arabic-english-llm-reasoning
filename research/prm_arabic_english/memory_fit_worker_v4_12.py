"""New memory-fit child; all historical workers and claims remain unchanged."""
import hashlib
import json
import os
from pathlib import Path
import sys
import warnings


def main():
    if sys.platform != 'win32' or os.environ.get('CI') or os.environ.get('GITHUB_ACTIONS'):
        raise SystemExit('MEMORY FIT WORKER BLOCKED IN CI/non-Windows')
    if len(sys.argv) != 2 or not os.environ.get('ARABICPRM_MEMORY_FIT_TOKEN'):
        raise SystemExit('Use the separately authorized NEW memory-fit controller')
    report = Path(sys.argv[1]).absolute(); sys.path.insert(0, str(report/'code'))
    import memory_fit_v4_12 as controller
    import memory_mmap_v4_12 as memory
    previous, fit = controller.dependencies(report); fit.frozen.real_guard()
    token = os.environ.pop('ARABICPRM_MEMORY_FIT_TOKEN')
    plan = controller.load(report/'plan_private.json')
    old = controller.worker_startup(report, token, previous, fit, plan)
    controller.record(report/'worker_started.json', {'plan_sha256': controller.digest(plan)})
    fit.backend.install_runtime_guard(report)
    import gpu_fit_worker_v4_7 as protocol
    def capture(message, category, filename, lineno, file=None, line=None):
        print('FIT WARNING '+json.dumps({'category': category.__name__, 'message': str(message)},
            ensure_ascii=True), flush=True)
    warnings.showwarning = capture; warnings.simplefilter('always')
    engine = memory.engine_class(fit.backend, report)(old['legacy_model_plan_private'])
    ledger = fit.Ledger(report/'ledger', plan)
    def request(op, payload):
        protocol.event('reserve', operation=op, payload=payload)
        line = sys.stdin.readline(4096); controller.check(line and len(line)<4096, 'new_parent_grant_missing')
        grant = json.loads(line); controller.check(set(grant) == {'grant'}, 'invalid_parent_grant')
        return grant['grant']
    try:
        memory.qualify_memory(memory.windows_memory())
        engine.imports_and_device()
        controller.check(controller.load(report/'gaudi_projection_completed.json') ==
            {'spec': fit.backend.projection.SPEC}, 'pinned_gaudi_projection_not_completed')
        controller.record(report/'device_private.json', engine.device)
        def operation(op):
            return previous.evidence.observe_one_authorized_load(lambda: engine.operate(op), report)
        class Observed:
            def __getattr__(self, name): return getattr(engine, name)
            def operate(self, op): return operation(op)
        protocol.execute(Observed(), ledger, request=request)
        engine.close(); fit.frozen.verify_models(old['models_private'])
        protocol.event('complete'); return 0
    except BaseException as exc:
        if not (report/'load_exception_private.json').exists():
            controller.record(report/'load_exception_private.json', previous.evidence.exception_graph(exc))
        protocol.event('failure', error_type=type(exc).__name__, error_private=str(exc)); return 1
    finally:
        try: engine.close()
        except BaseException as exc:
            controller.record(report/'cleanup_exception_private.json', previous.evidence.exception_graph(exc))


if __name__ == '__main__': sys.exit(main())
