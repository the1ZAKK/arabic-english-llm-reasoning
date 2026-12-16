"""Qualified checkpoint binding for the unchanged 96/240 development protocol.

Default preparation/replay is offline. Actual qualification and a NEW separately
bound evaluation approval are mandatory before any generation/scoring operation.
The original request roster, selectors, ledger methods and history are preserved.
"""
import argparse
import ast
from collections import Counter
from datetime import datetime, timezone
import getpass
import hashlib
import io
import csv
import json
from pathlib import Path
from types import SimpleNamespace

import armath_executor_v4_2 as frozen
import armath_handoff_v4_16 as handoff
import armath_matched_binding_v4_19 as binding
from native_study_v1 import digest, require, sha

ROOT = frozen.policy.ROOT
DIRECTORY = ROOT/'research/armath_evaluation_v4_19'
LIMITS = dict(frozen.LIMITS)
KIND = 'arabicprm_qualified_armath96_prm240_budget_v4_19'
APPROVE = 'AUTHORIZE QUALIFIED ARMATH96 PRM240'
NEW_FILES = tuple('research/prm_arabic_english/'+name for name in (
    'armath_evaluation_v4_19.py', 'armath_matched_binding_v4_19.py',
    'armath_matched_backend_v4_19.py', 'armath_matched_worker_v4_19.py'))
RUNTIME_POLICY = {'scoring_worker_startups': 1, 'tokenizer_loads': 1,
    'fresh_condition_loads': 8, 'maximum_candidate_forwards': 240,
    'batch_size': 1, 'maximum_input_tokens': 1024, 'maximum_worker_seconds': 7200,
    'maximum_request_seconds': 1800, 'warmup_forwards': 0,
    'automatic_retries': 0, 'downloads': 0, 'cpu_disk_offload': False,
    'attention_component_sha256': binding.ATTENTION_SHA,
    'attention_policy': binding.ATTENTION_SPEC}


def source_files():
    pending = list(frozen.release_files())+list(NEW_FILES)+[
        'research/prm_arabic_english/matched_qualification_v4_16.py',
        'research/prm_arabic_english/matched_diagnostics_v4_16.py',
        'research/prm_arabic_english/memory_mmap_v4_12.py',
        'research/prm_arabic_english/attention_scores_v4_15.py',
        'research/armath_evaluation_v4_19/execute_prepared_matched_qualification_v4_16.ps1']
    found = set()
    while pending:
        name = pending.pop()
        if name in found: continue
        path = ROOT/name; require(path.is_file(), 'Execution source missing: '+name); found.add(name)
        if path.suffix != '.py': continue
        for node in ast.walk(ast.parse(path.read_text(encoding='utf-8'))):
            modules = ([a.name for a in node.names] if isinstance(node, ast.Import) else
                       [node.module] if isinstance(node, ast.ImportFrom) and node.module else [])
            for module in modules:
                for target in (ROOT/(module.replace('.', '/')+'.py'), path.parent/(module.split('.')[0]+'.py')):
                    if target.is_file(): pending.append(target.relative_to(ROOT).as_posix())
    return sorted(found)


def release_document():
    original = frozen.release(); release, _ = binding.qualification.capsule()
    require(binding.qualification.digest(release) == binding.RELEASE_SHA, 'Approved qualification release changed')
    return {'kind': 'armath_qualified_execution_release_v4_19',
        'proposal_sha256': frozen.refs.PROPOSAL_SHA, 'reference_sha256': digest(frozen.refs.verified()),
        'legacy_release_sha256': digest(original), 'limits': LIMITS, 'runtime_policy': RUNTIME_POLICY,
        'qualified_plan_sha256': binding.PLAN_SHA, 'qualified_release_sha256': binding.RELEASE_SHA,
        'operation_roster_sha256': digest(frozen.operations()),
        'code_sha256': {p: frozen.legacy.sha((ROOT/p).read_bytes()) for p in source_files()},
        'approved': False, 'generation_requests_authorized': 0, 'scoring_cells_authorized': 0}


