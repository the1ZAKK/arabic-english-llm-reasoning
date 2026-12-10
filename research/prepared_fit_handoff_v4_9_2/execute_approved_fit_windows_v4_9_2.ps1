& {
    $ErrorActionPreference = 'Stop'
    if ($env:CI -or $env:GITHUB_ACTIONS) { throw 'APPROVED FIT HANDOFF BLOCKED IN CI; zero model operations.' }
    $AP_Identity = [Security.Principal.WindowsIdentity]::GetCurrent()
    try {
        $AP_Principal = New-Object Security.Principal.WindowsPrincipal($AP_Identity)
        if ($AP_Principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
            throw 'Open PowerShell normally, without Administrator privileges. Nothing executed.'
        }
    } finally { $AP_Identity.Dispose() }

    $AP_PlanSHA = 'bf6eb9ef078346e0d0216b11f5628f2af7125e007d725ab8da63992233429fe5'
    $AP_ReleaseSHA = '27ff7bfc1b1b61288d740dca2d0e1c210015921904de4250faed6fd876d33f88'
    $AP_CmdSHA = '6b302e80e1534ec87f3983c3b6011d663a3a61ffcaf4497ac163c871bad3a533'
    $AP_CapsuleSHA = 'ec8f69159bbe6d16d88cdf4f4c3d8c97f8138477d298d7b0147b7628ff5a2783'

    function Get-APFileHash([string] $AP_Path) {
        return (Get-FileHash -LiteralPath $AP_Path -Algorithm SHA256).Hash.ToLowerInvariant()
    }
    function Assert-APLocalFile([object] $AP_Path) {
        if ($AP_Path -isnot [string] -or [string]::IsNullOrWhiteSpace($AP_Path) -or
            -not [IO.Path]::IsPathRooted($AP_Path) -or $AP_Path.StartsWith('\\') -or
            $AP_Path -match '[\\/]WindowsApps[\\/]' -or
            -not (Test-Path -LiteralPath $AP_Path -PathType Leaf)) { throw 'Existing local non-alias file required; stop.' }
        $AP_Item = Get-Item -LiteralPath $AP_Path -Force
        if ($AP_Item.Attributes -band [IO.FileAttributes]::ReparsePoint) { throw 'Reparse file rejected; stop.' }
        $AP_Walk = $AP_Item.Directory
        while ($null -ne $AP_Walk) {
            if ($AP_Walk.Attributes -band [IO.FileAttributes]::ReparsePoint) { throw 'Reparse directory rejected; stop.' }
            $AP_Walk = $AP_Walk.Parent
        }
    }
    function Get-APPlanBinding([string] $AP_Root) {
        if (Test-Path -LiteralPath (Join-Path $AP_Root 'execution_claim.json')) { throw 'Existing v4.9.2 claim preserved; no retry or reopening.' }
        $AP_Reports = Join-Path $AP_Root 'reports'
        if (-not (Test-Path -LiteralPath $AP_Reports -PathType Container)) { throw 'Existing preparation reports required; no plan will be generated.' }
        $AP_Matches = @(
            foreach ($AP_Directory in @(Get-ChildItem -LiteralPath $AP_Reports -Directory)) {
                $AP_StatusFile = Join-Path $AP_Directory.FullName 'share_status.json'
                if (Test-Path -LiteralPath $AP_StatusFile -PathType Leaf) {
                    Assert-APLocalFile $AP_StatusFile
                    $AP_Status = Get-Content -LiteralPath $AP_StatusFile -Raw -Encoding UTF8 | ConvertFrom-Json
                    if ($AP_Status.plan_sha256 -ceq $AP_PlanSHA -and $AP_Status.release_sha256 -ceq $AP_ReleaseSHA -and
                        $AP_Status.status -ceq 'preparation_complete_zero_new_model_operations') { $AP_Directory.FullName }
                }
            }
        )
        if ($AP_Matches.Count -ne 1) { throw 'Exactly one matching existing preparation report required; stop without regeneration.' }
        $AP_Source = $AP_Matches[0]
        $AP_PlanFile = Join-Path $AP_Source 'plan_private.json'
        Assert-APLocalFile $AP_PlanFile
        $AP_Plan = Get-Content -LiteralPath $AP_PlanFile -Raw -Encoding UTF8 | ConvertFrom-Json
        if ($AP_Plan.schema -cne 'arabicprm-checkpoint-fit-plan-v4.9.2' -or
            $AP_Plan.scope -cne 'one_separately_authorized_fit_after_closed_v4_9_1_claim_failure' -or
            $AP_Plan.release_sha256 -cne $AP_ReleaseSHA) { throw 'Prepared plan schema, scope or release differs; stop.' }
        $AP_Runtime = $AP_Plan.runtime_private
        $AP_Python = $AP_Runtime.python_private
        Assert-APLocalFile $AP_Python
        $AP_ExpectedPython = Join-Path $AP_Runtime.destination_private 'Scripts\python.exe'
        if (-not [string]::Equals([IO.Path]::GetFullPath($AP_Python),[IO.Path]::GetFullPath($AP_ExpectedPython),[StringComparison]::OrdinalIgnoreCase)) {
            throw 'Approved interpreter location differs; stop.'
        }
        $AP_ManifestPath = $AP_Runtime.installed_manifest_path_private
        Assert-APLocalFile $AP_ManifestPath
        if ((Get-APFileHash $AP_ManifestPath) -cne $AP_Runtime.installed_manifest_sha256) { throw 'Installation manifest hash differs; stop.' }
        $AP_Manifest = Get-Content -LiteralPath $AP_ManifestPath -Raw -Encoding UTF8 | ConvertFrom-Json
        $AP_Entry = $AP_Manifest.PSObject.Properties['Scripts/python.exe'].Value
        if ((Get-APFileHash $AP_Python) -cne $AP_Entry.sha256 -or
            (Get-Item -LiteralPath $AP_Python).Length -ne $AP_Entry.bytes) { throw 'Approved interpreter bytes differ; stop.' }
        $AP_BaseFiles = @($AP_Runtime.base_identity_private.bootstrap_files_sha256.PSObject.Properties)
        if ($AP_BaseFiles.Count -lt 5) { throw 'Approved base Python fingerprints missing; stop.' }
        foreach ($AP_BaseFile in $AP_BaseFiles) {
            Assert-APLocalFile $AP_BaseFile.Name
            if ((Get-APFileHash $AP_BaseFile.Name) -cne $AP_BaseFile.Value) { throw 'Approved base Python bytes differ; stop.' }
        }
        # The frozen Python controller performs authoritative canonical plan hashing,
        # exact limits/pending-request validation and all environment/model/history checks.
        return [pscustomobject]@{ Python=$AP_Python; Source=$AP_Source; Reports=$AP_Reports }
    }

    $AP_Anchor = Join-Path $env:LOCALAPPDATA 'ArabicPRM'
    $AP_Root = Join-Path $AP_Anchor 'gpu-fit-followup-v4-9-2'
    $AP_Binding = Get-APPlanBinding $AP_Root
    $AP_Cmd = $null
    foreach ($AP_Folder in @((Join-Path $env:USERPROFILE 'Downloads'),(Join-Path $env:USERPROFILE 'Desktop'))) {
        if (Test-Path -LiteralPath $AP_Folder -PathType Container) {
            foreach ($AP_File in @(Get-ChildItem -LiteralPath $AP_Folder -Filter 'prepare_arabicprm_checkpoint_fit_windows_v4_9_2*.cmd' -File)) {
                if ((Get-APFileHash $AP_File.FullName) -ceq $AP_CmdSHA) { $AP_Cmd=$AP_File.FullName; break }
            }
        }
        if ($null -ne $AP_Cmd) { break }
    }
    if ($null -eq $AP_Cmd) {
        Add-Type -AssemblyName System.Windows.Forms
        $AP_Picker = New-Object System.Windows.Forms.OpenFileDialog
        try {
            $AP_Picker.Title = 'Select your EXISTING prepare_arabicprm_checkpoint_fit_windows_v4_9_2.cmd'
            $AP_Picker.Filter = 'Existing CMD launcher (*.cmd)|*.cmd'; $AP_Picker.Multiselect = $false
            if ($AP_Picker.ShowDialog() -ne [Windows.Forms.DialogResult]::OK) { throw 'Cancelled; zero model operations.' }
            $AP_Cmd = $AP_Picker.FileName
        } finally { $AP_Picker.Dispose() }
    }
    Assert-APLocalFile $AP_Cmd
    if ((Get-APFileHash $AP_Cmd) -cne $AP_CmdSHA) { throw 'Existing launcher hash differs; stop.' }
    $AP_Encoded = @(Get-Content -LiteralPath $AP_Cmd | ForEach-Object {
        if ($_ -match '^rem ARABICPRM-CLAIM-CAPSULE ([A-Za-z0-9+/=]+)$') { $Matches[1] }
    }) -join ''
    $AP_Bytes = [Convert]::FromBase64String($AP_Encoded)
    $AP_Hash = [Security.Cryptography.SHA256]::Create()
    try { $AP_Actual = [BitConverter]::ToString($AP_Hash.ComputeHash($AP_Bytes)).Replace('-','').ToLowerInvariant() }
    finally { $AP_Hash.Dispose() }
    if ($AP_Actual -cne $AP_CapsuleSHA) { throw 'Approved source capsule hash differs; stop.' }
    $AP_Walk = New-Object IO.DirectoryInfo($AP_Anchor)
    while ($null -ne $AP_Walk) {
        if (($AP_Walk.Exists -and ($AP_Walk.Attributes -band [IO.FileAttributes]::ReparsePoint)) -or
            (Test-Path -LiteralPath (Join-Path $AP_Walk.FullName '.git'))) { throw 'Private handoff directory boundary invalid; stop.' }
        $AP_Walk = $AP_Walk.Parent
    }
    $AP_Handoff = Join-Path $AP_Anchor ('prepared-fit-bf6e-' + [guid]::NewGuid().ToString('N'))
    if (Test-Path -LiteralPath $AP_Handoff) { throw 'Existing handoff destination rejected; nothing overwritten.' }
    New-Item -ItemType Directory -Path $AP_Handoff | Out-Null
    $AP_CapsuleFile = Join-Path $AP_Handoff 'approved-v4-9-2.pyz'
    [IO.File]::WriteAllBytes($AP_CapsuleFile,$AP_Bytes)
    $AP_Before = @(Get-ChildItem -LiteralPath $AP_Binding.Reports -Directory | ForEach-Object { $_.Name })
    $AP_Python = [string]$AP_Binding.Python
    Write-Host "Approved plan: $AP_PlanSHA"
    Write-Host "Approved release: $AP_ReleaseSHA"
    Write-Host '1 tokenizer; 2 fresh NF4 loads; 4 synthetic forwards (32/1024, batch 1); max 7 reservations / 1800 seconds.'
    Write-Host 'Executing only the existing prepared plan. The controller validates its canonical identity before local confirmation.'
    $AP_Exit = $null
    $AP_SavedPreference = $ErrorActionPreference
    try {
        # Native stderr remains visible; the exit code is checked explicitly.
        $ErrorActionPreference = 'Continue'
        & $AP_Python -I -S -B $AP_CapsuleFile --execute-prepared-plan $AP_PlanSHA
        $AP_Exit = $LASTEXITCODE
    } finally {
        $ErrorActionPreference = $AP_SavedPreference
        Write-Host "Execution exit code: $AP_Exit"
        $AP_NewReports = @(Get-ChildItem -LiteralPath $AP_Binding.Reports -Directory | Where-Object { $AP_Before -notcontains $_.Name })
        foreach ($AP_Report in $AP_NewReports) {
            Write-Host "New report folder: $($AP_Report.FullName)"
            $AP_Share = Join-Path $AP_Report.FullName 'share_status.json'
            if (Test-Path -LiteralPath $AP_Share -PathType Leaf) { Write-Host "Share ONLY: $AP_Share" }
            else { Write-Host 'No sanitized completion file yet. Preserve the whole report privately.' }
        }
    }
    if ($AP_Exit -ne 0 -or $AP_NewReports.Count -ne 1) { throw 'Execution stopped, failed or cancelled. Preserve all records; do not retry automatically.' }
    $AP_Result = Get-Content -LiteralPath (Join-Path $AP_NewReports[0].FullName 'share_status.json') -Raw -Encoding UTF8 | ConvertFrom-Json
    if ($AP_Result.status -cne 'new_bounded_nf4_fit_demonstrated_development_only' -or
        $AP_Result.plan_sha256 -cne $AP_PlanSHA -or $AP_Result.release_sha256 -cne $AP_ReleaseSHA -or
        $AP_Result.reservations_consumed -ne 7 -or $AP_Result.operations_dispatched -ne 7 -or
        $AP_Result.ledger_integrity -ne $true -or $AP_Result.model_fit_demonstrated -ne $true) {
        throw 'Unexpected result. Preserve all records; do not retry automatically.'
    }
    Write-Host 'Bounded synthetic fit completed. Share only the NEW share_status.json. No controlled experiment is authorized.'
}
