"""Separate, locally consented synthetic GPU fit test; import is stdlib-only.

This allowance is neither a generation budget nor a research-scoring allowance.
The fixed one-shot claim survives restarts: interrupted loads cannot be replayed.
"""
import argparse
import base64
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import queue
import shutil
import subprocess
import sys
import threading
import time
import uuid

import checkpoint_slices_v4_6_1 as slices
import runtime_setup_v4_5 as setup

prior = slices.prior
check = slices.check
PLAN_INSTALL = '47e3353833fb570f136ae514005031d1d52158eb02457d4c52074bf7d6986f2c'
LOCK = '572cfb6922df24b9eefd9f3be477ba0966238f1d70bedd68dca4e43142e7e994'
INSPECTOR = 'e93016e74499a0c02223226f8d517ebfe0e7fd7cafa21ba52a5081aa98057685'
BUNDLE = 'ce7f0883b0d4ba40af4ae19935f42faa35ba00a758ab435b0f903ccd56ea3e51'
OPS = ('tokenizer_load', 'base_load', 'base_forward_32', 'base_forward_1024',
       'adapter_load', 'adapter_forward_32', 'adapter_forward_1024')
NULL_FIELDS = ('kasa_config', 'lora_ga_config', 'monteclora_config', 'use_bdlora', 'velora_config')
SYNTHETIC = 'فحص تقني اصطناعي للذاكرة فقط. عدد رمزي وعلاقة جمع.\nخطوة تجريبية.\n'
PREFIX = 'ARABICPRM_FIT_EVENT '
LIMITS = {'tokenizer_loads': 1, 'condition_loads': 2, 'synthetic_forwards': 4,
          'batch_size': 1, 'sequence_lengths': [32, 1024], 'max_seconds': 1800,
          'generation_requests': 0, 'benchmark_scoring_cells': 0, 'training_steps': 0,
          'automatic_retries': 0, 'refunds': 0, 'minimum_free_gpu_bytes': 4 * 1024**3,
          'minimum_available_ram_bytes': 4 * 1024**3, 'minimum_report_disk_bytes': 1024**3}


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=True,
        separators=(',', ':'), allow_nan=False).encode('ascii')).hexdigest()


def load(path):
    return prior.load_json(setup.no_links(path))


def resource(name):
    try:
        return __loader__.get_data(str(Path(__file__).with_name(name)))
    except (AttributeError, OSError):
        root = Path(__file__).parents[1]
        options = {'fit_release.json': root / 'gpu_fit_v4_7/fit_release.json',
                   'selection.json': root / 'gpu_fit_v4_7/selection.json',
                   'setup_bundle.json': root / 'runtime_setup_v4_5/setup_bundle.json',
                   'peft_018_schema.json': root / 'checkpoint_compat_v4_6/peft_018_schema.json'}
        return options[name].read_bytes()


def capsule():
    manifest = json.loads(resource('fit_release.json'))
    check(manifest['schema'] == 'arabicprm-fit-release-v4.7', 'release_schema_mismatch')
    data = {}
    bundle = json.loads(resource('setup_bundle.json'))
    for name, expected in manifest['files'].items():
        if name in bundle['legacy_sources']:
            raw = base64.b64decode(bundle['legacy_sources'][name]['base64'], validate=True)
        elif name == 'model_utils/__init__.py':
            raw = b''
        else:
            raw = resource(name)
        check(hashlib.sha256(raw).hexdigest() == expected, 'release_file_mismatch')
        data[name] = raw
    check(hashlib.sha256(data['setup_bundle.json']).hexdigest() == BUNDLE,
          'frozen_setup_bundle_changed')
    check(bundle['lock_sha256'] == LOCK, 'frozen_wheel_lock_changed')
    setup.validate_lock(json.loads(base64.b64decode(bundle['lock_base64'], validate=True)))
    slices.self_check()
    return manifest, data, bundle


