# v4.7.1 — separate model-free startup diagnosis

The owner-supplied v4.7 report records a failed run with **zero reservations,
zero dispatched operations and an intact ledger**. The worker started but no
device report was written. Its only recorded cause is the combined
`Network/process creation blocked during synthetic fit` message. Actual GPU
model fit remains unmeasured. The original claim, approval, empty ledger, logs,
private plan and approved release are retained unchanged; **no fit retry** occurs.

## Reproduced compatibility problem

The pinned PyTorch 2.8.0 Windows DLL initializer calls `platform.machine()`.
CPython 3.11.9's cold Windows platform path calls `_syscmd_ver()`, which tries
`ver`, `command /c ver`, and `cmd /c ver`. It catches `OSError`/`CalledProcessError`
and can fall back to native `sys.getwindowsversion()` data. The approved worker
instead raises `RuntimeError` for process denial, bypassing that native fallback.

The separate compatibility hook raises **PermissionError**, an `OSError`
subclass, for process creation. **Every audited process launch is still denied**;
no shell query executes. Network operations remain denied with `RuntimeError`.
The exact old write/link sandbox remains installed. This model-free scope also
blocks model-like file reads. No package version, dependency, checkpoint, model
configuration, source record or existing approval is altered.

The old report did not record the event name/caller. This reproduction is
consistent with it; the exact laptop caller still needs direct evidence. The
new probe records the event and stack privately before denying it, and exposes
only safe event categories/caller groups. A successful probe demonstrates the
tested library/device startup under this policy, **not model fit**.

## One Windows action after source CI passes

Extract the delivered small ZIP into a new folder and double-click
`diagnose_arabicprm_startup_windows_v4_7_1.cmd` normally, without Administrator.
The embedded source capsule is SHA256-verified before execution. Existing Python
and the existing isolated installation are reused; nothing is installed/downloaded.
The old model-free qualification is read as evidence, never rerun or overwritten.

First the tool reads the fixed existing fit claim and requires the exact reported
failed plan/release, zero dispatches and an intact ledger. It hashes all original
fit report files and verifies the installed environment bytes/base interpreter.
Only a NEW private preparation directory is written:

`%LOCALAPPDATA%\ArabicPRM\startup-diagnostic-v4-7-1\reports\<unique-id>`.

The tool then displays its actual local private plan SHA256, new release identity
and **separate zero-model scope**. For this one new library/CUDA metadata probe,
the owner may type the exact displayed:

`AUTHORIZE STARTUP <first twelve characters of the displayed startup plan hash>`

This is separate consent for **one import/device-metadata probe, at most 120
seconds, zero tokenizer loads, zero model loads, zero forwards, zero generation,
zero scoring and zero training**. It is not another fit approval. The original
seven-reservation fit allowance is neither renewed nor replaced. Cancellation
creates no probe claim and imports no third-party library. Actual local identity
and UTC time are recorded only after the real affirmative action.

The child calls only the original pinned `Engine.imports_and_device()` method;
it has no model dispatch path. Its new denial hook runs before the unchanged
v4.7 sandbox. A fixed separate `probe_claim.json` and an exclusive child-start
witness permit at most one import probe, with no automatic retry after a crash,
timeout or failure. Preserve that claim too. Original fit records and installed
environment bytes are verified again afterwards. The Python audit layer is an
in-process guard over pinned trusted code, not a sandbox against hostile native
code.

The new report folder opens automatically. Upload **only its `share_status.json`**.
Keep private plans, actual identities, approvals, logs, denied argv and stack paths
local. Environment dictionaries are never captured by the recorder.

- `libraries_cuda_startup_checked_no_model_fit`: the exact startup checks passed;
  the denied-event summary can confirm the caller; no model has been tested.
- `startup_probe_failed_no_model_fit`: startup failed; safe error types/codes
  and any denied-event categories support follow-up. A handled process denial
  is not automatically attributed as the cause of a later failure.
- `startup_probe_stopped_preserve_claim`: inspect the saved evidence; no retry.
- `cancelled_zero_import_probes`: no import-probe claim or model operation.

Any later corrected GPU fit release and execution authorization remain separate.
The 96-generation/240-scoring experiment, pilot20 and diagnostic24 are untouched.
No independent Arabic annotation, human approval or training eligibility is added.

## Offline verification and source attribution

Tests use fake runtimes and the original CPython source, never Torch/GPU/model
operations. They reproduce the cold Windows platform failure and native fallback,
deny actual subprocess creation in an isolated stdlib fixture, preserve network/
model-file/write guards, reject changed scope, preserve original claims, and test
cancellation, one-shot failure, package hashes and CI execution blocking. Native
Windows tests use synthetic fixtures only. Both OS jobs must pass before delivery.

- [CPython 3.11.9 platform.py](https://github.com/python/cpython/blob/v3.11.9/Lib/platform.py),
  retained unchanged as `evidence/cpython_3119_platform.py`, SHA256
  `4a3cc68ba7354f8d5cc28c55315a7d77b77dcdbbaa3a092572a636b5fb5b6938`.
  The original [PSF license](evidence/CPYTHON_LICENSE.txt) is included.
- [PyTorch 2.8.0 initializer](https://github.com/pytorch/pytorch/blob/v2.8.0/torch/__init__.py),
  `_load_dll_libraries()` / `platform.machine()` inspected directly.
- [CPython 3.11.9 UUID startup](https://github.com/python/cpython/blob/v3.11.9/Lib/uuid.py)
  does not prime the platform cache on Windows.

Approved v4.7 release SHA256 (unchanged):
`f6640391d1f69c7abbac0d7020fa47f854eff48cb16456ca684e8fe40351ddac`.
Reported failed fit plan SHA256 (unchanged):
`d585f2866eb5874270c6b0146ec4ab468073c1f0f739be5ec03b59890fac31ff`.
