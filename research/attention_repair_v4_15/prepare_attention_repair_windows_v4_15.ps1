& {
    $ErrorActionPreference = 'Stop'
    $AP_Encoded = @(Get-Content -LiteralPath $env:ARABICPRM_ATTENTION_REPAIR_PREP_SELF | ForEach-Object {
        if ($_ -match '^rem ARABICPRM-ATTENTION-REPAIR-CAPSULE ([A-Za-z0-9+/=]+)$') { $Matches[1] }
    }) -join ''
    $AP_Bytes = [Convert]::FromBase64String($AP_Encoded)
    $AP_Hash = [Security.Cryptography.SHA256]::Create()
    try { $AP_Actual = [BitConverter]::ToString($AP_Hash.ComputeHash($AP_Bytes)).Replace('-','').ToLowerInvariant() }
    finally { $AP_Hash.Dispose() }
    if ($AP_Actual -cne '50b28e437ca37205b0ed652dcb560781c5b0e7d5ca8230a819ba43379bffa55c') { throw 'Attention-repair preparation capsule SHA256 mismatch; nothing executed.' }
    if ($env:ARABICPRM_ATTENTION_REPAIR_PREP_VERIFY_ONLY -eq '1') {
        Write-Host 'ATTENTION REPAIR PREPARATION CAPSULE VERIFIED: exact bytes; zero model operations.'
        return
    }
    if ($env:CI -or $env:GITHUB_ACTIONS) { throw 'ATTENTION REPAIR PREPARATION BLOCKED IN CI; zero model operations.' }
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
    $AP_Paths = @(Get-APInterpreterPaths)
    $AP_Python = Find-APBootstrapPython -AP_Paths $AP_Paths
    if (-not $AP_Python) { throw 'Existing Python 3.11+ required; nothing installed.' }
    $AP_Directory = Join-Path $env:TEMP ('ArabicPRM-attention-repair-preparation-' + [guid]::NewGuid().ToString('N'))
    if (Test-Path -LiteralPath $AP_Directory) { throw 'Existing destination rejected.' }
    New-Item -ItemType Directory -Path $AP_Directory | Out-Null
    $AP_Capsule = Join-Path $AP_Directory 'attention-repair-preparation.pyz'
    [IO.File]::WriteAllBytes($AP_Capsule,$AP_Bytes)
    & $AP_Python -I -S -B $AP_Capsule
    $AP_Exit = $LASTEXITCODE
    Write-Host "Preparation exit code: $AP_Exit. Preserve every report and claim."
    if ($AP_Exit -ne 0) { throw 'Preparation stopped. No automatic retry; share only the new share_status.json.' }
}