def projection(config):
    """No source rewrite, no silent PEFT forward-compatibility fallback."""
    review = slices.legacy.config_review(config)
    check(review['unknown_null_fields_private'] == sorted(NULL_FIELDS) and
          not review['unknown_active_fields_private'], 'unexpected_peft_extensions')
    check(all(config.get(k) is None for k in NULL_FIELDS), 'active_peft_extension')
    check(config.get('bias') == 'none' and not any(config.get(k) for k in
          ('use_dora', 'use_rslora', 'use_qalora', 'modules_to_save', 'layer_replication')),
          'unsupported_adapter_variant')
    projected = {k: v for k, v in config.items() if k not in NULL_FIELDS}
    return {'policy': 'explicit_null_only_projection_v4.7', 'omitted_null_keys': list(NULL_FIELDS),
            'original_canonical_sha256': digest(config), 'projected_canonical_sha256': digest(projected),
            'original_producer_version_label': config.get('peft_version'),
            'target_peft_version': '0.18.0', 'projected_config_private': projected,
            'source_file_modified': False, 'historical_compatibility_proven': False}


def unique(paths, predicate, label):
    values = []
    for p in sorted(paths):
        value = load(p)
        if predicate(value):
            values.append((p, value))
    check(len(values) == 1, 'unique_' + label + '_required')
    return values[0]


def runtime(root, bundle, *, full=True):
    reports = root / 'runtime-setup-v4-5/reports'
    path, receipt = unique(reports.glob('*/installation_receipt_private.json'),
        lambda x: x.get('plan_sha256') == PLAN_INSTALL, 'installation_receipt')
    plan = receipt['plan']; manifest = path.parent / 'installed_files_private.json'
    check(receipt['schema'] == 'arabicprm-runtime-install-receipt-v4.5' and
          receipt['status'] == 'installed_not_qualified' and receipt['model_operations'] == 0 and
          setup.fingerprint(plan) == PLAN_INSTALL and plan['lock_sha256'] == LOCK and
          plan['bundle_sha256'] == digest(bundle) and receipt['package_versions'] == plan['packages'],
          'installation_receipt_mismatch')
    check(setup.sha(manifest) == receipt['installed_files_sha256'], 'environment_manifest_changed')
    qualified, result = unique(reports.glob('*/qualification_private.json'),
        lambda x: x.get('status') == 'libraries_cuda_metadata_qualified_no_model_fit',
        'completed_library_qualification')
    auth = qualified.parent / 'qualification_authorization_private.json'
    setup.check_approval(load(auth), plan, 'non_model_imports_cuda_metadata', setup.sha(path))
    check(setup.sha(qualified.parent / 'runtime_qualify_v4_5.py') ==
          bundle['qualification_source']['sha256'], 'qualification_source_changed')
    for name, item in bundle['legacy_sources'].items():
        check(setup.sha(qualified.parent / name) == item['sha256'], 'qualified_legacy_source_changed')
    check(result['model_operations'] == 0 and result['model_fit_demonstrated'] is False and
          result['versions'] == {k: v for k, v in prior.PINS.items()} and
          result['cuda_available'] is True and result['torch_cuda_build'] == '12.6' and
          result['python']['version'] == '3.11.9' and result['python']['bits'] == 64,
          'qualification_evidence_incompatible')
    dest = setup.outside_git(plan['destination'])
    check((dest / 'Scripts/python.exe').is_file(), 'installed_interpreter_missing')
    if full:
        print('Rechecking installed environment bytes; existing files remain read-only.', flush=True)
        check(setup.environment_files(dest) == load(manifest), 'environment_changed_since_installation')
        check(setup.inspect_base(plan['base']['executable']) == plan['base'], 'base_interpreter_changed')
    return {'python_private': str(dest / 'Scripts/python.exe'), 'destination_private': str(dest),
            'receipt_path_private': str(path), 'receipt_sha256': setup.sha(path),
            'installed_manifest_path_private': str(manifest),
            'installed_manifest_sha256': setup.sha(manifest), 'installation_plan_sha256': PLAN_INSTALL,
            'lock_sha256': LOCK, 'qualification_path_private': str(qualified),
            'qualification_sha256': setup.sha(qualified), 'qualification_approval_sha256': setup.sha(auth),
            'base_identity_private': plan['base'], 'packages': plan['packages']}


