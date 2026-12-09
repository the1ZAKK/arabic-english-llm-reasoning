"""Build a pasteable, entirely local handoff; never rebuild the approved capsule."""
import base64
import hashlib
from pathlib import Path
import textwrap

ROOT=Path(__file__).resolve().parents[2]
HELPER=ROOT/'research/prepared_fit_handoff_v4_9_1/execute_prepared_fit_v4_9_1.py'
TARGET=ROOT/'research/prepared_fit_handoff_v4_9_1/execute_prepared_fit_windows_v4_9_1.ps1'

TEMPLATE=r'''& {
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
@HELPER_BASE64@
'@
    $AP_Helper = [Convert]::FromBase64String($AP_HelperEncoded)
    if ((Get-APHash $AP_Helper) -cne '@HELPER_SHA@') { throw 'Handoff text was changed or incompletely copied. Stop.' }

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
'''


def render():
    raw=HELPER.read_bytes()
    return TEMPLATE.replace('@HELPER_BASE64@','\n'.join(textwrap.wrap(base64.b64encode(raw).decode(),120))).replace(
        '@HELPER_SHA@',hashlib.sha256(raw).hexdigest()).encode('utf-8')


def build():
    raw=render();TARGET.write_bytes(raw)
    TARGET.with_suffix('.ps1.sha256').write_text(hashlib.sha256(raw).hexdigest()+'  '+TARGET.name+'\n',encoding='ascii',newline='\n')
    return raw


if __name__=='__main__':print(TARGET.name,hashlib.sha256(build()).hexdigest())
