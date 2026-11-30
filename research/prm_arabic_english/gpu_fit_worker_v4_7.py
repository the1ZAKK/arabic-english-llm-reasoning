"""One authorized synthetic fit worker. No ML imports at module import time."""
import hashlib
import json
import os
from pathlib import Path
import sys
import time
import warnings


def event(kind, **fields):
    print('ARABICPRM_FIT_EVENT ' + json.dumps({'kind': kind, **fields}, ensure_ascii=True,
          allow_nan=False, separators=(',', ':')), flush=True)


def sandbox(report):
    """Fail closed on network/process use and writes outside this new run.

    This is an in-process guard, not a security boundary against hostile native
    code. Only pinned installed packages and local trust_remote_code=False models
    are allowed. Checkpoint/environment byte identities are independently checked.
    """
    root = Path(report).resolve()
    def writable(p):
        if isinstance(p, int):
            return
        q = Path(os.fsdecode(p)).absolute().resolve()
        if q != root and root not in q.parents:
            raise RuntimeError('Write outside new fit report blocked')
        if q == root / 'code' or root / 'code' in q.parents:
            raise RuntimeError('Verified capsule is read-only')
    def audit(name, args):
        if name in ('socket.connect', 'socket.getaddrinfo', 'socket.bind', 'subprocess.Popen',
                    'os.system', 'os.posix_spawn', 'os.spawn'):
            raise RuntimeError('Network/process creation blocked during synthetic fit')
        if name == 'open' and len(args) > 2:
            mode, flags = args[1:3]
            if (isinstance(mode, str) and any(c in mode for c in 'wax+')) or (
                    isinstance(flags, int) and flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND)):
                writable(args[0])
        if name in ('os.mkdir', 'os.remove', 'os.rmdir', 'os.chmod', 'os.truncate'):
            writable(args[0])
        if name in ('os.rename', 'os.replace'):
            writable(args[0]); writable(args[1])
        if name in ('os.symlink', 'os.link'):
            raise RuntimeError('Links blocked during synthetic fit')
    sys.addaudithook(audit)