def model_binding(root):
    path, report = unique((root / 'checkpoint-compat-v4-6-1/reports').glob('*/report_private.json'),
        lambda x: x.get('helper_sha256') == INSPECTOR and x.get('issues_private') == [],
        'successful_checkpoint_report')
    by_id = {}; artifacts = []
    for kind in ('bases', 'adapters', 'heads'):
        for row in report[kind]:
            check(row['artifact_bytes_reverified'] is True and not row.get('error_private'),
                  'checkpoint_report_unverified')
            check(row['id'] not in by_id, 'duplicate_candidate_id')
            actual = prior.artifact(setup.no_links(row['path_private']))
            check(actual['sha256'] == row['bundle_sha256'], 'checkpoint_bundle_changed')
            item = {'id': row['id'], 'kind': kind, **actual}
            if kind in ('bases', 'heads'):
                f = Path(actual['path_private'])
                f = f / 'pytorch_model.bin' if kind == 'bases' else f
                check(setup.sha(f) == row['checkpoint_file_sha256'], 'checkpoint_file_changed')
                prefix = 'v_head.summary.' if kind == 'bases' else 'summary.'
                meta = slices.archive_metadata(f, prefix)
                # Original v4.6 head metadata lacks physical file offsets. All
                # previously checked fields must still match the stricter reader.
                for key, fields in row['checkpoint']['head'].items():
                    check(all(meta['head'][key][k] == v for k, v in fields.items()),
                          'checkpoint_head_metadata_changed')
                item.update(checkpoint_file_private=str(f), checkpoint_file_sha256=setup.sha(f),
                            checkpoint=meta)
            else:
                cfg = load(Path(actual['path_private']) / 'adapter_config.json')
                check(setup.sha(Path(actual['path_private']) / 'adapter_model.safetensors') ==
                      row['weights_sha256'], 'adapter_weight_changed')
                item.update(config_private=cfg, weights_sha256=row['weights_sha256'],
                            projection=projection(cfg))
            by_id[item['id']] = item; artifacts.append(item)
    check(set(by_id) == {'B001', 'A001', 'A002', 'H001', 'H002'}, 'candidate_set_changed')
    check(by_id['A001']['weights_sha256'] == by_id['A002']['weights_sha256'] and
          by_id['A001']['config_private'] == by_id['A002']['config_private'] and
          by_id['H001']['checkpoint_file_sha256'] == by_id['H002']['checkpoint_file_sha256'],
          'retained_copy_equivalence_changed')
    check(Path(by_id['A002']['path_private']).parent == Path(by_id['H002']['path_private']).parent,
          'selected_development_bundle_not_colocated')
    base = by_id['B001']
    check(base['sha256'] == prior.REPORTED['base'] and
          base['checkpoint']['body_namespace'] == 'qwen2_causal_lm', 'base_identity_or_layout_changed')
    names = {'tokenizer.json', 'tokenizer_config.json', 'special_tokens_map.json', 'vocab.json',
             'merges.txt', 'added_tokens.json'}
    tok = [f for f in base['files'] if f['name'] in names]
    check(tok and prior.digest(tok) == prior.REPORTED['tokenizer'], 'tokenizer_identity_changed')
    return {'report_path_private': str(path), 'report_sha256': setup.sha(path),
            'selected': {'base': 'B001', 'adapter': 'A002', 'head': 'H002'},
            'artifacts_private': artifacts, 'tokenizer_sha256': prior.digest(tok),
            'historical_training_pairing_verified': False, 'development_only': True}


def verify_models(binding):
    check(setup.sha(binding['report_path_private']) == binding['report_sha256'], 'checkpoint_report_changed')
    for a in binding['artifacts_private']:
        actual = prior.artifact(setup.no_links(a['path_private']))
        check(actual['sha256'] == a['sha256'] and actual['files'] == a['files'],
              'protected_checkpoint_changed')


def verify_environment(binding):
    receipt = load(binding['receipt_path_private'])
    check(setup.sha(binding['receipt_path_private']) == binding['receipt_sha256'] and
          setup.sha(binding['installed_manifest_path_private']) == binding['installed_manifest_sha256'] and
          setup.sha(binding['qualification_path_private']) == binding['qualification_sha256'] and
          setup.sha(Path(binding['qualification_path_private']).parent /
                    'qualification_authorization_private.json') == binding['qualification_approval_sha256'],
          'runtime_evidence_changed')
    check(setup.environment_files(Path(binding['destination_private'])) ==
          load(binding['installed_manifest_path_private']), 'protected_environment_changed')
    check(setup.inspect_base(receipt['plan']['base']['executable']) == binding['base_identity_private'],
          'base_interpreter_changed')


