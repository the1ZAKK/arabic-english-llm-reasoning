"""Make a private 12-problem review copy using existing sources and worksheets.

No traces, human identities, judgments, approvals, or training export are created.
"""
import argparse
import csv
import hashlib
import html
import json
from pathlib import Path

import armath_development_v4_1 as old
import armath_references_v4_2 as refs
import runtime_setup_v4_5 as setup

TEMPLATES = ('reviewers.csv', 'traces.csv', 'assessor_a.csv', 'assessor_b.csv',
             'timing.csv', 'adjudication.csv')
REFERENCE_COLUMNS = ('problem_id', 'question_sha256', 'reviewer_ref', 'prior_answer_exposure',
    'mathematical_validity', 'independently_derived_answer', 'unit', 'wording_ambiguity',
    'source_origin_evidence_decision', 'decision', 'explanation_ar', 'recorded_at_utc')


def prepare(destination):
    destination = setup.absent(destination)
    proposal = refs.proposal(); references = refs.verified(); originals = old.source_originals()
    cases = proposal['cases']
    old.require(len(cases) == 12 and len({c['problem_id'] for c in cases}) == 12,
                'Frozen development case count changed')
    # All input identities are checked before writing the separate copy.
    for c in cases:
        item = originals[c['problem_id']]
        old.require(old.byte_sha(item['question'].encode()) == c['question_sha256'] and
                    old.byte_sha(item['equation'].encode()) == c['equation_sha256'] and
                    old.digest(item) == c['source_record_sha256'], 'Original ArMATH source differs')
    destination.mkdir(parents=True, exist_ok=False)
    cards = []
    for i, c in enumerate(cases, 1):
        q = originals[c['problem_id']]['question']
        cards.append('<article><h2>' + str(i) + '. ' + html.escape(c['problem_id']) + '</h2><p lang="ar" dir="rtl">' +
            html.escape(q) + '</p><p>Source: <a href="' + html.escape(c['source_url'], quote=True) + '">' +
            html.escape(c['source_url']) + '</a>; JSON pointer <code>' + html.escape(c['json_pointer']) +
            '</code></p><p>Question SHA256: <code>' + c['question_sha256'] + '</code></p><p>Source label: novel; '
            'original authorship and independent mathematical approval remain unverified.</p></article>')
    page = ('<!doctype html><html lang="en"><meta charset="utf-8"><title>ArabicPRM development reference review</title>'
        '<meta name="viewport" content="width=device-width,initial-scale=1"><style>body{max-width:62rem;margin:2rem auto;'
        'padding:1rem;font:18px/1.6 sans-serif}article{border-top:1px solid #aaa;padding-top:1rem}code,a{overflow-wrap:anywhere}'
        '[lang=ar]{font-size:1.3rem}h2{font-size:1.1rem}</style><h1>Twelve development problems — independent first pass</h1>'
        '<p>Derive the requested answer from the Arabic question before opening technical_keys_NOT_HUMAN.json. '
        'Record ambiguity, units, prior answer exposure and an actual dated judgment separately in your own worksheet. '
        'Source links can expose published equations/answers: disclose any access. These are development cases, '
        'not an unseen benchmark or independently validated native-authorship set.</p>' + ''.join(cards) + '</html>')
    (destination / 'questions_first_pass.html').write_text(page, encoding='utf-8', newline='\n')
    for role in ('developer', 'reviewer_a', 'reviewer_b'):
        with (destination / (role + '_reference_review.csv')).open('x', encoding='utf-8-sig', newline='') as handle:
            writer = csv.DictWriter(handle, fieldnames=REFERENCE_COLUMNS); writer.writeheader()
            writer.writerows({'problem_id': c['problem_id'], 'question_sha256': c['question_sha256']} for c in cases)
    source = old.ROOT / 'research/native_pilot_v3_2'
    for name in TEMPLATES:
        # Preserve the existing schema; do not imply the 20-slot pilot validator
        # approves these 12 cases or a human's identity/independence.
        with (source / name).open(encoding='utf-8-sig', newline='') as handle:
            columns = next(csv.reader(handle))
        with (destination / name).open('x', encoding='utf-8-sig', newline='') as handle:
            csv.writer(handle).writerow(columns)
    (destination / 'HUMAN_ANNOTATION.md').write_bytes((source / 'HUMAN_ANNOTATION.md').read_bytes())
    setup.write_new(destination / 'technical_keys_NOT_HUMAN.json', references)
    text = (old.ROOT / 'research/gpu_fit_v4_7/ARABIC_REVIEW.md').read_bytes()
    (destination / 'START_HERE.md').write_bytes(text)
    files = {p.name: {'sha256': hashlib.sha256(p.read_bytes()).hexdigest(), 'bytes': p.stat().st_size}
             for p in sorted(destination.iterdir())}
    summary = {'schema': 'arabicprm-review-preparation-v4.7', 'proposal_sha256': refs.PROPOSAL_SHA,
        'development_problems': 12, 'technical_endpoint_keys': references['technical_endpoint_keys'],
        'conditional_excluded': references['conditional_excluded'],
        'original_arabic_traces_created': 0, 'human_step_labels': 0, 'human_reviews_completed': 0,
        'qualified_reviewers_assigned': 0, 'generation_slots_not_attempted': 96,
        'scoring_cells_not_attempted': 240, 'benchmark_eligibility_promoted': False,
        'active_budget_created': False, 'files': files}
    setup.write_new(destination / 'packet_manifest.json', summary)
    return summary


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', required=True)
    args = parser.parse_args()
    print(json.dumps(prepare(Path(args.output_dir)), ensure_ascii=True, indent=2))
