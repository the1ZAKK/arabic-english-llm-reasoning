# Execute the already approved v4.9.1 prepared plan

This handoff preserves both approved identities:

- Plan: `6147edb6e3c842f67a01463d0b23c061f1c5fa60ba370bba650583ef8e09c60a`.
- Model-running release: `c5e93b9872b13053b217c8dc20813081b4cf2538a3256184b69c510910fa2628`.

The existing release and its preparation CMD are unchanged. The new launch-only
helper calls the existing controller's `consent()` API. It never calls `main()`
or `make_plan()`: `--offer-new-fit` would regenerate a different plan because
preparation history has changed. Do not use that CLI for this authorization.

The helper validates the existing private plan using the controller's canonical
fingerprint method, the exact reviewed zero-operation status report, unchanged
pending request, approved interpreter/bootstrap bytes, installed environment,
checkpoints, protected history, source/manifest evidence, and absence of any
follow-up claim. It copies the original plan bytes into a fresh execution-report
directory. The preparation report and pending request stay unchanged. Actual
approval identity/time are written by the unchanged controller after final local
confirmation. The same fixed claim namespace and seven-operation ledger are
used; no new allowance namespace or retry path is introduced.

No model operation is run from Work or CI. Previous 1,011-test Windows/Linux
qualification of the unchanged c5e93 release remains applicable. Additional
handoff tests use synthetic fixtures only and native Windows PowerShell 5.1
parsing/CI guards. They perform no model/dependency downloads or installations.

## Python discovery correction

The handoff correction treats Get-Command application results as a collection,
filters WindowsApps aliases before invocation, and calls each existing launcher
path separately and at most once. Optional failed or missing launcher queries
cannot prevent direct/fallback interpreter selection. Every interpreter version
probe receives one scalar executable path; the final model-running interpreter
is still obtained and hash-validated from the exact approved private plan.

Eight native Windows PowerShell 5.1 regression cases invoke harmless compiled
fixture programs only: zero/null/single/multiple launcher results, aliases,
spaces, native query failure, missing launchers, duplicate/vector Source values,
and failed interpreter probes. Production functions are extracted from this
actual block and exercised, rather than testing only its early CI guard.

Files created by the failed handoff are retained. This corrected block creates
a new private handoff directory and reuses the same fixed one-shot claim. It
neither regenerates the prepared plan nor changes its approved scope/source.

## Local instructions

1. Open **Windows PowerShell normally**, without Administrator privileges.
2. Copy the **entire single block below** using its Copy button, paste it into
   PowerShell, and press Enter. No new download, Git update or installation is
   needed. It uses the preparation CMD you already downloaded. If that file is
   not found in Downloads/Desktop, select that existing CMD in the file picker.
3. Wait for the read-only byte checks. At the controller's final local prompt,
   verify the full plan/release and limits, then type exactly:

   `AUTHORIZE NEW FIT 6147edb6e3c8`

4. Leave the window open. The worker is limited to one tokenizer load, two fresh
   NF4 loads (base then A002/H002), and four synthetic forwards (32/1024 tokens
   per condition, batch one), at most seven reservations and 30 minutes. No
   generation, benchmark scoring, training, downloads or automatic retries.
5. The controller opens a **new execution-report folder**. Upload only its
   `share_status.json`. Keep the private plan, approval, logs, receipt and helper
   files local. The block prints its exit code: 0 success, 2 cancellation,
   1 stopped/failed. If any check stops, preserve every file and claim; do not
   delete, reset or retry automatically.

The local confirmation is the existing execution guard for the already approved
scope, not a request to extend it. Success is
`new_bounded_nf4_fit_demonstrated_development_only` with seven reservations and
seven dispatches. It establishes only a bounded synthetic fit. Historical
A002/H002 training pairing remains unverified; there is no authorization for the
96-generation/240-scoring study.

The encoded section transports the plain Python helper in this directory; its
SHA256 is checked before use. It contains no network client. Actual model-running
code comes only from the separately hash-verified **existing** c5e93 capsule.

## Single copy-and-paste block

