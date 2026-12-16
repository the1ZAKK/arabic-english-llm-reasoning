"""Read-only binding from a completed v4.16 qualification to frozen PRM cells.

No model imports, capability probes, generation, approval or inference occur here.
The old safetensors-only inventory prerequisite is deliberately not reused for
the actually qualified B001 .bin / A002 adapter / H002 .pt selection.
"""
import hashlib
import json
from pathlib import Path

import armath_backend_v4_2 as legacy_backend
import armath_executor_v4_2 as frozen
import armath_handoff_v4_16 as handoff
import matched_qualification_v4_16 as qualification
from native_study_v1 import digest, require, sha
from scoring_diagnosis_v3_1 import validate_condition, comparison_reasons

PLAN_SHA = '449007ae54fa7ac96022f568b38ff3bd42ddd438ec20ebdf97ce0c101cd7d680'
RELEASE_SHA = '4664c317c4e11ca1a4b3a1dc50721496870590f5d3bdaafcbd74f6f4493c09d3'
ATTENTION_SHA = handoff.ATTENTION_SHA
ATTENTION_SPEC = 'qwen2-eager-fp32-scores-mask-sentinels-v4.15'


def context(report):
    """A share JSON alone cannot satisfy this actual receipt/claim/history gate."""
    report = Path(report)
    binding = handoff.verified_qualification(report)
    old, previous, fit = qualification.dependencies(report)
    model_plan, tokenizer = qualification.verify_prepared(report, old, previous, fit)
    require(qualification.digest(qualification.load(report/'plan_private.json')) == PLAN_SHA and
            qualification.load(report/'plan_private.json')['release_sha256'] == RELEASE_SHA,
            'Only the exact qualified v4.16 plan/release can bind scoring')
    require(qualification.load(report/'selected_model_plan_private.json') == model_plan,
            'Selected qualified model plan changed')
    heads = qualification.load(report/'head_bytes_private.json')
    require(all(heads[k]['source_all_finite'] and heads[k]['fp16_conversion_all_finite']
                for k in ('B001', 'H002')), 'Qualified heads are not finite')
    return {'binding': binding, 'model_plan': model_plan, 'tokenizer': tokenizer,
            'device': qualification.load(report/'device_private.json'), 'heads': heads,
            'qualification_report_private': str(report.resolve())}


def checkpoint_roles(model_plan):
    models = model_plan['models_private']
    require(models['selected'] == {'base': 'B001', 'adapter': 'A002', 'head': 'H002'} and
            models['historical_training_pairing_verified'] is False and models['development_only'] is True,
            'Only the retained development B001/A002/H002 selection is supported')
    by_id = {r['id']: r for r in models['artifacts_private']}
    require(all(k in by_id for k in ('B001', 'A002', 'H002')), 'Selected checkpoint absent')
    base, adapter, head = (by_id[k] for k in ('B001', 'A002', 'H002'))
    require(Path(base['checkpoint_file_private']).name == 'pytorch_model.bin' and
            Path(head['checkpoint_file_private']).suffix == '.pt', 'Qualified .bin/.pt formats required')
    for item in (base, adapter, head):
        require(sha(item['sha256']), 'Actual checkpoint manifest hash required')
    require(sha(base['checkpoint_file_sha256']) and sha(head['checkpoint_file_sha256']),
            'Actual bounded head source-file hashes required')
    return by_id


