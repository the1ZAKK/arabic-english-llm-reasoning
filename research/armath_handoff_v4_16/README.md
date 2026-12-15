# Frozen96/240 evaluation handoff — contingent, not authorized

`handoff.json` reproduces the exact frozen v4.1 proposal, original request hashes,
all336 operation IDs, dispatch order and K=1,2,4,8 candidate prefixes. It does not
replace or expand a candidate. It includes96 Arabic candidate generations with
512-token ceilings and240 scoring cells with1,024-input-token ceilings;120 cells
per PRM condition, with192 canonical Arabic,48 total diagnostic cells split
between the existing rendering/language controls. Consult `score_cell_groups`
for exact counts rather than inferring independent samples from cell totals.

The original proposal SHA256 is
`da757e5b75c1c0ee9d7b1687ed26b8c50192cfc5cb56c89fe532e484316952cf`.
The exact336-operation roster SHA256 is
`6f637592ed7766995cee8a63382648a7eefb1f7e10c15ec1bf01a09f15d23870`.
The new inactive handoff's canonical SHA256 is
`4bcee11101f78370da0411c5e0d4db284899a63687f4608d0ced9af7ff0f81f4`.
The v4.2 reference decisions and all historical executable releases remain byte-exact.

Eleven of12 provisional AI technical references support development final-answer
endpoints. Equal sharing in the remaining case is implicit, so that case remains
excluded from accuracy. All12 problems and unavailable slots remain visible.
None has independent human reference/step approval. The sample is small,
purposive and already development-exposed; no held-out or population claim follows.

## What can be replayed now

Run `python -B research/prm_arabic_english/armath_handoff_v4_16.py --verify` for
offline reproducibility only. The `replay()` API reuses the frozen response parser,
token/step alignment, reference-blind selection seal and technical endpoints.
As soon as genuine candidates exist, it computes first-candidate, majority-vote,
uniform-random expectation and oracle availability without waiting for PRM scores.
At K=1,2,4,8 both PRMs must consume the **same prefix of the same candidate pool**.
The report adds adapted-minus-base and each PRM-minus-first/majority differences.
Unobserved outcomes remain N/A; missing-score fallback results are retained
separately and never presented as completed PRM scoring performance.

`zero_observations.json` is the actual current empty-state replay:0/96 generated
candidates,0/240 completed scoring cells and zero authenticated scoring runs.
No numeric accuracy or gain exists. Synthetic regression results are not research
measurements. Imported observations are not independently authenticated by replay;
future completed-run counts require actual execution ledgers and receipts.

## Concrete remaining gates

1. The separately approved matched qualification must actually complete both
   conditions and both lengths. `verified_qualification()` checks the real seven
   outcomes, same-token/policy evidence, strict head restoration, claim, receipt,
   anchor, runtime/model identities and unchanged history without modifying them.
2. Bind the selected `.bin` B001 and `.pt` H002 to a separately versioned scoring
   backend using that qualified loader and **the same v4.15 attention in both
   conditions**. The old v4.2 backend requires a safetensors head and does not apply
   the memory/attention repairs. Its existing CLI is **not** an execution handoff
   for A002/H002. Do not relax its checks, remove the worker's network/process
   guards or silently substitute it. The new fit engine supplies the tested
   loader/head/attention primitives; the evaluation transport binding is pending.
3. Retain actual English-mirror provenance and qualified bilingual alignment for
   the32 frozen English diagnostic cells (8 candidates ×2 conditions ×2 renderings). A plan is not a human-approved mirror;
   no AI reference draft enters the generated-candidate pool.
4. Separately approve96 generation reservations and240 scoring cells, bound to
   the eventual execution release and **actual** qualified runtime identities.
   No active evaluation allowance exists. Previous installation/fit consent and
   exhausted recovery allowances cannot provide this approval.
5. Final local confirmation; immutable reservation before operation; no hidden
   warmups, automatic retries/refunds or replacement candidates. Generation and
   PRM conditions run sequentially under explicit hardware gates.

Qualified Arabic-speaking assessors still need to judge reference interpretation,
source validity, step labels and disagreements independently. These human claims
remain separate from development numeric endpoints. Preserve original judgments,
source concerns and unresolved cases. No training or dataset export is prepared.