def repeat_ids(ids, length, vocabulary):
    if not ids or any(type(x) is not int or x < 0 or x >= vocabulary for x in ids):
        raise ValueError('Invalid synthetic tokenizer IDs')
    if length not in (32, 1024):
        raise ValueError('Synthetic token limit exceeded')
    return (ids * ((length + len(ids) - 1) // len(ids)))[:length]


class Engine:
    def __init__(self, plan):
        self.plan = plan; self.model = None; self.tokenizer = None; self.inputs = {}

    def imports_and_device(self):
        import ctypes
        import importlib.metadata
        import struct
        from gpu_fit_v4_7 import check, prior
        import torch
        from bitsandbytes.cextension import lib
        check(sys.version_info[:3] == (3, 11, 9) and struct.calcsize('P') == 8,
              'actual_interpreter_mismatch')
        check({k: importlib.metadata.version(k) for k in prior.PINS} == prior.PINS,
              'actual_package_versions_mismatch')
        check(torch.__version__ == '2.8.0+cu126' and torch.version.cuda == '12.6' and
              torch.cuda.is_available() and lib.compiled_with_cuda is True and
              str(lib._lib._name).lower().endswith('libbitsandbytes_cuda126.dll'),
              'native_cuda_library_mismatch')
        prop = torch.cuda.get_device_properties(0)
        check((prop.major, prop.minor) == (7, 5) and prop.total_memory >= int(5.5 * 1024**3) and
              'sm_75' in torch.cuda.get_arch_list(), 'actual_gpu_profile_mismatch')
        class Memory(ctypes.Structure):
            _fields_ = [('length', ctypes.c_ulong), ('load', ctypes.c_ulong)] + [
                (k, ctypes.c_ulonglong) for k in ('total', 'available', 'page_total', 'page_available',
                                                'virtual_total', 'virtual_available', 'extended')]
        mem = Memory(); mem.length = ctypes.sizeof(mem)
        check(ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(mem)), 'ram_metadata_unavailable')
        check(mem.available >= self.plan['limits']['minimum_available_ram_bytes'], 'insufficient_available_ram')
        free, total = torch.cuda.mem_get_info(0)
        check(free >= self.plan['limits']['minimum_free_gpu_bytes'], 'insufficient_free_gpu_memory')
        self.device = {'name': prop.name, 'compute_capability': [prop.major, prop.minor],
            'total_gpu_bytes': total, 'free_gpu_before_bytes': free, 'available_ram_before_bytes': mem.available,
            'torch': torch.__version__, 'cuda_build': torch.version.cuda}
        torch.manual_seed(42); torch.cuda.manual_seed_all(42); torch.use_deterministic_algorithms(True)
        torch.backends.cuda.matmul.allow_tf32 = False
        torch.backends.cudnn.allow_tf32 = False; torch.backends.cudnn.benchmark = False

    def artifact(self, identifier):
        return next(a for a in self.plan['models_private']['artifacts_private'] if a['id'] == identifier)

    def load_tokenizer(self):
        from transformers import AutoTokenizer
        from gpu_fit_v4_7 import SYNTHETIC, check, digest
        self.tokenizer = AutoTokenizer.from_pretrained(self.artifact('B001')['path_private'],
            local_files_only=True, trust_remote_code=False, use_fast=True)
        check(self.tokenizer.is_fast, 'expected_fast_tokenizer')
        encoded = self.tokenizer.encode(SYNTHETIC, add_special_tokens=True)
        vocabulary = 151936
        self.inputs = {n: repeat_ids(encoded, n, vocabulary) for n in (32, 1024)}
        return {'input_ids_sha256': {str(n): digest(ids) for n, ids in self.inputs.items()},
                'synthetic_only': True, 'vocabulary_size': vocabulary}

    def head(self, item, prefix):
        import torch
        from gpu_fit_v4_7 import slices
        buffers = slices.verified_head_buffers(item['checkpoint_file_private'], item['checkpoint_file_sha256'],
                                             item['checkpoint'], prefix)
        # Clone only the tiny, exactly bounded bytes into owned tensors.
        dtypes = {'F32': torch.float32, 'F16': torch.float16, 'BF16': torch.bfloat16}
        result = {}
        for name, row in buffers.items():
            key = name.removeprefix('v_head.')
            result[key] = torch.frombuffer(bytearray(row['bytes']), dtype=dtypes[row['dtype']]).clone().reshape(row['shape'])
        return result

    def load_condition(self, adapted):
        import torch
        from transformers import AutoModelForCausalLM, BitsAndBytesConfig
        from model_utils.prm_model import PRM_MODEL
        from gpu_fit_v4_7 import check, projection, verify_models, load
        self.close()
        check(torch.cuda.mem_get_info(0)[0] >= self.plan['limits']['minimum_free_gpu_bytes'],
              'insufficient_free_gpu_before_condition')
        verify_models(self.plan['models_private'])
        base = self.artifact('B001')
        quant = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type='nf4',
            bnb_4bit_use_double_quant=True, bnb_4bit_compute_dtype=torch.float16)
        body, info = AutoModelForCausalLM.from_pretrained(base['path_private'],
            local_files_only=True, trust_remote_code=False, weights_only=True,
            use_safetensors=False, low_cpu_mem_usage=True, quantization_config=quant,
            device_map={'': 0}, torch_dtype=torch.float16, attn_implementation='eager', output_loading_info=True)
        check(not info.get('missing_keys') and not info.get('mismatched_keys') and not info.get('error_msgs') and
              set(info.get('unexpected_keys', [])) <= {'v_head.summary.weight', 'v_head.summary.bias'},
              'incomplete_base_load_random_weights_forbidden')
        check(getattr(body, 'is_loaded_in_4bit', False) and body.hf_device_map and
              all(str(v) in ('0', 'cuda:0') for v in body.hf_device_map.values()), 'cpu_disk_offload_forbidden')
        model = PRM_MODEL(body); model.is_peft_model = False
        if adapted:
            from peft import PeftModel, LoraConfig, get_peft_model_state_dict
            from safetensors import safe_open
            a = self.artifact('A002')
            project = projection(load(Path(a['path_private']) / 'adapter_config.json'))
            check(project == a['projection'], 'adapter_projection_changed')
            # Direct strict constructor: do not use PEFT's catch/drop/retry path.
            cfg = LoraConfig(**project['projected_config_private'])
            cfg.inference_mode = True
            model.pretrained_model = PeftModel.from_pretrained(body, a['path_private'], config=cfg,
                local_files_only=True, is_trainable=False, ephemeral_gpu_offload=False)
            model.is_peft_model = True
            loaded = get_peft_model_state_dict(model.pretrained_model)
            with safe_open(str(Path(a['path_private']) / 'adapter_model.safetensors'), framework='pt', device='cpu') as f:
                check(set(loaded) == set(f.keys()), 'adapter_tensor_coverage_mismatch')
                for name, value in loaded.items():
                    check(torch.equal(value.detach().cpu(), f.get_tensor(name).to(dtype=value.dtype)),
                          'adapter_tensor_bytes_mismatch')
        self.restore_condition_head(model, adapted)
        model.v_head = model.v_head.to(device='cuda:0', dtype=torch.float16)
        model.eval()
        for parameter in model.parameters():
            parameter.requires_grad_(False)
        check(all(p.device.type == 'cuda' for p in model.parameters()), 'all_parameters_must_be_on_gpu')
        self.model = model
        return {'condition': 'adapter_nf4' if adapted else 'base_nf4', 'base_loading_info': info,
                'head_restored_strictly': True, 'all_parameters_frozen': True,
                'projection_sha256': a['projection']['projected_canonical_sha256'] if adapted else None,
                'historical_training_pairing_verified': False}

    def restore_condition_head(self, model, adapted):
        # Exactly one original-head restore and one trained-head restore over
        # the two conditions. Never restore an unused head as a hidden extra.
        item, prefix = (self.artifact('H002'), 'summary.') if adapted else (
            self.artifact('B001'), 'v_head.summary.')
        model.v_head.load_state_dict(self.head(item, prefix), strict=True)

    def forward(self, length):
        import torch
        from gpu_fit_v4_7 import check, digest
        check(self.model is not None and length in self.inputs, 'model_or_synthetic_input_absent')
        ids = torch.tensor([self.inputs[length]], dtype=torch.long, device='cuda:0')
        torch.cuda.synchronize(); torch.cuda.reset_peak_memory_stats(0); start = time.monotonic()
        with torch.inference_mode():
            logits, loss, values = self.model(input_ids=ids, attention_mask=torch.ones_like(ids),
                                              return_probs=True, use_cache=False)
        torch.cuda.synchronize()
        check(tuple(logits.shape) == (1, length, 151936) and tuple(values.shape) == (1, length) and
              loss is None, 'reward_or_logits_shape_mismatch')
        check(bool(torch.isfinite(values).all().item()) and
              bool(((values >= 0) & (values <= 1)).all().item()), 'invalid_reward_values')
        result = {'length': length, 'batch_size': 1, 'input_ids_sha256': digest(self.inputs[length]),
            'logits_shape': list(logits.shape), 'logits_dtype': str(logits.dtype),
            'reward_shape': list(values.shape), 'rewards_finite_and_in_unit_interval': True,
            'all_lm_logits_finite_checked': False,
            'peak_allocated_bytes': torch.cuda.max_memory_allocated(0),
            'peak_reserved_bytes': torch.cuda.max_memory_reserved(0),
            'elapsed_seconds_including_shape_reward_checks': time.monotonic() - start,
            'semantic_accuracy_measured': False}
        del logits, values, ids
        return result

    def operate(self, op):
        if op == 'tokenizer_load':
            return self.load_tokenizer()
        if op in ('base_load', 'adapter_load'):
            return self.load_condition(op == 'adapter_load')
        return self.forward(int(op.rsplit('_', 1)[1]))

    def close(self):
        if self.model is not None:
            self.model = None
            import gc
            import torch
            gc.collect(); torch.cuda.empty_cache()


