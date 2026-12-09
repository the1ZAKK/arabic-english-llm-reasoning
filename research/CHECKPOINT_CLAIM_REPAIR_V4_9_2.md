# v4.9.2 — strict claim-contract repair (10 December 2026)

The user reports a completed failed v4.9.1 execution: zero reservations and
dispatches, ledger integrity true, both installed-source checks true and no model
fit. The laptop's private worker log is not accessible from Work. A source audit
of release commit `0615e6ba5bbfb027fd1a1674548a2cfc439c7e89` confirms a deterministic
contract error: `checkpoint_fit_v4_9_1.claim()` writes
`arabicprm-new-followup-fit-claim-v4.9.1`, while its worker compares the entire
record against the `v4.9` schema. Rejection occurs at `new_worker_claim_mismatch`
before `worker_started.json`, library startup, reservations or model operations.
This explains the reported counts but is not a claim to have inspected a private
log that was not supplied.

The preceding handoff's 14 synthetic tests substituted its controller consent
path; the old fit tests exercised fake engines and ledger behavior. Neither
connected an actual controller-created claim to actual worker startup. Passing
those tests did not establish this cross-process contract. The new integration
regression closes that specific coverage gap.

## Narrow repair and preserved evidence

All old controller/worker sources, manifests, preparation and execution
handoffs remain byte-identical. The new v4.9.2 release adds a shared exact claim
contract, a separately versioned controller and a worker startup-validation
function used by the real worker before guard installation or engine
construction. It accepts one schema only, exact keys and exact plan, approval,
report and parent identities. Legacy schemas, extra/missing fields, changed
claims, mismatched sessions and nonempty ledgers are rejected. The controller retains its original environment checks; worker claim validation
adds no extra environment-probe subprocess. The A002/H002 loader, saved
reward-head restoration, NF4 settings, source projection, operation ledger,
process/network denials, token lengths, timeout and seven-operation protocol
remain unchanged.

The old `gpu-fit-followup-v4-9` namespace is an immutable prerequisite. Before
new preparation, the tool checks its exact failed plan and approval, claim,
zero-operation ledger/status, installed-source evidence, absence of later worker
or completion evidence, and exact worker-log marker. It then snapshots every
file in that namespace, including earlier failures, approvals, claims, ledgers,
staged source and detailed logs. Changes stop subsequent validation. The
`gpu-fit-initial` and startup histories remain protected by the existing checks.
No private files are copied into GitHub.

v4.9.2's fixed namespace is distinct because the old claim is closed. This is
not a refund, retry or automatic renewal: default launch only prepares a pending
plan; separate authorization for that exact NEW plan is required. Old approval
and old confirmation text are explicitly rejected. A failed v4.9.2 claim, even
with zero reservations, also stays closed.

## Identities and remaining action

| Identity | SHA256 |
| --- | --- |
| Closed v4.9.1 plan | `6147edb6e3c842f67a01463d0b23c061f1c5fa60ba370bba650583ef8e09c60a` |
| Closed v4.9.1 release | `c5e93b9872b13053b217c8dc20813081b4cf2538a3256184b69c510910fa2628` |
| New v4.9.2 release | `27ff7bfc1b1b61288d740dca2d0e1c210015921904de4250faed6fd876d33f88` |
| New preparation CMD | `6b302e80e1534ec87f3983c3b6011d663a3a61ffcaf4497ac163c871bad3a533` |

The new plan identity is **not yet known**; only the real laptop can bind its
closed-failure snapshot. Run the [preparation-only launcher](checkpoint_claim_v4_9_2/README.md)
and share its new sanitized status. Execution requires separate explicit
approval of that new plan/release, then final local confirmation, with the same
one-tokenizer/two-NF4-load/four-forward, seven-reservation/30-minute ceiling.
The previous authorization does not extend to this new release.

An optional read-only check below prints only whether the exact marker exists;
it exposes no paths or log contents and changes no file:

```powershell
& {
    $ErrorActionPreference = 'Stop'
    try {
    $apRoot = Join-Path $env:LOCALAPPDATA 'ArabicPRM\gpu-fit-followup-v4-9'
    $apClaim = Get-Content -LiteralPath (Join-Path $apRoot 'execution_claim.json') -Raw | ConvertFrom-Json
    if ($apClaim.report_id -notmatch '^[0-9a-f]{32}$') { throw 'Claim report identity invalid; stop.' }
    $apLog = Join-Path $apRoot ('reports\' + $apClaim.report_id + '\worker_private.log')
    if (-not (Test-Path -LiteralPath $apLog -PathType Leaf)) {
        Write-Output 'worker_log_unavailable'
    } elseif (Select-String -LiteralPath $apLog -Pattern '^ValueError: new_worker_claim_mismatch\s*$' -Quiet) {
        Write-Output 'new_worker_claim_mismatch: confirmed'
    } else {
        Write-Output 'new_worker_claim_mismatch: not observed'
    }
    } catch { Write-Output 'claim_or_log_unavailable_or_invalid' }
}
```

## Verification and research status

The repair has 21 synthetic regressions, including actual controller-to-worker
startup, reproduction of the old defect, every claim-field mutation, wrong
schema/session/approval/plan, corrupted history/ledger, zero-operation closed
claims, cancellation, exact-interpreter enforcement, prepared-plan reuse,
seven-operation completion and failed-reservation accounting. No ML package or
real model is loaded. Native Windows PowerShell 5.1 CI verifies syntax, source
and PowerShell payload hashes, both tamper guards and the early CI stop, and
reruns all eight scalar-path discovery cases. The full local offline suite passes **1,032 tests**, including these 21 repair
regressions. Windows/Linux CI and native launcher results gate delivery and are
linked from the verified handoff after the run. Software tests do not prove GPU fit.

Annotation and evaluation counts do not change: 90 complete AI primary drafts,
10 uncertain, four synthetic controls, 104 traces, 312 AI labels (284 correct /
8 incorrect / 20 uncertain), independent human annotation 0/100. Controlled
observations remain 0/96 generations, 0/240 scoring cells, zero authenticated
scoring runs; all selector accuracies and differences remain unavailable. No
historical score, synthetic fixture or failure report is treated as research
performance evidence.
