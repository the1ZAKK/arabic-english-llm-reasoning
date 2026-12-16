"""Single guarded scoring worker; qualified .bin/.pt loader, no extra forward.

Only actual approved cell charges can reach tokenization/loading/scoring. The
unchanged strict .bin/.pt scoring primitive runs once over the candidate under
v4.15 attention, retaining its full finite/range and exact reward-offset checks.
"""
import hashlib
import json
import math
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent))

from native_study_v1 import digest, require
from scoring_diagnosis_v3_1 import validate_item
import armath_executor_v4_2 as frozen
import armath_matched_binding_v4_19 as binding


class Runtime:
    """Lazy model implementation; constructed only after a valid source-bound cell."""
    def __init__(self, run, directory):
        self.run, self.directory = run, Path(directory)
        self.engine = None; self.tokenizer = None; self.key = None; self.loads = 0; self.forwards = 0
        self.tokenizer_evidence = None; self.startup_device = None

    def prepare(self, payload):
        if self.tokenizer is None:
            from memory_mmap_v4_12 import windows_memory, qualify_memory
            qualify_memory(windows_memory())
            self.new_engine(None)
            self.engine.imports_and_device()
            self.startup_device = self.engine.device
            expected = self.run.spec['runtime']['hardware']
            require({k:self.startup_device[k] for k in expected} == expected, 'Actual qualified scoring device differs')
            self.tokenizer_evidence = self.engine.load_tokenizer()
            self.tokenizer = self.engine.tokenizer
        import armath_backend_v4_2 as backend
        item = backend.token_record(self.tokenizer, payload['problem'], payload['text'], payload['item_id'],
                                    payload['problem_id'], payload['family_id'])
        item['language'] = payload['language']; validate_item(item)
        return item

    def new_engine(self, key):
        if self.engine is not None: self.engine.close()
        import matched_diagnostics_v4_16 as matched
        q = self.run.spec['qualified_private']
        report = Path(q['qualification_report_private'])
        old, previous, fit = binding.qualification.dependencies(report)
        probe, memory, ancestor = previous
        directory = self.directory/('startup' if key is None else f'block_{key[0]}_{key[1]}')
        directory.mkdir(parents=True, exist_ok=False)
        self.parent_class = memory.memory.engine_class(fit.backend, directory)
        self.engine = matched.engine_class(self.parent_class, directory, q['tokenizer'])(q['model_plan']['legacy_model_plan_private'])
        self.engine.tokenizer = self.tokenizer
        if self.startup_device is not None: self.engine.device = self.startup_device

    def score(self, role, item, block, op_id):
        import attention_scores_v4_15 as attention
        import forward_diagnostics_v4_13 as diagnostics
        from armath_evaluation_v4_19 import RUNTIME_POLICY
        require(role in frozen.policy.ROLES, 'Unknown scoring condition')
        key = (block, role)
        if self.key != key:
            require(self.loads < RUNTIME_POLICY['fresh_condition_loads'], 'Fixed eight condition loads exhausted')
            self.new_engine(key); self.engine.load_condition(role == 'adapter_nf4')
            self.loads += 1; self.key = key
        validate_item(item); length = len(item['input_ids'])
        require(0 < length <= 1024 and self.forwards < 240, 'Candidate forward/token cap exceeded')
        directory = self.directory/'forwards'/op_id; directory.mkdir(parents=True, exist_ok=False)
        class Observer(diagnostics.Observer):
            def document(self):
                value = super().document()
                value.update(weights_or_precision_changed=True, checkpoint_weights_changed=False,
                    attention_score_arithmetic_changed=True, attention_policy=attention.SPEC,
                    head_or_nf4_precision_changed=False)
                return value
        with attention.Projection(directory), Observer(self.engine.model, directory):
            # Existing checkpoint_backend_v4_9.Engine.score_values: ONE forward,
            # full values shape/finite/[0,1] checks and exact newline extraction.
            scores = self.engine.score_values(item)
        require(len(scores) == len(item['reward_positions']) and
                all(math.isfinite(v) and 0 <= v <= 1 for v in scores), 'Invalid extracted reward vector')
        binding.qualification.verify_attention_trace(binding.qualification.load(directory/'attention_arithmetic_private.json'))
        self.forwards += 1
        frozen.immutable.put(directory/'forward_contract.json', {'input_sha256':digest(item['input_ids']),
            'role':role,'block':block,'attention_component_sha256':binding.ATTENTION_SHA,
            'scores_sha256':digest(scores),'warmup_forwards':0,'batch_size':1,'input_tokens':length})
        return scores

    def close(self):
        if self.engine is not None: self.engine.close()