def release():
    value = frozen.immutable.load(DIRECTORY/'release.json')
    require(value == release_document(), 'Qualified evaluation release/source identity changed')
    return value


def committed_release(repo):
    require(not frozen.checkout_status(repo).strip(), 'Use the clean tested research checkout')
    for path in (*source_files(), 'research/armath_evaluation_v4_19/release.json'):
        require(frozen.repository.git(repo, 'cat-file', 'blob', 'HEAD:'+path) == (Path(repo)/path).read_bytes(),
                'Qualified execution source is not committed: '+path)


def make_spec(repo, qualification_report=None, inventory=None, original=None):
    repo = Path(repo).resolve(); frozen.repository.require_repository(repo)
    require(repo == ROOT.resolve(), 'Execute the source release in its own clean checkout')
    require((qualification_report is None) == (inventory is None),
            'Actual qualification and actual generator inventory must be supplied together')
    qualified = binding.context(qualification_report) if qualification_report is not None else None
    runtime = binding.runtime_binding(qualified, inventory, digest(release())) if qualified else None
    if qualified:
        qroot = Path(qualified['qualification_report_private']).parents[1]
        require(qroot.name == binding.qualification.NAMESPACE, 'Actual matched qualification required')
    body = {'kind': 'armath_qualified_execution_spec_v4_19',
        'proposal_sha256': frozen.refs.PROPOSAL_SHA, 'reference_sha256': digest(frozen.refs.verified()),
        'release_sha256': digest(release()), 'repo': str(repo),
        'repo_head': frozen.repository.git(repo, 'rev-parse', 'HEAD').decode().strip(),
        'original_repo': str(Path(original).resolve()) if original else None,
        'protected_snapshot': frozen.protected(repo, original),
        'runtime': runtime, 'inventory': inventory, 'qualified_private': qualified,
        'limits': LIMITS, 'runtime_policy': RUNTIME_POLICY, 'operations': frozen.operations(),
        'approved': False, 'generation_requests_authorized': 0, 'scoring_cells_authorized': 0,
        'annotation_packet_inputs': [], 'protected_test_annotation_inputs': []}
    return body | {'spec_sha256': digest(body)}


def assert_preserved(spec):
    require(spec['kind'] == 'armath_qualified_execution_spec_v4_19' and spec['limits'] == LIMITS and
            spec['runtime_policy'] == RUNTIME_POLICY and
            spec['spec_sha256'] == digest({k: v for k, v in spec.items() if k != 'spec_sha256'}),
            'Qualified evaluation spec/limits changed')
    require(spec['proposal_sha256'] == frozen.refs.PROPOSAL_SHA and
            spec['reference_sha256'] == digest(frozen.refs.verified()) and
            spec['release_sha256'] == digest(release()) and spec['operations'] == frozen.operations(),
            'Frozen roster, request, reference or execution source changed')
    require(spec['annotation_packet_inputs'] == spec['protected_test_annotation_inputs'] == [],
            'Annotations cannot enter generated-candidate selection')
    require(frozen.repository.git(spec['repo'], 'rev-parse', 'HEAD').decode().strip() == spec['repo_head'] and
            frozen.protected(spec['repo'], spec['original_repo']) == spec['protected_snapshot'],
            'Protected repository/history changed')
    if spec['qualified_private']:
        q = spec['qualified_private']; path = Path(q['qualification_report_private'])
        require(frozen.legacy.sha((path/'completion_receipt_private.json').read_bytes()) ==
                q['binding']['qualified_receipt_sha256'], 'Qualified completion receipt changed')


def verify_context(run):
    require(run.spec['runtime'] is not None, 'Actual qualification/runtime remains unbound')
    q = binding.context(run.spec['qualified_private']['qualification_report_private'])
    require(q == run.spec['qualified_private'], 'Actual qualified checkpoint/runtime evidence changed')
    binding.verify_inventory(run.spec['inventory'], run.spec['runtime'], q)
    require(Path(__import__('sys').executable).resolve() == Path(q['model_plan']['runtime_private']['python_private']).resolve(),
            'Exact approved interpreter required for evaluation too')


