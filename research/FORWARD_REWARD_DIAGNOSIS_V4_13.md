# v4.13: retained reward failure and observational repair

13 December 2026. This is a software/evidence milestone, not a PRM result.

## Established and still unknown

The supplied actual `execution_share_status(1).json` has canonical SHA256
`ccbad9e7000bf488a7017fc98bdd8d551e61d10bf6fa42b80c6949e6721fd1d0`.
Its sanitized exact copy is retained in `forward_probe_v4_13/retained_failure_evidence.json`;
the uploaded original is unchanged. It binds closed v4.12 plan
`aba89136427ef1971f2a3433a10c813cf8cc03ca16fa0243697bd5496aed4fdd` and release
`c514c397d0420b52b30faf5233d3121b6f124ecd3d1edab22583c3710cec5304`.
It records three dispatches/reservations, tokenizer/base load success, ValueError,
no CPU-allocation recurrence, ledger integrity true, zero generations/scoring,
no full fit and no reopened old claim. The user's retained message identifies
`invalid_reward_values` at `base_forward_32`; the new local reader verifies that
exact failed outcome and both successful predecessors without changing them.

The old combined guard did not retain separate masks or intermediate statistics.
**Neither which predicate failed nor the actual first invalid tensor is established.**
There is no evidence to justify editing weights, changing precision or claiming
NF4 corruption. The loading repair succeeded in this attempt; it is retained.

## Actual code path inspected

The unchanged `gpu_fit_worker_v4_7.Engine.load_condition` loads NF4 with double
quantization/FP16 compute, checks missing/mismatched/error keys and GPU placement,
constructs the actual frozen `model_utils/prm_model.py` wrapper, restores original
B001 head bytes with strict key coverage, then casts the head to GPU FP16.
The wrapper source SHA256 is
`308901e62bc6ef7fb23148b82933ce9c723da0cba2c9a88300a02f543839821f`.
Its comment mentions FP32, but its implementation casts hidden inputs to the
head's **actual weight dtype**; here that is FP16. This discrepancy is documented,
not changed without evidence. `ValueHead` applies dropout (disabled by eval),
input cast, linear projection, squeeze, then sigmoid when `return_probs=True`.
The worker explicitly passes True and `use_cache=False`. Shapes/loss are checked
before the unchanged finite and unit-interval guard.

For this source path, finite linear values produce unit-interval probabilities;
positive/negative infinities can produce the valid endpoints 1/0. NaNs propagate.
Thus NaN propagation is a stronger lead than a finite range error, **an inference,
not a measurement from the laptop**. Raw head-output overflow alone is insufficient
to explain the failure. Hidden-state invalidity, saved/cast head invalidity,
input-cast invalidity and incorrect returned-output handling must be distinguished.
The shape checks having passed are inferred from guard ordering, not recovered
numerical observations. No precision or condition change is introduced.

## Narrow repair and tests

The separately versioned `forward_diagnostics_v4_13.py` repairs missing evidence
before the original validator raises. Hooks return None and never alter parameters
or outputs. Bounded reductions record shape/dtype/device, finite/NaN/+Inf/-Inf
counts and finite ranges, first observed nonfinite boundary, both original
predicates and whether the old short-circuit would evaluate the range predicate.
The boundary identifies an observed module, not an unobserved internal CUDA kernel.
LM-logit-only invalidity is distinguished from the reward path. Saved head bytes,
strict restoration, actual final FP16 cast and initialized NF4 floating buffers
have separate private evidence. No large storage is cloned or dequantized.
Raw tensor values, source text and detailed tensor ranges stay private.

The actual frozen wrapper and original bounded ZIP/head restoration run on tiny
synthetic CPU fixtures under Torch 2.8.0+cpu / Transformers 4.57.3:

