"""Lazy exact-interpreter scoring RPC; generator wire protocol stays frozen.

No model process starts until a separately approved, durably reserved scoring
cell reaches prepare(). A single-use worker claim prevents automatic restarts.
"""
import hashlib
import json
import os
from pathlib import Path
import queue
import subprocess
import threading
import time
import uuid

import armath_backend_v4_2 as legacy_backend
from native_study_v1 import digest, require

PREFIX = 'ARABICPRM_QUALIFIED_SCORE_REPLY '


def verify_session_receipt(run):
    from armath_evaluation_v4_19 import RUNTIME_POLICY
    from armath_executor_v4_2 import immutable
    directory = run.root/'matched_worker'
    receipt = immutable.load(directory/'completion_receipt.json')
    require(receipt['schema'] == 'qualified-scoring-worker-completion-v4.19' and
            receipt['spec_sha256'] == run.spec['spec_sha256'] and
            receipt['release_sha256'] == run.spec['release_sha256'] and
            receipt['library_cuda_startups'] == receipt['tokenizer_loads'] == 1 and
            receipt['condition_loads'] <= RUNTIME_POLICY['fresh_condition_loads'] and
            receipt['forward_calls'] <= 240 and receipt['warmup_forwards'] == 0,
            'Actual qualified worker completion receipt required')
    from runtime_setup_v4_5 import environment_files
    require({k:v for k,v in environment_files(directory).items() if k != 'completion_receipt.json'} == receipt['files'],
            'Qualified worker receipt files changed')
    claim = immutable.load(run.guard/'matched_worker_claim.json')
    require(immutable.load(directory/'session_private.json') == claim and
            claim['spec_sha256'] == run.spec['spec_sha256'], 'Worker startup claim changed')
    state = run.read()
    cells = sorted((directory/'cells').glob('*.json')) if (directory/'cells').exists() else []
    require(len(cells) == receipt['forward_calls'], 'Worker forward receipt count differs')
    for path in cells:
        row = immutable.load(path); seq = row['reservation_index']
        require(state['charges'][seq]['sha256'] == row['charge_sha256'] and
                state['outcomes'][seq]['status'] == 'scored' and
                digest(state['outcomes'][seq]['payload']['scores']) == row['scores_sha256'],
                'Worker cell receipt differs from reserved parent outcome')
    return receipt