def make_plan(root, release, bundle):
    check(root == setup.outside_git(root), 'private_root_invalid')
    r = runtime(root, bundle); m = model_binding(root)
    output_root = root / 'gpu-fit-initial'
    for item in m['artifacts_private']:
        p = Path(item['path_private'])
        check(output_root != p and output_root not in p.parents and p not in output_root.parents,
              'report_root_overlaps_checkpoint')
    check(shutil.disk_usage(root).free >= LIMITS['minimum_report_disk_bytes'], 'insufficient_report_disk')
    return {'schema': 'arabicprm-synthetic-fit-plan-v4.7', 'release_sha256': digest(release),
            'runtime_private': r, 'models_private': m, 'limits': LIMITS.copy(),
            'operations': list(OPS), 'synthetic_text_sha256': hashlib.sha256(SYNTHETIC.encode()).hexdigest(),
            'selection_sha256': release['files']['selection.json'], 'seed': 42,
            'quantization': {'type': 'nf4', 'double_quant': True, 'compute_dtype': 'float16',
                             'attention': 'eager', 'device': 'cuda:0', 'cpu_disk_offload': False},
            'model_components': {'base_body_loads': 2, 'adapter_attaches': 1,
                                 'original_head_restores': 1, 'trained_head_restores': 1},
            'controlled_experiment_authorized': False, 'benchmark_results': None}


def validate_plan(plan, release):
    check(plan['schema'] == 'arabicprm-synthetic-fit-plan-v4.7' and digest(plan['limits']) == digest(LIMITS) and
          plan['operations'] == list(OPS) and plan['release_sha256'] == digest(release) and
          plan['selection_sha256'] == release['files']['selection.json'] and plan['seed'] == 42 and
          plan['controlled_experiment_authorized'] is False and plan['benchmark_results'] is None,
          'fit_plan_scope_mismatch')
    check(plan['runtime_private']['installation_plan_sha256'] == PLAN_INSTALL and
          plan['runtime_private']['lock_sha256'] == LOCK and
          plan['models_private']['selected'] == {'base': 'B001', 'adapter': 'A002', 'head': 'H002'} and
          plan['models_private']['historical_training_pairing_verified'] is False and
          plan['models_private']['development_only'] is True, 'fit_identity_mismatch')
    check(plan['quantization'] == {'type': 'nf4', 'double_quant': True, 'compute_dtype': 'float16',
          'attention': 'eager', 'device': 'cuda:0', 'cpu_disk_offload': False} and
          plan['model_components'] == {'base_body_loads': 2, 'adapter_attaches': 1,
              'original_head_restores': 1, 'trained_head_restores': 1} and
          plan['synthetic_text_sha256'] == hashlib.sha256(SYNTHETIC.encode()).hexdigest(),
          'fit_settings_mismatch')


def real_guard():
    if os.environ.get('CI') or os.environ.get('GITHUB_ACTIONS'):
        raise ValueError('GPU FIT EXECUTION BLOCKED IN CI; zero model operations.')
    check(sys.platform == 'win32', 'real_fit_is_windows_only')
    import ctypes
    check(not ctypes.windll.shell32.IsUserAnAdmin(), 'non_administrator_window_required')


def hardware_preflight():
    """Installed driver metadata only; no CUDA/ML import, unload or model call."""
    import ctypes
    tool = setup.no_links(Path(os.environ['WINDIR']) / 'System32/nvidia-smi.exe')
    check(tool.is_file(), 'installed_nvidia_smi_required')
    result = subprocess.run([str(tool), '--id=0', '--query-gpu=memory.free,memory.total',
        '--format=csv,noheader,nounits'], capture_output=True, text=True, timeout=20, check=True)
    rows = result.stdout.strip().splitlines()
    check(len(rows) == 1 and len(rows[0].split(',')) == 2, 'unambiguous_gpu_metadata_required')
    free, total = [int(x.strip()) * 1024**2 for x in rows[0].split(',')]
    check(free >= LIMITS['minimum_free_gpu_bytes'] and total >= int(5.5 * 1024**3),
          'insufficient_free_gpu_memory_wait_no_automatic_unload')
    class Memory(ctypes.Structure):
        _fields_ = [('length', ctypes.c_ulong), ('load', ctypes.c_ulong)] + [
            (k, ctypes.c_ulonglong) for k in ('total', 'available', 'page_total', 'page_available',
                                            'virtual_total', 'virtual_available', 'extended')]
    memory = Memory(); memory.length = ctypes.sizeof(memory)
    check(ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(memory)), 'ram_metadata_unavailable')
    check(memory.available >= LIMITS['minimum_available_ram_bytes'], 'insufficient_available_ram')
    return {'driver_tool_sha256': setup.sha(tool), 'gpu_free_bytes': free,
            'gpu_total_bytes': total, 'available_ram_bytes': memory.available, 'model_operations': 0}


