# v4.7.2 — evidence-driven NVIDIA startup repair

30 November 2026. Engineering and offline source verification only.

The actual sanitized v4.7.1 laptop result is `startup_probe_failed_no_model_fit`.
It records three `subprocess.Popen` denials with PyTorch/platform Windows-version
callers, then one with a bitsandbytes caller. All use PermissionError; all model
operation counts are zero; original fit records are preserved; no active
experiment budget exists. This confirms the first compatibility path was reached,
and exposes a second import-time process boundary. It does not prove model fit.

Inspection of bitsandbytes tag 0.48.2, commit
`b48ecdb3c7fe7bc0c467a015177258b35dfbc3ce`, found an unconditional Gaudi shell
query in `backends/utils.py`. The exact pinned source reproduces the observed
exception category with synthetic dependencies under the existing denial policy.
The safe report lacks the private exact argv/stack, so attribution to this query
is source-backed inference rather than publication of a verified private callsite.

Decision: keep every subprocess/network denial and both previous one-shot claims.
Prepare a separate Windows/NVIDIA-only in-memory projection that changes only
`GAUDI_SW_VER = get_gaudi_sw_version()` to `GAUDI_SW_VER = None`. Reject any other
source hash, version/build, HIP/XPU target, import origin or AST difference.
Leave installed package files, metadata, all quantization constants and callable
functions unchanged. Do not pretend that an HPU package query succeeded.

The [small Windows workflow](gpu_fit_startup_v4_7_2/README.md) checks installed
source bytes before offering separate actual local consent for one 120-second
zero-model startup check. This is not a fit retry or a replacement model budget.
The old fit and startup reports/approvals/claims are read, hashed and reverified,
never updated. Real private identity/time are recorded only after local consent.
Cancellation imports no third-party library. Test and CI fixtures use no models.

Scientific status is unchanged: A002/H002 remains development-only with unverified
historical pairing; actual NF4 model fit is pending; 96 generation/240 scoring
operations remain unauthorized. Original ArMATH bytes, frozen experiments,
historical counters and human-QC records remain unchanged. Independent Arabic
labels and final-answer checking cannot be supplied by this software milestone.

Previous verified source: [d48e34f](https://github.com/the1ZAKK/arabic-english-llm-reasoning/commit/d48e34f5659b7daa600163abcd64d3155f0d0c28),
[Windows/Linux CI](https://github.com/the1ZAKK/arabic-english-llm-reasoning/actions/runs/46409155006)
passed 929 tests on each OS, including native Windows safeguards. New source must
pass both OS jobs before its launcher is delivered. No real import probe, fit,
model request, scoring, training, download or budget activation is run in Work.
