# One base-load cause diagnostic — separate authorization still required

The previous v4.9.2 fit is closed after two spent reservations. This proposal
does not resume it. No new model operation or active allowance was created
during development.

## What is established

The actual report binds failed plan `bf6eb9ef…`, release `27ff7bfc…`, and intact
closed-history snapshot
`55f0b09fb8d0ca495f2a8f812c9bd6a8bdd545b24f839ff50f6b1e7d2b5a22a6`.
Tokenizer loading succeeded; base loading failed. The retained worker reported
only the outer exception. A socket.bind denial and three process-query denials
are recorded, but their presence alone does not identify the base-load cause.

[Actual Windows/Linux CPU evidence](synthetic_CPU_evidence.json) at commit
`bd58e3aea4034db647cfa49d4335bdc59a39319b` passed seven probes per platform:
six real loads of tiny synthetic CPU checkpoints and one deliberately injected
bind denial. Torch was 2.8.0+cpu, Transformers 4.57.3, Accelerate 1.11.0, and the
tiny Qwen2 fixture had 944 parameters. No real checkpoint, forward or scoring
operation was used. The Windows fixture used Python 3.11.9. The loader source
hash was identical on both platforms. The injected denial reproduced the
generic Transformers OSError and its cause was retained privately.

These tests fix and verify the **loss of diagnostic context** in the new outer
recorder. They do not establish the laptop root cause or demonstrate GPU NF4
fit. The actual model-loading code, weights_only setting, in-memory Gaudi
projection and process/network/write guards remain unchanged.

## Smallest local step: read-only preparation

Download the pinned `prepare_arabicprm_base_load_cause_windows_v4_11.cmd` and
double-click it as your normal Windows user. The default path only verifies
the closed history, installed-file identities and checkpoint hashes; stages
verified code in a new private directory; and writes an inactive proposal.
It installs and downloads nothing and imports no ML libraries.

The new shareable report also includes retained **library/function names** for
the bind/process denials, with paths, arguments and unknown private modules
removed. This may identify the caller without any new model operation.

The report directory opens automatically. Share only its new `share_status.json`.
Keep detailed reports, log files, approvals, checkpoint paths and local identity
private. The output is under
`%LOCALAPPDATA%\ArabicPRM\base-load-cause-v4-11\reports\<id>\`.
An existing execution claim is never reopened. Changed histories, runtime,
checkpoint identities or prepared source bytes stop the workflow.

## Exact proposed authorization

- Plan SHA256: `e2310a4dc2691ff74332c12c3cc49997cb43a9ecd88f45535597ca596645d642`.
- Release SHA256: `770e00e0ce0717e45c13a774e27dd160889bcf5e8856c8be3fb52a518a04a653`.
- Launcher SHA256: `a76af5c84b34bc6fa10854a3e7b0694a726286ec142f7474101e3d82d2abe1f4`.
- **One new reservation maximum**, covering pinned library/CUDA startup and
  one unchanged base NF4 condition load, including its original reward head.
- A **600-second worker deadline**, followed by termination and read-only
  integrity verification. Failures, process-launch errors and interruption
  consume the reservation. No retry, refund or replacement claim is allowed.
- **Zero tokenizer loads, adapted-condition loads, forwards, generation,
  benchmark scoring, training, downloads or scheduling.** A002/H002 is not
  loaded, and its historical pairing remains unverified.

This is a proposed new diagnostic, not a grant of authorization. After separate
explicit approval of these identities, the supported CLI is
`--execute-prepared <the-existing-preparation-report-directory>` through the
verified staged `base_load_diagnostic_v4_11.py`. It reuses the exact approved
interpreter bound by the old immutable runtime plan; it does not regenerate
that plan or use bootstrap Python for model loading. A complete local handoff
can be supplied for the actual prepared directory without manual path guessing.

Before reserving anything, the laptop displays these limits and requires the
exact affirmative text **`AUTHORIZE BASE LOAD e2310a4dc269`**. It records the
actual Windows identity and current UTC time only after that local consent.
Cancellation creates no claim or reservation. Approval, claim and mirrored
ledger files are create-only. Controller and worker use the same strict claim
constructor, and both validate the exact source and plan.

Private cause/context graphs are recorded before exceptions lose their inner
context, with separate cleanup/controller evidence. Following actual execution,
only `execution_share_status.json` should be shared. Success means a base load
completed; it does **not** mean model fit, adapted-model qualification, a
forward pass or a PRM scoring run occurred.

The frozen 96-generation/240-scoring experiment remains unchanged and needs
its own scoped authorization after prerequisites are demonstrated. No allowance
from pilot20, diagnostic24 or any closed fit applies to it.
