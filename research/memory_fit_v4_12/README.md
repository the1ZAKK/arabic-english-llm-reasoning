# Memory-repaired bounded fit — preparation only by default

The previous v4.11 diagnostic is closed after one spent reservation. Its CPU
allocation failure is established. No new model operation is authorized by this
package. See [cause and scientific status](../CPU_MEMORY_LOADING_REPAIR_V4_12.md).

## Smallest laptop action

Download `prepare_arabicprm_memory_fit_windows_v4_12.cmd` and double-click it as
an ordinary Windows user. It reuses an existing Python only for standard-library
inspection; no model tensors or ML libraries are loaded. It checks all frozen
history/runtime/model identities, the actual retained allocation exception,
current physical RAM/commit headroom and existing ZIP storage metadata. It never
installs packages, changes a pagefile, unloads processes or edits checkpoints.

The report directory opens automatically. Upload only the NEW `share_status.json`.
Keep private reports, approvals, checkpoint paths and logs local. Reports are at
`%LOCALAPPDATA%\ArabicPRM\memory-fit-v4-12\reports\<id>\`.
The proposed plan remains inactive and `request_PENDING.json` stays unapproved.
Low memory or identity mismatch stops preparation; no claim is created.

## Exact identities (require separate execution authorization)

- Plan SHA256: `aba89136427ef1971f2a3433a10c813cf8cc03ca16fa0243697bd5496aed4fdd`
- Release SHA256: `c514c397d0420b52b30faf5233d3121b6f124ecd3d1edab22583c3710cec5304`
- Launcher SHA256: `5045e5527ddd52980f782d80cba923edc3bfbdc2b32ee35ed71461f13ea5f825`

The one proposed fit permits 1 pinned library/CUDA startup, 1 tokenizer load,
2 fresh NF4 loads (base and development A002/H002) and 4 synthetic forwards
(32/1,024 tokens per condition, batch 1). Maximum **7 reservations**, **1,800-second
worker deadline**, no generation, scoring, training, downloads, retry or refund.
Every model operation is reserved and witnessed using the existing frozen ledger
and orchestration before dispatch. Failure/interruption preserves its charge and
closes this claim. No old allowance is renewed.

Host gates: **6 GiB available physical RAM**, **8 GiB system commit headroom**,
and the unchanged 4 GiB free-VRAM threshold. These are conservative safety margins,
not measured actual model peaks or proof of fit. Both conditions retain the same
NF4/FP16 settings, tokenizer, strict head restoration and forward implementation.
Historical A002/H002 training pairing remains unverified.

Only after new explicit approval of these identities, use the staged
`code/memory_fit_v4_12.py --execute-prepared <existing-report-directory>` through
the **exact approved interpreter recovered from the closed v4.9.2 runtime plan**.
Do not use a discovered bootstrap interpreter for execution or regenerate a plan.
The controller validates the staged bytes, private history snapshot, prepared
plan and pending request; then verifies environment/model hashes and memory.
The final local affirmative text is:

`AUTHORIZE MEMORY FIT aba89136427e`

Actual identity/time are recorded locally after consent. Cancellation creates no
claim or reservation. The single fixed new namespace rejects any previous claim,
including failed claims. No automatic retry/resume path exists. Controller and
worker use one strict claim constructor and the original seven-operation ledger.

After authorized execution, share only NEW `execution_share_status.json` from
that same report directory. Private exception chains remain local. Fit success
still grants no 96-generation/240-scoring authorization, and is not semantic or
human approval. No original installed source file is patched; the exact
Transformers function change exists only during the selected base load in memory.

Successful completion seals every source/log/ledger outcome plus the claim in a
create-only private receipt and separate anchor. The read-only `verified_fit`
helper rechecks source identity, history, installed runtime, checkpoints and all
seven outcomes. A share-status file alone is not authenticated fit evidence.
Failure summaries expose only safe exception types/categories and numeric CPU
allocation sizes, never raw messages or paths. Old receipts/anchors are unchanged.
