"""One read-only launcher; embeds the unchanged approved reader dependencies."""
import base64,hashlib,io,json,textwrap,zipfile
import build_checkpoint_claim_windows_v4_9_2 as old

ROOT=old.ROOT
DIRECTORY=ROOT/'research/fit_failure_v4_10'
NAME='inspect_arabicprm_fit_failure_windows_v4_10.cmd'


def payload():
    runtime=old.payload()
    assert hashlib.sha256(runtime).hexdigest()=='ec8f69159bbe6d16d88cdf4f4c3d8c97f8138477d298d7b0147b7628ff5a2783'
    data={'approved_runtime_v4_9_2.pyz':runtime,
        'fit_failure_evidence_v4_10.py':(ROOT/'research/prm_arabic_english/fit_failure_evidence_v4_10.py').read_bytes(),
        '__main__.py':b'import fit_failure_evidence_v4_10 as review\nraise SystemExit(review.main())\n'}
    out=io.BytesIO()
    with zipfile.ZipFile(out,'w',compression=zipfile.ZIP_STORED) as z:
        for n,b in sorted(data.items()):
            i=zipfile.ZipInfo(n,date_time=(1980,1,1,0,0,0));i.create_system=3;i.external_attr=0o600<<16
            z.writestr(i,b)
    return out.getvalue()


def powershell():
    ps=old.powershell().decode('ascii')
    ps=ps.replace(hashlib.sha256(old.payload()).hexdigest(),hashlib.sha256(payload()).hexdigest())
    for a,b in (('ARABICPRM_CLAIM_PREP','ARABICPRM_FIT_ERROR'),('ARABICPRM-CLAIM-CAPSULE','ARABICPRM-ERROR-CAPSULE'),
        ('Claim repair capsule','Read-only error capsule'),('CLAIM PREPARATION CAPSULE VERIFIED:','READONLY ERROR CAPSULE VERIFIED:'),
        ('CLAIM PREPARATION BLOCKED IN CI','READONLY ERROR REVIEW BLOCKED IN CI'),
        ('ArabicPRM-claim-preparation-','ArabicPRM-retained-error-'),('preparation.pyz','readonly-error-review.pyz'),
        ('Preparation exit code:','Read-only review exit code:'),('Preparation stopped.','Read-only inspection stopped.')):
        ps=ps.replace(a,b)
    return ps.encode('ascii')


def render():
    ps=powershell();raw=payload()
    lines=['@echo off','setlocal EnableExtensions DisableDelayedExpansion',
        'title ArabicPRM retained fit failure - READ ONLY',
        'echo Reading existing CLOSED failure records only. No model imports, loads, scoring, downloads or retries.',
        'echo Existing claims, approvals, ledgers and checkpoints remain unchanged.',
        'set "ARABICPRM_FIT_ERROR_SELF=%~f0"',
        '''powershell.exe -NoLogo -NoProfile -Command "$ErrorActionPreference='Stop'; try { $encoded=@(Get-Content -LiteralPath $env:ARABICPRM_FIT_ERROR_SELF | ForEach-Object { if($_ -match '^rem ARABICPRM-ERROR-PS ([A-Za-z0-9+/=]+)$'){$Matches[1]} }) -join ''; $bytes=[Convert]::FromBase64String($encoded); $hash=[Security.Cryptography.SHA256]::Create(); try {$actual=[BitConverter]::ToString($hash.ComputeHash($bytes)).Replace('-','').ToLowerInvariant()} finally {$hash.Dispose()}; if($actual -cne '@PS_HASH@'){throw 'Read-only error PowerShell SHA256 mismatch; nothing executed.'}; & ([scriptblock]::Create([Text.Encoding]::UTF8.GetString($bytes))); exit 0 } catch { [Console]::Error.WriteLine($_.Exception.Message); exit 1 }"'''.replace('@PS_HASH@',hashlib.sha256(ps).hexdigest()),
        'set "ARABICPRM_FIT_ERROR_EXIT=%ERRORLEVEL%"',
        'if "%ARABICPRM_FIT_ERROR_VERIFY_ONLY%"=="1" goto done',
        'if /i "%GITHUB_ACTIONS%"=="true" goto done',
        'echo Share ONLY the new share_status.json. Keep original logs, paths and private reports local.',
        'pause',':done','endlocal & exit /b %ARABICPRM_FIT_ERROR_EXIT%']
    for marker,content in (('PS',ps),('CAPSULE',raw)):
        lines+=['rem ARABICPRM-ERROR-'+marker+' '+x for x in textwrap.wrap(base64.b64encode(content).decode(),96)]
    assert max(map(len,lines))<8000
    return ('\r\n'.join(lines)+'\r\n').encode('ascii')


def build():
    DIRECTORY.mkdir(exist_ok=True)
    (DIRECTORY/'.gitattributes').write_text('* -text\n')
    (DIRECTORY/'inspect_fit_failure_windows_v4_10.ps1').write_bytes(powershell())
    p=DIRECTORY/NAME;p.write_bytes(render())
    p.with_suffix('.cmd.sha256').write_text(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+NAME+'\n')
    return p


if __name__=='__main__':print(build())