def actual_identity():
    import ctypes
    size = ctypes.c_ulong(1024); text = ctypes.create_unicode_buffer(size.value)
    check(ctypes.windll.secur32.GetUserNameExW(2, text, ctypes.byref(size)), 'actual_windows_identity_unavailable')
    return text.value


def approval(plan, identity, when):
    check(type(identity) is str and identity.strip(), 'approval_identity_required')
    moment = datetime.fromisoformat(when)
    check(moment.utcoffset() is not None and moment <= datetime.now(timezone.utc),
          'actual_past_or_present_approval_time_required')
    return {'schema': 'arabicprm-local-synthetic-fit-approval-v4.7', 'scope': 'one_synthetic_gpu_fit',
            'approved': True, 'approved_by_private': identity, 'approved_at_utc': when,
            'plan_sha256': digest(plan), 'release_sha256': plan['release_sha256'],
            'limits': LIMITS.copy(), 'controlled_experiment_authorized': False}


def validate_approval(value, plan):
    expected = approval(plan, value['approved_by_private'], value['approved_at_utc'])
    check(digest(value) == digest(expected), 'approval_identity_or_scope_mismatch')


class Ledger:
    """Immutable numbered charge/mirror/witness/outcome files; no mutable counter.

    A partial write or unmirrored charge stops execution conservatively. The
    fixed parent claim forbids starting a replacement run at another output path.
    """
    def __init__(self, path, plan, *, create=False):
        self.path, self.plan = Path(path), plan
        if create:
            self.path.mkdir(exist_ok=False)
            (self.path / 'mirror').mkdir()
            setup.write_new(self.path / 'identity.json', {'plan_sha256': digest(plan), 'operations': list(OPS)})

    def read(self):
        check(load(self.path / 'identity.json') == {'plan_sha256': digest(self.plan), 'operations': list(OPS)},
              'ledger_identity_corrupt')
        previous = digest(self.plan); rows = []
        allowed = {'identity.json', 'mirror'}
        for i, op in enumerate(OPS):
            name = f'{i:02d}-charge.json'; a = self.path / name; b = self.path / 'mirror' / name
            if not a.exists() and not b.exists():
                continue
            check(len(rows) == i and a.exists() and b.exists(), 'ledger_charge_gap_or_partial_write')
            row = load(a)
            check(row == load(b) and set(row) == {'index', 'operation', 'plan_sha256', 'previous', 'payload'} and
                  row['index'] == i and row['operation'] == op and row['plan_sha256'] == digest(self.plan) and
                  row['previous'] == previous, 'ledger_charge_corrupt')
            previous = digest(row); rows.append(row); allowed.add(name)
            for suffix in ('dispatch', 'outcome'):
                n = f'{i:02d}-{suffix}.json'; p = self.path / n
                if p.exists():
                    value = load(p)
                    check(value['charge_sha256'] == digest(row), 'ledger_witness_or_outcome_corrupt')
                    if suffix == 'outcome':
                        check((self.path / f'{i:02d}-dispatch.json').exists(), 'outcome_without_dispatch')
                    allowed.add(n)
        check({p.name for p in self.path.iterdir()} == allowed, 'unrecognized_ledger_file')
        check({p.name for p in (self.path / 'mirror').iterdir()} ==
              {f'{i:02d}-charge.json' for i in range(len(rows))}, 'ledger_mirror_corrupt')
        return rows

    def reserve(self, op, payload):
        rows = self.read(); i = len(rows)
        check(i < len(OPS) and op == OPS[i], 'fit_budget_exhausted_or_wrong_order')
        if i:
            old = load(self.path / f'{i-1:02d}-outcome.json')
            check(old['result']['status'] == 'ok', 'previous_operation_incomplete_or_failed')
        row = {'index': i, 'operation': op, 'plan_sha256': digest(self.plan),
               'previous': digest(rows[-1]) if rows else digest(self.plan), 'payload': payload}
        setup.write_new(self.path / f'{i:02d}-charge.json', row)
        setup.write_new(self.path / 'mirror' / f'{i:02d}-charge.json', row)
        return digest(row)

    def dispatch(self, op, charge):
        rows = self.read(); i = len(rows) - 1
        check(i >= 0 and rows[i]['operation'] == op and digest(rows[i]) == charge, 'dispatch_charge_mismatch')
        setup.write_new(self.path / f'{i:02d}-dispatch.json', {'charge_sha256': charge})

    def finish(self, op, result):
        rows = self.read(); i = len(rows) - 1
        check(i >= 0 and rows[i]['operation'] == op and result['status'] in ('ok', 'failed'),
              'outcome_charge_mismatch')
        setup.write_new(self.path / f'{i:02d}-outcome.json',
                        {'charge_sha256': digest(rows[i]), 'result': result})

    def complete(self):
        rows = self.read()
        check(len(rows) == len(OPS) and all(load(self.path / f'{i:02d}-outcome.json')['result']['status'] == 'ok'
              for i in range(len(OPS))), 'fit_operations_incomplete')