class Session:
    def __init__(self, run, directory, runtime_factory=Runtime):
        self.run, self.directory, self.runtime_factory = run, Path(directory), runtime_factory
        self.runtime = None; self.pending = None; self.finished = set()

    def operation(self, charge, witnessed):
        state = self.run.read(); index = charge['index']
        require(state['charges'].get(index) == charge and charge['phase'] == 'scoring' and
                index == max(state['charges']) and index not in state['outcomes'] and charge['op_id'] not in self.finished,
                'A current uncompleted scoring reservation is required')
        require((index in state['dispatch']) is witnessed, 'Scoring input-witness state differs')
        return state, self.run.ops[charge['op_id']]

    def prepare(self, payload):
        require(self.pending is None, 'Cannot replace a prepared cell')
        state, op = self.operation(payload['charge'], False)
        doc, _ = frozen.generation_rows(self.run, state)
        mirrors = frozen.immutable.load(self.run.guard/'english_mirrors.json')
        from armath_evaluation_v4_19 import english_qc
        english_qc(self.run, mirrors, frozen.immutable.load(self.run.guard/'english_qc.json'))
        validated = frozen.mirror_bundle(self.run, state, mirrors)
        source = frozen.score_source(op, doc, validated)
        cid = op['candidate_id'] if op['language']=='ar' and op['rendering']=='canonical' else op['candidate_id']+':'+op['language']+':'+op['rendering']
        family = next(c['legacy_component_not_verified_family'] for c in frozen.refs.proposal()['cases'] if c['problem_id']==op['problem_id'])
        require(source == (payload['problem'],payload['text']) and payload['item_id']==cid and
                payload['problem_id']==op['problem_id'] and payload['family_id']==family and payload['language']==op['language'],
                'Tokenization source is outside the frozen generated pool')
        if self.runtime is None: self.runtime = self.runtime_factory(self.run, self.directory)
        item = self.runtime.prepare(payload); validate_item(item)
        self.pending = (payload['charge'], op, item)
        return item

    def score(self, payload):
        state, op = self.operation(payload['charge'], True)
        require(self.pending == (payload['charge'], op, payload['input_item']) and
                payload['role']==op['role'] and payload['block']==op['block'], 'Prepared condition/input changed')
        index = payload['charge']['index']; item = payload['input_item']
        witness = state['dispatch'][index]
        require(witness['payload_kind']=='model_input' and witness['payload_sha256']==digest(item),
                'Actual scoring lacks the immutable token witness')
        scores = self.runtime.score(payload['role'], item, payload['block'], op['op_id'])
        frozen.immutable.put(self.directory/'cells'/f'{op["ordinal"]:04d}.json', {
            'reservation_index':index,'op_id':op['op_id'],'charge_sha256':payload['charge']['sha256'],
            'input_sha256':digest(item),'scores_sha256':digest(scores),'forward_calls':1})
        self.finished.add(op['op_id']); self.pending = None
        return scores

    def close(self):
        require(self.pending is None, 'An interrupted prepared cell cannot become complete')
        if self.runtime is not None: self.runtime.close()
        from runtime_setup_v4_5 import environment_files
        receipt = {'schema':'qualified-scoring-worker-completion-v4.19', 'spec_sha256':self.run.spec['spec_sha256'],
            'release_sha256':self.run.spec['release_sha256'], 'library_cuda_startups':int(self.runtime is not None),
            'tokenizer_loads':int(self.runtime is not None),'condition_loads':self.runtime.loads if self.runtime else 0,
            'forward_calls':len(self.finished),'warmup_forwards':0,
            'runtime_origin':'qualified_real_worker' if isinstance(self.runtime, Runtime) else 'SYNTHETIC_TEST_RUNTIME',
            'files':environment_files(self.directory)}
        frozen.immutable.put(self.directory/'completion_receipt.json', receipt)
        return {'forward_calls':len(self.finished),'receipt_sha256':frozen.legacy.sha((self.directory/'completion_receipt.json').read_bytes())}


