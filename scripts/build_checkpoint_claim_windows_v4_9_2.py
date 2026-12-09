"""Preparation-only capsule for the strict v4.9.2 claim contract; old releases frozen."""
import base64
import hashlib
import io
import json
from pathlib import Path
import textwrap
import zipfile
import build_checkpoint_wheel_windows_v4_9_1 as old

ROOT=old.ROOT
DIRECTORY=ROOT/'research/checkpoint_claim_v4_9_2'
NAME='prepare_arabicprm_checkpoint_fit_windows_v4_9_2.cmd'


def source_data():
    data=old.source_data()
    data['checkpoint_wheel_release.json']=(old.DIRECTORY/'checkpoint_wheel_release.json').read_bytes()
    for name in ('checkpoint_claim_contract_v4_9_2.py','checkpoint_fit_v4_9_2.py','checkpoint_fit_worker_v4_9_2.py'):
        data[name]=(ROOT/'research/prm_arabic_english'/name).read_bytes()
    return data


def release(data):
    return {'schema':'arabicprm-checkpoint-claim-release-v4.9.2',
        'files':{n:hashlib.sha256(b).hexdigest() for n,b in sorted(data.items())}}


def payload():
    data=source_data()
    data['checkpoint_claim_release.json']=json.dumps(release(data),sort_keys=True,indent=2).encode()+b'\n'
    data['__main__.py']=b'import checkpoint_fit_v4_9_2\nraise SystemExit(checkpoint_fit_v4_9_2.main())\n'
    out=io.BytesIO()
    with zipfile.ZipFile(out,'w',compression=zipfile.ZIP_STORED) as z:
        for n,b in sorted(data.items()):
            i=zipfile.ZipInfo(n,date_time=(1980,1,1,0,0,0));i.create_system=3;i.external_attr=0o600<<16
            z.writestr(i,b)
    return out.getvalue()


def powershell():
    # Reuse the native-5.1-tested discovery implementation, not an array-valued Source call.
    prior=(ROOT/'research/prepared_fit_handoff_v4_9_1/execute_prepared_fit_windows_v4_9_1.ps1').read_text()
    start=prior.index('    function Test-APExecutablePath(')
    end=prior.index('    $AP_CmdHash = ',start)
    functions=prior[start:end]
    template=r'''& {
    $ErrorActionPreference = 'Stop'
    $AP_Encoded = @(Get-Content -LiteralPath $env:ARABICPRM_CLAIM_PREP_SELF | ForEach-Object {
        if ($_ -match '^rem ARABICPRM-CLAIM-CAPSULE ([A-Za-z0-9+/=]+)$') { $Matches[1] }
    }) -join ''
    $AP_Bytes = [Convert]::FromBase64String($AP_Encoded)
    $AP_Hash = [Security.Cryptography.SHA256]::Create()
    try { $AP_Actual = [BitConverter]::ToString($AP_Hash.ComputeHash($AP_Bytes)).Replace('-','').ToLowerInvariant() }
    finally { $AP_Hash.Dispose() }
    if ($AP_Actual -cne '@CAPSULE_HASH@') { throw 'Claim repair capsule SHA256 mismatch; nothing executed.' }
    if ($env:ARABICPRM_CLAIM_PREP_VERIFY_ONLY -eq '1') {
        Write-Host 'CLAIM PREPARATION CAPSULE VERIFIED: exact bytes; zero model operations.'
        return
    }
    if ($env:CI -or $env:GITHUB_ACTIONS) { throw 'CLAIM PREPARATION BLOCKED IN CI; zero model operations.' }
@FUNCTIONS@
    $AP_Paths = @(Get-APInterpreterPaths)
    $AP_Python = Find-APBootstrapPython -AP_Paths $AP_Paths
    if (-not $AP_Python) { throw 'Existing Python 3.11+ required; nothing installed.' }
    $AP_Directory = Join-Path $env:TEMP ('ArabicPRM-claim-preparation-' + [guid]::NewGuid().ToString('N'))
    if (Test-Path -LiteralPath $AP_Directory) { throw 'Existing destination rejected.' }
    New-Item -ItemType Directory -Path $AP_Directory | Out-Null
    $AP_Capsule = Join-Path $AP_Directory 'preparation.pyz'
    [IO.File]::WriteAllBytes($AP_Capsule,$AP_Bytes)
    & $AP_Python -I -S -B $AP_Capsule
    $AP_Exit = $LASTEXITCODE
    Write-Host "Preparation exit code: $AP_Exit. Preserve every report and claim."
    if ($AP_Exit -ne 0) { throw 'Preparation stopped. No automatic retry; share only the new share_status.json.' }
}
'''
    return template.replace('@FUNCTIONS@',functions.rstrip()).replace('@CAPSULE_HASH@',hashlib.sha256(payload()).hexdigest()).encode('ascii')


