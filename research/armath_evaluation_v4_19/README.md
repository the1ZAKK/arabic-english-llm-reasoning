# ArabicPRM-T: matched qualification execution and frozen evaluation handoff

The user approved **only one v4.16 matched qualification** on 17 December 2026.
The separate v4.19 evaluation worker is implemented for offline review; **no
generation, PRM scoring, training, model download or evaluation budget is approved**.
No real model operation was performed in this development session.

## Run the already prepared qualification once

Use `execute_prepared_matched_qualification_v4_16.ps1` in ordinary Windows
PowerShell. It discovers exactly one existing matching preparation report under
`%LOCALAPPDATA%\ArabicPRM\matched-qualification-v4-16\reports`; it cannot prepare
or replace a report. It rejects an existing execution claim, cancellation or prior
execution evidence. Stop and preserve evidence if any check fails; do not retry.

| Approved identity | SHA256 |
|---|---|
| v4.16 plan | `449007ae54fa7ac96022f568b38ff3bd42ddd438ec20ebdf97ce0c101cd7d680` |
| v4.16 release | `4664c317c4e11ca1a4b3a1dc50721496870590f5d3bdaafcbd74f6f4493c09d3` |
| Shared v4.15 attention component | `86f8ce5c3175a46b956538d9695197dd8c469f29c332b211b7f1e212d3c1512a` |

The exact approved CPython 3.11.9 x64 interpreter comes from the retained closed
v4.9.2 private plan, not PATH or a guessed environment. Its installation manifest,
`Scripts/python.exe` bytes, bootstrap fingerprints and full plan identity must
match. The staged controller, worker, diagnostics, attention, retained evidence
and legacy capsule are verified. The unchanged controller then verifies retained
v4.15 success, closed claims/anchors/receipts, selected B001/A002/H002 checkpoint
and installed source identities, finite head bytes, and **current** memory.
This session cannot observe live laptop memory. Required immediately before the
claim: available RAM ≥6 GiB, commit headroom ≥8 GiB, free VRAM ≥4 GiB. Per-load
memory gates are retained.

The script passes the user's exact matched-fit approval once to the unchanged
controller. Scope: one library/CUDA startup, one tokenizer load, fresh base B001
with its original head and adapted A002/H002 conditions, and one synthetic forward
at each of 32 and 1,024 tokens in each condition, batch one. Maximum **seven
reservations / 1,800 seconds**, unchanged v4.15 attention in both conditions,
zero retries. Every historical spent reservation and claim remains intact.
Success requires `matched_base_adapter_32_1024_validated_development_only`, seven
consumed/dispatched operations, valid ledger, and the private completion evidence.
Share only `execution_share_status.json`; preserve the private report locally.
A share file alone cannot subsequently bind evaluation.

## Completed software binding

The old v4.2 backend requires a safetensors reward head. The qualified B001 base
uses `pytorch_model.bin` and H002 uses `.pt`. Separate v4.19 modules resolve this
format gap without editing any frozen qualification or evaluation source:

* `armath_matched_binding_v4_19.py` validates the actual successful v4.16 private
  ledger/claim/anchor/receipt chain, selected checkpoint and head identities,
  interpreter and local generator inventory. Metadata checks use no inference
  probe or capability subprocess. Runtime/hardware hashes are derived from real
  qualified evidence; no identities are guessed.
* `armath_matched_worker_v4_19.py` reuses the strict qualified `.bin`/`.pt` loader,
  memory mmap repair, exact head restoration checks and existing single-forward
  `Engine.score_values`. It wraps candidate forwards in unchanged v4.15 attention
  and finite attention/reward diagnostics. No clipping, precision/head replacement,
  extra probe, warmup or truncation is added.
* `armath_matched_backend_v4_19.py` starts that worker with the exact interpreter
  only after an approved fresh scoring reservation. One durable startup claim,
  one tokenizer, at most eight fresh condition loads and 240 forwards; no restart
  or automatic retry. Actual token/offset evidence precedes every forward.
* `armath_evaluation_v4_19.py` specializes the exact frozen orchestration in a new
  namespace. Reservation, input-witness, mirrored outcome, missing-slot and fixed
  request algorithms are preserved. It uses the **same** proposal guard and
  budget ID, rejects a different historical approval, and cannot replenish spent
  allowances. Matched qualification consent is rejected as evaluation consent.

Worker limits (including a proposed 7,200-second session and 1,800-second request
deadline) belong to a **separate inactive evaluation proposal**. They do not alter
or extend the approved 1,800-second qualification. A002/H002 historical training
pairing remains unverified; all conclusions remain development-only.

## Frozen evaluation and result availability

| Component | Fixed scope |
|---|---|
| Generated candidate pool | 12 development problems ×8 =96 slots |
| Canonical Arabic scores | 96 candidates ×2 conditions =192 cells |
| Arabic blank-line control | 8 fixed diagnostic candidates ×2 =16 cells |
| English diagnostics | 8 fixed candidates ×2 renderings ×2 conditions =32 cells |
| Total scoring allowance | 240 cells, batch one, input ≤1,024 tokens |
| Selectors at each K=1,2,4,8 | first-candidate, answer majority, uniform random expectation, base PRM, adapted PRM, oracle |
| Technical reference denominator | 11 question-derived development keys; ambiguous boat-sharing case excluded |

