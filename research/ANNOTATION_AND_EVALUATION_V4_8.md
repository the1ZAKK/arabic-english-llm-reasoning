# v4.8 — Arabic annotation and measured evaluation status

30 November 2026. The owner prioritized the existing 100-problem development
panel and actual PRM results. No full-dataset manual-review prerequisite is added.
The machine-readable, sanitized findings are in
[annotation_v4_8/progress.json](annotation_v4_8/progress.json).

## Arabic annotation completed

The five original ArMATH files reverify byte-for-byte: **6,000 problems**, with
**3,533 source-tagged `novel` candidates** and **2,467 `translated` records**.
Those tags are upstream declarations, not independently authenticated authorship.
The exact earlier 100-problem panel was recovered using existing tools: its
original 32, extension 68, source identities and all 16 packet hashes match.
Translated records, future test candidates and original sources are unchanged.

The assistant inspected the exact Arabic wording of all 100 selected questions
and wrote Arabic solution drafts directly in this session. Source equations were
visible. Every draft records source ID, question/equation hashes, source link,
units, final answer, step labels, AI origin and supporting checks. This is AI
annotation work, not human work or 96-slot Ollama generation.

| Work product | Completed | Remaining / uncertain |
|---|---:|---:|
| Primary AI Arabic solution drafts | 100 traces | 11 retain unresolved interpretations |
| Complete primary AI drafts | 89 problems | 11 of the initial 100 |
| AI primary step labels | 300: 278 correct, 0 incorrect, 22 uncertain | Human verification pending |
| Explicit AI synthetic negative controls | 4 traces / 12 steps: 4 correct, 8 incorrect | Not authentic source worked solutions or model outputs |
| Total AI work | 104 traces / 312 steps: 282 correct, 8 incorrect, 22 uncertain | No human labels claimed |
| Independently human-annotated ArMATH panel | 0 problems / 0 steps | 100 problems |

The 11 incomplete cases retain ambiguous operation scope, implicit cost/sharing
assumptions, an unspecified rounding choice, a farm/garden referent change, a
daily-hours ambiguity, unspecified carton count or the missing unit on “12 per
day”. They are not silently forced into unique references. Seven geometric
answers retain exact symbolic π/radical expressions rather than treating 3.14 as
exact. Four known source-equation errors have separate correct-from-question AI
drafts and explicitly synthetic negative reconstructions; original equations
remain byte-identical and their old accuracy exclusions remain in force.

All 103 recorded local arithmetic equalities pass the existing exact-rational
parser. This verifies local calculations, not the semantic truth of every Arabic
step, the completeness of all assumptions or qualified human agreement. The
private ledger retains the complete AI evidence and revision history. Raw
annotations and populated per-problem judgments are not published to GitHub or
exported as training/benchmark data. The private packet is a research working
copy with all eligibility flags false, outside the frozen generation pool.

Keep the older material separate: ArabicPRM-T v1 has 32 translated trajectories,
298 steps (261 positive, 15 negative, 22 neutral/masked), with retained translation
QC and inherited English supervision. The separately recorded student submission
has one student-stated trace/seven numbered steps, prior-answer/AI-feedback
disclosures and zero independent labels; its raw private text was not recovered
in the current workspace. Neither is counted as ArMATH-100 human annotation.

## Actual PRM observations and baselines

The frozen 12-problem design is unchanged: **96 Arabic generation slots** and
**240 scoring cells**, K=1,2,4,8 using shared candidate prefixes. Available Git and
owner-supplied local evidence contain **0 controlled generated candidates,
0 completed scoring cells and 0 completed controlled PRM model runs**. They do
not establish the absence of other unshared laptop files; the laptop filesystem
has not been independently inspected here. There is no active scoped execution
authorization in the available evidence. Empty replay is missingness accounting,
not a synthetic model experiment.

There are 11 provisional technical numeric reference keys and one conditional
exclusion in the preserved v4.2 interpretation. No reference is human-approved.