def render():
    ps=powershell();raw=payload()
    # Native bootstrap verifies the full embedded PowerShell before parsing it.
    lines=['@echo off','setlocal EnableExtensions DisableDelayedExpansion',
        'title ArabicPRM v4.9.2 strict claim repair preparation',
        'echo Read-only verification of CLOSED v4.9.1 failure; NEW plan preparation only.',
        'echo No model operations, approvals, budgets, installs, downloads or old-claim changes.',
        'set "ARABICPRM_CLAIM_PREP_SELF=%~f0"',
        '''powershell.exe -NoLogo -NoProfile -Command "$ErrorActionPreference='Stop'; try { $encoded=@(Get-Content -LiteralPath $env:ARABICPRM_CLAIM_PREP_SELF | ForEach-Object { if($_ -match '^rem ARABICPRM-CLAIM-PS ([A-Za-z0-9+/=]+)$'){$Matches[1]} }) -join ''; $bytes=[Convert]::FromBase64String($encoded); $hash=[Security.Cryptography.SHA256]::Create(); try {$actual=[BitConverter]::ToString($hash.ComputeHash($bytes)).Replace('-','').ToLowerInvariant()} finally {$hash.Dispose()}; if($actual -cne '@PS_HASH@'){throw 'Claim preparation PowerShell SHA256 mismatch; nothing executed.'}; & ([scriptblock]::Create([Text.Encoding]::UTF8.GetString($bytes))); exit 0 } catch { [Console]::Error.WriteLine($_.Exception.Message); exit 1 }"'''.replace('@PS_HASH@',hashlib.sha256(ps).hexdigest()),
        'set "ARABICPRM_CLAIM_PREP_EXIT=%ERRORLEVEL%"',
        'if "%ARABICPRM_CLAIM_PREP_VERIFY_ONLY%"=="1" goto done',
        'if /i "%GITHUB_ACTIONS%"=="true" goto done',
        'echo Share ONLY the new share_status.json. Keep private reports, approvals and logs local.',
        'pause',':done','endlocal & exit /b %ARABICPRM_CLAIM_PREP_EXIT%']
    for marker,content in (('PS',ps),('CAPSULE',raw)):
        lines+=['rem ARABICPRM-CLAIM-'+marker+' '+x for x in textwrap.wrap(base64.b64encode(content).decode(),96)]
    if max(map(len,lines))>=8000:raise ValueError('CMD line too long')
    return ('\r\n'.join(lines)+'\r\n').encode('ascii')


def build():
    DIRECTORY.mkdir(exist_ok=True)
    (DIRECTORY/'checkpoint_claim_release.json').write_text(json.dumps(release(source_data()),sort_keys=True,indent=2)+'\n',encoding='ascii',newline='\n')
    (DIRECTORY/'prepare_fit_windows_v4_9_2.ps1').write_bytes(powershell())
    raw=render();p=DIRECTORY/NAME;p.write_bytes(raw)
    p.with_suffix('.cmd.sha256').write_text(hashlib.sha256(raw).hexdigest()+'  '+NAME+'\n',encoding='ascii',newline='\n')
    return raw


if __name__=='__main__':print(NAME,hashlib.sha256(build()).hexdigest())
