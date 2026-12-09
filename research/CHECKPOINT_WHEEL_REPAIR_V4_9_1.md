# v4.9.1 — approved Windows-wheel source repair

9 December 2026. Failed release: `feb01542c87101ff1c1840905503359e220a5e38`.
This is a compatibility/preparation repair. No package installation, model
operation, active approval or budget has been created during development.

## Established cause

The exact approved wheel is `bitsandbytes-0.48.2-py3-none-win_amd64.whl`,
58,992,447 bytes, SHA256
`a048c285eb6ff53a8d189880e9dfa421d2bfb54e8cab263311757cf5b742d865`.
It was obtained from the exact official URL in the unchanged
[approved v4.5 lock](runtime_setup_v4_5/wheel_lock.json), whose SHA256 remains
`572cfb6922df24b9eefd9f3be477ba0966238f1d70bedd68dca4e43142e7e994`.
No package code was imported or installed for this investigation.

| `bitsandbytes/backends/utils.py` representation | Bytes | CRLF / bare LF | SHA256 |
|---|---:|---|---|
| Approved Windows wheel member | 1,892 | 83 / 0 | `88f7a4fb362463367466a1f9fc1456217d879be395eca66a2ee2ade29db51656` |
| v4.7.2 Git fixture used by v4.9 | 1,809 | 0 / 83 | `242b8fed686cc3a2d52b0b2e86b321d5540ee3932ae02dbb739c5c23dca5edf3` |

The wheel's internal RECORD independently lists
`sha256=iPek-zYkYzZ0ZqH5_BRWIX2Hm-OV7KZqLuKt4p21FlY`, size `1892`, and matches
its actual member. Removing CR only for forensic comparison makes the member
identical to the frozen Git source from revision
`b48ecdb3c7fe7bc0c467a015177258b35dfbc3ce`. Parsed ASTs are identical. For this
member the entire packaging difference is line endings: no additional or missing
statements, encoding BOM, or semantic patch was found. This comparison does not
claim that every file in the wheel is identical to that Git revision.

The previous implementation incorrectly bound installed Windows bytes to the
Git LF identity. Its fixtures used those same Git bytes on both platforms, so
passing CI did not detect the mismatch with the actual approved wheel. The hash
guard correctly refused the different input; the guard itself is retained.
[Measured evidence](checkpoint_wheel_v4_9_1/wheel_source_evidence.json) and the
[unaltered wheel member](checkpoint_wheel_v4_9_1/evidence/bnb_0482_windows_wheel_utils.py)
are checked in with the wheel's actual MIT license.

## Actual laptop evidence and installation integrity

Both uploaded reports remain untouched and private. Their exact SHA256 values:

- `preparation_failure_private.json`: `a4cc8b1b19edce63cecbe1861f409f1efaaab6a297ff516bb170ea8ba852c3c5`.
- `share_status(9).json`: `e45880188d3f44a212a41d1587b93cb794c064fc3c13bdf2d9dcff77b2d2f81b`.

They record `gaudi_projection_source_mismatch`, zero reservations/dispatches,
null plan/release identities and no reopened claim. This is a failed
**preparation**, not a consumed model operation or a completed fit.

In the exact failed controller, `verify_environment` completes a byte-for-byte
comparison of the entire installed environment to its original installation
manifest **before** `project()` is reached. Given the pinned code and reported
exception, this is code-path evidence that the manifest check passed at that
preceding point. The reports do not contain the installed member's hash itself,
and Work cannot read the laptop now. Do not present this inference as a fresh
independent filesystem observation.

The repaired preparation explicitly rechecks the original manifest's anchored
hash, the source entry's SHA256 and size, and the exact wheel-member hash. Its
new sanitized report exposes `installed_source_sha256`,
`installed_source_matches_installation_manifest`, and
`installed_source_matches_approved_wheel`. A mismatch stops; no hash is learned
from arbitrary installed content and then trusted.

## Narrow, separately versioned fix

`startup_wheel_projection_v4_9_1.py` accepts only the exact **CRLF wheel bytes**
above. It does not normalize line endings or allow both representations. It
requires exactly one AST assignment and changes only:

```python
GAUDI_SW_VER = get_gaudi_sw_version()
# becomes, in memory only:
GAUDI_SW_VER = None
```

Every unrelated byte, statement and original CRLF is preserved in the projected
source. The explicit Gaudi-query function is unchanged and remains subject to
process denial if called. The exact Windows CPython 3.11.9 / Torch 2.8.0+cu126 /
bitsandbytes 0.48.2 NVIDIA-only profile, no-HIP/no-XPU checks, import-origin check,
reload rejection, network/process denials and write sandbox are unchanged.
No installed source, dependency, model, PEFT config or checkpoint is rewritten.
The strict B001/A002/H002 loader is reused unchanged; its historical training
pairing is still unverified and its selection remains development-only.

All v4.7/v4.9 releases remain immutable. The new controller uses the **same**
`gpu-fit-followup-v4-9` claim namespace. Any existing v4.9 claim stops the repair;
there is no new path giving seven replacement reservations. Every pre-existing
v4.9 preparation report is snapshotted and compared without modification. A new
report directory is used for this preparation. Old failed claims and all spent
operations stay closed. No inferred old approval can authorize the new source.

