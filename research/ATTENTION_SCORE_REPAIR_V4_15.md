# v4.15 — source-bound attention-score repair, not a measured PRM result

15 December 2026. Starting branch head: `aee56c3fcc685edd7330aab27a1834c5cfa21ff9`.
The supplied sanitized retained statistics were read in full. Their four original
input hashes and measured boundaries are recorded in
`attention_repair_v4_15/retained_evidence.json`. All previous claims stay closed;
the three v4.13 reservations remain spent. No laptop model operation was run.

## What the laptop actually establishes

| Retained boundary | Actual evidence |
|---|---|
| Layer0 Q projection | 49,152 finite FP16 values, range −122.125 to 82.9375 |
| Layer0 K projection | 8,192 finite FP16 values, range −399.25 to 403 |
| Layer0 V projection | 8,192 finite FP16 values, range −1.8984375 to 2.55078125 |
| Layer0 attention context, before o_proj | 8,320 NaNs of 49,152; no ±Inf; 40,832 finite |
| After o_proj / subsequent hidden states | NaNs propagate to all 49,152 hidden values |
| Original head restoration / final FP16 cast | Exact expected conversions and finite weights/bias |
| NF4 initialization | 196 states present, zero missing states or nonfinite audited buffer modules |

The earliest **observed invalid activation** is the attention context. It is not
an expected mask sentinel. At head dimension128, 8,320 corresponds to 65 complete
head/query rows; that is consistent with softmax-row poisoning but does not prove
it. The first observation is downstream of RoPE, score arithmetic, masks, softmax
and the weighted-value product. Those intermediate laptop tensors were not
retained. Marginal Q/K extrema do not establish coincident dot products. Finite
audited NF4 buffers are not a proof of every dequantized weight or kernel result.
There is no evidence-based reason here to replace the original head.

## Exact pinned arithmetic and justified change

Transformers4.57.3 Qwen2 source SHA256:
`08742a7c82a8713bc22f632f01c97b7eca3ef0e947180e7d6c9beec4897c4ff8`.
Actual dispatch: Q/K/V projections → reshape → unchanged RoPE → KV repetition →
QK matmul in query dtype → scaling → additive mask → FP32 softmax → cast back to
query dtype → unchanged dropout → probability/value matmul → o_proj. The old
FP32 softmax cannot recover an FP16 dot product that already overflowed.

The new worker-scoped, exact-source AST projection changes only:

1. Compute QK and scaling in FP32, explicitly disabling autocast around that
   computation. The existing FP32 softmax, probability cast and V matmul remain.
2. Promote the sliced additive mask to FP32. Its original minimum-finite blocking
   sentinel becomes exact negative infinity. A naive cast leaves −65504 too weak
   to block a sufficiently large future-key score; a targeted regression exposes
   that causal leak. Ordinary finite attention biases remain unchanged.

There is no clipping, NaN/Inf replacement in activations/rewards, head/weight
replacement, checkpoint rewrite, package edit or weaker reward guard. Negative
infinity is used only for the mask's documented blocking sentinel. Invalid masks,
bad post-RoPE inputs and nonfinite scaling still fail; all-masked rows are not
converted into fabricated valid contexts. RoPE precision is unchanged. The body
remains NF4 double-quantized FP16 compute, and the reward head remains FP16.
Every non-target source statement is checked structurally unchanged.

One implementation applies to **both base and adapted conditions**, without a
condition branch. Synthetic actual-Qwen2 dispatch tests verify this and unchanged
weights. Any later base/adapted comparison must use this same disclosed attention
policy; it cannot mix historical eager scores with repaired scores. The frozen
96-generation/240-cell scope and original release remain untouched. Applying the
new arithmetic to a future execution needs a separately bound release/approval.

## Demonstrated offline, not demonstrated on the laptop

Fifteen CPU fixture checks exercise the pinned functions and projected source:
finite Q/K overflowing FP16 scores; a deliberately synthetic 65-row/8,320-NaN
example within the retained marginal ranges; a finite FP32 reference; both causal
sentinels; finite-bias preservation; GQA versus expanded KV; mask slicing; FP16,
BF16 and FP32 output dtypes; nontrivial RoPE and a distinct RoPE-overflow failure;
bad masks/inputs/scaling; dropout; autocast; actual dispatch for two synthetic
conditions; scoped restoration; and the actual frozen PRM wrapper with strict
bounded original-head restoration and unchanged finite/range guard.

The 8,320-NaN fixture is a constructed mechanism test, **not a replay of laptop
raw tensors**. The repaired fixture agrees with a finite FP32 reference within
declared cast tolerances. It does not establish the laptop's unobserved QK values
or prove that no later layer will fail. The GPU probe remains necessary and
unauthorized. The standard-library suite separately tests strict controller/worker
claim startup, old-history immutability, exact source identities, cancellation,
three-slot exhaustion, interruption, wrong schemas and no allowance reuse.

## One inactive bounded handoff

See [the exact preparation package](attention_repair_v4_15/README.md). Default
double-click preparation checks the closed v4.13 history, all four retained-file
hashes, checkpoint/runtime/interpreter identities, bounded original/trained head
bytes and memory gates. It imports no ML, creates no approval/claim, and dispatches
no model operation. It writes only a new private preparation report and an
unapproved request in the new namespace.

Proposed scope: one pinned startup, one tokenizer load, one fresh base NF4 load
with its original head, one synthetic32-token forward at batch1; maximum3 new
reservations, 600-second worker deadline. Zero adapted loads, 1,024-token forwards,
generation, benchmark scoring, training, downloads, retries, refunds or reopening.
Memory gates remain6GiB available RAM,8GiB Windows commit headroom,4GiB free VRAM.
At12 heads and length32, one FP32 score matrix is48KiB versus24KiB in FP16;
the FP32 Q/repeated-K temporaries together are approximately384KiB. These are
tensor-size calculations, not measured allocator/model peaks or a GPU-fit claim.

If later authorized, private diagnostics record post-RoPE Q/K, V, mask semantics,
unscaled/scaled FP32 scores, masked scores, cast probabilities and context by
layer, plus blocked-position probability counts, head restoration, buffers and
chained exceptions. The new observation document explicitly discloses the changed
attention arithmetic. Frozen reward validation remains authoritative. Even a pass
qualifies only base32, not adapted/1,024-token fit or mathematical accuracy.

## Annotation and actual evaluation

Five additional fixed development records were selected before annotation, one
per existing **heuristic bucket**, excluding all prior150 IDs/folded duplicates,
known overlap and every future-test component. No answer-success filter or
replacement was used. Four new AI drafts are complete; one approximation question
remains conditional. The previous150, their drafts/ledgers and four controls are
retained byte-for-byte. See `annotation_v4_15/progress.json`.

Current primary scope:155 AI traces,138 complete/17 partial,461 step labels
(434 correct,0 incorrect,27 uncertain). Four separate controls retain12 steps
(4 correct,8 incorrect). Independent human annotations remain zero. These are
source-tagged native candidates, not independently authenticated native authorship
or an approved benchmark. Actual controlled outcomes remain0/96 generations,
0/240 scoring cells, zero completed PRM scoring runs; all selector accuracies and
paired differences remain N/A. Annotation reference drafts never enter the frozen
generated-candidate pool.