Proposal SHA256 remains
`da757e5b75c1c0ee9d7b1687ed26b8c50192cfc5cb56c89fe532e484316952cf`;
the immutable 336-operation roster SHA256 remains
`6f637592ed7766995cee8a63382648a7eefb1f7e10c15ec1bf01a09f15d23870`.
The generator remains qwen3:4b, digest
`359d7dd4bcdab3d86b87d73ac27966f4dbb9f5efdfcc75d34a8764a09474fae7`,
thinking off, ≤512 generated tokens, context 2,048. Requests contain the original
question only. The same frozen c0…c(K−1) prefixes, tie rules and scoring reductions
apply. All missing, failed and interrupted slots stay visible without replacement.

**Observed now: 0/96 generated candidates, 0/240 scored cells, zero completed
actual PRM runs. All 24 selector/K result entries are unobserved**, as recorded in
`K_1_2_4_8_results_NOT_OBSERVED.csv` and `zero_observations.json`. Offline fixtures
exercise the full 336-operation protocol but never count as research results.
After an eventual authorized run, the executable reporter emits the same six
result types at each K and paired descriptive differences. These technical keys
do not become independent human or held-out accuracy claims.

## Exact remaining English requirements

The genuine 96-slot generation ledger must close before mirror preparation.
For each of the eight fixed diagnostic candidates that is actually available,
retain its Arabic response hash, faithful English question, one-to-one English
mathematical steps, unchanged numbers/operators and final numeric string. Failed
slots stay missing and cannot be replaced. Both canonical and blank-line English
renderings are derived from the same supplied mirror.

Actual qualified bilingual fidelity and step-boundary review must be supplied
with reviewer identity, actual review time, relevant Arabic/English qualification,
independence from the annotation author, source response hash and evidence hash.
`armath_english_mirror_qc_v4_19` binds these assertions to the actual closed pool
and exact mirror bundle. The executable scoring gate rejects missing, altered,
future-dated or incomplete evidence before any scoring reservation. Recorded
assertions do not independently authenticate a person's identity. AI drafts,
unchecked placeholders or raw hashes alone cannot satisfy genuine human review.
Human semantic step-discrimination claims additionally need independent step
maps/labels and outcomes; paired score shifts alone do not establish them.
No review of all 6,000 annotations is a prerequisite for this small diagnostic.

## Offline verification and later execution boundary

`python -B research/prm_arabic_english/armath_evaluation_v4_19.py --verify` checks
the source release, frozen handoff and zero-state replay; no model is imported.
`test_armath_matched_v4_19` is registered in `scripts/check_reproducibility.py`.
PowerShell AST parsing is performed when PowerShell is installed; Linux without
PowerShell validates the embedded Python preflight and script identities only.

After actual qualification, future metadata collection must call the existing
inspector with `probe=False`. Offline preparation accepts explicit clean checkout,
private state directory, actual qualification report and metadata inventory:
`--repo-root REPO --state-dir PRIVATE --qualification-report REPORT --inventory JSON`.
No budget is created. The source release must be committed and clean before any
later approved phase. State/guard directories must be separate from qualification
and checkpoint evidence. Existing conflicting historical state is preserved.

The later `--approve`, `--generate` and `--score` modes are deliberately gated and
**are not authorized by the current instruction**. `--score` additionally requires
`--mirrors` and `--english-qc` from the genuine sealed pool. The source handoff
contains all 336 exact operation bodies and checksums for review. No models or
checkpoint files are distributed.

## Annotation and historical preservation

Starting branch commit: `433a716145092d19dfdc544fdfc4a1992ca16fd9`.
All 6,000 model-generated annotations remain covered, including 412 substantive
partials with their uncertainties, prior versions, duplicate links and four
separate synthetic controls. Development packet SHA256
`b1fd950f3f2102b2f861a6c7fa3fee0c531c99dff960f89f18dd2d9a83bd326a`;
protected quarantine SHA256
`2704c98e5e83c2b3742f4945e1293ec155772916fb6d7d14013d26bac42d65af`.
Neither packet is an input to this workflow; protected annotation contents were
not opened. The fixed development questions and technical reference ledger are
unchanged. No annotation becomes a generated candidate or grants training,
tuning, held-out evaluation or candidate-selection eligibility. Historical
successes, failures, ledgers, claims and all frozen capsule identities remain intact.

Completed local validation: **1,171 offline tests passed** (15 new matched-binding
tests), including all96 synthetic generations,240 synthetic scoring cells and
eight condition loads. The clean committed checkout and real offline preparation
also passed; no budget, model import or operation was created. Native PowerShell
is absent on this Linux host; its AST parse test is registered for Windows CI.
See `validation_results.json` for exact evidence and limits.