def claim(root, report, plan, approved):
    validate_approval(approved, plan)
    check(report.parent == root / 'reports' and report.is_dir(), 'claim_report_boundary')
    setup.write_new(root / 'execution_claim.json',
        {'schema': 'arabicprm-one-shot-fit-claim-v4.7', 'plan_sha256': digest(plan),
         'approval_sha256': digest(approved), 'report_id': report.name})
    setup.write_new(report / 'approval_private.json', approved)
    Ledger(report / 'ledger', plan, create=True)


def stage(report, data):
    code = report / 'code'; code.mkdir(exist_ok=False)
    for name, raw in data.items():
        check(not Path(name).is_absolute() and '..' not in Path(name).parts, 'capsule_path_invalid')
        p = code / name; p.parent.mkdir(parents=True, exist_ok=True)
        with p.open('xb') as f:
            f.write(raw); f.flush(); os.fsync(f.fileno())
    return code


def run_worker(report, plan):
    ledger = Ledger(report / 'ledger', plan)
    token = uuid.uuid4().hex + uuid.uuid4().hex
    setup.write_new(report / 'worker_authorization_private.json',
        {'plan_sha256': digest(plan), 'token_sha256': hashlib.sha256(token.encode()).hexdigest()})
    env = setup.child_env(report)
    scratch = report / 'scratch'; scratch.mkdir()
    env.update(ARABICPRM_FIT_TOKEN=token, CUBLAS_WORKSPACE_CONFIG=':4096:8',
               CUDA_MODULE_LOADING='LAZY', CUDA_CACHE_PATH=str(scratch / 'cuda-cache'),
               TORCH_HOME=str(scratch / 'torch'), TRITON_CACHE_DIR=str(scratch / 'triton'),
               XDG_CACHE_HOME=str(scratch / 'xdg'), HF_HUB_DISABLE_PROGRESS_BARS='1')
    cmd = [plan['runtime_private']['python_private'], '-I', '-B',
           str(report / 'code/gpu_fit_worker_v4_7.py'), str(report)]
    messages = queue.Queue(); start = time.monotonic(); done = False
    with (report / 'worker_private.log').open('x', encoding='utf-8') as log:
        process = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT, cwd=report, env=env, text=True, encoding='utf-8', errors='strict', bufsize=1)
        def reader():
            try:
                for line in process.stdout:
                    messages.put(line)
            finally:
                messages.put(None)
        threading.Thread(target=reader, daemon=True).start()
        try:
            while time.monotonic() - start < LIMITS['max_seconds']:
                try:
                    line = messages.get(timeout=1)
                except queue.Empty:
                    continue
                if line is None:
                    break
                log.write(line); log.flush()
                check(len(line) <= 1024 * 1024, 'worker_event_too_large')
                if not line.startswith(PREFIX):
                    continue
                event = json.loads(line[len(PREFIX):]); kind = event['kind']
                if kind == 'reserve':
                    charge = ledger.reserve(event['operation'], event['payload'])
                    process.stdin.write(json.dumps({'grant': charge}) + '\n'); process.stdin.flush()
                    print('Reserved:', event['operation'], flush=True)
                elif kind == 'outcome':
                    ledger.finish(event['operation'], event['result'])
                elif kind == 'complete':
                    rows = ledger.read()
                    check(len(rows) == len(OPS) and all(load(ledger.path / f'{i:02d}-outcome.json')['result']['status'] == 'ok'
                          for i in range(len(OPS))), 'incomplete_fit_claimed_success')
                    done = True
                elif kind == 'failure':
                    break
                else:
                    raise ValueError('unexpected_worker_event')
            if not done:
                raise ValueError('fit_interrupted_failed_or_timeout_no_automatic_retry')
            check(process.wait(timeout=30) == 0, 'fit_worker_failed')
        finally:
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    process.kill(); process.wait(timeout=10)
            process.stdin.close(); process.stdout.close()


