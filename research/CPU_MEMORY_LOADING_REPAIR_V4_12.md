# v4.12 — CPU checkpoint allocation diagnosis and narrow mmap repair

11 December 2026. This is a development repair and an inactive fit proposal,
not an execution authorization, model-fit result or PRM measurement.

## Established evidence and remaining uncertainty

The actual v4.11 execution report matches plan `e2310a4d…` and release
`770e00e0…`: one reservation was consumed, one startup/base-load operation was
dispatched, and the condition did not complete. The private exception graph
reported by the owner retains `OSError -> UnicodeDecodeError -> RuntimeError`;
the root message is `DefaultCPUAllocator: not enough memory` for **3,087,316,992
bytes (2.875 GiB)**. That establishes a CPU allocation failure. Unicode decoding
and the TensorFlow suggestion come from Transformers' exception handler. The
socket/process denials are not the established cause of this allocation failure.
The previous two-reservation v4.9.2 fit and this one-reservation diagnostic remain
closed. None is reopened or refunded.

Current Windows physical availability, commit usage, commit limit and headroom
are absent from the retained sanitized result. Physical RAM pressure and system
commit exhaustion therefore cannot yet be separated retrospectively. A 16 GiB
machine is not evidence of sufficient current headroom. The new preparation tool
uses `GetPerformanceInfo` to measure these quantities separately, without ML
imports, tensor reads, pagefile changes, process termination or installation.
Its new share report contains only numeric memory/layout evidence and identities.

## Exact pinned path and avoidable peak

The frozen Engine passes the local B001 directory (a JSON string) to
`AutoModelForCausalLM.from_pretrained`, with `weights_only=True`, `.bin` loading,
`low_cpu_mem_usage=True`, an explicit FP16 dtype, NF4 double quantization,
GPU-only placement and strict loading-info/head checks. Transformers resolves
`pytorch_model.bin` to a **string filename**, not a file handle or Path object.
Its `_load_pretrained_model` discovers keys with `load_state_dict(...,
map_location='meta')`, even with the dtype supplied. A later `load_shard_file`
uses `map_location='cpu'` for this `.bin` checkpoint.

In pinned Transformers 4.57.3 `modeling_utils.py` (wheel SHA256
`bf1c6b2a43cf7c36fb79f37c981424dd6ae78eb863fcaa5d2a37e76c9828611d`),
**the CPU string/ZIP path already passes `mmap=True`**. The predicate explicitly
excludes the meta path. Torch 2.8 `_load.load_tensor` then uses
`get_storage_from_record` to read a full CPU backing storage before applying
meta restore. Views of a large storage can repeat this eager read because meta
storages have no ordinary data pointer for the existing cache. This is an
avoidable preliminary loading peak; it does not show checkpoint corruption.

The retained B001 inventory identifies a 3,087,498,236-byte `.bin` with SHA256
`c1de1109b83e4835855daf766ae4281bd1be38a0a4fd165820b5a3a1498d3ceb`.
The new read-only preparation reuses the existing symbolic pickle VM and ZIP
validators to recover **actual** storage sizes, aliases, head windows and stored
little-endian archive eligibility. It reads only `data.pkl`/headers/byteorder for
layout, never storage payloads. Existing streaming hash checks still verify
checkpoint bytes. Do not equate the allocator request with a measured largest
storage until this local layout report is available.

## Repair and evidence

A separately versioned scoped projection removes **only** `map_location !=
'meta'` from the existing mmap predicate. It supplies no unsupported
`from_pretrained` argument. Torch already supports `mmap=True` here. The whole
installed Transformers source must match the pinned wheel hash; AST restoration
proves every other statement is identical. The wrapper only accepts the exact
verified B001 string path and `weights_only=True`; it restores the original
function on success and exceptions. Installed packages and checkpoint files are
not edited. The ordinary CPU mmap path, NF4/FP16 settings, process/network/write
guards, bounded strict head restoration, adapter load and forward implementation
remain unchanged. No cloned full state dictionary or converted checkpoint is
created.

