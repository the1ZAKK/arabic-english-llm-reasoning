# Synthetic metadata only. Fake .exe files are data and are never invoked.
$ErrorActionPreference = 'Stop'
if (-not $env:CI -or -not $env:GITHUB_ACTIONS -or $PSVersionTable.PSVersion.Major -ne 5 -or $PSVersionTable.PSVersion.Minor -ne 1) {
    throw 'Native Windows PowerShell 5.1 CI fixtures only.'
}
$AP_TestRoot = Join-Path $env:RUNNER_TEMP ('approved plan handoff fixtures '+[guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $AP_TestRoot | Out-Null
try {
    $AP_Production = Join-Path $PSScriptRoot 'execute_approved_fit_windows_v4_9_2.ps1'
    $AP_Tokens=$null; $AP_Errors=$null
    $AP_AST=[Management.Automation.Language.Parser]::ParseFile($AP_Production,[ref]$AP_Tokens,[ref]$AP_Errors)
    if ($AP_Errors.Count) { throw ($AP_Errors | Out-String) }
    $AP_Names=@('Get-APFileHash','Assert-APLocalFile','Get-APPlanBinding')
    $AP_Functions=@($AP_AST.FindAll({param($node)
        $node -is [Management.Automation.Language.FunctionDefinitionAst] -and $AP_Names -contains $node.Name
    },$true))
    if ($AP_Functions.Count -ne 3) { throw 'Expected exact production metadata helpers.' }
    foreach ($AP_Function in $AP_Functions) { . ([scriptblock]::Create($AP_Function.Extent.Text)) }
    $AP_PlanSHA='bf6eb9ef078346e0d0216b11f5628f2af7125e007d725ab8da63992233429fe5'
    $AP_ReleaseSHA='27ff7bfc1b1b61288d740dca2d0e1c210015921904de4250faed6fd876d33f88'
    function Assert-AP([bool]$Value,[string]$Text) { if (-not $Value) { throw $Text } }
    function Write-APJSON([string]$Path,$Value) { [IO.File]::WriteAllText($Path,($Value | ConvertTo-Json -Depth 20)) }
    function New-APFixture {
        $dir=Join-Path $AP_TestRoot ([guid]::NewGuid().ToString('N'))
        $root=Join-Path $dir 'gpu-fit-followup-v4-9-2'
        $report=Join-Path $root ('reports\'+('a'*32))
        $destination=Join-Path $dir 'environment with spaces'
        New-Item -ItemType Directory -Path $report -Force | Out-Null
        New-Item -ItemType Directory -Path (Join-Path $destination 'Scripts') -Force | Out-Null
        $python=Join-Path $destination 'Scripts\python.exe'
        [IO.File]::WriteAllText($python,'SYNTHETIC DATA, NOT AN EXECUTABLE')
        $manifest=Join-Path $dir 'installed manifest.json'
        Write-APJSON $manifest @{'Scripts/python.exe'=@{sha256=(Get-APFileHash $python);bytes=(Get-Item $python).Length}}
        $baseFiles=@{}
        for ($i=0;$i -lt 5;$i++) {
            $path=Join-Path $dir ('base metadata '+$i+'.txt')
            [IO.File]::WriteAllText($path,'SYNTHETIC BASE FILE')
            $baseFiles[$path]=Get-APFileHash $path
        }
        # This is intentionally only binder metadata, not a canonical approved plan.
        # The real Python controller alone validates the canonical plan before models.
        $plan=@{schema='arabicprm-checkpoint-fit-plan-v4.9.2';
            scope='one_separately_authorized_fit_after_closed_v4_9_1_claim_failure';release_sha256=$AP_ReleaseSHA;
            fixture_only=$true;runtime_private=@{python_private=$python;destination_private=$destination;
                installed_manifest_path_private=$manifest;installed_manifest_sha256=(Get-APFileHash $manifest);
                base_identity_private=@{bootstrap_files_sha256=$baseFiles}}}
        Write-APJSON (Join-Path $report 'plan_private.json') $plan
        Write-APJSON (Join-Path $report 'share_status.json') @{plan_sha256=$AP_PlanSHA;release_sha256=$AP_ReleaseSHA;
            status='preparation_complete_zero_new_model_operations';fixture_only=$true}
        return [pscustomobject]@{Root=$root;Report=$report;Plan=$plan;Python=$python;Manifest=$manifest;Dir=$dir}
    }
    function Assert-APStops([scriptblock]$Action,[string]$Pattern) {
        try { & $Action | Out-Null } catch {
            if ($_.Exception.Message -notmatch $Pattern) { throw }
            return
        }
        throw ('Expected stop: '+$Pattern)
    }
    # 1: Valid existing paths with spaces; read-only binding returns one scalar interpreter.
    $f=New-APFixture
    $before=@(Get-ChildItem $f.Dir -Recurse -File | ForEach-Object { $_.FullName+':'+(Get-APFileHash $_.FullName) }) -join '|'
    $binding=Get-APPlanBinding $f.Root
    Assert-AP ($binding.Python -is [string] -and $binding.Python -ceq $f.Python) 'Exact scalar interpreter was lost.'
    $after=@(Get-ChildItem $f.Dir -Recurse -File | ForEach-Object { $_.FullName+':'+(Get-APFileHash $_.FullName) }) -join '|'
    Assert-AP ($before -ceq $after) 'Metadata binding changed existing files.'
    # 2: No report; never prepare another one.
    Assert-APStops {Get-APPlanBinding (Join-Path $AP_TestRoot 'absent')} 'Existing preparation reports required'
    # 3: Multiple matching reports fail closed.
    $other=Join-Path $f.Root ('reports\'+('b'*32));New-Item -ItemType Directory $other | Out-Null
    Copy-Item -LiteralPath (Join-Path $f.Report 'share_status.json') -Destination (Join-Path $other 'share_status.json')
    Assert-APStops {Get-APPlanBinding $f.Root} 'Exactly one matching'
    # 4: A zero-operation existing claim is still closed and preserved.
    $f=New-APFixture;$claim=Join-Path $f.Root 'execution_claim.json'
    [IO.File]::WriteAllText($claim,'SYNTHETIC CLOSED CLAIM; ZERO RESERVATIONS')
    Assert-APStops {Get-APPlanBinding $f.Root} 'Existing v4.9.2 claim preserved'
    Assert-AP ([IO.File]::ReadAllText($claim) -ceq 'SYNTHETIC CLOSED CLAIM; ZERO RESERVATIONS') 'Claim changed.'
    # 5: WindowsApps aliases are rejected before any invocation.
    $f=New-APFixture;$aliasDir=Join-Path $f.Dir 'Microsoft\WindowsApps'
    New-Item -ItemType Directory $aliasDir -Force | Out-Null
    $alias=Join-Path $aliasDir 'python.exe';[IO.File]::WriteAllText($alias,'SYNTHETIC ALIAS')
    $f.Plan.runtime_private.python_private=$alias;Write-APJSON (Join-Path $f.Report 'plan_private.json') $f.Plan
    Assert-APStops {Get-APPlanBinding $f.Root} 'non-alias file required'
    # 6: Interpreter bytes must match the original manifest.
    $f=New-APFixture;[IO.File]::WriteAllText($f.Python,'TAMPERED SYNTHETIC DATA')
    Assert-APStops {Get-APPlanBinding $f.Root} 'interpreter bytes differ'
    # 7: A changed manifest is not accepted as new authority.
    $f=New-APFixture;[IO.File]::WriteAllText($f.Manifest,'{}')
    Assert-APStops {Get-APPlanBinding $f.Root} 'manifest hash differs'
    # 8: Existing executable at the wrong destination must not be selected.
    $f=New-APFixture;$f.Plan.runtime_private.destination_private=Join-Path $f.Dir 'different destination'
    Write-APJSON (Join-Path $f.Report 'plan_private.json') $f.Plan
    Assert-APStops {Get-APPlanBinding $f.Root} 'interpreter location differs'
    # 9: A changed scope is rejected, not repaired or regenerated.
    $f=New-APFixture;$f.Plan.scope='unapproved';Write-APJSON (Join-Path $f.Report 'plan_private.json') $f.Plan
    Assert-APStops {Get-APPlanBinding $f.Root} 'scope or release differs'
    # 10: Actual whole handoff blocks CI before touching any local state or Python.
    $oldLocal=$env:LOCALAPPDATA
    try {
        $env:LOCALAPPDATA=Join-Path $AP_TestRoot 'never created'
        Assert-APStops { & $AP_Production } 'APPROVED FIT HANDOFF BLOCKED IN CI'
        Assert-AP (-not (Test-Path $env:LOCALAPPDATA)) 'CI handoff created local state.'
    } finally { $env:LOCALAPPDATA=$oldLocal }
    Write-Host 'NATIVE PREPARED FIT HANDOFF PASSED: 10 model-free cases; no Python/model operations.'
} finally {
    # Only this unique synthetic fixture directory is removed.
    Remove-Item -LiteralPath $AP_TestRoot -Recurse -Force -ErrorAction SilentlyContinue
}