def status(report, plan, state, *, error=None, output=None):
    p = report / 'ledger'
    reservations = len(list(p.glob('*-charge.json'))) if p.exists() else 0
    dispatched = len(list(p.glob('*-dispatch.json'))) if p.exists() else 0
    observed = []; integrity = True
    if p.exists() and plan is not None:
        try:
            rows = Ledger(p, plan).read()
            for i, row in enumerate(rows):
                outcome = p / f'{i:02d}-outcome.json'
                result = load(outcome)['result'] if outcome.exists() else {'status': 'reserved_without_result'}
                detail = result.get('details_private', {})
                keys = ('length', 'batch_size', 'logits_shape', 'logits_dtype', 'reward_shape',
                        'rewards_finite_and_in_unit_interval', 'all_lm_logits_finite_checked',
                        'peak_allocated_bytes', 'peak_reserved_bytes',
                        'elapsed_seconds_including_shape_reward_checks', 'semantic_accuracy_measured')
                observed.append({'operation': row['operation'], 'status': result['status'],
                                 **{k: detail[k] for k in keys if k in detail}})
        except (ValueError, OSError, KeyError, TypeError):
            integrity = False
    value = {'schema': 'arabicprm-fit-share-v4.7', 'status': state,
        'plan_sha256': digest(plan) if plan else None,
        'release_sha256': plan['release_sha256'] if plan else None,
        'reservations_consumed': reservations, 'operations_dispatched': dispatched,
        'maximum_reservations': len(OPS), 'generation_requests': 0, 'benchmark_scoring_cells': 0,
        'model_fit_demonstrated': state == 'bounded_nf4_fit_demonstrated_development_only',
        'historical_training_pairing_verified': False, 'development_only': True,
        'experiment_authorized': False, 'active_experiment_budget': False,
        'independent_human_annotations': 0, 'automatic_retry_allowed': False,
        'error_code': error, 'ledger_integrity': integrity, 'observed_operations': observed,
        'checkpoint_selection': {'adapter': 'A002', 'head': 'H002'}}
    target = output or report
    setup.write_new(target / 'share_status.json', value)
    print('STATUS:', state)
    print('Share ONLY:', target / 'share_status.json')
    return value


