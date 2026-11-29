# v4.6.1 — bounded head views of larger backing storage

29 November 2026. This separate model-free inspector addresses the actual
`reward_head_storage_too_large` stop in the owner's v4.6 report. It does not
load, modify, convert or select a checkpoint. All original reports and the
v4.6 tool remain intact. The model experiment remains **NO-GO**.

## What the real report establishes

The supplied sanitized report reproduces from the private report. The helper,
schema and input-inventory hashes match the previously reviewed files. It
records one base inspection issue, two reverified adapters with five unknown
null PEFT fields each and no active unknown fields, and two reverified heads.
The head metadata has F32 shapes `[1,1536]` and `[1]`. These are structural
observations, not training-lineage proof or a successful model load.

The base stopped at the inspector's 1 MiB **backing-storage** limit. A small
tensor can be a view into a larger storage, as documented in
[PyTorch's serialization semantics](https://github.com/pytorch/pytorch/blob/v2.8.0/docs/source/notes/serialization.rst).
The report does not establish a damaged checkpoint. The false reverified flag
for that base means the inspection did not complete its two-sided check; it
does not by itself identify a hash mismatch. The actual backing size, offsets,
remaining head checks and body namespace require the new local inspection.
No private path, checkpoint identity or correspondence is published here.

## Exact correction and retained limits

The old v4.6 module and CMD are byte-preserved. The new module reuses its
nonexecuting symbolic pickle VM, fingerprints, config review, rejection policy
and report-output boundaries. A versioned copy of the ZIP layout validator
retains its global/storage, archive, dtype, shape, stride, alias, byte-order,
physical-range and overlap checks. Only the requested head slice is capped at
1 MiB. Each fixed head is in practice at most 6,144 bytes plus a four-byte bias
for F32. Existing global storage/file limits remain unchanged.

The new inspection reconsiders **only** the exact old storage-limit stop. A
hash mismatch, unknown active config field, unsupported pickle global, bad
shape or other rejection cannot be cleared by this extension. Fresh full-file
fingerprints are checked before and after any reconsidered candidate. Previous
issues and resolutions are retained in the **new** private report. Old reports
are never updated. No model-operation reservation or approval is created.

The inspection CLI opens no tensor-storage member and creates no tensors.
Complete existing files are streamed for SHA256, and bounded archive metadata
is interpreted without executing its pickle. The separate future-loader helper
can return exact head-byte windows using validated physical file offsets. It
never allocates or streams through the complete backing storage. That helper is
not called by the CLI and has been tested only on fabricated data. No real head
bytes were extracted in the cloud, and no executor was changed to use it.

## One local action after successful Windows/Linux CI

Use the separately named
`inspect_arabicprm_checkpoints_windows_v4_6_1.cmd`. Compare its SHA256 with the
adjacent checksum. The CMD checks its embedded source payload and uses an
existing Python 3.11+ with `-I -S -B`; there are no package downloads or installs.

Double-click normally and select the **same existing v4.3 private inventory**
used for v4.6. A name such as `report_private(1).json` is acceptable; content and
hash checks determine its identity. Do not select a v4.5 qualification result
or the new v4.6 result as the input. Keep every original file and checkpoint.

New reports go under
`%LOCALAPPDATA%\ArabicPRM\checkpoint-compat-v4-6-1\reports\<new-id>\`.
The folder opens automatically after a normal Windows run. Upload **only the
new `share_status.json`**, including when its status still needs review. It now
includes safe blocker codes. Keep `report_private.json`, inventories and all
checkpoint/run/approval records local. Cancellation produces no model operation.

`checkpoint_metadata_checked_no_model_fit` means metadata inspection completed,
not that a checkpoint was selected, its history authenticated, or NF4 loading
demonstrated. Every result retains zero model operations, no active allowance,
no automatic selection, unverified lineage and experiment NO-GO.

## Offline reproduction and remaining gates

```text
python scripts/build_checkpoint_slices_windows_v4_6_1.py
python -m unittest discover -s research/prm_arabic_english -p test_checkpoint_slices_v4_6_1.py
python scripts/check_reproducibility.py
```

Tests reproduce the actual v4.6 stop with ~1.15 MiB of fabricated backing bytes,
verify exact 6,148-byte window reads, and retain hash/tamper/format/bounds,
immutability, privacy, no-execution and cross-platform package checks. Native
Windows CI uses the same large-backing fixture and checks payload tampering.
Neither tests nor CI load a model or certify translation quality or human QC.
The local full suite passed **875 tests** in 80.192 seconds, including all 15 new
slice-extension regressions. The actual Windows/Linux Actions results for the
delivery commit remain the release gate; laptop verification has not been rerun.

Review actual laptop metadata next. Explicit development-only bundle selection,
PEFT warning review, body-namespace/loading qualification and a separately
authorized bounded model-fit probe remain gates. The frozen v4.2 executor still
has its original safetensors-only head path. This extension does not activate
that executor, the exhausted pilot20, diagnostic24, or ArMATH96/PRM240 proposal.