def check_approval(value, spec, state_path):
    frozen.immutable.checked(value)
    fixed = {'kind': KIND, 'approved': True, 'proposal_sha256': frozen.refs.PROPOSAL_SHA,
        'reference_sha256': spec['reference_sha256'], 'release_sha256': spec['release_sha256'],
        'spec_sha256': spec['spec_sha256'], 'runtime_sha256': digest(spec['runtime']),
        'model_digest': frozen.policy.MODEL_DIGEST, 'budget_id': 'armath96-'+frozen.refs.PROPOSAL_SHA,
        'state_path': str(Path(state_path).resolve()), 'limits': LIMITS, 'approval_statement': APPROVE,
        'identity_source': 'person_at_laptop', 'timestamp_source': 'actual_laptop_utc_clock'}
    require(spec['runtime'] is not None and set(value) == set(fixed)|{'approved_by', 'approved_at_utc', 'laptop_account', 'sha256'} and
            all(type(value[k]) is type(v) and value[k] == v for k, v in fixed.items()),
            'Separate evaluation approval for this qualified release/runtime required; fit consent is insufficient')
    frozen.identity(value['approved_by']); require(bool(value['laptop_account']), 'Actual laptop identity required')
    when = datetime.fromisoformat(value['approved_at_utc'].replace('Z', '+00:00'))
    require(value['approved_at_utc'].endswith('Z') and when.tzinfo is not None and
            when.utcoffset() == timezone.utc.utcoffset(when) and when <= datetime.now(timezone.utc),
            'Actual nonfuture UTC approval time required')
    require(all(type(v) is int for v in value['limits'].values()), 'Integer fixed limits required')
    return value


class Run(frozen.Run):
    """Inherit the unchanged reservation, mirrored witness and outcome algorithms."""
    def __init__(self, state, spec, guard=None):
        super().__init__(state, spec, guard)
        qualified = spec.get('qualified_private')
        if qualified:
            sources = [Path(qualified['qualification_report_private']).resolve().parents[1]]
            sources += [Path(a['path_private']).resolve()
                        for a in qualified['model_plan']['models_private']['artifacts_private']]
            for destination in (self.root, self.guard):
                require(all(destination != source and destination not in source.parents and
                            source not in destination.parents for source in sources),
                        'Evaluation state must be separate from retained qualification/checkpoint evidence')

    def prepare(self):
        assert_preserved(self.spec)
        self.approval()  # Reject old/different approvals; never create a parallel allowance.
        frozen.immutable.put(self.root/'experiment.json', self.spec)
        frozen.immutable.put(self.root/'approval_request_NOT_APPROVED.json', {
            'kind': 'qualified_armath96_prm240_request_v4_19', 'spec_sha256': self.spec['spec_sha256'],
            'limits': LIMITS, 'runtime_policy': RUNTIME_POLICY, 'approved': False,
            'actual_qualification_bound': self.spec['runtime'] is not None,
            'generation_requests_authorized': 0, 'scoring_cells_authorized': 0})

    def approval(self):
        a, b = self.guard/'budget.json', self.root/'budget.json'
        if not a.exists():
            require(not b.exists() and not any((self.guard/n).exists() or (self.root/n).exists()
                    for n in ('charges', 'dispatch', 'outcomes', 'anchor.json')), 'Historical state cannot be reset')
            return None
        value = check_approval(frozen.immutable.load(a), self.spec, self.root)
        require(b.exists() and frozen.immutable.load(b) == value, 'Approval mirror changed')
        require(frozen.immutable.load(self.guard/'anchor.json') == {
            'approval_sha256': digest(value), 'spec_sha256': self.spec['spec_sha256'], 'state_path': str(self.root)},
            'Evaluation approval anchor changed')
        require(frozen.immutable.load(self.root/'experiment.json') == self.spec, 'Prepared spec changed')
        return value

    def reserve(self, op):
        charge = super().reserve(op); self.current_charge = charge
        return charge