class LocalBackend:
    def __init__(self, run):
        self.run = run
        self.generator = legacy_backend.LocalBackend(run.spec['inventory'], run.spec['runtime'])
        self.process = None; self.messages = queue.Queue(); self.log = None
        self.loads = 0; self.sequence = 0; self.prepared = None; self.failed = False

    def metadata(self): return self.generator.metadata()
    def generate(self, body): return self.generator.generate(body)
    def score_preflight(self): return self.generator.score_preflight()

    def start(self):
        from armath_evaluation_v4_19 import RUNTIME_POLICY
        from armath_executor_v4_2 import immutable
        require(self.process is None and not self.failed, 'Scoring worker cannot restart')
        state = self.run.read(); charge = self.run.current_charge
        require(state['charges'][charge['index']] == charge and charge['phase'] == 'scoring' and
                charge['index'] not in state['dispatch'] and charge['sha256'] in self.run.fresh,
                'A fresh approved scoring reservation is required before worker startup')
        directory = self.run.root/'matched_worker'
        require(not directory.exists() and not (self.run.guard/'matched_worker_claim.json').exists(),
                'Existing scoring startup claim preserved; no restart/retry')
        token = uuid.uuid4().hex+uuid.uuid4().hex
        claim = {'schema':'qualified-scoring-session-v4.19','state_private':str(self.run.root),
            'guard_private':str(self.run.guard),'spec_sha256':self.run.spec['spec_sha256'],
            'release_sha256':self.run.spec['release_sha256'], 'first_charge_sha256':charge['sha256'],
            'token_sha256':hashlib.sha256(token.encode()).hexdigest(), 'runtime_policy':RUNTIME_POLICY}
        immutable.put(self.run.guard/'matched_worker_claim.json', claim)
        immutable.put(directory/'session_private.json', claim)
        python = self.run.spec['qualified_private']['model_plan']['runtime_private']['python_private']
        env = dict(os.environ, ARABICPRM_QUALIFIED_SCORE_TOKEN=token,
                   HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1', HF_HUB_DISABLE_TELEMETRY='1',
                   PYTHONDONTWRITEBYTECODE='1', CUBLAS_WORKSPACE_CONFIG=':4096:8', CUDA_MODULE_LOADING='LAZY')
        self.log = (self.run.root/'matched_worker_stdout_private.log').open('x', encoding='utf-8')
        self.started = time.monotonic()
        self.process = subprocess.Popen([python, '-I', '-B', str(Path(__file__).with_name('armath_matched_worker_v4_19.py')),
            str(directory)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            cwd=directory, env=env, text=True, encoding='utf-8', errors='strict', bufsize=1)
        process = self.process
        def read():
            try:
                for line in process.stdout: self.messages.put(line)
            finally: self.messages.put(None)
        threading.Thread(target=read, daemon=True).start()

    def request(self, kind, payload):
        from armath_evaluation_v4_19 import RUNTIME_POLICY
        require(self.process is not None and not self.failed, 'Worker absent or failed; no automatic restart')
        self.sequence += 1
        event = {'sequence': self.sequence, 'kind': kind, 'payload': payload}
        self.process.stdin.write(json.dumps(event, ensure_ascii=True)+'\n'); self.process.stdin.flush()
        deadline = min(self.started+RUNTIME_POLICY['maximum_worker_seconds'],
                       time.monotonic()+RUNTIME_POLICY['maximum_request_seconds'])
        while time.monotonic() < deadline:
            try: line = self.messages.get(timeout=min(1, max(.01, deadline-time.monotonic())))
            except queue.Empty: continue
            if line is None: self.failed = True; raise RuntimeError('Scoring worker exited; reservation stays spent')
            require(len(line) <= 1024**2, 'Scoring worker message too large')
            self.log.write(line); self.log.flush()
            if not line.startswith(PREFIX): continue
            reply = json.loads(line[len(PREFIX):])
            require(reply['sequence'] == self.sequence, 'Scoring response sequence differs')
            if reply['status'] != 'ok':
                self.failed = True; raise RuntimeError('Scoring worker failed: '+reply['error_type'])
            self.loads = reply.get('condition_loads', self.loads)
            return reply['result']
        self.failed = True
        raise TimeoutError('Bounded scoring worker deadline; no retry/refund')

    def prepare(self, problem, text, cid, pid, family, language):
        if self.process is None: self.start()
        charge = self.run.current_charge
        result = self.request('prepare', {'charge': charge, 'problem': problem, 'text': text,
            'item_id': cid, 'problem_id': pid, 'family_id': family, 'language': language})
        self.prepared = (charge['sha256'], result)
        return result

    def score(self, role, item, block):
        charge = self.run.current_charge
        require(self.prepared == (charge['sha256'], item), 'The witnessed prepared cell changed')
        return self.request('score', {'charge': charge, 'role': role, 'block': block, 'input_item': item})

    def close(self):
        process = self.process
        try:
            if process is not None and process.poll() is None and not self.failed:
                self.request('close', {})
                require(process.wait(timeout=30) == 0, 'Scoring worker close failed')
                verify_session_receipt(self.run)
        finally:
            if process is not None:
                if process.poll() is None:
                    process.terminate()
                    try: process.wait(timeout=10)
                    except subprocess.TimeoutExpired: process.kill(); process.wait(timeout=10)
                process.stdin.close(); process.stdout.close()
            if self.log is not None: self.log.close()
            self.process = None
