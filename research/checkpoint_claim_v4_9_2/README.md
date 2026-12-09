# v4.9.2 strict controller/worker claim repair

This is a preparation-only handoff. Double-click
`prepare_arabicprm_checkpoint_fit_windows_v4_9_2.cmd` in a normal, non-administrator
Windows session. It does not prompt for execution consent, import ML libraries,
load a tokenizer/model, create a claim, or activate a budget.

The tool verifies the actual CLOSED v4.9.1 attempt, its exact plan/release,
approval, empty immutable ledger, both installed-source checks and the exact
`new_worker_claim_mismatch` traceback marker. It hashes the entire old namespace
without changing it. Missing, different or later execution evidence stops
preparation. It then rechecks the existing installed environment, checkpoint
bytes, protected history, approved wheel/installation-manifest equality and
read-only GPU/RAM metadata. It prepares a NEW pending plan under
`%LOCALAPPDATA%\ArabicPRM\gpu-fit-followup-v4-9-2\reports\<id>`.

Share only that new `share_status.json`; all private plans, paths, approvals,
ledgers and logs stay local. Expected preparation status is
`preparation_complete_zero_new_model_operations`, with zero dispatches and zero
reservations, and `previous_worker_claim_mismatch_observed: true`.

The new release is
`e3d6c752b320272bbf8cb26be49ad3ca4ba7037ddc0b0ead3daeeadf6b56b570`.
The complete preparation CMD SHA256 is
`5116455aabbe1481754d1432f20fc1194d3f34b4bdd5161886fc27007be0fd90`.
Both embedded PowerShell and source capsule hashes are verified before use.
Python discovery reuses the native PowerShell 5.1-tested scalar-path functions.
No dependency/model download, package edit or reinstall is involved.

## Execution gate

The old plan `6147edb6e3c842f67a01463d0b23c061f1c5fa60ba370bba650583ef8e09c60a`,
release `c5e93b9872b13053b217c8dc20813081b4cf2538a3256184b69c510910fa2628`,
approval and failed claim remain permanently closed. Zero reservations does not
refund them. They cannot authorize v4.9.2.

The new plan fingerprint depends on authentic private laptop evidence; there is
no fabricated plan hash or approval in GitHub. After successful preparation,
review the actual new plan/release and separately authorize **one** bounded fit:
one tokenizer load, two fresh NF4 condition loads (base and adapted A002/H002),
four synthetic forwards (32/1024 tokens each, batch one), maximum seven immutable
reservations and 1,800 seconds. No generation, benchmark scoring, training,
downloads, replacements, automatic retries or refunds. Historical A002/H002
training pairing is still unverified.

Only the already prepared exact plan can enter the executor through
`--execute-prepared-plan <NEW_APPROVED_PLAN_SHA256>`, using the exact existing
plan-bound Python executable and verified capsule. It does not regenerate a
plan. A final local `AUTHORIZE NEW FIT <new-plan-first-12>` confirmation records
the actual Windows identity and current timestamp. Existing claims always take
a read-only report path. Cancellation creates no claim or reservation. A fresh
execution report receives byte-identical plan files; the preparation stays
unchanged. This repair directive grants no execution authorization.

See [cause and verification](../CHECKPOINT_CLAIM_REPAIR_V4_9_2.md). No new PRM
measurements or human annotation results are claimed.
