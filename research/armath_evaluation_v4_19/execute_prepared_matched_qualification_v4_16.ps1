& {
    $ErrorActionPreference = 'Stop'
    if ($env:CI -or $env:GITHUB_ACTIONS) { throw 'No execution in CI.' }
    $AP_Id = [Security.Principal.WindowsIdentity]::GetCurrent()
    try {
        $AP_Principal = New-Object Security.Principal.WindowsPrincipal($AP_Id)
        if ($AP_Principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
            throw 'Open ordinary PowerShell, without Administrator privileges.'
        }
    } finally { $AP_Id.Dispose() }

    $AP_PlanSHA = '449007ae54fa7ac96022f568b38ff3bd42ddd438ec20ebdf97ce0c101cd7d680'
    $AP_ReleaseSHA = '4664c317c4e11ca1a4b3a1dc50721496870590f5d3bdaafcbd74f6f4493c09d3'
    function Assert-APFile([string] $Path) {
        if (-not [IO.Path]::IsPathRooted($Path) -or $Path.StartsWith('\\') -or
            $Path -match '[\\/]WindowsApps[\\/]' -or
            -not (Test-Path -LiteralPath $Path -PathType Leaf)) { throw 'Required local non-alias file missing.' }
        $AP_Walk = Get-Item -LiteralPath $Path -Force
        while ($null -ne $AP_Walk) {
            if ($AP_Walk.Attributes -band [IO.FileAttributes]::ReparsePoint) { throw 'Reparse path rejected.' }
            if ($AP_Walk -is [IO.FileInfo]) { $AP_Walk = $AP_Walk.Directory } else { $AP_Walk = $AP_Walk.Parent }
        }
    }
    function Get-APHash([string] $Path) {
        Assert-APFile $Path
        $AP_Stream = [IO.File]::OpenRead($Path)
        $AP_Hash = [Security.Cryptography.SHA256]::Create()
        try { return [BitConverter]::ToString($AP_Hash.ComputeHash($AP_Stream)).Replace('-','').ToLowerInvariant() }
        finally { $AP_Hash.Dispose(); $AP_Stream.Dispose() }
    }
    function Read-APJson([string] $Path) {
        Assert-APFile $Path
        Get-Content -LiteralPath $Path -Raw -Encoding UTF8 | ConvertFrom-Json
    }

    $AP_Anchor = Join-Path $env:LOCALAPPDATA 'ArabicPRM'
    $AP_Root = Join-Path $AP_Anchor 'matched-qualification-v4-16'
    if (Test-Path -LiteralPath (Join-Path $AP_Root 'execution_claim.json')) {
        throw 'A v4.16 execution claim already exists. Preserve it; no retry or reopening.'
    }
    $AP_Reports = Join-Path $AP_Root 'reports'
    $AP_Matches = @(
        foreach ($AP_Directory in @(Get-ChildItem -LiteralPath $AP_Reports -Directory)) {
            if ($AP_Directory.Name -cnotmatch '^[0-9a-f]{32}$') { throw 'Unexpected report directory.' }
            $AP_File = Join-Path $AP_Directory.FullName 'share_status.json'
            if (Test-Path -LiteralPath $AP_File -PathType Leaf) {
                $AP_Status = Read-APJson $AP_File
                if ($AP_Status.status -ceq 'readonly_matched_qualification_prepared_not_authorized' -and
                    $AP_Status.plan_sha256 -ceq $AP_PlanSHA -and $AP_Status.release_sha256 -ceq $AP_ReleaseSHA) {
                    $AP_Directory.FullName
                }
            }
        }
    )
    if ($AP_Matches.Count -ne 1) { throw 'Exactly one matching existing preparation report is required. Stop; do not regenerate it.' }
    $AP_Report = [string]$AP_Matches[0]
    foreach ($AP_Name in @('cancellation.json','approval_private.json','ledger','worker_authorization_private.json',
        'worker_started.json','execution_share_status.json','controller_exception_private.json','completion_receipt_private.json')) {
        if (Test-Path -LiteralPath (Join-Path $AP_Report $AP_Name)) { throw 'Prior execution/cancellation evidence exists. Preserve it and stop.' }
    }

    # Read the retained CLOSED v4.9.2 plan to locate its approved interpreter.
    # This neither executes nor reopens that old plan.
    $AP_OldRoot = Join-Path $AP_Anchor 'gpu-fit-followup-v4-9-2'
    $AP_OldClaim = Read-APJson (Join-Path $AP_OldRoot 'execution_claim.json')
    if ($AP_OldClaim.schema -cne 'arabicprm-new-followup-fit-claim-v4.9.2' -or
        $AP_OldClaim.report_id -cnotmatch '^[0-9a-f]{32}$' -or
        $AP_OldClaim.plan_sha256 -cne 'bf6eb9ef078346e0d0216b11f5628f2af7125e007d725ab8da63992233429fe5') {
        throw 'Retained interpreter lineage differs; stop.'
    }
    $AP_OldPlanFile = Join-Path (Join-Path (Join-Path $AP_OldRoot 'reports') $AP_OldClaim.report_id) 'plan_private.json'
    $AP_OldPlan = Read-APJson $AP_OldPlanFile
    $AP_Runtime = $AP_OldPlan.runtime_private
    $AP_Python = [string]$AP_Runtime.python_private
    Assert-APFile $AP_Python
    if (-not [string]::Equals([IO.Path]::GetFullPath($AP_Python),
        [IO.Path]::GetFullPath((Join-Path $AP_Runtime.destination_private 'Scripts\python.exe')),
        [StringComparison]::OrdinalIgnoreCase)) { throw 'Approved interpreter location differs.' }
    if ((Get-APHash $AP_Runtime.installed_manifest_path_private) -cne $AP_Runtime.installed_manifest_sha256) {
        throw 'Installation manifest changed.'
    }
    $AP_Manifest = Read-APJson $AP_Runtime.installed_manifest_path_private
    $AP_Entry = $AP_Manifest.PSObject.Properties['Scripts/python.exe'].Value
    if ((Get-APHash $AP_Python) -cne $AP_Entry.sha256 -or (Get-Item -LiteralPath $AP_Python).Length -ne $AP_Entry.bytes) {
        throw 'Approved interpreter bytes differ.'
    }
    $AP_BaseFiles = @($AP_Runtime.base_identity_private.bootstrap_files_sha256.PSObject.Properties)
    if ($AP_BaseFiles.Count -lt 5) { throw 'Approved base interpreter fingerprints missing.' }
    foreach ($AP_BaseFile in $AP_BaseFiles) {
        if ((Get-APHash $AP_BaseFile.Name) -cne $AP_BaseFile.Value) { throw 'Approved base interpreter changed.' }
    }

    $AP_Code = Join-Path $AP_Report 'code'
    $AP_Files = @{
        'approved_attention_repair_v4_15.pyz' = '50b28e437ca37205b0ed652dcb560781c5b0e7d5ca8230a819ba43379bffa55c'
        'attention_scores_v4_15.py' = '86f8ce5c3175a46b956538d9695197dd8c469f29c332b211b7f1e212d3c1512a'
        'matched_diagnostics_v4_16.py' = 'e29c773b75033e78b7bce875fd2e4fa48f9004c7beea00df049d4366189c23c4'
        'matched_qualification_v4_16.py' = '290e33d50ca24b992d4339467424a287a5488a1245d33714dc67dd42f605d24b'
        'matched_qualification_worker_v4_16.py' = '679e97c410ca9b4e4e4cfbe141838a930a7b7962aa2e83f7d17d8b0f9384c209'
        'retained_success_evidence.json' = 'bf6d8fcee05af74b1b60eedecf0f10b3c83c3cd5025c09eb1fcd3e57abff6fa1'
    }
    $AP_Allowed = @($AP_Files.Keys) + @('release.json','legacy')
    $AP_Actual = @(Get-ChildItem -LiteralPath $AP_Code -Force | ForEach-Object { $_.Name })
    if ($AP_Actual.Count -ne $AP_Allowed.Count -or @($AP_Actual | Where-Object { $AP_Allowed -cnotcontains $_ }).Count) {
        throw 'Prepared code directory differs.'
    }
    foreach ($AP_Name in $AP_Files.Keys) {
        if ((Get-APHash (Join-Path $AP_Code $AP_Name)) -cne $AP_Files[$AP_Name]) { throw 'Prepared code SHA256 mismatch.' }
    }
    $AP_Verify = @'
import json, struct, sys
from pathlib import Path
report, oldfile = Path(sys.argv[1]), Path(sys.argv[2])
sys.path.insert(0, str(report / 'code'))
import matched_qualification_v4_16 as p
try:
    p.check(sys.version_info[:3] == (3, 11, 9) and struct.calcsize('P') == 8, 'interpreter')
    old = p.load(oldfile)
    p.check(p.digest(old) == 'bf6eb9ef078346e0d0216b11f5628f2af7125e007d725ab8da63992233429fe5', 'old identity')
    p.check(Path(sys.executable).resolve() == Path(old['runtime_private']['python_private']).resolve(), 'interpreter')
    release, _ = p.capsule()
    plan = p.load(report / 'plan_private.json')
    p.check(p.digest(plan) == sys.argv[3] and p.digest(release) == sys.argv[4] == plan['release_sha256'], 'identity')
    p.check(plan['operations'] == ['tokenizer_load','base_load','base_forward_32','base_forward_1024','adapter_load','adapter_forward_32','adapter_forward_1024'], 'scope')
    request = p.load(report / 'request_PENDING.json')
    p.check(request == dict(approved=False, plan_sha256=sys.argv[3], authorized_operations=0), 'request')
    status = p.load(report / 'share_status.json')
    p.check(status['schema'] == 'arabicprm-forward-readonly-share-v4.16' and status['status'] == 'readonly_matched_qualification_prepared_not_authorized', 'preparation')
    p.check(status['plan_sha256'] == sys.argv[3] and status['release_sha256'] == sys.argv[4], 'preparation identity')
    p.check(status['new_model_operations'] == status['new_reservations_consumed'] == 0 and status['active_budget_created'] is False and status['old_claim_reopened'] is False, 'existing execution')
    p.check(plan['limits']['maximum_reservations'] == 7 and plan['limits']['max_seconds'] == 1800 and plan['limits']['batch_size'] == 1 and plan['attention_policy']['both_conditions_same_implementation_required'] is True, 'fixed matched limits')
    p.check('torch' not in sys.modules and 'transformers' not in sys.modules, 'model-free check')
except Exception:
    raise SystemExit('Identity or interpreter verification failed. Preserve all records; stop.')
print('EXISTING PLAN, RELEASE AND APPROVED INTERPRETER VERIFIED; zero model operations in this check.')
'@
    & $AP_Python -I -S -B -c $AP_Verify $AP_Report $AP_OldPlanFile $AP_PlanSHA $AP_ReleaseSHA
    if ($LASTEXITCODE -ne 0) { throw 'Read-only verification failed. Nothing will be retried.' }

    $AP_Share = Join-Path $AP_Report 'execution_share_status.json'
    $AP_EntryPoint = Join-Path $AP_Code 'matched_qualification_v4_16.py'
    Write-Host 'Approved: one library/CUDA startup and tokenizer; fresh base/original head and adapted A002/H002; 32/1024 tokens each, batch1.'
    Write-Host 'Maximum7 reservations /1800 seconds. Same v4.15 attention in both conditions; ZERO generation, scoring, training, model downloads or retries.'
    Write-Host 'The original controller rechecks retained evidence, checkpoint/source identities and CURRENT memory before creating its one new claim.'
    Write-Host 'Required: 6 GiB available RAM, 8 GiB commit headroom, 4 GiB free VRAM.'
    Write-Host 'The exact matched-fit approval supplied in this chat is passed once to the unchanged controller; no evaluation approval is supplied.'
    $AP_Exit = $null
    $AP_PreviousPreference = $ErrorActionPreference
    try {
        $ErrorActionPreference = 'Continue'
        'AUTHORIZE MATCHED FIT 449007ae54fa' | & $AP_Python -I -B $AP_EntryPoint --execute-prepared $AP_Report
        $AP_Exit = $LASTEXITCODE
    } finally {
        $ErrorActionPreference = $AP_PreviousPreference
        Write-Host "Execution exit code: $AP_Exit"
        Write-Host "Prepared report folder: $AP_Report"
        if (Test-Path -LiteralPath $AP_Share -PathType Leaf) { Write-Host "Share ONLY: $AP_Share" }
        else { Write-Host 'No execution_share_status.json was created. Preserve the report; do not retry.' }
    }
    if ($AP_Exit -ne 0) { throw 'Execution failed or stopped. Preserve all claims, reservations and reports; do not retry.' }
    if (-not (Test-Path -LiteralPath $AP_Share -PathType Leaf)) { throw 'Cancelled or stopped before an execution result. Preserve everything; do not retry.' }
    $AP_Result = Read-APJson $AP_Share
    if ($AP_Result.status -cne 'matched_base_adapter_32_1024_validated_development_only' -or
        $AP_Result.plan_sha256 -cne $AP_PlanSHA -or $AP_Result.release_sha256 -cne $AP_ReleaseSHA -or
        $AP_Result.reservations_consumed -ne 7 -or $AP_Result.operations_dispatched -ne 7 -or
        $AP_Result.ledger_integrity -ne $true -or $AP_Result.generation_requests -ne 0 -or
        $AP_Result.scoring_cells -ne 0 -or $AP_Result.old_claim_reopened -ne $false -or
        $AP_Result.active_experiment_budget -ne $false -or $AP_Result.full_fit_demonstrated -ne $true) {
        throw 'Unexpected result. Preserve all evidence; do not repeat or expand execution.'
    }
    Write-Host 'MATCHED QUALIFICATION PASSED for base/adapted32/1024. Generation, PRM scoring and training remain unapproved.'
}
