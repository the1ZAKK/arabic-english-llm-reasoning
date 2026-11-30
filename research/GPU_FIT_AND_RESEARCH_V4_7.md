# ArabicPRM-T v4.7 — development selection, bounded fit and scientific handoff

Engineering review date: 30 November 2026. No model operation performed in Work.

## Actual evidence and engineering decision

The owner's completed installation and model-free library/CUDA qualification are
retained. The subsequent actual v4.6.1 sanitized report records zero issues:
B001's original head and both trained heads recognized, every candidate byte
fingerprint reverified, and the previous storage-view inspection limit resolved.
Inspector SHA256: `e93016e74499a0c02223226f8d517ebfe0e7fd7cafa21ba52a5081aa98057685`.
Its source release `213a5d4d94804c407f781d1609e0677cf38678db` passed 875 offline
tests on each OS in [CI 46277880167](https://github.com/the1ZAKK/arabic-english-llm-reasoning/actions/runs/46277880167).
Neither that report nor CI demonstrates a loaded model or GPU forward fit.

Under the owner's new explicit engineering delegation, select **A002/H002** with
B001 for development only. Use A002's complete metadata bundle and its co-located
head, preserving A001/H001. Identical retained weight bytes and metrics do not
prove historical training pairing. No authentic hash-bound contemporaneous
pairing evidence was found; the uncertainty remains visible in every fit report.
Any later comparison describes this existing development checkpoint; it cannot
retroactively certify which historical epoch produced both components.

The five observed unknown PEFT fields are all null. A separate in-memory policy
omits only those five after explicit checks, records original/projected hashes,
and uses a strict PEFT 0.18 constructor. Saved metadata, producer label and all
checkpoint bytes remain unchanged. This addresses the known configuration-policy
warning without claiming untested execution compatibility or hiding warnings.
PEFT's actual pinned [config API](https://github.com/huggingface/peft/blob/77daa8d3b7decf2b40238ab47e2c1bd0f26c7749/src/peft/config.py)
and [model config argument](https://github.com/huggingface/peft/blob/77daa8d3b7decf2b40238ab47e2c1bd0f26c7749/src/peft/peft_model.py)
were inspected; installed-package hashes still must match the owner's receipt.

## Fit question and limits

Can both matched local NF4 conditions load on the actual 6 GiB Turing GPU and
execute the unchanged legacy full-logit wrapper at batch 1, lengths 32 and 1,024,
with restored reward heads, aligned output shapes and finite [0,1] rewards?

The new [launcher](gpu_fit_v4_7/README.md) binds real local identities and requires
separate local consent. Seven reservations maximum: one tokenizer load, two fresh
condition loads and four synthetic forwards. The explicit component accounting
includes two base-body loads, one adapter attachment and both head restorations.
No generation, model download, real candidate scoring, training or old allowance
is used. Reservation/dispatch ordering, failure consumption, one-shot restart
handling, byte guards and cancellation are tested using fabricated fixtures only.

At 1,024 tokens and vocabulary 151,936, full FP32 logits alone are 622,329,856 bytes
(0.580 GiB); an overlapping FP16 tensor adds 311,164,928 bytes (0.290 GiB).
Twenty-nine FP16 hidden-state arrays at hidden size 1,536 add about 87 MiB.
Quantized bodies, unquantized embeddings/head, CUDA context/workspaces and
fragmentation add further memory. These calculations explain why total GPU RAM
does not establish fit. Driver preflight requires 4 GiB free VRAM/4 GiB available
RAM; actual peaks/times are measured only by the separately consented run. There
is no fallback to CPU, shorter input, altered precision or hidden retry after OOM.

## Advance the controlled evaluation without fabricating observations

The existing ArMATH proposal remains
`da757e5b75c1c0ee9d7b1687ed26b8c50192cfc5cb56c89fe532e484316952cf`:
12 development problems, 96 proposed original-Arabic generation slots (512 output
tokens maximum), 240 proposed matched scoring cells (1,024 input tokens maximum).
All remain not attempted; no active experiment budget exists.

1. Review the actual fit report before a scientific run. A fit pass proves only
   the tested local shapes/configurations, not PRM accuracy or trained provenance.
2. A later **separate versioned evaluation release** must bind the demonstrated
   `.bin`/`.pt` reader and explicit projection to all existing proposal/source/
   runtime/checkpoint hashes. The frozen v4.2 backend is safetensors-head-only;
   this fit extension does not patch it or silently make its old release compatible.
3. Freeze one Arabic-original candidate pool; compare every selector on identical
   candidates, problems, tokenizer boundaries, precision and budgets. Report first,
   seeded-random, majority, original PRM, adapted PRM and oracle; include failed,
   partial and missing outputs. Preserve blank-line/reward-position diagnostics.
4. Measure paired final-answer accuracy and coverage on the endpoint-eligible
   cases, with problem-level uncertainty and source/template clustering. Keep the
   conditional boat-cost case excluded. Eleven technical keys are provisional
   development evidence, not independently validated human answers.
5. Diagnosing language weakness still requires matched Arabic/English observations
   and independently checked Arabic steps. The synthetic fit test produces neither.
   Twelve purposively selected development cases cannot establish general efficacy.

The next evaluation's 96/240 limits and approval remain separate. A fit approval
cannot create, renew, convert or spend those allowances; pilot20 remains closed,
diagnostic24 inactive and all frozen execution identities remain unchanged.

## Immediately usable independent Arabic review

`prepare_arabic_review_v4_7.py --output-dir <new-private-folder>` reuses the frozen
source/proposal/reference checks and v3.2 worksheet headers. It prepares twelve
original Arabic question cards with exact source URLs, pointers and hashes; three
separate blank reference-review sheets; the existing trace/step/adjudication/timing
schemas; and a separate clearly labelled technical-answer appendix. It refuses an
existing output folder or a destination inside a Git checkout. Private review
preparation is not a training export or benchmark promotion.

Actual packet reproduction verified: **12 questions, 11 technical keys, 1
conditional exclusion; zero new traces, human labels, completed reviews or
assigned reviewers; 96/240 not attempted**. Reviewers first derive answers without
seeing technical keys, disclose source-answer/AI exposure, preserve their original
assessments, then independently judge real Arabic-authored reasoning steps. A
separate qualified adjudicator handles disagreements. Developer judgments remain
separate. The software cannot recruit real people or supply their independence,
qualifications, work or signatures. See [the concise protocol](gpu_fit_v4_7/ARABIC_REVIEW.md).

## Decision

**Prepared for separately consented local synthetic fit, subject to this release's
Windows/Linux CI. Controlled evaluation remains NO-GO pending actual fit evidence,
a compatible separately bound evaluation release and explicit experiment approval.**
Qualified independent Arabic review remains a real human dependency. No claim of
human review, new model-performance results, dataset correctness or training
eligibility is made. Keep private records local and share only sanitized results.

## Prepared source identities and validation

The initial preparation commit
[`c953697`](https://github.com/the1ZAKK/arabic-english-llm-reasoning/commit/c9536977b3eba0a59e592872d355161d4d52da8e)
passed [CI 46392230947](https://github.com/the1ZAKK/arabic-english-llm-reasoning/actions/runs/46392230947):
910 tests on Linux (116.456 s) and Windows (569.453 s), plus native CMD guards.
The following corrected release removes a redundant head restore identified by
static audit; the corrected source needs its own full CI before delivery.

Fit release canonical SHA256:
`f6640391d1f69c7abbac0d7020fa47f854eff48cb16456ca684e8fe40351ddac`.
CMD SHA256:
`223d3ec055e7068173ca216603ddd898ba00ee31c386f6a18e3502e977753c07`.
The private execution plan will additionally bind the actual laptop files;
there is no pre-invented active plan/approval in the repository.

Local offline validation: full suites 908/908 (81.514 s) and 909/909 (87.250 s),
then the final report-directory boundary regression passed in the 35-test target
suite (0.941 s). The first full 910-test suite passed locally (82.827 s). A subsequent final
audit removed an unused original-head restore in the adapted condition, matching
the plan's exact one-original/one-trained restore accounting. A mocked full
condition-load regression and 36/36 targeted tests (0.942 s) verify the corrected
path without tensors or model operations. The prompt now also shows the private
plan path and base/tokenizer hashes before consent. The corrected full suite
contains 911 tests; both OS jobs and
native Windows full-CMD/hash/tamper/CI-execution-block checks must pass at the
published source commit before delivery. No real model/backend was used in tests.