def approve(run, input_fn=input):
    frozen.no_ci_execution()
    import checkpoint_fit_v4_9_2 as fit
    fit.frozen.real_guard()
    with frozen.legacy.run_lock(run.guard):
        run.prepare(); assert_preserved(run.spec); verify_context(run); committed_release(run.spec['repo'])
        if run.approval() is not None: return run.read()  # Same allowance, never renew.
        print('SEPARATE, NOT CURRENTLY APPROVED:96 generations/240 cells; exact qualified v4.19 source/runtime.')
        print('Qualification approval does not authorize this operation. Release:', run.spec['release_sha256'])
        who = frozen.identity(input_fn('Actual evaluation approver (blank cancels): ').strip())
        if input_fn('Type '+APPROVE+' to create this bounded evaluation allowance: ') != APPROVE:
            return {'status': 'cancelled_zero_operations_no_approval'}
        body = {'kind': KIND, 'approved': True, 'proposal_sha256': frozen.refs.PROPOSAL_SHA,
            'reference_sha256': run.spec['reference_sha256'], 'release_sha256': run.spec['release_sha256'],
            'spec_sha256': run.spec['spec_sha256'], 'runtime_sha256': digest(run.spec['runtime']),
            'model_digest': frozen.policy.MODEL_DIGEST, 'budget_id': 'armath96-'+frozen.refs.PROPOSAL_SHA,
            'state_path': str(run.root), 'limits': LIMITS, 'approval_statement': APPROVE,
            'identity_source': 'person_at_laptop', 'timestamp_source': 'actual_laptop_utc_clock',
            'approved_by': who, 'approved_at_utc': frozen.immutable.now(), 'laptop_account': getpass.getuser()}
        value = check_approval(frozen.immutable.stamped(body), run.spec, run.root)
        frozen.immutable.put(run.guard/'budget.json', value); frozen.immutable.put(run.root/'budget.json', value)
        frozen.immutable.put(run.guard/'anchor.json', {
            'approval_sha256': digest(value), 'spec_sha256': run.spec['spec_sha256'], 'state_path': str(run.root)})
        return {'status': 'separate_evaluation_authorized_zero_operations', 'approval_sha256': digest(value)}


def english_qc(run, mirrors, qc):
    """Supplied bilingual attestations are recorded assertions, not authentication."""
    state = run.read(); validated = frozen.mirror_bundle(run, state, mirrors)
    require(isinstance(qc, dict) and qc.get('kind') == 'armath_english_mirror_qc_v4_19' and
            qc.get('generation_pool_sha256') == frozen.pool_seal(run, state) and
            qc.get('mirror_bundle_sha256') == digest(mirrors), 'English QC must bind the actual closed candidate pool/mirrors')
    items = qc.get('items', []); require(isinstance(items, list), 'English QC rows required')
    by_id = {}
    for row in items:
        cid = row['candidate_id']; require(cid in validated and cid not in by_id, 'Unknown/duplicate English QC candidate')
        require(row.get('faithful') is True and row.get('step_boundaries_one_to_one') is True and
                row.get('qualification_ar_en') and row.get('independent_of_annotation_author') is True and
                row.get('reviewer_identity') and sha(row.get('evidence_sha256')) and
                row.get('arabic_response_sha256') == validated[cid]['arabic_response_sha256'],
                'Actual qualified bilingual fidelity and step-alignment evidence is pending')
        stamp = datetime.fromisoformat(row['reviewed_at_utc'].replace('Z', '+00:00'))
        require(stamp.tzinfo is not None and stamp <= datetime.now(timezone.utc), 'Actual English review time required')
        by_id[cid] = row
    require(set(by_id) == set(validated), 'All available fixed English diagnostic candidates need actual QC; no replacements')
    return {'submitted_qc_sha256': digest(qc), 'supplied_qualified_bilingual_assertions': len(items),
            'human_identity_independently_authenticated': False}


