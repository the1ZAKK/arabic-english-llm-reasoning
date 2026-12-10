# Execute the already prepared, approved v4.9.2 plan

The user approved plan
`bf6eb9ef078346e0d0216b11f5628f2af7125e007d725ab8da63992233429fe5`
and unchanged model-running release
`27ff7bfc1b1b61288d740dca2d0e1c210015921904de4250faed6fd876d33f88`.
This launch-only PowerShell block uses the existing verified preparation CMD;
it does not run that CMD, regenerate a plan, download anything or modify the
model-running capsule. No repeat chat approval is needed for this exact scope.

Open Windows PowerShell normally and paste the whole `.ps1` block. It finds the
existing matching preparation report and reads the interpreter from the private
plan. It verifies its location, original installation-manifest hash, executable
hash/size and base Python fingerprints, rejecting aliases and changed files.
It verifies the original CMD and capsule hashes, then extracts the capsule into
a new private GUID directory. Old handoff files, reports and claims are retained.

The only execution command is the existing supported CLI:
`<approved-python> -I -S -B <verified-capsule.pyz> --execute-prepared-plan <approved-hash>`.
The unchanged controller independently validates the canonical plan fingerprint,
exact release/limits, pending request, actual interpreter, source/model/environment
hashes and all protected history before its final confirmation. It copies the
original plan bytes into a new execution report; approvals/identity/time are
recorded only locally by the unchanged controller after confirmation.

At the local prompt type `AUTHORIZE NEW FIT bf6eb9ef0783`. Scope: one tokenizer,
two fresh NF4 conditions (base and adapted A002/H002), four synthetic forwards
(32/1024 tokens per condition, batch one), at most seven reservations and 1800
seconds. No generation, benchmark scoring, training, downloads, automatic retries
or refunds. A002/H002 training pairing remains unverified and development-only.

Leave the window open. The block prints the exit code and new report folder.
Share only its new `share_status.json`. Success is
`new_bounded_nf4_fit_demonstrated_development_only`, with seven reservations and
seven dispatches and ledger integrity true. Cancellation/failure stops; preserve
all files. An existing v4.9.2 claim blocks this handoff even if it spent zero.
No operation or active allowance is created by Work/CI. The original 1032-test
Windows/Linux qualification remains applicable to the unchanged runtime.
