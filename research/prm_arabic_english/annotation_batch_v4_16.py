"""Reuse the fixed fifty selector, now excluding all155 previous development IDs."""
import ast
import copy
import hashlib
from pathlib import Path

import annotation_batch_v4_11 as previous
import armath_feasibility_v4 as panel
from native_study_v1 import digest, require

SEED = 'armath-additional50-development-v4.16-20261216'
SELECTOR_SHA256 = '3f4cb9b11265876455a22952f15681eb01ee9f1ec363e0770a3364d3b83e381c'


def select(records, previous_ids):
    raw = Path(previous.__file__).read_bytes()
    require(hashlib.sha256(raw).hexdigest() == SELECTOR_SHA256, 'original selector changed')
    node = copy.deepcopy(next(n for n in ast.parse(raw).body if isinstance(n, ast.FunctionDef) and n.name == 'select'))
    targets = [n for n in ast.walk(node) if isinstance(n, ast.Compare) and
               ast.unparse(n.left) == 'len(previous_ids)' and len(n.comparators) == 1 and
               isinstance(n.comparators[0], ast.Constant) and n.comparators[0].value == 100]
    require(len(targets) == 1, 'selector prior-cohort guard changed')
    targets[0].comparators[0].value = 155
    namespace = dict(previous.__dict__); namespace['SEED'] = SEED
    exec(compile(ast.fix_missing_locations(ast.Module(body=[node], type_ignores=[])),
                 '<arabicprm-fixed50-v4.16>', 'exec'), namespace)
    return namespace['select'](records, previous_ids)


def freeze(audit_directory):
    summary, records = panel.read_verified_audit(audit_directory)
    old100 = panel.select(summary, records)[0]
    load = lambda name: previous.json.loads((panel.ROOT/name).read_bytes())
    old50 = load('research/annotation_v4_11/selection.json')['selected']
    old5 = load('research/annotation_v4_15/selection.json')['selected']
    prior = {r['problem_id'] for r in old100+old50+old5}
    require(len(prior) == 155, 'exact existing155 required')
    selected = select(records, prior)
    result = {'kind': 'fixed_additional50_AI_annotation_selection_v4.16', 'seed': SEED,
        'source_revision': panel.SOURCE_REVISION, 'previous155_ids_sha256': digest(sorted(prior)),
        'original_selector_sha256': SELECTOR_SHA256,
        'selector_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'rule': 'unchanged v4.11 priority/quota rule with new seed and155 prior exclusions; development-only, no future-test component, known overlap, prior ID or folded duplicate; ten per heuristic bucket; no success filter or replacement',
        'annotation_started': False, 'human_annotations': 0, 'new_model_operations': 0,
        'replacement_after_annotation_allowed': False, 'buckets_are_heuristic_not_human_domains': True,
        'future_test_candidates_selected': 0, 'future_test_reservations_changed': 0,
        'selected': [{k: r[k] for k in ('problem_id','source_path','json_pointer','source_url',
            'canonical_source_record_sha256','question_utf8_sha256','equation_utf8_sha256',
            'punctuation_normalized_sha256','template_component_id','equation_template_id')} |
            {'bucket': panel.bucket(r)} for r in selected]}
    result['selection_sha256'] = digest(result)
    return result
