# v4.9 — verified checkpoint loader and one concrete bounded-fit handoff

30 November 2026. No model operation was performed while developing this release.

The latest available actual laptop evidence is the failed v4.7.1 startup probe:
three denied Windows version queries and a bitsandbytes process query, with zero
model loads/forwards. The original fit report records zero reservations and zero
dispatches, but its one-shot claim is **closed**. No successful v4.7.2 laptop
probe or bounded GPU fit is available. Installed libraries/CUDA metadata alone
do not prove model fit. The new workflow does not require repeating an old probe.

## Implementation and boundaries

`checkpoint_backend_v4_9.Engine` shares the exact strict v4.7 loader methods. It
loads the selected B001 `.bin` base locally with `weights_only=True`, no remote
code or offload, restores the original base reward head from a bounded verified
ZIP view, and strictly loads A002's safetensors adapter plus H002's saved `.pt`
head. It does not materialize the head's entire large backing storage. The base
and adapted conditions each restore their own head exactly once. The five known
null PEFT fields are omitted only in memory; unexpected active extensions fail.
Warnings are retained. Checkpoint bytes and installed package bytes are unchanged.
B001/A002/H002 remains a development-only selection: historical training pairing
is **unverified**, even where copies share weight hashes.

The versioned process policy keeps network/process denials, but uses
`PermissionError` for process queries so CPython can fall back to native Windows
metadata. The exact pinned NVIDIA-only v4.7.2 projection replaces only the
unconditional, inapplicable Gaudi version-query assignment with `None` in memory.
All other module statements and installed files remain unchanged. Approved model
reads are permitted only in the new fit process; checkpoint/code writes and
writes outside the new report directory remain blocked. These are defensive
Python audit guards, not a sandbox against hostile native code.

A reusable per-cell scoring method validates tokens and reward/step alignment,
returns only recorded newline rewards, and rejects overlength/nonfinite outputs.
It provides **no scoring command or allowance**. Integration of this loader into
an execution binding for the frozen 96/240 study remains contingent on successful
fit evidence and a separately approved runtime/spec. The frozen v4.2 executor
and its old safetensors-only binding are not silently rewritten or claimed to
support these `.bin`/`.pt` checkpoints. The original global 96/240 guard, roster,
source identities and K prefixes must be reused at that later binding step.

## Exact source and local decision

Release SHA256:
`132bae821132d58a54cabdf8568687167140c2aece89d82cc1bf4ff7d5506196`.

Windows CMD SHA256:
`a8eb708877f1e390651f4e1bf8771639a2ec1509cc6136786bc9930fd286a0be`.

Controller / worker / backend hashes are recorded in
[the release manifest](checkpoint_backend_v4_9/checkpoint_backend_release.json).
The CMD carries an exact SHA256-verified source capsule, without downloading code
or models at execution time. It first performs read-only checks of the existing
installation, actual driver free memory/RAM, checkpoints and retained old records.
It produces a fresh private plan; its hash cannot be invented in the cloud because
it binds the actual laptop paths and evidence. Any mismatch stops before consent.

**One action after Windows/Linux CI passes:** download the pinned
`review_arabicprm_checkpoint_fit_windows_v4_9.cmd`, verify the above full-file hash,
and double-click in a normal, non-Administrator session. The installer is not
rerun. The launcher displays the new plan/release and asks whether to grant:

| New allowance | Maximum |
|---|---:|
| Library/CUDA startup check | 1 |
| Tokenizer load | 1 |
| Fresh NF4 condition loads (base, then adapted) | 2 |
| Synthetic forwards (32 and 1024 tokens per condition; batch 1) | 4 |
| Durable model-operation reservations | 7 |
| Whole worker wall-clock limit | 30 minutes |
| Generation / experiment scoring / training / downloads | 0 |

Enter **`AUTHORIZE NEW FIT <displayed-plan-first-12>`** only if approving that
new allowance. This is different from the old `AUTHORIZE FIT` phrase, and cannot
use old fit, installation, pilot20, diagnostic24 or 96/240 approvals. Anything
else cancels with zero new model operations. Actual Windows identity and actual
local timestamp are recorded privately only after consent and repeated byte checks.

The new fixed claim lives under `%LOCALAPPDATA%\ArabicPRM\gpu-fit-followup-v4-9`.
It is explicitly a **new allowance**, not an old resume/refund. Old fit/startup
claims, reports, ledgers and approvals remain immutable and hash-compared. Each
of seven fixed operations is reserved and witnessed before dispatch. Failure,
OOM, interruption and timeout consume reservations and close this allowance;
there is no retry, replacement or repeated dispatch. An existing new claim makes
later launches report-only. Do not delete claims or partial directories.

A successful run seals all seven outcomes, device evidence, code and private logs
with a receipt and independent anchor. A standalone share-status file is not fit
proof. Even a successful fit creates **no controlled-experiment authorization**.
It does not demonstrate translation or solution quality.

Only upload the **new `share_status.json`** shown in the opened report folder.
Keep model paths, identities, private plan/approval, receipt and detailed logs
local. Success is `new_bounded_nf4_fit_demonstrated_development_only`; failure
is `new_fit_failed_or_interrupted_preserve_both_claims`. Report a stop as a stop,
without automatically rerunning. Free-memory preparation never unloads a model
or closes a user process automatically.

## Verification and research status

23 new synthetic regressions cover shared strict loading and head selection,
limits, wrong/old approvals, cancellation, immutable old/new claims, charging and
crash behavior, corrupt ledgers/receipts, alignment, source tampering, process/
network/write boundaries, reproducible capsule bytes, and CI model-operation
blocking. The full local suite passes **983 tests**. Native Windows CI additionally
verifies the full CMD hash, payload hash, tamper rejection and pre-import CI block.
No test calls a real model.

Annotation progress: 90 complete AI drafts / 10 unresolved, 104 traces including
four synthetic controls, 312 AI labels (284/8/20 correct/incorrect/uncertain), zero
independent human labels. See [the measured report](ANNOTATION_AND_EVALUATION_V4_9.md).
Actual controlled outcomes remain **0/96 generated, 0/240 scored, zero new
authenticated scoring runs**; every baseline accuracy/difference is N/A with
0/11 observed provisional technical-reference problems at each K. One conditional
reference is excluded. Fit evidence and scoped model authorization are missing.
Independent Arabic annotation can proceed in the private 100-panel concurrently;
there is no 6,000-record human-review prerequisite.
