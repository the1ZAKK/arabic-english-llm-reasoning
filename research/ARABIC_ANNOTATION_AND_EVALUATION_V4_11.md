# Fifty additional Arabic development annotations — 10 December 2026

The fifty IDs were fixed in commit `de3ffc06335436fec6bcd2f49d66e128cd305283`
**before reading them for annotation**. Selection identity:
`02357b579ce0d471f30d900247c69e59905a9b8d88495c128df87e4d05a8a257`.
The unchanged source audit and original 100-panel manifests reproduce exactly.
All fifty are previously unstarted, source-tagged `novel` records from the
existing development partition. No future-test record or component was borrowed.
Ten cases per existing heuristic screening bucket cover 49 canonical equation
templates and nine conservative components. The buckets are not human domain
labels and these cases are not independent held-out benchmark observations.
No source-quality or answer-success filter was applied and no case was replaced.

## Actual annotation work

| Outcome | Preserved original panel | New fixed batch | Combined primary scope |
| --- | ---: | ---: | ---: |
| Problems with AI traces | 100 | 50 | 150 |
| Complete AI drafts | 90 | 43 | 133 |
| Partial; final interpretation unresolved | 10 | 7 | 17 |
| Wholly unresolved without a usable labelled step | 0 | 0 | 0 |
| Not started within this scope | 0 | 0 | 0 |
| Independently human-completed problems | 0 | 0 | 0 |

The seven unresolved cases are included in the seven partial records; they are
not additional cases. All fifty contain Arabic steps, final or explicitly
conditional answers, source identities and AI provenance. Source equations were
visible during authoring, so these are disclosed AI technical drafts. Neither
the arithmetic checker nor its author is an independent human assessor.

| Step evidence | Preserved primary 100 | New primary 50 | Separate old controls | Total |
| --- | ---: | ---: | ---: | ---: |
| Traces | 100 | 50 | 4 | 154 |
| Correct AI labels | 307 | 112 | 4 | 423 |
| Incorrect AI labels | 0 | 0 | 8 | 8 |
| Uncertain AI labels | 20 | 7 | 0 | 27 |
| Labelled steps | 327 | 119 | 12 | 458 |

The additional batch has **93 exact-rational checks**. Checks establish the
stated arithmetic equalities, not source semantics or human correctness.
All eight incorrect labels remain deliberately synthetic controls. No natural
model-error rate or PRM step discrimination can be estimated from these labels.

The full ArMATH dataset remains **6,000 records: 3,533 source-tagged novel
candidates and 2,467 translated records**, kept separate. Outside the 150-problem
AI scope, **3,383 candidates remain unstarted**. There are 17 partial drafts
within scope, hence 3,400 candidates are incomplete or unstarted overall.
Independent human step labels remain zero; none of these drafts has been
promoted to a human-validated benchmark or training export.

## Retained mathematical and wording problems

| New source ID suffix | Retained issue | Treatment |
| --- | --- | --- |
| `fold3:0966` | Time per cut versus time per resulting piece | Conditional cut-count calculations; no unique time reference |
| `fold1:0561` | Cost per friend without explicit allocation | Equal-share calculation retained conditionally |
| `fold0:1194` | Triangle area expressed in a length unit | Conditional height; original unit untouched |
| `fold4:0597` | Seven purchased books versus five in the question | Five- and seven-book totals retained; source equation not accepted as a unique answer |
| `fold1:0001` | Another triangle area expressed in a length unit | Conditional base; original unit untouched |
| `fold1:0731` | Corners included in or added to side counts | Both counts retained conditionally |
| `fold3:0862` | Ambiguous operation scope in prose | Both parenthesizations retained; no silent choice |

One further complete draft, `fold1:0848`, explicitly converts 160 minutes to
8/3 hours because the question asks for hours; the source equation stops at the
minute count. Circle solutions keep exact pi expressions and disclose the
source's unstated 3.14 approximation. These are AI technical findings, not
qualified human adjudications. Original question text, equations, previous
drafts, all old controls and future-test reservations are unchanged.

The private packet includes an append-only hash-linked annotation ledger, the
original v4.10 ZIP byte-for-byte, new source-backed Arabic solutions and separate
blank independent-review worksheets. One wording-only revision adds Arabic
explanation to an otherwise unchanged numeric step; its initial draft and ledger
entry remain present. Public [counts and artifact identities](annotation_v4_11/progress.json)
contain no private reviewer identity or populated human decision.

## Actual controlled evaluation observations

Generated candidates: **0/96**. Scoring cells: **0/240**. Authenticated completed
PRM scoring runs: **0**. At each K=1, 2, 4 and 8:

| Selector | Correct / observed eligible problems | Accuracy |
| --- | --- | --- |
| First candidate | 0 / 0 | N/A |
| Majority vote | 0 / 0 | N/A |
| Uniform-random expectation | No candidates / 0 problems | N/A |
| Base Skywork PRM | 0 / 0 | N/A |
| Adapted PRM with saved head | 0 / 0 | N/A |
| Oracle availability | 0 / 0 | N/A |

Adapted-minus-base and PRM-minus-first/majority differences are N/A, with zero
matched observed pairs. All 96 candidates and 240 scores remain missing.
Fallback selections and recorded generation/scoring failures are zero because
the controlled experiment has not begun. The eleven provisional technical
references do not turn missing observations into 0% accuracy. Annotation drafts,
synthetic controls, old score margins and software checks are not substituted.

The closed laptop fit completed tokenizer loading and failed during base
loading, spending two reservations with no forward completed. Its report
contains process-query and socket.bind denials, but no original exception chain.
The root cause remains unestablished. Windows and Linux CPU tests at commit `bd58e3a` passed six genuine loads of
tiny synthetic checkpoints per platform under the same process/network/write
guards, plus one intentionally injected bind denial per platform. The latter
reproduced the generic wrapper and preserved its private cause graph. Both
platforms used Torch 2.8.0+cpu, Transformers 4.57.3 and Accelerate 1.11.0; Windows
used Python 3.11.9. All four CI jobs passed in
[run 48508997278](https://github.com/the1ZAKK/arabic-english-llm-reasoning/actions/runs/48508997278),
including 1,055 offline tests on each OS. These tests do not establish GPU NF4
fit or identify the laptop failure.

The [bounded cause-diagnostic handoff](base_load_v4_11/README.md) fixes the
confirmed loss of exception context in a separate outer recorder. Default
preparation remains read-only and exposes safe retained caller/function names.
A proposed new operation is limited to one base NF4 condition load including
startup/original-head restore, one reservation and a 600-second worker deadline,
with no tokenizer, adapter, forward, generation, scoring, training, download or
retry. It needs separate explicit authorization and a final local confirmation.
No new 96-generation/240-scoring authorization exists in the available evidence.

## Concise supervisor update

We added 50 source-backed Arabic development solution drafts: 43 complete and
seven partial because of mathematical or wording issues. The combined scope is
now 150 problems, with 133 complete AI drafts and 17 unresolved drafts. There
are 458 AI-labelled steps across 154 traces, including four separate synthetic
controls. Independent human annotation remains zero. The complete dataset
remains 6,000 problems, with 3,533 source-tagged novel candidates and 2,467
translated records kept separate. Controlled evaluation remains at 0/96
generated candidates, 0/240 scoring cells and zero completed PRM scoring runs.
No selector accuracy or baseline gain is available yet; the base-model loading
failure and separately scoped execution authorization remain the blockers.
