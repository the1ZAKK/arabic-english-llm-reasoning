# v4.14 — retained numerical evidence before any new model operation

15 December 2026. The actual v4.13 report records **three dispatches and three
spent reservations**, nonfinite returned rewards and a closed failed claim.
Canonical supplied report SHA256:
`b9c570c34b79a66b1c4fe8041b1781aeb1ae3be0e50d8fa168d88d14da909050`.
The sanitized public copy is `forward_evidence_v4_14/retained_execution_summary.json`;
the uploaded original and every historical record remain unchanged.

## What the supplied evidence establishes

`return_probs_observed=true`, `finite_all=false`, `unit_interval_all=false` and
`frozen_range_check_would_be_evaluated=false`. **The finiteness predicate failed**;
the original short-circuit did not reach its range check. A false interval mask
can arise from NaNs, so it does not independently establish finite out-of-range
rewards. The first recorded bad reward-path category is `body_module_input`.
It does not name the module or identify the operation that produced its input.
There are no new generated candidates, scoring cells or measured accuracies.

The four detailed JSON files are retained on the laptop, not present among the
supplied report's contents. No actual layer name, tensor counts or head/buffer
statistics are invented here. The next action reads those files; **no repeat
forward, new budget, model load, retry or precision change is authorized**.

## Pinned source and observed boundaries

Transformers 4.57.3 Qwen2 eager attention performs QK matmul in the input dtype,
then scaling/mask addition, then FP32 softmax and a cast back to the input dtype.
Thus its existing FP32 softmax cannot repair values that already overflowed.
Qwen2MLP computes `SiLU(gate_proj(x)) * up_proj(x)` before calling `down_proj`.
Residual additions precede later norm inputs. These functional operations are
between v4.13's leaf-module hooks; the first bad *input* may follow finite module
outputs. The hook records only the first positional input and direct tuple
outputs, not complete argument roles, attention masks or internal kernel traces.

The read-only extractor whitelists Qwen2 module names and derives known roles:
`o_proj.input` is attention context, `down_proj.input` is the gated product, norm
inputs are hidden/residual activations, and embedding inputs are token IDs.
Unknown names are redacted and remain unresolved. **A tensor's shape or negative
infinity alone never proves that it is a valid attention mask.** The pinned
v4.13 hook did not record an explicit mask role. Normal mask sentinels may be
valid, but a mask containing NaNs/+Inf or a completely masked softmax row is a
different failure. Explicit mask-role classification in offline fixtures is
conditional evidence, not a fabricated observation of the laptop.

## One read-only laptop extraction

Paste `forward_evidence_v4_14/extract_retained_forward_v4_13.ps1` into ordinary
PowerShell. It uses only existing JSON and file hashes: **no Python, CUDA, Torch,
process launch, file write, model access or network operation**. It finds the
actual closed report through the fixed claim, checks plan/release/counts, reads
all four detailed JSON files, and checks their hashes again after reading.
Output contains sanitized module names, roles, dtype/device/shape, finite/NaN/Inf
counts and finite ranges around the first nonfinite and first NaN observations,
plus final hidden/head/reward boundaries. Head-source/restoration/final-cast
statistics and equality flags stay separate. Quantization output includes total
missing/nonfinite-module counts and selected relevant/bad buffer statistics;
truncation is explicit. Paths, arbitrary strings, raw tensor values, identities,
checkpoint locations and unrelated private fields are excluded. Copy only the
resulting JSON into chat; detailed originals remain local and unchanged.

## Evidence-based repair decision, still pending actual retained statistics

| Earliest meaningful retained boundary | What must be distinguished before repair |
|---|---|
| Attention-context input | RoPE, score matmul/scaling, mask validity, softmax, weighted-value matmul |
| Gated-product input | Finite gate/up outputs versus their unobserved elementwise product |
| Hidden/residual norm input | Preceding branch outputs versus residual addition before FP32 norm conversion |
| Head post-cast input | Actual hidden dtype/range versus conversion to the unchanged head dtype |
| Head linear output | Original/restored/cast weights versus dot-product overflow or cancellation |
| Nonfinite quantization buffers | Initialization/source evidence, affected modules and timing; not just later reward NaNs |

No production numerical repair is selected from the generic category alone.
The source-bound repair candidates are explicitly conditional: FP32 attention
score arithmetic for demonstrated score overflow, or a reviewed matched body
precision policy if activations exceed FP16 representation. Promoting a product
and immediately casting it back to FP16 is insufficient when the true product
exceeds FP16 range. Any production precision/condition change would be a separate
version with disclosed matched base/adapted settings and new applicable consent.
There is no clipping, NaN replacement, replacement head, weakened validator,
checkpoint edit, installed-source edit or new execution path in this milestone.

## Targeted model-free verification

The pinned actual Qwen2 CPU functions demonstrate nine checks: ordinary causal
mask sentinels, an all-masked row, +Inf mask failure, finite Q/K producing FP16
score overflow before FP32 softmax, an explicitly synthetic FP32-score
counterfactual, a failing gated product after finite leaf outputs, failed
cast-back-only mitigation, anti-correlated extrema that do not prove actual
product overflow, and residual overflow before the norm's existing FP32 cast.
No real weights or GPU forward is used. The stdlib interpreter has deterministic
mask/activation/unknown-role, head/quantization-separation and no-authorization
regressions. Native Windows tests exercise the exact extraction block on nine
synthetic records, including redaction, missing/invalid buffers, false head
checks, corrupt counts and wrong claims; all input bytes must remain unchanged.
CI results on the published commit establish these software behaviors only.

## Annotation and evaluation outcomes

One private AI annotation revision resolves the explicitly requested five-book
cost without changing the source equation. The old 150-problem packet and all
51 old ledger entries are retained; event52 is appended in a new working copy.
Current scope: **134 complete / 16 partial AI drafts**, 150 primary traces and
446 primary step labels (420 correct, zero incorrect, 26 uncertain), plus four
unchanged synthetic controls with 12 labels (four correct, eight incorrect).
Independent human annotations remain **zero**. This is AI technical progress,
not human benchmark approval. See `annotation_v4_14/progress.json` and its README.

Controlled study: **0/96 generated candidates, 0/240 scoring cells, zero completed
PRM scoring runs**. First-candidate, majority, uniform-random, base/adapted PRM
and oracle accuracies and paired differences remain N/A. After retained evidence
resolves the numerical blocker, valid base/adapted bounded qualification must
precede the separately authorized frozen evaluation. Do not reuse this closed
probe's three reservations or any historical allowance.

The first native Windows test exposed unavailable `Get-FileHash` autoloading in
the isolated child shell. The extractor now uses .NET streaming SHA256 directly;
a separate native fixture deliberately disables that cmdlet. No laptop package,
profile, PATH, policy, guard or runtime source is changed. The initial CI failures
remain recorded; the corrected command must pass native CI before delivery.