def phase(run, which, input_fn=input, backend_factory=None, mirrors=None, qc=None, *, guard=None, verifier=None):
    """Specialize the exact frozen orchestration at a new, separately hashed boundary.

    No frozen global/source is modified. Its reserve-before-prepare/witness-before-
    forward, missing-slot, no-retry and mirrored ledger behavior remain unchanged.
    """
    import checkpoint_fit_v4_9_2 as fit
    (guard or fit.frozen.real_guard)()
    require(run.approval() is not None, 'Matched qualification approval is NOT an evaluation allowance')
    if which == 'scoring':
        qc_binding = english_qc(run, mirrors or {}, qc)
        frozen.immutable.put(run.root/'english_qc.json', qc)
        frozen.immutable.put(run.guard/'english_qc.json', qc)
    from armath_matched_backend_v4_19 import LocalBackend
    production_factory = lambda inventory, runtime: LocalBackend(run)
    factory = backend_factory or production_factory
    raw = Path(frozen.__file__).read_bytes()
    require(frozen.legacy.sha(raw) == release()['code_sha256']['research/prm_arabic_english/armath_executor_v4_2.py'],
            'Frozen orchestration source changed')
    node = next(n for n in ast.parse(raw).body if isinstance(n, ast.FunctionDef) and n.name == 'run_phase')
    namespace = dict(frozen.__dict__)
    namespace.update(assert_preserved=assert_preserved, committed_release=committed_release, report=report,
        transport=SimpleNamespace(LocalBackend=production_factory, verify_inventory=lambda *_: (verifier or verify_context)(run)))
    exec(compile(ast.Module(body=[node], type_ignores=[]), '<qualified-frozen-roster-controller-v4.19>', 'exec'), namespace)
    return namespace['run_phase'](run, which, input_fn=input_fn, backend_factory=factory, mirrors=mirrors)


def report(run, status, error=None):
    old = frozen.report(run, status, error)
    value = handoff.replay(old['observations'])
    value.update(schema='arabicprm-qualified-evaluation-report-v4.19', spec_sha256=run.spec['spec_sha256'],
        release_sha256=run.spec['release_sha256'], runtime_bound=run.spec['runtime'] is not None,
        spent=old['spent'], scoring_cells=old['scoring_cells'], status=old['status'], error=error,
        historical_A002_H002_pairing_verified=False, human_validated_accuracy=False,
        interpretation='Frozen11-key technical development endpoint; not held-out/human-certified accuracy.')
    value['authenticated_completed_PRM_runs'] = 0
    if sum(c['status'] == 'scored' for c in old['scoring_cells']) == 240 and (run.root/'matched_worker/completion_receipt.json').exists():
        from armath_matched_backend_v4_19 import verify_session_receipt
        receipt = verify_session_receipt(run)
        value['authenticated_completed_PRM_runs'] = int(receipt.get('runtime_origin') == 'qualified_real_worker')
        value['external_observations_independently_authenticated'] = False
        value['actual_local_execution_ledger_and_worker_receipt_verified'] = True
    destination = run.root/'qualified_reports'/digest(value)
    frozen.immutable.put(destination/'report.json', value)
    path = destination/'K_1_2_4_8_results.csv'
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open('x', encoding='utf-8', newline='') as f: f.write(results_csv(value))
    return value


def results_csv(value):
    stream = io.StringIO(newline=''); writer = csv.writer(stream)
    writer.writerow(['K', 'selector', 'technical_accuracy', 'successes_or_expectation', 'technical_reference_problems', 'measurement_status'])
    for k in (1, 2, 4, 8):
        table = value['k_tables'][str(k)]
        for name, key in (('first-candidate', 'first'), ('majority-vote', 'answer_majority'),
                          ('base-PRM', 'base_nf4'), ('adapted-PRM', 'adapter_nf4')):
            row = table['selectors'][key]
            writer.writerow([k, name, row['accuracy'], row.get('successes') if row['accuracy'] is not None else None, value['technical_reference_denominator'],
                             row.get('measurement_status', 'incomplete')])
        random = table['uniform_random_expectation']; oracle = table['oracle']
        writer.writerow([k, 'random-expectation', random,
                         random*value['technical_reference_denominator'] if random is not None else None,
                         value['technical_reference_denominator'], 'available' if random is not None else 'incomplete'])
        writer.writerow([k, 'oracle', oracle['accuracy'], oracle['successes'] if oracle['accuracy'] is not None else None, value['technical_reference_denominator'],
                         'available' if oracle['accuracy'] is not None else 'incomplete'])
    return stream.getvalue()