def execute(engine, ledger, *, request, emit=event):
    """Shared deterministic orchestration; unit tests supply a fake engine only."""
    from gpu_fit_v4_7 import OPS, digest
    for op in OPS:
        payload = {'operation': op, 'synthetic_only': True}
        if '_forward_' in op:
            payload['input_ids_sha256'] = digest(engine.inputs[int(op.rsplit('_', 1)[1])])
        charge = request(op, payload)
        ledger.dispatch(op, charge)  # Exclusive witness BEFORE the actual operation.
        try:
            result = engine.operate(op)
        except BaseException as exc:
            emit('outcome', operation=op, result={'status': 'failed', 'error_type': type(exc).__name__,
                                                 'error_private': str(exc)})
            raise
        emit('outcome', operation=op, result={'status': 'ok', 'details_private': result})


def main():
    # This guard occurs before imports of torch, transformers or project code.
    if os.environ.get('CI') or os.environ.get('GITHUB_ACTIONS') or sys.platform != 'win32':
        raise SystemExit('Real GPU fit worker is Windows-only and blocked in CI')
    if len(sys.argv) != 2 or not os.environ.get('ARABICPRM_FIT_TOKEN'):
        raise SystemExit('Use the separately consented fit launcher')
    report = Path(sys.argv[1]).absolute()
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(report / 'code'))
    import gpu_fit_v4_7 as fit
    fit.real_guard()
    release, _, _ = fit.capsule()
    plan = fit.load(report / 'plan_private.json'); fit.validate_plan(plan, release)
    approved = fit.load(report / 'approval_private.json'); fit.validate_approval(approved, plan)
    authorization = fit.load(report / 'worker_authorization_private.json')
    token = os.environ.pop('ARABICPRM_FIT_TOKEN')
    fit.check(authorization == {'plan_sha256': fit.digest(plan),
        'token_sha256': hashlib.sha256(token.encode()).hexdigest()}, 'worker_authorization_mismatch')
    root = report.parent.parent
    fit.check(root.name == 'gpu-fit-initial' and root ==
        fit.setup.outside_git(Path(os.environ['LOCALAPPDATA']) / 'ArabicPRM/gpu-fit-initial'), 'worker_claim_boundary')
    fit.check(fit.load(root / 'execution_claim.json') == {'schema': 'arabicprm-one-shot-fit-claim-v4.7',
        'plan_sha256': fit.digest(plan), 'approval_sha256': fit.digest(approved), 'report_id': report.name},
        'worker_claim_mismatch')
    fit.setup.write_new(report / 'worker_started.json', {'plan_sha256': fit.digest(plan)})
    sandbox(report)
    def capture(message, category, filename, lineno, file=None, line=None):
        # Includes deprecation and producer-version warnings; none are suppressed.
        print('FIT WARNING ' + json.dumps({'category': category.__name__, 'message': str(message)},
              ensure_ascii=True), flush=True)
    warnings.showwarning = capture; warnings.simplefilter('always')
    engine = Engine(plan)
    ledger = fit.Ledger(report / 'ledger', plan)
    def request(op, payload):
        event('reserve', operation=op, payload=payload)
        line = sys.stdin.readline(4096)
        fit.check(line and len(line) < 4096, 'parent_grant_missing')
        grant = json.loads(line)
        fit.check(set(grant) == {'grant'}, 'invalid_parent_grant')
        return grant['grant']
    try:
        engine.imports_and_device()  # Inside real consent, no model loaded here.
        fit.setup.write_new(report / 'device_private.json', engine.device)
        execute(engine, ledger, request=request)
        engine.close()
        fit.verify_models(plan['models_private'])
        event('complete')
        return 0
    except BaseException as exc:
        event('failure', error_type=type(exc).__name__, error_private=str(exc))
        return 1
    finally:
        engine.close()


if __name__ == '__main__':
    sys.exit(main())
