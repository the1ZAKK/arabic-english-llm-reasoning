# v4.7: one separate, synthetic Windows GPU-fit decision

The project owner delegated engineering selection on 30 November 2026. The
documented [selection](selection.json) is **B001 + complete A002 bundle + H002**,
development-only, with historical adapter/head training pairing **unverified**.
This is an AI engineering decision under delegation, not the owner's signature,
human mathematical review or confirmation of historical checkpoint provenance.
All retained copies and original configuration files stay unchanged.

## One Windows action, after this source's Windows/Linux checks pass

Download the pinned `review_arabicprm_gpu_fit_windows_v4_7.cmd` and its `.sha256`
from the delivered research commit (or extract the delivered small ZIP). Open it
normally, without Administrator privileges. No checkout update, installation,
model download, old qualification rerun or manual PowerShell block is needed.
The embedded code capsule is SHA256-verified before execution; it needs no network.
Do not download a moving branch version and assume it is the tested release.

The first stage is read-only for existing files: locate exactly one matching
installation receipt, one completed library qualification and one successful
v4.6.1 checkpoint report under `%LOCALAPPDATA%\ArabicPRM`. Recheck environment,
base interpreter/bootstrap, checkpoint bundles, tokenizer, heads and the five
null PEFT extensions. Use driver-only `nvidia-smi` metadata to require at least
4 GiB free VRAM and 4 GiB available RAM, plus 1 GiB free report-disk space. It
does not unload an Ollama model. If those resources are busy, wait/close other
applications yourself; no active fit allowance exists at a preparation stop.
Ambiguous reports or changed files stop preparation rather than picking newest.

It creates a new **private** plan/report under:
`%LOCALAPPDATA%\ArabicPRM\gpu-fit-initial\reports\<unique-id>`.
The plan binds actual local checkpoint/runtime/receipt/qualification/code hashes.
No laptop-specific plan identity, approver or timestamp is invented in GitHub.

Before model access, it displays the exact private plan/release SHA256, selected
adapter/head hashes, limitations and the separate confirmation:

`AUTHORIZE FIT <first twelve characters of the displayed plan SHA256>`

Only typing that exact text grants **one local synthetic model-fit run**. Empty
input, a different answer, EOF or Ctrl+C cancels with zero model operations and no
active approval/claim. The tool records the actual Windows identity and current
UTC timestamp only after that real local affirmative action. Old installation,
pilot20, diagnostic24 and ArMATH approvals cannot authorize this scope.

## Precisely bounded operations

| Order | Reservation | Limit |
|---|---|---|
| 1 | Tokenizer load | One local fast tokenizer |
| 2 | Original base condition load | One NF4 base body + verified original reward head |
| 3–4 | Original-condition synthetic forwards | One batch each at 32 and 1,024 tokens |
| 5 | Adapted condition load | One fresh NF4 base body, one A002 attachment, verified H002 |
| 6–7 | Adapted-condition synthetic forwards | Same token IDs, one batch at each length |

Settings: seed 42; eager attention; NF4 double quantization; float16 compute;
CUDA device 0; no CPU/disk offload; frozen parameters; inference mode; no KV cache;
no retries/refunds; 30-minute operation deadline plus bounded process termination.
The four forwards compute synthetic PRM rewards: they **are model operations**,
not benchmark observations. No real research problem, generated response,
benchmark scoring cell, step label, accuracy measurement or training datum is used.

An immutable charge and mirror are flushed before the parent grants an operation;
an exclusive dispatch witness precedes the actual call. Failures/crashes consume
reservations. A fixed `gpu-fit-initial/execution_claim.json` prevents a second run
at a new output path. On restart it reports the existing result or creates a
separate interruption-inspection report, without modifying or replaying the old
ledger. **No automatic model-load resume** is possible: a lost GPU model would
require additional loads. Preserve the claim, directories and all failure logs;
do not delete partial records, renew the allowance or retry automatically.

Only pinned installed libraries and local `trust_remote_code=False` models are
used. The worker blocks network/process creation and writes outside its new report
directory at the Python audit layer; this is not a sandbox against hostile native
code. Parent/child source hashes, offline settings and before/after checkpoint and
environment checks independently guard reproducibility. Real execution is blocked
in CI and outside a non-elevated Windows session.

## Configuration warnings and checkpoint handling

The producer label `peft_version=0.21.2` is retained as metadata, not established
historical training-stack evidence. For PEFT 0.18.0 the tool explicitly omits only
`kasa_config`, `lora_ga_config`, `monteclora_config`, `use_bdlora`, `velora_config`
when all five are null. Any active/new/missing extension or different LoRA
architecture stops. Original/projected hashes and omissions are in the private
plan. Strict `LoraConfig` construction bypasses PEFT's silent unknown-key
drop/retry path; inference-only mode is then applied in memory. All actual warnings
(including producer-version/dtype deprecations) remain logged for review.
Successful construction/loading is **not claimed before actual authorized fit**.

The separately tested v4.6.1 bounded-byte reader restores both reward heads from
their hash-bound `.bin`/`.pt` archives without allocating an entire backing storage
or using `torch.load` for the heads. The base body uses Transformers' local
weights-only loading; adapters are checked against every saved safetensor tensor.
No randomly initialized or mismatched reward head may reach a forward call.

Report only `share_status.json`: reservations/dispatch counts, status, safe forward
shapes/memory/times and scope flags. Keep the private plan, actual identity,
approval, receipt, device details, tensor provenance and logs local. A successful
report is `bounded_nf4_fit_demonstrated_development_only`; the research experiment
is still **NO-GO** and historical pairing still unverified. Software CI alone
demonstrates no laptop fit, language quality or independent human annotation.

## Scientific next work, prepared without model operations

See [the practical Arabic-review instructions](ARABIC_REVIEW.md) and
[v4.7 decision/report](../GPU_FIT_AND_RESEARCH_V4_7.md). The existing twelve cases
have eleven provisional technical keys and one conditional exclusion. The review
copy uses the existing annotation schemas and source hashes; all actual human
decisions and original Arabic reasoning remain pending. No automatic human
approval or training-eligibility promotion is possible in this kit.