def runtime_binding(qualified, inventory, extraction_sha):
    """Pure construction over *verified* private evidence; never guesses hashes."""
    require(sha(extraction_sha), 'Versioned extraction identity required')
    model_plan = qualified['model_plan']; models = model_plan['models_private']
    by_id = checkpoint_roles(model_plan)
    require(qualified['binding']['qualified_plan_sha256'] == PLAN_SHA and
            qualified['binding']['attention_component_sha256'] == ATTENTION_SHA,
            'Matched receipt attention/plan binding changed')
    require(inventory.get('kind') == 'armath_readonly_inventory_v4_2' and
            inventory['ollama']['exact_digest_match'] is True and
            inventory['ollama']['observed_digest'] == frozen.policy.MODEL_DIGEST and
            inventory['ollama_storage']['integrity_verified'] is True,
            'Exact local generator metadata and blob integrity are required')
    require(Path(inventory['python_executable']).resolve() ==
            Path(model_plan['runtime_private']['python_private']).resolve(), 'Inventory interpreter differs')
    for role, key in (('base', 'B001'), ('adapter', 'A002'), ('reward_head', 'H002')):
        require(Path(inventory['artifacts'][role]['path']).resolve() == Path(by_id[key]['path_private']).resolve(),
                'Inventory path differs from qualified checkpoint: '+role)
        require(inventory['artifacts'][role]['sha256'] == by_id[key]['sha256'],
                'Inventory bytes differ from qualified checkpoint: '+role)
    require(inventory['artifacts']['tokenizer']['sha256'] == models['tokenizer_sha256'],
            'Tokenizer identity differs from qualified source')
    show = inventory['ollama']['show'] or {}
    contexts = [v for k, v in show.get('model_info', {}).items() if k.endswith('.context_length')]
    require(contexts and all(type(v) is int for v in contexts) and max(contexts) >= 2048 and
            any(type(v) is bool and v is False for v in show.get('thinking', {}).get('values', [])),
            'Generator context/thinking-off metadata is missing')
    device = qualified['device']
    hardware = {k: device[k] for k in ('name', 'compute_capability', 'total_gpu_bytes', 'torch', 'cuda_build')}
    require(hardware['compute_capability'] == [7, 5], 'Qualified device identity required')
    settings = {'seed': 42, 'deterministic_algorithms': True, 'tf32': False,
                'cudnn_benchmark': False, 'cublas_workspace_config': ':4096:8',
                'use_cache': False, 'batch_size': 1}
    conditions = {}
    for role in frozen.policy.ROLES:
        adapted = role == 'adapter_nf4'
        condition = {
            'base_weights_sha256': by_id['B001']['sha256'], 'tokenizer_sha256': models['tokenizer_sha256'],
            'input_policy_sha256': frozen.policy.byte_sha((frozen.policy.ROOT/'model_utils/io_utils.py').read_bytes()),
            'extraction_sha256': extraction_sha,
            'software_sha256': digest({'installed_manifest_sha256': model_plan['runtime_private']['installed_manifest_sha256'],
                                       'python': inventory['python'], 'packages': inventory['packages']}),
            'determinism_sha256': digest(settings), 'hardware_sha256': digest(hardware), 'device': 'cuda:0',
            'compute_dtype': 'float16', 'precision': 'nf4',
            'quantization': {'bits': 4, 'type': 'nf4', 'double_quant': True},
            'adapter_bundle_sha256': by_id['A002']['sha256'] if adapted else None,
            'reward_head_sha256': digest(qualified['heads']['H002' if adapted else 'B001']['head_parameters'])}
        validate_condition(role, condition); conditions[role] = condition
    require(not comparison_reasons(conditions['base_nf4'], conditions['adapter_nf4'], 'adaptation'),
            'Qualified base/adapted conditions are unmatched')
    return {'conditions': conditions, 'settings': settings, 'hardware': hardware,
            'qualified_binding': qualified['binding'], 'checkpoint_formats': {'base': 'pytorch_model.bin', 'head': '.pt'},
            'attention_component_sha256': ATTENTION_SHA, 'attention_policy': ATTENTION_SPEC,
            'historical_training_pairing_verified': False, 'development_only': True,
            'ollama_version': inventory['ollama']['version'], 'model_digest': frozen.policy.MODEL_DIGEST,
            'ollama_manifest_sha256': inventory['ollama_storage']['manifest_sha256'],
            'ollama_blobs': inventory['ollama_storage']['blobs'], 'show_sha256': digest(show)}


def verify_inventory(inventory, expected, qualified):
    """No capability subprocess, ML import, tokenization or inference probe."""
    for kind in ('base', 'adapter', 'reward_head'):
        require(legacy_backend.inventory.artifact(inventory['artifacts'][kind]['path']) == inventory['artifacts'][kind],
                'Actual local artifact changed: '+kind)
    require(legacy_backend.inventory.package_versions() == inventory['packages'], 'Installed packages changed')
    fresh = dict(inventory)
    fresh['ollama'] = legacy_backend.inventory.ollama()
    fresh['ollama_storage'] = legacy_backend.inventory.ollama_storage(inventory.get('ollama_models_dir'))
    require(runtime_binding(qualified, fresh, expected['conditions']['base_nf4']['extraction_sha256']) == expected,
            'Actual local generator/runtime/qualified checkpoint identity differs')
