# One inactive FP32 attention-score verification handoff

This is a new proposal, not a retry or activation of the closed v4.13 claim.
The actual old32-token forward produced8,320 attention-context NaNs before o_proj;
all three old reservations remain spent. Read [evidence, arithmetic changes and
limits](../ATTENTION_SCORE_REPAIR_V4_15.md).

- Plan SHA256: `f984fc5582721590e147af50ef603512701fe97f4ca0d175d92e4f681b8a81ae`
- Release SHA256: `97d17b09a628f43fc0733279b079fcfd555e3b737c7ba3a9bbb528b9522e3040`
- Preparation CMD SHA256: `f7920054ed278a5a1eddaf8dbef91f1adbc7b56d73a179270f0a486bdd93d481`
- Scope: one startup, one tokenizer, one base NF4/original-head load, one synthetic
  32-token forward, batch1; maximum3 reservations and600 seconds.
- Zero adapter loads,1,024-token forwards, generation, scoring, training,
  downloads, retries or refunds. Full fit and controlled evaluation are not
  authorized. A002/H002 historical training pairing remains unverified.

The proposed numerical policy promotes QK scores/scaling/mask to FP32 and maps
minimum-finite mask sentinels to -Inf. RoPE, NF4/FP16 body compute, FP16 head,
probability cast, V matmul and finite/[0,1] validation remain. Both conditions
must use the same policy in any later comparison. Nothing edits installed
packages, checkpoint bytes, old claims or existing releases.

## Safe local action before any new model authorization

After Windows/Linux CI passes, download the pinned
`prepare_arabicprm_attention_repair_windows_v4_15.cmd`, check its SHA256 above,
and double-click as an ordinary Windows user. It performs **read-only preparation**
against old data and creates only a fresh private report at
`%LOCALAPPDATA%\ArabicPRM\attention-repair-v4-15\reports\<id>\`.
No ML import, model operation, approval, allowance or claim occurs.

Expected status: `readonly_attention_repair_prepared_not_authorized`.
Share only its new `share_status.json`. It binds the four retained-file hashes,
old claims/ledgers, runtime/model/checkpoint identities, exact approved interpreter,
source/head byte checks and current memory. Stop on mismatch; never delete a
report/claim or reinstall/retry to pass. Old cancelled/failed reports remain local.

## Later execution, only after separate exact-identity authorization

Do not execute now. The supported entry point is the prepared
`code/attention_repair_v4_15.py --execute-prepared <same-report-folder>`, invoked
through the **exact approved interpreter recovered from the old runtime plan**.
Preparation can use a bootstrap Python, but execution cannot. Do not regenerate
the approved plan or silently choose a different interpreter. It rechecks the
plan/release/history/head/source/memory gates before recording actual local
identity/time and a fresh exclusive claim. Final affirmative local text would be
`AUTHORIZE ATTENTION REPAIR f984fc558272`. Anything else cancels with zero dispatches.
That text and an inactive request in this repository are not an existing approval.

After an eventually authorized run, share only the NEW
`execution_share_status.json`. Keep `attention_arithmetic_private.json`, the
original stage/head/buffer evidence, approvals, receipts, paths and worker logs
private. Failed/interrupted/reserved operations remain spent and cannot be retried
by rerunning this launcher. A successful base32 check would still leave matched
base/adapted32/1,024 qualification and the96/240 experiment separately pending.