The actual pinned CPU tests use one 4 MiB synthetic backing storage with many
parameter views and tied weights. An injected eager-read allocation failure
reproduces the same wrapper chain without causing a real OOM. Repaired meta,
CPU and actual `from_pretrained` loads perform **zero eager storage reads**;
All CPU-loaded model parameters match the checkpoint values. CPU views retain
shared storage and offsets, and copy-on-write mutation leaves
the archive hash unchanged. Original guard hooks remain active. No real model
checkpoint, GPU load or forward is executed in development or CI.

## Host budget and execution gate

The proposed new fit keeps seven reservations, one tokenizer load, two fresh
base/adapted A002/H002 NF4 loads, four synthetic forwards at 32/1,024 tokens,
batch one and a 1,800-second worker deadline. A002/H002 remains development-only
with unverified historical pairing. No generation, scoring, training, download,
retry, refund or old-budget reuse is authorized.

Require **6 GiB available physical RAM and 8 GiB current system commit headroom**
before consent and again in the worker/before condition loads. These are
conservative engineering gates, not an empirically established peak or a promise
of fit: approximately 3 GiB for a checkpoint-sized mapped working set plus
3 GiB for runtime/staging/OS variability; a larger 8 GiB commit margin covers
private mapping/copy-on-write and driver/runtime buffers. Windows private mmap
can still require commit; mmap is not a guarantee of zero host-memory use.
The old 4 GiB free-VRAM guard remains unchanged. Full logits at 1,024 tokens can
still overlap FP16/FP32 buffers, so GPU forward fit remains unproved.

[Exact prepared proposal, launcher and local instructions](memory_fit_v4_12/README.md).
Successful fit evidence retains a create-only receipt and independent anchor;
a standalone status JSON is insufficient. Safe failure summaries keep error
types and allocation sizes while full exception chains stay private.
The default launcher only prepares an inactive proposal. The previous v4.11
approval does not authorize this different release or its forwards.

For a concise independent **read-only** current-memory check in PowerShell:

```powershell
$m = Get-CimInstance Win32_PerfFormattedData_PerfOS_Memory; [pscustomobject]@{AvailableRAM_GiB=[math]::Round([double]$m.AvailableBytes/1GB,2); CommitUsed_GiB=[math]::Round([double]$m.CommittedBytes/1GB,2); CommitLimit_GiB=[math]::Round([double]$m.CommitLimit/1GB,2); CommitHeadroom_GiB=[math]::Round(([double]$m.CommitLimit-[double]$m.CommittedBytes)/1GB,2)} | Format-List
```

## Research counts and next dependency

The 150-problem private annotation packet remains untouched: **133 complete,
17 partial AI drafts**, four separate synthetic controls, 458 combined labels,
zero independent human annotations. Actual controlled observations remain
**0/96 generated candidates, 0/240 scoring cells and zero completed PRM scoring
runs**. All six selector accuracies at K=1/2/4/8 and paired differences remain N/A.
The real repaired fit needs local memory/layout verification and new exact-plan
authorization. The frozen controlled evaluation then needs its own authorization
and compatible scoring-runtime binding; this preparation creates neither.

Supervisor update: Arabic annotation remains 133 complete and 17 partial AI
drafts across 150 problems; independent human annotation is still pending.
No new mathematical solving accuracy or PRM baseline comparison is available:
0/96 candidate generations and 0/240 scores have been completed.

Primary sources: [Transformers v4.57.3 loader](https://github.com/huggingface/transformers/blob/v4.57.3/src/transformers/modeling_utils.py),
[Torch v2.8 serialization](https://github.com/pytorch/pytorch/blob/v2.8.0/torch/serialization.py),
[PyTorch serialization/view semantics](https://docs.pytorch.org/docs/2.8/notes/serialization.html),
[Windows commit and physical-memory fields](https://learn.microsoft.com/en-us/windows/win32/api/psapi/ns-psapi-performance_information).
