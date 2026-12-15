# Matched qualification v4.16 — preparation only

The supplied authentic v4.15 report records `base32_validation_passed_not_full_fit`:
three dispatched/spent reservations, finite rewards in [0,1], intact ledger,
zero generation/scoring and a closed successful claim. Its canonical JSON SHA256
is `97618ccc99dad3fed5a1616dbd3a4a63f9f6df0a7a575fe3d1365ca6e6363019`.
The new preparation requires the local successful claim, three successful
outcomes, private completion receipt, root anchor, exact retained attention
evidence and complete older history. A public report alone cannot qualify it.

## Inactive identities

| Item | SHA256 |
|---|---|
| New proposed plan | `449007ae54fa7ac96022f568b38ff3bd42ddd438ec20ebdf97ce0c101cd7d680` |
| New tested-source release | `4664c317c4e11ca1a4b3a1dc50721496870590f5d3bdaafcbd74f6f4493c09d3` |
| Preparation CMD | `0bb8a6e15b41b100bf98d7289b17d80cf6bb741dc93dc489be846bd7c3b0780b` |
| Unchanged v4.15 attention component | `86f8ce5c3175a46b956538d9695197dd8c469f29c332b211b7f1e212d3c1512a` |

These identify prepared software, not an approved allowance or completed fit.
No approval identity or future timestamp has been invented. Previous approvals
apply only to their previous plans; none authorizes this new test.

## One local action now

Download the final commit-pinned `prepare_arabicprm_matched_qualification_windows_v4_16.cmd`
and its checksum. The separately delivered ZIP retains both. Extract into a new
folder outside either checkout and double-click the CMD in a normal Windows
session. It verifies embedded PowerShell and Python capsule SHA256 before use.
It downloads/installs nothing and imports no model libraries. Existing records
are read-only; only a fresh private preparation report and staged code are created.

Expected status: `readonly_matched_qualification_prepared_not_authorized`.
Report folder: `%LOCALAPPDATA%\ArabicPRM\matched-qualification-v4-16\reports\<new-id>`.
Share **only that folder's `share_status.json`**. Keep the private plan, head
audits, paths, source snapshots, old reports and approvals local. A stop/failure
must be inspected; do not delete directories, reopen claims or retry automatically.

## Proposed future operation order

1. One tokenizer load, using the exact approved interpreter recovered from retained evidence.
2. Fresh base B001 NF4 body load with its exact original reward head.
3. One base32 synthetic forward, batch one.
4. One base1,024 synthetic forward, batch one.
5. Fresh adapted A002/H002 NF4 body/adapter/saved-head condition load.
6. One adapted32 synthetic forward, batch one.
7. One adapted1,024 synthetic forward, batch one.

One pinned library/CUDA startup; seven reservations maximum; 1,800-second worker
deadline. Reserve and persist each charge before dispatch, including failed or
interrupted operations; no retries/refunds/replacement operations. The two
conditions use identical synthetic token IDs, tokenizer, NF4 double quantization,
FP16 body/head, formatting and strict restored-head validation. Both use the
**unchanged** `qwen2-eager-fp32-scores-mask-sentinels-v4.15` implementation:
FP32 score/scaling/mask arithmetic, preserved causal blocking, original RoPE,
FP16 probability cast/value matmul and unchanged finite/[0,1] reward checks.
No clipping, NaN substitution or replacement weights. Source/checkpoint bytes
and the original process/network guards remain unchanged.

The conditional loads restore only the appropriate original or saved head.
Each condition and forward has its own private diagnostics directory; the four
observations cannot overwrite each other. Current RAM, Windows commit and GPU
gates are checked again before authorization and each load: at least6 GiB free
physical RAM,8 GiB commit headroom and4 GiB free GPU memory. The existing mmap
repair remains active. At1,024 tokens the12-head FP32 score matrix is48 MiB;
full vocabulary logits can coexist in FP16 and FP32, about890 MiB combined.
These gates and estimates are safeguards, not proof that the6 GiB GPU will fit.
No process is terminated and Ollama is not automatically unloaded.

Historical A002/H002 training pairing remains **unverified and development-only**.
Successful qualification would establish bounded synthetic fit and valid rewards,
not semantic model quality, a completed scoring run, checkpoint lineage or human QC.

## Separate execution boundary

Do not run `--execute-prepared` during this preparation directive. After reviewing
the actual preparation report, separate explicit authorization must identify the
new plan/release and seven-operation scope above. A later handoff must use the
already prepared report and exact retained interpreter; no plan regeneration.
The new local prompt would be `AUTHORIZE MATCHED FIT 449007ae54fa`.
It records the real local identity/time only upon that later affirmative input.
This documentation and the preparation CMD do not grant that authorization.

Future execution would write a **new** `execution_share_status.json` in the same
new report folder. Every historical claim, including the successful v4.15 claim,
stays closed. Qualification does not authorize generation, scoring, training,
model downloads, diagnostic24/pilot20 reuse or experiment budgets.
