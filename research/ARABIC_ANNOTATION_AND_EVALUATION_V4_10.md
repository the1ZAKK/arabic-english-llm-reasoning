# Arabic annotation and controlled evaluation — 10 December 2026

ArMATH remains 6,000 original records: 3,533 source-tagged novel Arabic candidates
and 2,467 translated records, kept separate. These origin tags are source
claims, not independent verification of native authorship or PRM labels.

The original private v4.9 annotation packet was recovered and every manifest
hash verified. Twelve completed AI solutions now have explicit intermediate
operations, units and mathematical checks: book prices, savings, pages, purchase
costs, donations, rates, integer fish allocation, geometry, volume conversion
and time. Their final reference values are unchanged. This adds **27 AI-labelled
steps**, rather than manufacturing more completed problems. All ten previously
uncertain cases remain byte-identical: no new evidence supports resolving them.
The four synthetic controls and all original source records are unchanged.

| Annotation state | Initial 100-problem panel | Entire 3,533-candidate pool |
| --- | ---: | ---: |
| Complete primary AI drafts | 90 | 90 |
| Partial drafts; final interpretation unresolved | 10 | 10 |
| Wholly unresolved without a usable labelled step | 0 | 0 |
| Not started | 0 | 3,433 |
| Incomplete AI drafts or not started | 10 | 3,443 |
| Independent human-completed problems | 0 | 0 |

“Partial” includes a usable conditional arithmetic step but no unqualified final
answer. The ten unresolved interpretations are those same ten partial records,
not ten additional problems. The pool-wide counts describe available work;
reviewing all 3,533 is not a prerequisite for development experiments.

| AI annotation evidence | Previous | Current |
| --- | ---: | ---: |
| Primary traces | 100 | 100 |
| Primary labelled steps | 300 | 327 |
| Primary correct / incorrect / uncertain labels | 280 / 0 / 20 | 307 / 0 / 20 |
| Synthetic control traces / labelled steps | 4 / 12 | 4 / 12 |
| All traces / labelled steps | 104 / 312 | 104 / 339 |
| All correct / incorrect / uncertain labels | 284 / 8 / 20 | 311 / 8 / 20 |
| Independent human-labelled steps | 0 | 0 |

All eight incorrect labels remain deliberately synthetic; they are not observed
model errors. AI annotations disclose source-equation and previous-draft exposure.
Human identities, judgments and approval remain unfilled. The private v4.10
packet preserves the complete original v4.9 ZIP and original independent-review
worksheets; its AI drafts are outside the frozen candidate pool and are not a
training export or approved benchmark. Exact arithmetic checks support the AI
work but do not establish independent human correctness.

Original v4.9 annotation JSONL SHA256:
`9721f8518b8ab6d305e37d3ee55859c37053ee2eca0e7e97a360f68bad25de29`.
Revised v4.10 JSONL SHA256:
`3f365a526e3465e4f69734b8571e225d8a3486478b6f60e5cbe1e8d70e6c79b8`.
[Sanitized measured counts and deltas](annotation_v4_10/progress.json).

## Completed evaluation observations

| Work | Completed | Planned |
| --- | ---: | ---: |
| Generated candidates | 0 | 96 |
| PRM scoring cells | 0 | 240 |
| Authenticated completed PRM scoring runs | 0 | — |

At each frozen prefix K=1, 2, 4, 8, the same missing-data result applies:

| Selector | Correct / observed reference problems | Accuracy |
| --- | --- | --- |
| First candidate | 0 / 0 | N/A |
| Majority vote | 0 / 0 | N/A |
| Uniform-random expectation | No candidates / 0 problems | N/A |
| Base Skywork PRM | 0 / 0 | N/A |
| Adapted PRM plus saved reward head | 0 / 0 | N/A |
| Oracle candidate availability | 0 / 0 | N/A |

The design has eleven provisional technical-reference endpoints among twelve
problems; the conditional twelfth reference stays excluded. Zero observed
problems is not 0% accuracy on eleven problems. Adapted-minus-base and
PRM-minus-first/majority differences are **N/A**, with zero evaluable matched
pairs. All 96 generation observations and 240 scoring cells remain missing;
no generation/scoring failures or fallback selections are invented. No
annotation draft, historical PRM margin or synthetic control is substituted for
a generated candidate, score or final-answer measurement.

## Actual blocker and next action

The recovered latest laptop report binds plan `bf6eb9ef…` and release `27ff7bfc…`.
Tokenizer loading completed; base loading failed after two reservations and two
dispatches. No condition load or forward completed. This is a failed **fit**, not
a completed scoring run. The claim stays closed; the five unused slots are not
a resumable allowance.

The retained screenshot shows a generic `OSError` from checkpoint loading. The
[official Transformers 4.57.3 loader](https://github.com/huggingface/transformers/blob/v4.57.3/src/transformers/modeling_utils.py)
wraps broad load exceptions in that message after a text-probe failure. Its
TensorFlow suggestion does not establish TensorFlow format, file corruption,
or memory exhaustion. The frozen worker serialized only exception type/text,
not the Python cause/context graph. The [single read-only Windows inspector](fit_failure_v4_10/README.md) validates
the closed claim and two-charge ledger, then examines retained private logs and
denial records. It creates only a new sanitized report and never loads a model
or retries this fit. If the underlying exception was not retained, capture it
during a separately authorized, explicitly bounded diagnostic; never replay
this claim. A tested passive cause/context recorder is available for such a
future release but is not wired into any model execution path.

No current authorization covers the frozen 96-generation/240-scoring experiment.
A validated loading path and separately scoped execution authorization are still
needed before actual generation/scoring. Independent Arabic reviewers can work
on the existing panel in parallel; no full-dataset manual-review gate is added.

## Verification

The annotation milestone [`7c8d513`](https://github.com/the1ZAKK/arabic-english-llm-reasoning/commit/7c8d51352dd49356d51b1efda942ce485ecb396c)
passed [Windows and Linux CI](https://github.com/the1ZAKK/arabic-english-llm-reasoning/actions/runs/48496462880).
Software tests establish accounting, integrity and implementation behavior;
they are not additional annotations, model observations or accuracy evidence.

## Concise supervisor update

The 100-problem development panel has 90 complete AI solution drafts and ten
partial drafts requiring clarification. Twelve solutions were refined into
clearer reasoning steps, bringing the AI annotation total to 339 labels across
104 traces, including four separate synthetic controls. Independent human step
annotation remains zero; all 100 panel problems still require that human work.
The source dataset remains 6,000 records, including 3,533 source-tagged native
candidates and 2,467 translated records. Controlled evaluation remains at 0/96
generated candidates, 0/240 scoring cells and zero completed PRM scoring runs.
Consequently, selector accuracies and improvements over baselines are not yet
available. The latest fit failed at base-model loading before any scoring.
