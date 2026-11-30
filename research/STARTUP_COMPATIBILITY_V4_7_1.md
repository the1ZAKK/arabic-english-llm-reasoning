# v4.7.1 — startup failure, evidence limits and narrow denial compatibility

30 November 2026. Software diagnosis/preparation only; no model operation in Work.

The actual owner-supplied sanitized v4.7 result binds the previously tested release
`f6640391d1f69c7abbac0d7020fa47f854eff48cb16456ca684e8fe40351ddac`
and reports a failed fit run with **0 reservations, 0 dispatches, ledger integrity
true, no fit demonstration and no active experiment budget**. A subsequent
read-only local extract reports worker authorization/log/start witnesses present,
no device report, `RuntimeError`, and the combined network/process denial signal.
No tokenizer, model load or synthetic forward was dispatched. The original
seven-slot claim remains sealed; zero expenditure is not a refund or replacement.
Actual identities/times and private records are not published or reconstructed.

The old sanitized message combined several audited events and retained no caller
in its failure result. That observability gap prevents certifying the precise
laptop callsite from the uploaded evidence alone.

Inspection of official pinned source identifies a deterministic compatible
explanation: PyTorch's Windows initializer requests `platform.machine()`;
CPython 3.11.9 can query `ver` through `_syscmd_ver()`. It catches `OSError` and
can use native Windows version metadata. The old `RuntimeError` process denial
is not caught. A cold-path regression reproduces this failure without importing
Torch, launching a shell, opening models or accessing a GPU.

The new **separate** policy denies process creation using `PermissionError`, an
`OSError` subclass. It grants no subprocess/network permission. The same pinned
CPython code now falls back to native metadata while every attempted process
launch remains denied. Existing write/link boundaries are applied unchanged;
this model-free diagnostic additionally denies model-file reads. A new private
audit recorder stores the event/caller before denial, without capturing process
environment dictionaries. Only safe event names and caller groups are shared.

The original approved v4.7 source, manifest, CMD, checkpoint policy and private
records are unchanged. The new capsule rechecks their frozen release identity.
It does not patch the existing run, change its approval or resume its worker.
The one-shot diagnostic has a distinct zero-model schema, source identity,
pending request and fixed claim. It requires a real new local confirmation for
one import/device-metadata probe, max 120 seconds. It calls only the frozen
`Engine.imports_and_device()` method and has no tokenization/model-dispatch path.
Network access and library-created subprocesses remain denied. It preserves and
rehashes the complete original fit report/claim and installed environment.

The metadata probe is prepared, not executed by Work or CI. Actual startup
compatibility, the precise blocked laptop caller, and subsequent GPU model fit
remain unverified until authentic local results arrive. The independent Arabic
review packet remains ready for actual assessors; no human judgments were added.
No generation, scoring, training, installation, budget activation, original-source
change or Global-MGSM access occurred.

**Decision:** deliver the separately tested [model-free diagnostic](gpu_fit_startup_v4_7_1/README.md)
after its Windows/Linux CI and native CMD guards pass. Review its actual result
before preparing any separately authorized corrected model-fit execution.
The controlled 96/240 experiment remains NO-GO. Preserve both the existing fit
claim and any new metadata-probe claim. No allowance renewal is authorized here.