## One laptop action

After Windows/Linux CI passes, download and double-click
`prepare_arabicprm_checkpoint_fit_windows_v4_9_1.cmd` normally, without elevation.
It verifies its embedded code, reads the existing installation/model evidence,
checks the source/manifest identities and driver memory metadata, and writes a
new private preparation report. **The double-click entry is preparation-only**:
no consent prompt, library/CUDA imports, model loads, forwards, installation,
downloads, activation or automatic fit. The pending request remains unapproved.

Expected successful status: `preparation_complete_zero_new_model_operations`,
with both source-match fields true, a source hash beginning `88f7a4fb`, and zero
reservations/dispatches. The full plan/release identities will then be present.
Upload only its new `share_status.json`; keep private paths, reports, approvals
and original failures local. If it stops, share that sanitized stop; do not delete
files, reinstall, normalize package text or retry model operations automatically.

Release SHA256: `c5e93b9872b13053b217c8dc20813081b4cf2538a3256184b69c510910fa2628`.
Launcher SHA256: `636190fd3958dca895ba850e0af751a08e34e0ec3b88e7f34af983f802c3126f`.

A later bounded fit still needs explicit consent to the exact repaired local
plan: seven reservations (one tokenizer, two NF4 loads and four 32/1024-token
synthetic forwards, batch one, 30-minute limit). There is no fit or study
allowance activated by this repair. Actual fit evidence and a separately bound
and authorized 96-generation/240-scoring experiment are still needed before new
PRM measurements; frozen candidate pools and K=1,2,4,8 prefixes are unchanged.

## Optional single read-only diagnostic command

The corrected launcher already records this information. If a direct source
check is needed instead, the following is one PowerShell command/block; it reads
the retained original fit plan and installation manifest, prints hashes/booleans
only, and neither imports a library nor writes a file:

```powershell
& {
    $ErrorActionPreference = 'Stop'
    $root = Join-Path $env:LOCALAPPDATA 'ArabicPRM\gpu-fit-initial'
    $claim = Get-Content -LiteralPath (Join-Path $root 'execution_claim.json') -Raw | ConvertFrom-Json
    if ($claim.report_id -cnotmatch '^[0-9a-f]{32}$') { throw 'Invalid report identity; stop.' }
    $report = Join-Path (Join-Path $root 'reports') $claim.report_id
    $runtime = (Get-Content -LiteralPath (Join-Path $report 'plan_private.json') -Raw | ConvertFrom-Json).runtime_private
    $mh = (Get-FileHash -LiteralPath $runtime.installed_manifest_path_private -Algorithm SHA256).Hash.ToLowerInvariant()
    if ($mh -cne $runtime.installed_manifest_sha256) { throw 'Manifest changed; stop.' }
    $manifest = Get-Content -LiteralPath $runtime.installed_manifest_path_private -Raw | ConvertFrom-Json
    $row = $manifest.'Lib/site-packages/bitsandbytes/backends/utils.py'
    $file = Join-Path $runtime.destination_private 'Lib\site-packages\bitsandbytes\backends\utils.py'
    $actual = (Get-FileHash -LiteralPath $file -Algorithm SHA256).Hash.ToLowerInvariant()
    [pscustomobject]@{
        SourceSHA256 = $actual
        RecordedSHA256 = $row.sha256
        MatchesInstallationManifest = ($actual -ceq $row.sha256 -and (Get-Item -LiteralPath $file).Length -eq $row.bytes)
        MatchesApprovedWheel = ($actual -ceq '88f7a4fb362463367466a1f9fc1456217d879be395eca66a2ee2ade29db51656')
    } | Format-List
}
```

## Verification and unchanged research results

28 new offline regressions exercise the real wheel source/RECORD identity,
original mismatch, CRLF preservation, exact AST change, tamper rejection,
installed-manifest checks, fake-module import, original guards and loader,
immutable claims/history, preparation-only default, cancellation, interruption,
exhaustion, receipt corruption and no CI model operations. The existing full
suite plus these tests contains **1,011 tests**. CI also fetches the actual pinned
58.99 MB wheel on Windows and Linux, verifies its hash/RECORD/member against the
checked-in fixture, and exercises native CMD hash/tamper/pre-import guards.
Reproduce the artifact audit without installation:

```text
python -B scripts/audit_bnb_wheel_source_v4_9_1.py --wheel PATH_TO_APPROVED_WHEEL
```

No inference, scoring, training, active budget, independent annotation or new
performance result has been produced. Annotation counts remain 90 AI-complete /
10 unresolved primary drafts, 104 traces including four synthetic controls,
312 AI labels (284 correct / 8 incorrect / 20 uncertain), and independent human
annotations 0/100. Controlled generations 0/96; scored cells 0/240; new
authenticated scoring runs zero. ArMATH originals, historical counters,
checkpoints, human-QC records and `main` remain unchanged.