| Selector | K=1 | K=2 | K=4 | K=8 | Observed eligible problems |
|---|---|---|---|---|---:|
| First candidate | N/A | N/A | N/A | N/A | 0/11 |
| Answer majority | N/A | N/A | N/A | N/A | 0/11 |
| Uniform-random expectation | N/A | N/A | N/A | N/A | 0/11 |
| Base Skywork PRM | N/A | N/A | N/A | N/A | 0/11 |
| Existing adapter + saved reward head | N/A | N/A | N/A | N/A | 0/11 |
| Oracle availability upper bound | N/A | N/A | N/A | N/A | 0/11 |

All 96 generation slots and 240 scores are missing/not attempted. No controlled
failure, successful selection, executed fallback, accuracy numerator or paired
gain/loss is observed. Provisional fallback positions in empty replay do not
become executed selections. Base–adapter, first-candidate and majority contrasts
remain null, not zero; planned denominators do not establish observed accuracy.

Existing retained evidence **does** contain four 80-response score files (320
response scores), and two 20-record pilot result files (40 trajectory scores).
These are six result artifacts, not six independently authenticated process
invocations. Recomputed selected-set results are:

| Historical response set | Base score gap | Adapted score gap | Nominal “correct” uniquely top, base → adapted |
|---|---:|---:|---:|
| Arabic: 20 problems × 4 authored responses | 0.108043 | 0.190227 | 12/20 → 16/20 |
| English: 20 problems × 4 authored responses | 0.356174 | 0.356280 | 20/20 → 20/20 |

The old pilot step gap is 0.240758 → 0.669094; its trajectory gap is
0.082271 → 0.279188. These are replayed historical score measurements, not new
scoring or generated-solution accuracy. Historical base/adapted quantization was
not matched in the retained scripts, some blank boundaries received rewards and
the adapted twenty-problem examples repeat earlier examples. Runtime revisions,
full checkpoint lineage and qualified human outcome labels are not authenticated.
Do not turn this table into evidence of downstream mathematical solving gains.

## Necessary next work, without enlarging the experiment

The fixed plan identity remains
`da757e5b75c1c0ee9d7b1687ed26b8c50192cfc5cb56c89fe532e484316952cf`.
The generator remains qwen3:4b at the expected digest, 96 requests maximum and
512 output tokens/request; matched base/adapter scoring remains 240 cells maximum
and 1,024 input tokens/cell, same tokenizer, NF4 double quantization, float16,
formatting and step-reward extraction. A002/H002 is development-only; historical
training pairing stays unverified. Exact expected component identities and
available local authorization evidence are in the sanitized progress JSON.

The necessary execution blockers are specific: actual GPU NF4 fit is unmeasured
after a zero-dispatch failed one-shot fit; a separate scoped 96/240 authorization
does not exist; and the frozen v4.2 loading backend needs a separately tested
`.bin`/`.pt`-compatible successor. The [tested model-free startup repair](STARTUP_NVIDIA_PROJECTION_V4_7_2.md)
addresses the observed import blocker only. It cannot reopen the old fit claim
or authorize scoring. No package reinstall, model download, budget renewal or
repeat operation is part of this milestone.

Continue the 11 unresolved AI drafts and obtain actual qualified Arabic step and
final judgments, retaining origin/independence distinctions. Only eventual
separately authorized candidate generation/scoring can supply the missing
baseline numbers. AI drafts remain outside those frozen candidate pools and do
not establish a held-out Arabic-native benchmark or human annotation completion.

## Reproduce the actual private annotation audit

With the delivered private packet and existing repository, the offline command
is `python -B research/prm_arabic_english/annotation_progress_v4_8.py --panel PRIVATE_PACKET/original_panel --annotations PRIVATE_PACKET/ai_annotations.jsonl`.
It reads/hashes only, prints aggregate JSON and makes no request, approval or
training/export change. CI uses synthetic annotations to test counts, missingness,
source/translation safeguards, arithmetic rejection and no human promotion;
the real private ledger was audited locally and is identified by its SHA256 in
the public summary. CI does not read or certify private human annotations.