```powershell
& {
    $ErrorActionPreference = 'Stop'
    if ($env:CI -or $env:GITHUB_ACTIONS) { throw 'PREPARED PLAN EXECUTION BLOCKED IN CI; zero model operations.' }
    $AP_Identity = [Security.Principal.WindowsIdentity]::GetCurrent()
    try {
        $AP_Principal = New-Object Security.Principal.WindowsPrincipal($AP_Identity)
        if ($AP_Principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
            throw 'Close this elevated window and open PowerShell normally. Nothing was executed.'
        }
    } finally { $AP_Identity.Dispose() }

    function Get-APHash([byte[]] $AP_Bytes) {
        $AP_Hash = [Security.Cryptography.SHA256]::Create()
        try { return [BitConverter]::ToString($AP_Hash.ComputeHash($AP_Bytes)).Replace('-','').ToLowerInvariant() }
        finally { $AP_Hash.Dispose() }
    }
    function Test-APExecutablePath([object] $AP_Path) {
        if ($AP_Path -isnot [string] -or [string]::IsNullOrWhiteSpace($AP_Path) -or
            $AP_Path -match '[\\/]WindowsApps[\\/]') { return $false }
        try { return (Test-Path -LiteralPath $AP_Path -PathType Leaf -ErrorAction Stop) }
        catch { return $false }
    }
    function Get-APInterpreterPaths {
        param(
            [scriptblock] $AP_CommandResolver = {
                param([string] $AP_Name)
                Get-Command -Name $AP_Name -All -CommandType Application -ErrorAction SilentlyContinue
            },
            [string[]] $AP_FallbackPaths = @((Join-Path $env:LOCALAPPDATA 'Programs\Python\Python311\python.exe'))
        )
        $AP_Candidates = New-Object 'System.Collections.Generic.List[string]'
        try { $AP_Applications = @(& $AP_CommandResolver 'python.exe') } catch { $AP_Applications = @() }
        foreach ($AP_Application in $AP_Applications) {
            if ($null -ne $AP_Application -and (Test-APExecutablePath $AP_Application.Source) -and
                $AP_Candidates -notcontains $AP_Application.Source) { [void]$AP_Candidates.Add($AP_Application.Source) }
        }
        foreach ($AP_Path in $AP_FallbackPaths) {
            if ((Test-APExecutablePath $AP_Path) -and $AP_Candidates -notcontains $AP_Path) { [void]$AP_Candidates.Add($AP_Path) }
        }
        try { $AP_Launchers = @(& $AP_CommandResolver 'py.exe') } catch { $AP_Launchers = @() }
        $AP_SeenLaunchers = New-Object 'System.Collections.Generic.List[string]'
        foreach ($AP_Launcher in $AP_Launchers) {
            if ($null -eq $AP_Launcher) { continue }
            $AP_LauncherPath = $AP_Launcher.Source
            if (-not (Test-APExecutablePath $AP_LauncherPath) -or $AP_SeenLaunchers -contains $AP_LauncherPath) { continue }
            [void]$AP_SeenLaunchers.Add($AP_LauncherPath)
            try {
                # Optional metadata only. Local error handling never changes the outer Stop policy.
                $AP_Query = & {
                    param([string] $AP_Executable)
                    $ErrorActionPreference = 'Continue'
                    $AP_Lines = @(& $AP_Executable -0p 2>&1)
                    [pscustomobject]@{ ExitCode = $LASTEXITCODE; Lines = $AP_Lines }
                } $AP_LauncherPath
                if ($AP_Query.ExitCode -ne 0) { continue }
                foreach ($AP_Line in $AP_Query.Lines) {
                    if ([string]$AP_Line -match '(?i)([A-Z]:[\\/].+?[\\/]python\.exe)\s*$') {
                        $AP_Path = $Matches[1]
                        if ((Test-APExecutablePath $AP_Path) -and $AP_Candidates -notcontains $AP_Path) { [void]$AP_Candidates.Add($AP_Path) }
                    }
                }
            } catch { continue }
        }
        return $AP_Candidates.ToArray()
    }
    function Find-APBootstrapPython([string[]] $AP_Paths) {
        foreach ($AP_Path in $AP_Paths) {
            if (-not (Test-APExecutablePath $AP_Path)) { continue }
            try {
                $AP_Query = & {
                    param([string] $AP_Executable)
                    $ErrorActionPreference = 'Continue'
                    $AP_Output = @(& $AP_Executable -I -S -B -c 'import sys; sys.exit(0 if sys.version_info >= (3,11) else 1)' 2>&1)
                    [pscustomobject]@{ ExitCode = $LASTEXITCODE }
                } $AP_Path
                if ($AP_Query.ExitCode -eq 0) { return $AP_Path }
            } catch { continue }
        }
        return $null
    }
    $AP_CmdHash = '636190fd3958dca895ba850e0af751a08e34e0ec3b88e7f34af983f802c3126f'
    $AP_Cmd = $null
    foreach ($AP_Folder in @((Join-Path $env:USERPROFILE 'Downloads'), (Join-Path $env:USERPROFILE 'Desktop'))) {
        if (Test-Path -LiteralPath $AP_Folder) {
            foreach ($AP_File in @(Get-ChildItem -LiteralPath $AP_Folder -Filter 'prepare_arabicprm_checkpoint_fit_windows_v4_9_1*.cmd' -File | Sort-Object FullName)) {
                if ((Get-FileHash -LiteralPath $AP_File.FullName -Algorithm SHA256).Hash.ToLowerInvariant() -ceq $AP_CmdHash) {
                    $AP_Cmd = $AP_File.FullName; break
                }
            }
        }
        if ($AP_Cmd) { break }
    }
    if (-not $AP_Cmd) {
        Add-Type -AssemblyName System.Windows.Forms
        $AP_Dialog = New-Object System.Windows.Forms.OpenFileDialog
        $AP_Dialog.Title = 'Select the EXISTING v4.9.1 preparation CMD. No download is needed.'
        $AP_Dialog.Filter = 'Windows CMD files (*.cmd)|*.cmd'
        try {
            if ($AP_Dialog.ShowDialog() -ne [System.Windows.Forms.DialogResult]::OK) { throw 'Cancelled; zero model operations.' }
            $AP_Cmd = $AP_Dialog.FileName
        } finally { $AP_Dialog.Dispose() }
    }
    if ((Get-FileHash -LiteralPath $AP_Cmd -Algorithm SHA256).Hash.ToLowerInvariant() -cne $AP_CmdHash) {
        throw 'The existing preparation CMD differs from the tested file. Stop; nothing executed.'
    }
    $AP_Encoded = @([IO.File]::ReadAllLines($AP_Cmd) | ForEach-Object {
        if ($_ -match '^rem ARABICPRM-WHEEL-PREP-PAYLOAD ([A-Za-z0-9+/=]+)$') { $Matches[1] }
    }) -join ''
    $AP_Capsule = [Convert]::FromBase64String($AP_Encoded)
    if ((Get-APHash $AP_Capsule) -cne '3779eb9651eb38bc83292bba740cafae91878a3eb55e71511287b6b705e372f3') {
        throw 'Approved source capsule differs. Stop; nothing executed.'
    }
    $AP_HelperEncoded = @'
IiIiSW52b2tlIHRoZSB1bmNoYW5nZWQgdjQuOS4xIGNvbnRyb2xsZXIgd2l0aCB0aGUgb3duZXIncyBleGFjdCBwcmVwYXJlZCBwbGFuLgoKTm8gcGxhbiBy
ZWdlbmVyYXRpb24gb3IgZG93bmxvYWQuIERlZmF1bHQgQ0xJIHJlcXVpcmVzIGFuIGV4cGxpY2l0IG1vZGU7IG1vZGVsCmV4ZWN1dGlvbiByZW1haW5zIGJl
aGluZCB0aGUgY29udHJvbGxlcidzIGZpbmFsIGxvY2FsIHR5cGVkIGNvbmZpcm1hdGlvbi4KIiIiCmltcG9ydCBhcmdwYXJzZQppbXBvcnQgaGFzaGxpYgpp
bXBvcnQganNvbgppbXBvcnQgb3MKZnJvbSBwYXRobGliIGltcG9ydCBQYXRoCmltcG9ydCBzdHJ1Y3QKaW1wb3J0IHN5cwppbXBvcnQgdXVpZAoKUExBTl9T
SEE9JzYxNDdlZGI2ZTNjODQyZjY3YTAxNDYzZDBiMjNjMDYxZjFjNWZhNjBiYTM3MGJiYTY1MDU4M2VmOGUwOWM2MGEnClJFTEVBU0VfU0hBPSdjNWU5M2I5
ODcyYjEzMDUzYjIxN2M4ZGMyMDgxMzA4MWI0Y2YyNTM4YTMyNTYxODRiNjljNTEwOTEwZmEyNjI4JwpDQVBTVUxFX1NIQT0nMzc3OWViOTY1MWViMzhiYzgz
MjkyYmJhNzQwY2FmYWU5MTg3OGEzZWI1NWU3MTUxMTI4N2I2YjcwNWUzNzJmMycKUkVBRFlfUkVQT1JUX1NIQT0nM2NmYzdhMzY1ZWFlZGQ4OTY1YTZlN2Y5
Yjg3ODQxNDdmYzlhMjVkODg5MDkwM2RmNTU2NjEzNjM1Y2Q4MzQ1MycKCgpkZWYgY2hlY2sodmFsdWUsbWVzc2FnZSk6CiAgICBpZiBub3QgdmFsdWU6cmFp
c2UgVmFsdWVFcnJvcihtZXNzYWdlKQoKCmRlZiBndWFyZCgpOgogICAgY2hlY2sobm90IG9zLmVudmlyb24uZ2V0KCdDSScpIGFuZCBub3Qgb3MuZW52aXJv
bi5nZXQoJ0dJVEhVQl9BQ1RJT05TJyksCiAgICAgICAgICAnUFJFUEFSRUQgUExBTiBFWEVDVVRJT04gQkxPQ0tFRCBJTiBDSTsgemVybyBtb2RlbCBvcGVy
YXRpb25zJykKICAgIGNoZWNrKHN5cy5wbGF0Zm9ybT09J3dpbjMyJywnV2luZG93cyBsYXB0b3Agb25seScpCiAgICBpbXBvcnQgY3R5cGVzCiAgICBjaGVj
ayhub3QgY3R5cGVzLndpbmRsbC5zaGVsbDMyLklzVXNlckFuQWRtaW4oKSwnVXNlIG5vbi1BZG1pbmlzdHJhdG9yIFBvd2VyU2hlbGwnKQoKCmRlZiBsb2Fk
X2NvbnRyb2xsZXIoY2Fwc3VsZSk6CiAgICBjYXBzdWxlPVBhdGgoY2Fwc3VsZSkuYWJzb2x1dGUoKQogICAgY2hlY2sobm90IHN0cihjYXBzdWxlKS5zdGFy
dHN3aXRoKCgnXFxcXCcsJy8vJykpLCdMb2NhbCBjYXBzdWxlIHJlcXVpcmVkJykKICAgIGNoZWNrKGFsbChub3QgcC5pc19zeW1saW5rKCkgYW5kIG5vdCBn
ZXRhdHRyKHAubHN0YXQoKSwnc3RfZmlsZV9hdHRyaWJ1dGVzJywwKSYweDQwMAogICAgICAgIGZvciBwIGluIFtjYXBzdWxlLCpjYXBzdWxlLnBhcmVudHNd
KSwnQ2Fwc3VsZSByZXBhcnNlL3N5bWxpbmsgcmVqZWN0ZWQnKQogICAgY2hlY2soaGFzaGxpYi5zaGEyNTYoY2Fwc3VsZS5yZWFkX2J5dGVzKCkpLmhleGRp
Z2VzdCgpPT1DQVBTVUxFX1NIQSwnRXhpc3RpbmcgY2Fwc3VsZSBieXRlcyBkaWZmZXI7IHN0b3AnKQogICAgY2hlY2soJ2NoZWNrcG9pbnRfZml0X3Y0Xzlf
MScgbm90IGluIHN5cy5tb2R1bGVzLCdDb250cm9sbGVyIGFscmVhZHkgaW1wb3J0ZWQ7IHN0b3AnKQogICAgc3lzLnBhdGguaW5zZXJ0KDAsc3RyKGNhcHN1
bGUpKQogICAgaW1wb3J0IGNoZWNrcG9pbnRfZml0X3Y0XzlfMSBhcyBmaXQKICAgIGNoZWNrKGZpdC5fX2xvYWRlcl9fLmFyY2hpdmU9PXN0cihjYXBzdWxl
KSwnQ29udHJvbGxlciBtdXN0IGNvbWUgZnJvbSB0aGUgdmVyaWZpZWQgY2Fwc3VsZScpCiAgICByZWxlYXNlLGRhdGE9Zml0LmNhcHN1bGUoKQogICAgY2hl
Y2soZml0LmRpZ2VzdChyZWxlYXNlKT09UkVMRUFTRV9TSEEsJ0FwcHJvdmVkIHJlbGVhc2UgY2hhbmdlZDsgc3RvcCcpCiAgICByZXR1cm4gZml0LHJlbGVh
c2UsZGF0YQoKCmRlZiBpbnNwZWN0X3ByZXBhcmVkKGZpdCxyZWxlYXNlKToKICAgIHJvb3Q9Zml0LnNldHVwLm91dHNpZGVfZ2l0KFBhdGgob3MuZW52aXJv
blsnTE9DQUxBUFBEQVRBJ10pLydBcmFiaWNQUk0nL2ZpdC5OQU1FU1BBQ0UpCiAgICBjaGVjayhub3QgKHJvb3QvJ2V4ZWN1dGlvbl9jbGFpbS5qc29uJyku
ZXhpc3RzKCksJ0V4aXN0aW5nIGZvbGxvdy11cCBjbGFpbSBwcmVzZXJ2ZWQ7IG5vIHJldHJ5IG9yIG5ldyBhbGxvd2FuY2UnKQogICAgbWF0Y2hlcz1bXQog
ICAgZm9yIHAgaW4gc29ydGVkKChyb290LydyZXBvcnRzJykuZ2xvYignKi9wbGFuX3ByaXZhdGUuanNvbicpKToKICAgICAgICBwPWZpdC5zZXR1cC5ub19s
aW5rcyhwKQogICAgICAgIHZhbHVlPWZpdC5sb2FkKHApCiAgICAgICAgaWYgZml0LmRpZ2VzdCh2YWx1ZSk9PVBMQU5fU0hBOm1hdGNoZXMuYXBwZW5kKChw
LnBhcmVudCx2YWx1ZSkpCiAgICBjaGVjayhsZW4obWF0Y2hlcyk9PTEsJ0V4YWN0bHkgb25lIGV4aXN0aW5nIGFwcHJvdmVkIHByZXBhcmVkIHBsYW4gcmVx
dWlyZWQ7IG5vIHJlZ2VuZXJhdGlvbicpCiAgICBzb3VyY2UscGxhbj1tYXRjaGVzWzBdO2ZpdC52YWxpZGF0ZV9wbGFuKHBsYW4scmVsZWFzZSkKICAgIGNo
ZWNrKGZpdC5zZXR1cC5zaGEoc291cmNlLydzaGFyZV9zdGF0dXMuanNvbicpPT1SRUFEWV9SRVBPUlRfU0hBLCdSZXZpZXdlZCBwcmVwYXJhdGlvbiByZXBv
cnQgY2hhbmdlZDsgc3RvcCcpCiAgICBzaGFyZT1maXQubG9hZChzb3VyY2UvJ3NoYXJlX3N0YXR1cy5qc29uJykKICAgIGNoZWNrKHNoYXJlWydwbGFuX3No
YTI1NiddPT1QTEFOX1NIQSBhbmQgc2hhcmVbJ3JlbGVhc2Vfc2hhMjU2J109PVJFTEVBU0VfU0hBIGFuZAogICAgICAgIHNoYXJlWydzdGF0dXMnXT09J3By
ZXBhcmF0aW9uX2NvbXBsZXRlX3plcm9fbmV3X21vZGVsX29wZXJhdGlvbnMnIGFuZAogICAgICAgIGFsbChzaGFyZVtrXSBpcyBUcnVlIGZvciBrIGluICgn
aW5zdGFsbGVkX3NvdXJjZV9tYXRjaGVzX2FwcHJvdmVkX3doZWVsJywKICAgICAgICAgICAgJ2luc3RhbGxlZF9zb3VyY2VfbWF0Y2hlc19pbnN0YWxsYXRp
b25fbWFuaWZlc3QnLCdsZWRnZXJfaW50ZWdyaXR5JywncHJlcGFyYXRpb25faXNfbW9kZWxfZnJlZScpKSBhbmQKICAgICAgICBhbGwoc2hhcmVba10gaXMg
RmFsc2UgZm9yIGsgaW4gKCdhY3RpdmVfZXhwZXJpbWVudF9idWRnZXQnLCdleHBlcmltZW50X2F1dGhvcml6ZWQnLAogICAgICAgICAgICAnaW5zdGFsbGVk
X3BhY2thZ2VzX21vZGlmaWVkJywnb2xkX2NsYWltX3Jlb3BlbmVkJywnbW9kZWxfZml0X2RlbW9uc3RyYXRlZCcpKSBhbmQKICAgICAgICBhbGwodHlwZShz
aGFyZVtrXSkgaXMgaW50IGFuZCBzaGFyZVtrXT09MCBmb3IgayBpbiAoJ3Jlc2VydmF0aW9uc19jb25zdW1lZCcsJ29wZXJhdGlvbnNfZGlzcGF0Y2hlZCcs
CiAgICAgICAgICAgICdnZW5lcmF0aW9uX3JlcXVlc3RzJywnYmVuY2htYXJrX3Njb3JpbmdfY2VsbHMnKSksJ1Jldmlld2VkIHByZXBhcmF0aW9uIHN0YXRl
IG9yIHNjb3BlIGRpZmZlcnMnKQogICAgZXhwZWN0ZWQ9eydwbGFuX3NoYTI1Nic6UExBTl9TSEEsJ2FwcHJvdmVkJzpGYWxzZSwnYXBwcm92ZWRfYnknOk5v
bmUsJ2FwcHJvdmVkX2F0X3V0Yyc6Tm9uZSwKICAgICAgICAnbmV3X21vZGVsX3Jlc2VydmF0aW9uc19hdXRob3JpemVkJzowLCdwcm9wb3NlZF9saW1pdHMn
OmRpY3QoZml0LkxJTUlUUyksJ2NvbnRyb2xsZWRfZXhwZXJpbWVudF9hdXRob3JpemVkJzpGYWxzZX0KICAgIGNoZWNrKGZpdC5sb2FkKHNvdXJjZS8ncmVx
dWVzdF9QRU5ESU5HLmpzb24nKT09ZXhwZWN0ZWQsJ1BlbmRpbmcgcmVxdWVzdCBjaGFuZ2VkOyBkbyBub3QgYWN0aXZhdGUgaXQnKQogICAgcnVudGltZT1w
bGFuWydydW50aW1lX3ByaXZhdGUnXQogICAgZXhlY3V0YWJsZT1maXQuc2V0dXAubm9fbGlua3MocnVudGltZVsncHl0aG9uX3ByaXZhdGUnXSk7ZGVzdGlu
YXRpb249Zml0LnNldHVwLm5vX2xpbmtzKHJ1bnRpbWVbJ2Rlc3RpbmF0aW9uX3ByaXZhdGUnXSkKICAgIGNoZWNrKGV4ZWN1dGFibGU9PWRlc3RpbmF0aW9u
LydTY3JpcHRzL3B5dGhvbi5leGUnLCdBcHByb3ZlZCBpbnRlcnByZXRlciBsb2NhdGlvbiBkaWZmZXJzJykKICAgIG1hbmlmZXN0PWZpdC5zZXR1cC5ub19s
aW5rcyhydW50aW1lWydpbnN0YWxsZWRfbWFuaWZlc3RfcGF0aF9wcml2YXRlJ10pCiAgICBjaGVjayhmaXQuc2V0dXAuc2hhKG1hbmlmZXN0KT09cnVudGlt
ZVsnaW5zdGFsbGVkX21hbmlmZXN0X3NoYTI1NiddLCdPcmlnaW5hbCBpbnN0YWxsYXRpb24gbWFuaWZlc3QgY2hhbmdlZCcpCiAgICBjaGVjayhmaXQubG9h
ZChtYW5pZmVzdClbJ1NjcmlwdHMvcHl0aG9uLmV4ZSddPT17J3NoYTI1Nic6Zml0LnNldHVwLnNoYShleGVjdXRhYmxlKSwnYnl0ZXMnOmV4ZWN1dGFibGUu
c3RhdCgpLnN0X3NpemV9LAogICAgICAgICAgJ0FwcHJvdmVkIGludGVycHJldGVyIGJ5dGVzIGNoYW5nZWQnKQogICAgZm9yIG5hbWUsZXhwZWN0ZWRfc2hh
IGluIHJ1bnRpbWVbJ2Jhc2VfaWRlbnRpdHlfcHJpdmF0ZSddWydib290c3RyYXBfZmlsZXNfc2hhMjU2J10uaXRlbXMoKToKICAgICAgICBjaGVjayhmaXQu
c2V0dXAuc2hhKGZpdC5zZXR1cC5ub19saW5rcyhuYW1lKSk9PWV4cGVjdGVkX3NoYSwnQXBwcm92ZWQgYmFzZSBQeXRob24vYm9vdHN0cmFwIGJ5dGVzIGNo
YW5nZWQnKQogICAgcmV0dXJuIHJvb3Qsc291cmNlLHBsYW4sZml0LnNldHVwLmVudmlyb25tZW50X2ZpbGVzKHNvdXJjZSkKCgpkZWYgdmVyaWZ5KGZpdCxz
b3VyY2UscGxhbixzbmFwc2hvdCk6CiAgICBjaGVjayhmaXQuZGlnZXN0KHBsYW4pPT1QTEFOX1NIQSBhbmQgcGxhblsncmVsZWFzZV9zaGEyNTYnXT09UkVM
RUFTRV9TSEEsJ0FwcHJvdmVkIHBsYW4gaWRlbnRpdHkgY2hhbmdlZCcpCiAgICBjaGVjayhmaXQuc2V0dXAuZW52aXJvbm1lbnRfZmlsZXMoc291cmNlKT09
c25hcHNob3QsJ1ByZXBhcmVkIHJlcG9ydCBmaWxlcyBjaGFuZ2VkOyBzdG9wJykKICAgIGZpdC52ZXJpZnlfb3JpZ2luYWwocGxhblsnY29udGV4dF9wcml2
YXRlJ10pCiAgICBmaXQuZnJvemVuLnZlcmlmeV9lbnZpcm9ubWVudChwbGFuWydydW50aW1lX3ByaXZhdGUnXSkKICAgIGZpdC5mcm96ZW4udmVyaWZ5X21v
ZGVscyhwbGFuWydtb2RlbHNfcHJpdmF0ZSddKQogICAgY2hlY2soZml0LmJhY2tlbmQucHJvamVjdGlvbi5pbnNwZWN0X2luc3RhbGxlZChwbGFuWydydW50
aW1lX3ByaXZhdGUnXSk9PQogICAgICAgIGZpdC5sb2FkKHNvdXJjZS8ncHJvamVjdGlvbl9wcmVwYXJhdGlvbl9wcml2YXRlLmpzb24nKSwnSW5zdGFsbGVk
LXNvdXJjZSBldmlkZW5jZSBjaGFuZ2VkJykKCgpkZWYgZXhlY3V0ZShmaXQscmVsZWFzZSxkYXRhLCosY29uZmlybT1pbnB1dCxjb25zZW50PU5vbmUpOgog
ICAgcm9vdCxzb3VyY2UscGxhbixzbmFwc2hvdD1pbnNwZWN0X3ByZXBhcmVkKGZpdCxyZWxlYXNlKQogICAgY2hlY2soUGF0aChzeXMuZXhlY3V0YWJsZSku
YWJzb2x1dGUoKT09UGF0aChwbGFuWydydW50aW1lX3ByaXZhdGUnXVsncHl0aG9uX3ByaXZhdGUnXSkuYWJzb2x1dGUoKSBhbmQKICAgICAgICBzeXMudmVy
c2lvbl9pbmZvWzozXT09KDMsMTEsOSkgYW5kIHN0cnVjdC5jYWxjc2l6ZSgnUCcpPT04LCdVc2UgdGhlIGV4YWN0IGFwcHJvdmVkIFB5dGhvbiAzLjExLjkg
eDY0IGludGVycHJldGVyJykKICAgIHZlcmlmeShmaXQsc291cmNlLHBsYW4sc25hcHNob3QpCiAgICAjIE5ldyBvdXRwdXQgZGlyZWN0b3J5IG9ubHkuIEV4
YWN0IG9yaWdpbmFsIHBsYW4gYnl0ZXMgYXJlIHByZXNlcnZlZCwgbm90IHJlZ2VuZXJhdGVkLgogICAgcmVwb3J0PXJvb3QvJ3JlcG9ydHMnL3V1aWQudXVp
ZDQoKS5oZXg7cmVwb3J0Lm1rZGlyKGV4aXN0X29rPUZhbHNlKQogICAgZm9yIG5hbWUgaW4gKCdwbGFuX3ByaXZhdGUuanNvbicsJ3Byb2plY3Rpb25fcHJl
cGFyYXRpb25fcHJpdmF0ZS5qc29uJyk6CiAgICAgICAgd2l0aCAocmVwb3J0L25hbWUpLm9wZW4oJ3hiJykgYXMgZjpmLndyaXRlKChzb3VyY2UvbmFtZSku
cmVhZF9ieXRlcygpKQogICAgZml0LnNldHVwLndyaXRlX25ldyhyZXBvcnQvJ3ByZXBhcmVkX29yaWdpbl9wcml2YXRlLmpzb24nLHsncHJlcGFyZWRfcmVw
b3J0X3ByaXZhdGUnOnN0cihzb3VyY2UpLAogICAgICAgICdwcmVwYXJlZF9maWxlcyc6c25hcHNob3QsJ3BsYW5fc2hhMjU2JzpQTEFOX1NIQSwncmVsZWFz
ZV9zaGEyNTYnOlJFTEVBU0VfU0hBLAogICAgICAgICdoYW5kb2ZmX3NoYTI1Nic6aGFzaGxpYi5zaGEyNTYoUGF0aChfX2ZpbGVfXykucmVhZF9ieXRlcygp
KS5oZXhkaWdlc3QoKX0pCiAgICB3aXRoIChyZXBvcnQvJ2V4ZWN1dGlvbl9oYW5kb2ZmX3ByaXZhdGUucHknKS5vcGVuKCd4YicpIGFzIGY6Zi53cml0ZShQ
YXRoKF9fZmlsZV9fKS5yZWFkX2J5dGVzKCkpCiAgICBwcmludCgnQXBwcm92ZWQgcGxhbjonLFBMQU5fU0hBKTtwcmludCgnVW5jaGFuZ2VkIGNvcmUgcmVs
ZWFzZTonLFJFTEVBU0VfU0hBKQogICAgcHJpbnQoJ05FVyBleGVjdXRpb24gcmVwb3J0OicscmVwb3J0KQogICAgdHJ5OgogICAgICAgIHJlc3VsdD0oY29u
c2VudCBvciBmaXQuY29uc2VudCkocm9vdCxyZXBvcnQscGxhbixyZWxlYXNlLGRhdGEsY29uZmlybT1jb25maXJtLAogICAgICAgICAgICB2ZXJpZmllcj1s
YW1iZGE6dmVyaWZ5KGZpdCxzb3VyY2UscGxhbixzbmFwc2hvdCkpCiAgICAgICAgaWYgcmVzdWx0Wydtb2RlbF9maXRfZGVtb25zdHJhdGVkJ106CiAgICAg
ICAgICAgIGZpdC52ZXJpZmllZF9maXQocmVwb3J0KQogICAgICAgICAgICByZXR1cm4gMAogICAgICAgIHJldHVybiAyIGlmIHJlc3VsdFsnc3RhdHVzJ109
PSdjYW5jZWxsZWRfemVyb19uZXdfbW9kZWxfb3BlcmF0aW9ucycgZWxzZSAxCiAgICBleGNlcHQgKEV4Y2VwdGlvbixLZXlib2FyZEludGVycnVwdCkgYXMg
ZXhjOgogICAgICAgIGlmIG5vdCAocmVwb3J0LydzaGFyZV9zdGF0dXMuanNvbicpLmV4aXN0cygpOgogICAgICAgICAgICBmaXQuc2V0dXAud3JpdGVfbmV3
KHJlcG9ydC8naGFuZG9mZl9mYWlsdXJlX3ByaXZhdGUuanNvbicseyd0eXBlJzp0eXBlKGV4YykuX19uYW1lX18sJ2Vycm9yX3ByaXZhdGUnOnN0cihleGMp
fSkKICAgICAgICAgICAgZml0LnN0YXR1cyhyZXBvcnQscGxhbiwnZXhlY3V0aW9uX3N0b3BwZWRfcHJlc2VydmVfcmVjb3JkcycsZXJyb3I9Zml0LnNhZmVf
ZXJyb3IoZXhjKSkKICAgICAgICByYWlzZQoKCmRlZiBtYWluKGFyZ3Y9Tm9uZSk6CiAgICBwPWFyZ3BhcnNlLkFyZ3VtZW50UGFyc2VyKGRlc2NyaXB0aW9u
PV9fZG9jX18pCiAgICBnPXAuYWRkX211dHVhbGx5X2V4Y2x1c2l2ZV9ncm91cChyZXF1aXJlZD1UcnVlKTtnLmFkZF9hcmd1bWVudCgnLS1pbnNwZWN0LW9u
bHknLGFjdGlvbj0nc3RvcmVfdHJ1ZScpO2cuYWRkX2FyZ3VtZW50KCctLWV4ZWN1dGUtYXBwcm92ZWQtcGxhbicsYWN0aW9uPSdzdG9yZV90cnVlJykKICAg
IHAuYWRkX2FyZ3VtZW50KCctLWNhcHN1bGUnLHR5cGU9UGF0aCxyZXF1aXJlZD1UcnVlKTthcmdzPXAucGFyc2VfYXJncyhhcmd2KQogICAgZ3VhcmQoKTtm
aXQscmVsZWFzZSxkYXRhPWxvYWRfY29udHJvbGxlcihhcmdzLmNhcHN1bGUpCiAgICBpZiBhcmdzLmluc3BlY3Rfb25seToKICAgICAgICBfLHNvdXJjZSxw
bGFuLHNuYXBzaG90PWluc3BlY3RfcHJlcGFyZWQoZml0LHJlbGVhc2UpCiAgICAgICAgcHJpbnQoanNvbi5kdW1wcyh7J3B5dGhvbl9wcml2YXRlJzpwbGFu
WydydW50aW1lX3ByaXZhdGUnXVsncHl0aG9uX3ByaXZhdGUnXSwKICAgICAgICAgICAgJ3ByZXBhcmVkX3JlcG9ydF9wcml2YXRlJzpzdHIoc291cmNlKSwn
cGxhbl9zaGEyNTYnOlBMQU5fU0hBLCdyZWxlYXNlX3NoYTI1Nic6UkVMRUFTRV9TSEF9KSkKICAgICAgICByZXR1cm4gMAogICAgcmV0dXJuIGV4ZWN1dGUo
Zml0LHJlbGVhc2UsZGF0YSkKCgppZiBfX25hbWVfXz09J19fbWFpbl9fJzoKICAgIHRyeTpyYWlzZSBTeXN0ZW1FeGl0KG1haW4oKSkKICAgIGV4Y2VwdCAo
RXhjZXB0aW9uLEtleWJvYXJkSW50ZXJydXB0KSBhcyBleGM6CiAgICAgICAgcHJpbnQoJ1NUT1BQRUQ7IHByZXNlcnZlIGFsbCByZWNvcmRzOyBubyBhdXRv
bWF0aWMgcmV0cnk6JyxzdHIoZXhjKSxmaWxlPXN5cy5zdGRlcnIpO3JhaXNlIFN5c3RlbUV4aXQoMSkK
'@
    $AP_Helper = [Convert]::FromBase64String($AP_HelperEncoded)
    if ((Get-APHash $AP_Helper) -cne '0a8a31da22b89272dbcf17ed77aa45bafe4a9ecd71828e1db31d5d7f2e039b7c') { throw 'Handoff text was changed or incompletely copied. Stop.' }

    $AP_Anchor = Join-Path $env:LOCALAPPDATA 'ArabicPRM'
    if ($AP_Anchor.StartsWith('\\')) { throw 'Local private directory required; stop.' }
    $AP_Walk = New-Object IO.DirectoryInfo($AP_Anchor)
    while ($null -ne $AP_Walk) {
        if ($AP_Walk.Exists -and ($AP_Walk.Attributes -band [IO.FileAttributes]::ReparsePoint)) { throw 'Reparse directory rejected; stop.' }
        if (Test-Path -LiteralPath (Join-Path $AP_Walk.FullName '.git')) { throw 'Private handoff must stay outside Git checkouts.' }
        $AP_Walk = $AP_Walk.Parent
    }
    $AP_Handoff = Join-Path $AP_Anchor ('prepared-fit-6147-' + [guid]::NewGuid().ToString('N'))
    if (Test-Path -LiteralPath $AP_Handoff) { throw 'Existing destination rejected; nothing overwritten.' }
    New-Item -ItemType Directory -Path $AP_Handoff | Out-Null
    $AP_CapsuleFile = Join-Path $AP_Handoff 'approved-source.pyz'
    $AP_Runner = Join-Path $AP_Handoff 'execute-prepared-fit.py'
    [IO.File]::WriteAllBytes($AP_CapsuleFile, $AP_Capsule)
    [IO.File]::WriteAllBytes($AP_Runner, $AP_Helper)

    $AP_Paths = @(Get-APInterpreterPaths)
    $AP_Bootstrap = Find-APBootstrapPython -AP_Paths $AP_Paths
    if (-not $AP_Bootstrap) { throw 'No existing Python 3.11+ found. Nothing was installed; stop.' }
    Write-Host 'Inspecting the EXISTING approved plan; no model operation or plan regeneration.'
    $AP_BindingText = @(& $AP_Bootstrap -I -S -B $AP_Runner --inspect-only --capsule $AP_CapsuleFile)
    $AP_InspectionExit = $LASTEXITCODE
    if ($AP_InspectionExit -ne 0) { throw "Prepared-plan inspection stopped ($AP_InspectionExit). Preserve all records; do not retry automatically." }
    $AP_Binding = ($AP_BindingText -join "`n") | ConvertFrom-Json
    if ($AP_Binding.plan_sha256 -cne '6147edb6e3c842f67a01463d0b23c061f1c5fa60ba370bba650583ef8e09c60a' -or
        $AP_Binding.release_sha256 -cne 'c5e93b9872b13053b217c8dc20813081b4cf2538a3256184b69c510910fa2628') {
        throw 'Approved identity changed; stop before model operations.'
    }
    Write-Host 'Using the exact approved Python interpreter. The existing controller will request final local confirmation.'
    & $AP_Binding.python_private -I -S -B $AP_Runner --execute-approved-plan --capsule $AP_CapsuleFile
    $AP_FitExit = $LASTEXITCODE
    Write-Host "Fit exit code: $AP_FitExit"
    Write-Host "Private handoff files retained: $AP_Handoff"
    Write-Host 'Share ONLY the NEW share_status.json from the execution report opened by the controller.'
    if ($AP_FitExit -ne 0) { Write-Host 'Stopped, cancelled, or failed. Preserve every file and claim; do not retry automatically.' }
}
```