| Synthetic case | Distinction verified |
|---|---|
| Healthy head/hidden values | Both predicates pass; outputs/bytes unchanged |
| NaN hidden state | Invalidity precedes the head |
| Infinite hidden value times zero weight | Invalid body input can lead to NaN reward |
| NaN saved head | Parameter evidence differs from healthy hidden input |
| Finite saved head overflowing FP16 | Cast invalidity separated from source bytes |
| FP32 counterfactual for that synthetic head | Test only; no laptop precision change |
| Finite BF16 input overflowing head FP16 | First invalid post-cast head input |
| Infinite raw head logits | Sigmoid may still pass; no false cause attribution |
| `return_probs=False` | Finite but out-of-range values distinguished from NaNs |

Additional synthetic checks cover exact original-head `restore_condition_head`,
NaN payload/parameter immutability, evidence written before validation raises,
noncontiguous chunk bounds, invalid NF4 initialization buffers, hook removal on
exceptions, private/public separation, actual controller-to-worker claim startup,
old-schema/tamper rejection, cancellation, three-operation cap and no refund or
reopening after startup/interruption/forward failures. Nested source capsules
verify unchanged legacy releases without importing Torch in preparation mode.
The native Windows check exercises PS5.1 parsing, hashes, both tamper guards and
CI's zero-operation stop. Full Linux/Windows results are recorded in the handoff
when available; fixture outcomes are not real checkpoint or scoring outcomes.

## Smallest next observation and authorization boundary

First run the [read-only head/history preparation launcher](forward_probe_v4_13/README.md).
It uses standard-library decoding of existing hash/metadata-verified tiny head
windows. Nonfinite saved or FP16-projected base weights stop a GPU proposal.
If healthy, the separate inactive proposal allows one startup, tokenizer, fresh
base NF4 load and 32-token synthetic forward: three reservations/600 seconds.
Reconstruction of the closed process requires these dependencies; it does not
repeat the adapted or 1,024-token portions of the failed full fit. Installed
source guards, model bytes, mmap repair, strict heads and precision stay unchanged.
A new explicit approval is required; no approval, claim or allowance was activated.
Private chained exceptions and stage evidence survive failure; no automatic retry.

This probe can reveal where actual invalid values first appear. It cannot yet
supply a numerical fix, validate the adapted condition, establish full fit, verify
historical A002/H002 pairing, or authorize the controlled study. The next scientific
goal remains valid base/adapted rewards and bounded forward qualification, then
separate execution of the existing 96/240 evaluation with identical K prefixes.

## Supervisor-facing research status

ArMATH: 6,000 records, 3,533 source-tagged native candidates / 2,467 translated.
Preserved development scope: 150 primary AI drafts, 133 complete / 17 partial;
four separate controls, 154 traces and 458 AI labels (423 correct, eight synthetic
incorrect, 27 uncertain). Zero independent human annotations. No new annotation
completion or human approval is claimed in this debugging milestone.

| Controlled measure | Actual observed count/result |
|---|---|
| Generated candidates | 0/96 |
| Scoring cells | 0/240 |
| Completed PRM scoring runs | 0 |
| First, majority, uniform-random, base, adapted, oracle accuracy | N/A; no evaluated candidate denominator |
| Adapted-minus-base / PRM-minus-first or majority | N/A |

Successful loading is progress toward execution, not a solving-accuracy result.
All old reports, claims, spent reservations, frozen proposals and checkpoint bytes
remain unchanged; `main`, training, export and Global-MGSM are outside this work.

## Offline verification record

Local full selected suite: **1,098 passed in 92.789 seconds**. The pinned CPU
wrapper script passed nine numerical cases plus bounded reduction, quantization
metadata and exception cleanup checks. Synthetic summary SHA256:
`cf3bb400471bdff7336f73bebe0abdb85859677fe3fdc7000c455554241079b7`.
Cross-platform CI and native PS5.1 results must pass on the published commit
before the launcher is delivered as verified. No real checkpoint, GPU operation
or controlled scoring observation was produced by these checks.