def consent_and_run(root, report, plan, release, data, *, confirm=input,
                    identity=actual_identity, worker=run_worker,
                    verifier=None, guard=real_guard):
    guard(); validate_plan(plan, release)
    check(not (root / 'execution_claim.json').exists(), 'existing_one_shot_claim_preserved_no_retry')
    token = 'AUTHORIZE FIT ' + digest(plan)[:12]
    print('LOCAL SEPARATE AUTHORIZATION REQUIRED — synthetic hardware fit only.')
    print('Plan SHA256:', digest(plan)); print('Release SHA256:', digest(release))
    print('Private plan for review (keep local):', report / 'plan_private.json')
    print('Base bundle SHA256:', next(a['sha256'] for a in plan['models_private']['artifacts_private']
          if a['id'] == 'B001'))
    print('Tokenizer bundle SHA256:', plan['models_private']['tokenizer_sha256'])
    print('A002/H002: development-only; historical training pairing UNVERIFIED.')
    print('1 tokenizer load; 2 fresh NF4 condition loads; 4 synthetic forwards (32/1024 tokens, batch 1).')
    print('Two base-body loads, one adapter attachment; original/trained heads restored from verified bytes.')
    print('30-minute timeout; NO generation, benchmark scoring, training, downloads, retries or refunds.')
    print('Selected adapter/head SHA256:', *(a.get('weights_sha256', a.get('checkpoint_file_sha256'))
        for a in plan['models_private']['artifacts_private'] if a['id'] in ('A002', 'H002')))
    print('Original PEFT config stays unchanged; omit ONLY five known null fields in memory; log every warning.')
    try:
        answer = confirm('Type ' + token + ' to grant this separate local authorization; anything else cancels: ')
    except (EOFError, KeyboardInterrupt):
        answer = ''
    if answer.strip() != token:
        status(report, plan, 'cancelled_zero_model_operations')
        return 2
    if verifier is None:
        verifier = lambda: (verify_environment(plan['runtime_private']), verify_models(plan['models_private']))
    verifier()  # Recheck AFTER real consent and before the one-shot allowance.
    if worker is run_worker:
        hardware_preflight()
    approved = approval(plan, identity(), datetime.now(timezone.utc).isoformat())
    claim(root, report, plan, approved)
    code = stage(report, data)
    setup.write_new(code / 'fit_release.json', release)
    try:
        worker(report, plan)
        Ledger(report / 'ledger', plan).complete()
        verifier()
        status(report, plan, 'bounded_nf4_fit_demonstrated_development_only')
        return 0
    except (Exception, KeyboardInterrupt) as exc:
        setup.write_new(report / 'failure_private.json', {'type': type(exc).__name__, 'error_private': str(exc)})
        status(report, plan, 'fit_failed_or_interrupted_preserve_claim', error='private_details_require_review')
        return 1


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--offer-fit', action='store_true')
    parser.add_argument('--self-check', action='store_true')
    args = parser.parse_args(argv)
    release, data, bundle = capsule()
    if args.self_check:
        print('GPU FIT CAPSULE VERIFIED:', digest(release), '; zero model operations.')
        return 0
    real_guard()
    # Fixed namespace, not user-configurable, shared by future patch versions.
    root = setup.outside_git(Path(os.environ['LOCALAPPDATA']) / 'ArabicPRM')
    fit = setup.outside_git(root / 'gpu-fit-initial')
    fit.mkdir(exist_ok=True)
    if (fit / 'execution_claim.json').exists():
        c = load(fit / 'execution_claim.json')
        check(type(c['report_id']) is str and Path(c['report_id']).name == c['report_id'], 'claim_report_id_invalid')
        old = fit / 'reports' / c['report_id']
        print('EXISTING FIT CLAIM: report-only; no operation will be repeated.')
        print('Preserved report:', old)
        if (old / 'share_status.json').is_file():
            print('Share ONLY:', old / 'share_status.json')
        else:
            # Recovery writes a NEW report only. Never complete or alter the old
            # partial ledger/approval, and never restart its worker.
            old_plan = load(old / 'plan_private.json')
            check(digest(old_plan) == c['plan_sha256'], 'claimed_plan_changed')
            observed = fit / 'reports' / ('inspection-' + uuid.uuid4().hex)
            observed.mkdir(exist_ok=False)
            summary = status(old, old_plan, 'fit_interrupted_preserve_claim', error='no_completed_report', output=observed)
            setup.write_new(observed / 'inspection_private.json', {'inspected_report_id': old.name,
                'summary_sha256': digest(summary), 'operations_repeated': 0})
        print('Do not delete or replace the claim; no automatic retry is available.')
        return 1
    reports = fit / 'reports'; reports.mkdir(exist_ok=True)
    report = reports / uuid.uuid4().hex; report.mkdir(exist_ok=False)
    plan = None
    try:
        setup.write_new(report / 'hardware_preflight_private.json', hardware_preflight())
        plan = make_plan(root, release, bundle); validate_plan(plan, release)
        setup.write_new(report / 'plan_private.json', plan)
        setup.write_new(report / 'authorization_request_PENDING.json',
            {'schema': 'arabicprm-fit-request-v4.7', 'plan_sha256': digest(plan), 'limits': LIMITS,
             'approved': False, 'approved_by': None, 'approved_at_utc': None})
        if not args.offer_fit:
            status(report, plan, 'prepared_no_model_operations_no_authorization')
            return 0
        return consent_and_run(fit, report, plan, release, data)
    except (Exception, KeyboardInterrupt) as exc:
        if not (report / 'share_status.json').exists():
            setup.write_new(report / 'preparation_failure_private.json',
                {'type': type(exc).__name__, 'error_private': str(exc)})
            status(report, plan, 'preparation_stopped_zero_model_operations', error='private_details_require_review')
        return 1


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (Exception, KeyboardInterrupt) as exc:
        print('GPU FIT STOPPED:', str(exc), file=sys.stderr)
        sys.exit(1)
