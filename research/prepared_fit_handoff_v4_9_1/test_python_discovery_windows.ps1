# Native fixture tests only; no real Python, model, approval or experiment is invoked.
$ErrorActionPreference = 'Stop'
if (-not $env:CI -or -not $env:GITHUB_ACTIONS -or $PSVersionTable.PSVersion.Major -ne 5 -or $PSVersionTable.PSVersion.Minor -ne 1) {
    throw 'These fixtures require CI and native Windows PowerShell 5.1.'
}
$AP_TestRoot = Join-Path $env:RUNNER_TEMP ('ap discovery fixtures '+[guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $AP_TestRoot | Out-Null
$AP_OldPath = $env:PATH
try {
    $AP_Production = Join-Path $PSScriptRoot 'execute_prepared_fit_windows_v4_9_1.ps1'
    $AP_Tokens = $null; $AP_Errors = $null
    $AP_Ast = [Management.Automation.Language.Parser]::ParseFile($AP_Production,[ref]$AP_Tokens,[ref]$AP_Errors)
    if ($AP_Errors.Count) { throw ($AP_Errors | Out-String) }
    $AP_Names = @('Test-APExecutablePath','Get-APInterpreterPaths','Find-APBootstrapPython')
    $AP_Functions = @($AP_Ast.FindAll({ param($node)
        $node -is [Management.Automation.Language.FunctionDefinitionAst] -and $AP_Names -contains $node.Name
    },$true))
    if ($AP_Functions.Count -ne 3) { throw 'Production discovery functions missing or duplicated.' }
    foreach ($AP_Function in $AP_Functions) { . ([scriptblock]::Create($AP_Function.Extent.Text)) }

    $AP_Template = Join-Path $AP_TestRoot 'fixture-template.exe'
    Add-Type -OutputAssembly $AP_Template -OutputType ConsoleApplication -TypeDefinition @'
using System;
using System.IO;
using System.Reflection;
public class DiscoveryFixture {
    public static int Main(string[] args) {
        string dir = Path.GetDirectoryName(Assembly.GetExecutingAssembly().Location);
        File.AppendAllText(Path.Combine(dir,"calls.txt"), string.Join("|",args)+Environment.NewLine);
        if (args.Length == 1 && args[0] == "-0p") {
            int status = int.Parse(File.ReadAllText(Path.Combine(dir,"launcher_exit.txt")));
            if (status != 0) { Console.Error.WriteLine("Synthetic optional launcher failure"); return status; }
            foreach (string line in File.ReadAllLines(Path.Combine(dir,"reply.txt"))) Console.WriteLine(line);
            return 0;
        }
        if (args.Length == 5 && args[0] == "-I" && args[1] == "-S" && args[2] == "-B" && args[3] == "-c") {
            return int.Parse(File.ReadAllText(Path.Combine(dir,"probe_exit.txt")));
        }
        return 99;
    }
}
'@
    function New-APFixture([string]$Folder,[string]$Name,[int]$LauncherExit=0,[int]$ProbeExit=0) {
        $dir = Join-Path $AP_TestRoot $Folder
        New-Item -ItemType Directory -Path $dir -Force | Out-Null
        $exe = Join-Path $dir $Name
        Copy-Item -LiteralPath $AP_Template -Destination $exe
        [IO.File]::WriteAllText((Join-Path $dir 'launcher_exit.txt'),[string]$LauncherExit)
        [IO.File]::WriteAllText((Join-Path $dir 'probe_exit.txt'),[string]$ProbeExit)
        [IO.File]::WriteAllText((Join-Path $dir 'reply.txt'),'')
        return [pscustomobject]@{ Exe=$exe; Dir=$dir }
    }
    function Assert-AP([bool]$Condition,[string]$Message) { if (-not $Condition) { throw $Message } }
    function Clear-APCalls($Fixture) {
        $path = Join-Path $Fixture.Dir 'calls.txt'
        if (Test-Path -LiteralPath $path) { Remove-Item -LiteralPath $path }
    }
    function Count-APCalls($Fixture) {
        $path = Join-Path $Fixture.Dir 'calls.txt'
        if (Test-Path -LiteralPath $path) { return @([IO.File]::ReadAllLines($path)).Count }
        return 0
    }
    $AP_Good = New-APFixture 'good Python with spaces' 'python.exe'
    $AP_Second = New-APFixture 'second Python with spaces' 'python.exe'
    $AP_OldPython = New-APFixture 'old Python with spaces' 'python.exe' 0 1
    $AP_FirstLauncher = New-APFixture 'first launcher with spaces' 'py.exe'
    $AP_SecondLauncher = New-APFixture 'second launcher with spaces' 'py.exe'
    $AP_FailedLauncher = New-APFixture 'failed launcher with spaces' 'py.exe' 7
    $AP_Alias = New-APFixture 'Microsoft\WindowsApps' 'py.exe'
    $AP_AliasPython = New-APFixture 'Microsoft\WindowsApps' 'python.exe'
    [IO.File]::WriteAllLines((Join-Path $AP_FirstLauncher.Dir 'reply.txt'),@(' -V:3.11 * '+$AP_Good.Exe))
    [IO.File]::WriteAllLines((Join-Path $AP_SecondLauncher.Dir 'reply.txt'),@(' -V:3.12 '+$AP_Second.Exe))

    # 1. Actual Get-Command with zero py.exe matches; direct interpreter survives.
    $env:PATH = $AP_Good.Dir
    $AP_Result = @(Get-APInterpreterPaths -AP_FallbackPaths @())
    Assert-AP ($AP_Result.Count -eq 1 -and $AP_Result[0] -eq $AP_Good.Exe) 'Zero-launcher discovery lost direct Python.'

    # 2. Explicit null output is distinct from one command and remains harmless.
    $AP_Result = @(Get-APInterpreterPaths -AP_CommandResolver { param($name) $null } -AP_FallbackPaths @($AP_Good.Exe))
    Assert-AP ($AP_Result.Count -eq 1 -and $AP_Result[0] -eq $AP_Good.Exe) 'Null command results broke fallback.'

    # 3. One real harmless fixture executable, with spaces in both paths.
    $env:PATH = $AP_FirstLauncher.Dir
    Clear-APCalls $AP_FirstLauncher
    $AP_Result = @(Get-APInterpreterPaths -AP_FallbackPaths @())
    Assert-AP ($AP_Result.Count -eq 1 -and $AP_Result[0] -eq $AP_Good.Exe) 'Single launcher/path-with-spaces discovery failed.'
    Assert-AP ((Count-APCalls $AP_FirstLauncher) -eq 1) 'Single launcher was not called exactly once.'

    # 4. Reproduce actual multiple ApplicationInfo.Source results, including WindowsApps.
    $env:PATH = @($AP_FirstLauncher.Dir,$AP_Alias.Dir,$AP_SecondLauncher.Dir) -join ';'
    $AP_Commands = @(Get-Command py.exe -All -CommandType Application)
    Assert-AP ($AP_Commands.Count -ge 3) 'Multiple-launcher fixture did not reproduce Get-Command array.'
    foreach ($item in @($AP_FirstLauncher,$AP_SecondLauncher,$AP_Alias)) { Clear-APCalls $item }
    $AP_Result = @(Get-APInterpreterPaths -AP_FallbackPaths @())
    Assert-AP ($AP_Result.Count -eq 2 -and $AP_Result -contains $AP_Good.Exe -and $AP_Result -contains $AP_Second.Exe) 'Multiple launchers were combined or lost.'
    Assert-AP ((Count-APCalls $AP_FirstLauncher) -eq 1 -and (Count-APCalls $AP_SecondLauncher) -eq 1) 'Launchers must be invoked individually once.'
    Assert-AP ((Count-APCalls $AP_Alias) -eq 0) 'WindowsApps alias was invoked.'
    Assert-AP (-not (Test-APExecutablePath ($AP_Alias.Exe.Replace('\','/')))) 'Forward-slash WindowsApps alias was accepted.'

    # 5. Native optional launcher failure must not prevent subsequent valid metadata.
    $env:PATH = @($AP_FailedLauncher.Dir,$AP_FirstLauncher.Dir) -join ';'
    Clear-APCalls $AP_FailedLauncher; Clear-APCalls $AP_FirstLauncher
    $AP_Result = @(Get-APInterpreterPaths -AP_FallbackPaths @())
    Assert-AP ($AP_Result.Count -eq 1 -and $AP_Result[0] -eq $AP_Good.Exe) 'Failed optional launcher blocked valid launcher.'
    Assert-AP ((Count-APCalls $AP_FailedLauncher) -eq 1 -and (Count-APCalls $AP_FirstLauncher) -eq 1) 'Optional discovery retried or skipped a launcher.'
    Assert-AP ($ErrorActionPreference -eq 'Stop') 'Optional discovery changed outer error policy.'

    # 6. Missing command or missing executable preserves valid fallback candidates.
    $AP_Result = @(Get-APInterpreterPaths -AP_CommandResolver { param($name) throw 'Synthetic CommandNotFoundException' } -AP_FallbackPaths @($AP_Good.Exe))
    Assert-AP ($AP_Result.Count -eq 1 -and $AP_Result[0] -eq $AP_Good.Exe) 'Missing launcher lookup broke fallback.'
    $AP_Missing = Join-Path $AP_TestRoot 'missing launcher\py.exe'
    $AP_Result = @(Get-APInterpreterPaths -AP_CommandResolver { param($name) [pscustomobject]@{Source=$AP_Missing} } -AP_FallbackPaths @($AP_Good.Exe))
    Assert-AP ($AP_Result.Count -eq 1 -and $AP_Result[0] -eq $AP_Good.Exe) 'Missing executable broke fallback.'

    # 7. Deduplicate real launcher paths; malformed vector Source values never reach &.
    Clear-APCalls $AP_FirstLauncher
    $AP_Result = @(Get-APInterpreterPaths -AP_CommandResolver { param($name)
        if ($name -eq 'py.exe') {
            [pscustomobject]@{Source=$AP_FirstLauncher.Exe}
            [pscustomobject]@{Source=$AP_FirstLauncher.Exe}
            [pscustomobject]@{Source=@($AP_FirstLauncher.Exe,$AP_SecondLauncher.Exe)}
        }
    } -AP_FallbackPaths @())
    Assert-AP ($AP_Result.Count -eq 1 -and (Count-APCalls $AP_FirstLauncher) -eq 1) 'Duplicate/vector source paths were invoked incorrectly.'

    # 8. Probe one existing interpreter path at a time; continue after failed version probe.
    foreach ($item in @($AP_Good,$AP_OldPython,$AP_AliasPython)) { Clear-APCalls $item }
    $AP_Selected = Find-APBootstrapPython -AP_Paths @($AP_AliasPython.Exe,$AP_Missing,$AP_OldPython.Exe,$AP_Good.Exe)
    Assert-AP ($AP_Selected -is [string] -and $AP_Selected -eq $AP_Good.Exe) 'Bootstrap did not return one valid scalar interpreter.'
    Assert-AP ((Count-APCalls $AP_AliasPython) -eq 0 -and (Count-APCalls $AP_OldPython) -eq 1 -and (Count-APCalls $AP_Good) -eq 1) 'Bootstrap invoked an alias, combined paths, or stopped too early.'
    Assert-AP ($ErrorActionPreference -eq 'Stop') 'Bootstrap changed outer error policy.'
    Write-Host 'NATIVE PYTHON DISCOVERY REGRESSIONS PASSED: 8 cases; zero real Python/model operations.'
} finally {
    $env:PATH = $AP_OldPath
    # This uniquely named directory contains only synthetic fixture executables/logs.
    Remove-Item -LiteralPath $AP_TestRoot -Recurse -Force -ErrorAction SilentlyContinue
}