def document():
    value = handoff.document(); value.update(schema='arabicprm-executable-frozen-handoff-v4.19',
        qualified_evaluation_release_sha256=digest(release()), runtime_policy=RUNTIME_POLICY,
        checkpoint_binding_software_completed=True, qualification_observed=False,
        qualification_runtime_binding_pending=True, evaluation_authorized=False,
        operation_roster=frozen.operations(),
        selected_checkpoint_loader='unchanged qualified v4.16 .bin/.pt strict loader and v4.15 attention',
        protected_annotation_inputs=[], annotation_drafts_allowed_as_generated_candidates=False)
    value['remaining_gates'] = ['actual successful approved v4.16 seven-operation qualification receipt and unchanged local identities',
        'actual qualified runtime/checkpoint/generator inventory binding to the new v4.19 source release',
        'separate explicit approval of the frozen96-generation/240-cell evaluation and its8 condition loads',
        'sealed generated pool plus8 authentic English mirrors and qualified bilingual fidelity/step-alignment evidence for32 English cells',
        'final local phase confirmation; no retries/refunds/replacement candidates']
    return value


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--verify', action='store_true'); p.add_argument('--repo-root', type=Path)
    p.add_argument('--state-dir', type=Path); p.add_argument('--qualification-report', type=Path)
    p.add_argument('--inventory', type=Path); p.add_argument('--original-repo', type=Path)
    p.add_argument('--mirrors', type=Path); p.add_argument('--english-qc', type=Path)
    modes = p.add_mutually_exclusive_group(); modes.add_argument('--approve', action='store_true')
    modes.add_argument('--generate', action='store_true'); modes.add_argument('--score', action='store_true')
    modes.add_argument('--report', action='store_true'); a = p.parse_args(argv)
    if a.verify:
        require(document() == frozen.immutable.load(DIRECTORY/'handoff.json'), 'Frozen executable handoff changed')
        require(handoff.replay() == frozen.immutable.load(DIRECTORY/'zero_observations.json'), 'Zero-state replay changed')
        print('QUALIFIED EVALUATION SOFTWARE VERIFIED;0/96 candidates,0/240 scores; no budget or model operation.'); return 0
    require(a.repo_root is not None and a.state_dir is not None, 'Explicit clean repo/private state folder required')
    if (a.state_dir/'experiment.json').exists():
        spec = frozen.immutable.load(a.state_dir/'experiment.json')
        require(spec['repo'] == str(a.repo_root.resolve()), 'Prepared checkout differs')
    else:
        inventory = frozen.immutable.load(a.inventory) if a.inventory else None
        spec = make_spec(a.repo_root, a.qualification_report, inventory, a.original_repo)
    run = Run(a.state_dir, spec)
    if a.approve: print(json.dumps(approve(run)))
    elif a.generate or a.score:
        mirrors = frozen.immutable.load(a.mirrors) if a.mirrors else None
        qc = frozen.immutable.load(a.english_qc) if a.english_qc else None
        phase(run, 'generation' if a.generate else 'scoring', mirrors=mirrors, qc=qc)
    elif a.report: report(run, 'read_only_record_analysis')
    else:
        run.prepare(); report(run, 'offline_preparation_zero_operations')
        print('Prepared only; actual qualification bound:', spec['runtime'] is not None,
              '; evaluation approval:False; new operations:0.')
    return 0


if __name__ == '__main__': main()
