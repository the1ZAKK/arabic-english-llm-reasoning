"""Fix fifty NEW development IDs before Arabic annotation; no model runner."""
from collections import Counter
import hashlib
import json
from pathlib import Path

import armath_feasibility_v4 as panel
from native_study_v1 import digest, require

SEED = 'armath-additional50-development-v4.11-20261210'
PREVIOUS_ANNOTATIONS = '3f365a526e3465e4f69734b8571e225d8a3486478b6f60e5cbe1e8d70e6c79b8'


def select(records, previous_ids):
    by_id = {r['problem_id']: r for r in records}
    require(len(by_id) == len(records) and len(previous_ids) == 100 and
            set(previous_ids) <= set(by_id), 'exact previous panel required')
    previous = [by_id[key] for key in previous_ids]
    seen = {r['punctuation_normalized_sha256'] for r in previous}
    templates = Counter(r['equation_template_id'] for r in previous)
    components = Counter(r['template_component_id'] for r in previous)
    held_out = {r['template_component_id'] for r in records
                if r['partition_proposal_not_locked'] == 'test_candidate_proposal'}
    eligible = [r for r in records if r['source_tag'] == 'novel' and
                r['partition_proposal_not_locked'] == 'development_proposal' and
                r['template_component_id'] not in held_out and
                r['problem_id'] not in previous_ids and not r['known_exact_project_overlap']]
    counts = Counter(); chosen = []
    while len(chosen) < 50:
        candidates = [r for r in eligible if counts[panel.bucket(r)] < 10 and
                      r['punctuation_normalized_sha256'] not in seen]
        require(candidates, 'insufficient development coverage; never borrow held-out IDs')
        def priority(r):
            t, c = templates[r['equation_template_id']], components[r['template_component_id']]
            return counts[panel.bucket(r)], bool(t), bool(c), t, c, digest([SEED, r['problem_id']])
        row = min(candidates, key=priority); chosen.append(row)
        seen.add(row['punctuation_normalized_sha256'])
        counts[panel.bucket(row)] += 1
        templates[row['equation_template_id']] += 1; components[row['template_component_id']] += 1
    require(set(counts) == set(panel.BUCKETS) and set(counts.values()) == {10}, 'fixed quota mismatch')
    return chosen


def freeze(audit_directory, original_panel):
    from annotation_progress_v4_8 import read_panel
    previous = read_panel(original_panel)
    _, rows = panel.read_verified_audit(audit_directory)
    chosen = select(rows, {r['problem_id'] for r in previous})
    result = {'kind': 'additional50_AI_annotation_selection_v4_11', 'seed': SEED,
        'source_revision': panel.SOURCE_REVISION, 'previous_annotations_sha256': PREVIOUS_ANNOTATIONS,
        'previous_panel_sha256': hashlib.sha256((Path(original_panel)/'review_records.jsonl').read_bytes()).hexdigest(),
        'selection_code_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'rule': 'existing development partition only; exclude prior 100 IDs and folded duplicates; exclude known project overlap and every future-test component; ten per existing heuristic bucket; prefer unseen canonical templates then components, seeded SHA256 tie-break',
        'quality_or_answer_success_filter': False, 'replacement_after_annotation_allowed': False,
        'annotation_started': False, 'human_annotations': 0, 'new_model_operations': 0,
        'buckets_are_heuristic_not_human_domains': True, 'future_test_candidates_selected': 0,
        'future_test_reservations_changed': 0, 'frozen_proposal_or_candidate_pool_changed': False,
        'selected': [{k: row[k] for k in ('problem_id','source_path','json_pointer','source_url',
            'canonical_source_record_sha256','question_utf8_sha256','equation_utf8_sha256',
            'punctuation_normalized_sha256','template_component_id','equation_template_id')} |
            {'bucket': panel.bucket(row)} for row in chosen]}
    result['selection_sha256'] = digest(result)
    return result
