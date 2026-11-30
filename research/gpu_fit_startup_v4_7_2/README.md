# v4.7.2 — NVIDIA-only, model-free startup check

The actual owner-supplied v4.7.1 report records three denied Windows version
queries during PyTorch startup, followed by one denied bitsandbytes subprocess.
It reports zero tokenizer/model loads, forwards, generation, scoring or training,
preserved original fit records, and no active experiment budget. The earlier fit
and v4.7.1 import-probe claims remain permanently retained. Neither is retried.

The pinned bitsandbytes 0.48.2 source unconditionally assigns
`GAUDI_SW_VER = get_gaudi_sw_version()`. That function runs
`pip list | grep habana-torch-plugin` with `shell=True`, without a CUDA/HPU guard.
The original exact source reproduces PermissionError under our process policy.
The sanitized laptop report identifies the bitsandbytes caller group, not its
private command/stack; the source-backed explanation is consistent with that
fourth denial. No private argv or log is published.

This version installs a single-module import projection for
`bitsandbytes.backends.utils`. It requires the exact pinned source SHA256 and
Windows CPython 3.11.9 x64 / Torch 2.8.0+cu126 / CUDA 12.6 / bitsandbytes 0.48.2,
with no HIP or XPU build. It replaces only that one module-level assignment with
`GAUDI_SW_VER = None` in memory: Gaudi is inapplicable to this NVIDIA setup.
An AST comparison checks that all other code and quantization tables remain
identical. The query function itself is unchanged and remains denied if called.
Every process launch and network operation stays denied. No fake subprocess
result or fabricated CUDA device data is supplied. Installed package bytes,
dependencies, package metadata, checkpoints and historical artifacts stay intact.

## Run after exact-source Windows and Linux CI passes

1. Extract the delivered small ZIP into a new folder.
2. Double-click `diagnose_arabicprm_cuda_startup_windows_v4_7_2.cmd` normally,
   without Administrator. No terminal commands, downloads or installs are needed.
3. Preparation revalidates the original fit, the actual failed v4.7.1 probe,
   both immutable releases, old approvals and all retained report bytes. It
   verifies installed environment bytes and reads/hashes the target `.py` before
   any third-party import or new consent. An unexpected source stops here.
4. Review the displayed NEW private plan, release and scope. Only if approving
   **one model-free library/CUDA metadata probe, maximum 120 seconds**, type the
   exact displayed `AUTHORIZE STARTUP PATCH <first twelve plan-hash characters>`.
   Any other input cancels with zero library probes and no new probe claim.
5. The NEW report folder opens. Upload **only its `share_status.json`**. Keep
   private plans, approvals, actual identities, detailed logs and paths local.

The old approvals do not authorize this changed probe. Real local identity and
UTC time are recorded after the new affirmative action; no approval is invented.
One fixed new `probe_claim.json` and exclusive start witness prevent replay,
failure refunds or automatic retries. The new private namespace is
`%LOCALAPPDATA%\ArabicPRM\startup-projection-v4-7-2\reports\<unique-id>`.
Both previous report trees and claim bytes, plus installed environment bytes,
are reverified after the probe. Do not delete any claim or rerun an old launcher.

The child calls only the frozen `Engine.imports_and_device()` method. It has no
model-operation dispatch path, and model-like file reads are blocked. Its limits
are **zero tokenizer/model loads, zero forwards, zero generation/scoring/training,
zero downloads, zero allowed library subprocesses and zero network operations**.
The original in-process Python guard is not a hostile-native-code sandbox.

`libraries_cuda_startup_checked_no_model_fit` means only that the exact projected
startup and device-metadata checks passed. It does not demonstrate GPU model fit
or scientific accuracy. `startup_probe_failed_no_model_fit` retains safe error
codes and denied caller groups; `startup_probe_stopped_preserve_claim` requires
inspection without retry. `startup_preparation_stopped_zero_imports` means the
read-only prerequisites failed. Only `gaudi_assignment_projected_in_memory: true`
records successful completion of the projected module import.

## Preserved identities and attribution

- Original fit plan: `d585f2866eb5874270c6b0146ec4ab468073c1f0f739be5ec03b59890fac31ff`.
- Original fit release: `f6640391d1f69c7abbac0d7020fa47f854eff48cb16456ca684e8fe40351ddac`.
- Actual failed v4.7.1 startup plan: `be84f8d5ada4c5020ac3be6072590b93a70a4400da7f2a8f636f8da996c6d35e`.
- Frozen v4.7.1 release: `b0a43279f0fb87094b1255a6a92df664136e1a4a8846b9632fad386f5717c0bf`.
- [bitsandbytes 0.48.2 backend utilities](https://github.com/bitsandbytes-foundation/bitsandbytes/blob/b48ecdb3c7fe7bc0c467a015177258b35dfbc3ce/bitsandbytes/backends/utils.py),
  unchanged evidence SHA256 `242b8fed686cc3a2d52b0b2e86b321d5540ee3932ae02dbb739c5c23dca5edf3`.
  Original [MIT license](evidence/BITSANDBYTES_LICENSE.txt) retained.

Tests use this exact source with plain-Python fake tensors and fake runtimes,
never real ML imports, tensors, GPU calls or model data. They reproduce the
unprojected failure, assert the single AST change, retain quantization constants,
block changed sources/profiles/import origins, preserve both claims, and cover
cancellation, one-shot failure, release/tamper checks and native Windows guards.
Source CI is required before delivery; actual laptop startup remains unmeasured
until separately confirmed locally. GPU fit, the controlled 96/240 experiment,
checkpoint training pairing and independent Arabic judgments remain unresolved.