def main(argv=None):
    import checkpoint_fit_v4_9_2 as fit
    fit.frozen.real_guard()  # Windows, non-admin, no CI; before any model import.
    args = argv if argv is not None else sys.argv[1:]
    require(len(args)==1, 'Only a parent-authorized private scoring session may start this worker')
    directory = fit.setup.no_links(Path(args[0])); claim = frozen.immutable.load(directory/'session_private.json')
    token = os.environ.pop('ARABICPRM_QUALIFIED_SCORE_TOKEN', '')
    require(token and hashlib.sha256(token.encode()).hexdigest()==claim['token_sha256'], 'Parent scoring token required')
    from armath_evaluation_v4_19 import Run, assert_preserved, verify_context, committed_release, RUNTIME_POLICY
    spec = frozen.immutable.load(Path(claim['state_private'])/'experiment.json')
    run = Run(Path(claim['state_private']),spec,guard=Path(claim['guard_private']))
    require(directory==run.root/'matched_worker' and frozen.immutable.load(run.guard/'matched_worker_claim.json')==claim and
            claim['spec_sha256']==spec['spec_sha256'] and claim['release_sha256']==spec['release_sha256'] and
            claim['runtime_policy']==RUNTIME_POLICY, 'Scoring worker claim/source boundary changed')
    state=run.read(); assert_preserved(spec); verify_context(run); committed_release(spec['repo'])
    require(state['charges'][max(state['charges'])]['sha256']==claim['first_charge_sha256'] and
            not (directory/'worker_started.json').exists(), 'Scoring worker already started; no retry')
    require(Path(sys.executable).resolve()==Path(spec['qualified_private']['model_plan']['runtime_private']['python_private']).resolve(),
            'Exact approved worker interpreter required')
    frozen.immutable.put(directory/'worker_started.json',{'spec_sha256':spec['spec_sha256']})
    old, previous, fit = binding.qualification.dependencies(Path(spec['qualified_private']['qualification_report_private']))
    fit.backend.install_runtime_guard(directory)  # Retain original process/network guards.
    session = Session(run,directory); sequence=0
    from armath_matched_backend_v4_19 import PREFIX
    for line in sys.stdin:
        require(len(line)<=1024**2, 'Worker input message too large')
        event=json.loads(line);sequence+=1;require(event['sequence']==sequence,'Worker input sequence changed')
        try:
            require(event['kind'] in ('prepare','score','close'),'Unknown scoring worker request')
            result=getattr(session,event['kind'])(event['payload']) if event['kind']!='close' else session.close()
            print(PREFIX+json.dumps({'sequence':sequence,'status':'ok','result':result,
                'condition_loads':session.runtime.loads if session.runtime else 0}),flush=True)
            if event['kind']=='close':return 0
        except BaseException as exc:
            if session.runtime is not None:session.runtime.close()
            frozen.immutable.put(directory/'worker_exception_private.json',{'type':type(exc).__name__,'message':str(exc)})
            print(PREFIX+json.dumps({'sequence':sequence,'status':'failed','error_type':type(exc).__name__}),flush=True)
            return 1
    if session.runtime is not None:session.runtime.close()
    return 1  # EOF/interruption is never a completion receipt.


if __name__ == '__main__':
    sys.path.insert(0,str(Path(__file__).parent))
    main()
