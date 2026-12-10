"""Build one preparation-only CMD; the optional load needs new local consent."""
import base64,hashlib,io,json,sys,textwrap,zipfile
import build_checkpoint_claim_windows_v4_9_2 as old

ROOT=old.ROOT
DIRECTORY=ROOT/'research/base_load_v4_11'
NAME='prepare_arabicprm_base_load_cause_windows_v4_11.cmd'
sys.path.insert(0,str(ROOT/'research/prm_arabic_english'))
import base_load_diagnostic_v4_11 as diagnostic


def contents():
    data={'approved_runtime_v4_9_2.pyz':old.payload(),
        **{n:(ROOT/'research/prm_arabic_english'/n).read_bytes() for n in diagnostic.FILES if n.endswith('.py')}}
    assert hashlib.sha256(data['approved_runtime_v4_9_2.pyz']).hexdigest()==diagnostic.evidence.CAPSULE
    release={'schema':'arabicprm-one-base-load-release-v4.11',
        'files':{n:hashlib.sha256(raw).hexdigest() for n,raw in data.items()},
        'model_loading_code':'unchanged pinned v4.9.2 import closure; only outer private exception capture is new',
        'operations':[diagnostic.OPERATION],'maximum_new_reservations':1,'automatic_retries':False}
    return release,data


def payload():
    release,data=contents();data=dict(data)
    data['release.json']=json.dumps(release,sort_keys=True,ensure_ascii=True,indent=2).encode()+b'\n'
    data['__main__.py']=b'import base_load_diagnostic_v4_11 as diagnostic\nraise SystemExit(diagnostic.main())\n'
    out=io.BytesIO()
    with zipfile.ZipFile(out,'w',compression=zipfile.ZIP_STORED) as z:
        for name,raw in sorted(data.items()):
            info=zipfile.ZipInfo(name,date_time=(1980,1,1,0,0,0));info.create_system=3;info.external_attr=0o600<<16
            z.writestr(info,raw)
    return out.getvalue()


def powershell():
    ps=old.powershell().decode('ascii')
    ps=ps.replace(hashlib.sha256(old.payload()).hexdigest(),hashlib.sha256(payload()).hexdigest())
    for a,b in (('ARABICPRM_CLAIM_PREP','ARABICPRM_BASE_CAUSE_PREP'),
        ('ARABICPRM-CLAIM-CAPSULE','ARABICPRM-BASE-CAUSE-CAPSULE'),
        ('Claim repair capsule','One-base-load preparation capsule'),
        ('CLAIM PREPARATION CAPSULE VERIFIED:','BASE LOAD PREPARATION CAPSULE VERIFIED:'),
        ('CLAIM PREPARATION BLOCKED IN CI','BASE LOAD PREPARATION BLOCKED IN CI'),
        ('ArabicPRM-claim-preparation-','ArabicPRM-one-base-load-preparation-'),
        ('preparation.pyz','one-base-load-preparation.pyz')):ps=ps.replace(a,b)
    return ps.encode('ascii')


def render():
    ps=powershell()
    lines=['@echo off','setlocal EnableExtensions DisableDelayedExpansion',
        'title ArabicPRM one-base-load diagnostic - PREPARATION ONLY',
        'echo Read-only preparation. No new model operation or approval is performed by double-clicking.',
        'echo Old claims, two spent reservations, checkpoint files and experiment scopes remain unchanged.',
        'set "ARABICPRM_BASE_CAUSE_PREP_SELF=%~f0"',
        '''powershell.exe -NoLogo -NoProfile -Command "$ErrorActionPreference='Stop'; try {$encoded=@(Get-Content -LiteralPath $env:ARABICPRM_BASE_CAUSE_PREP_SELF | ForEach-Object {if($_ -match '^rem ARABICPRM-BASE-CAUSE-PS ([A-Za-z0-9+/=]+)$'){$Matches[1]}}) -join ''; $bytes=[Convert]::FromBase64String($encoded);$hash=[Security.Cryptography.SHA256]::Create();try {$actual=[BitConverter]::ToString($hash.ComputeHash($bytes)).Replace('-','').ToLowerInvariant()}finally {$hash.Dispose()};if($actual -cne '@PS_HASH@'){throw 'One-base-load preparation PowerShell SHA256 mismatch; nothing executed.'};& ([scriptblock]::Create([Text.Encoding]::UTF8.GetString($bytes)));exit 0}catch {[Console]::Error.WriteLine($_.Exception.Message);exit 1}"'''.replace('@PS_HASH@',hashlib.sha256(ps).hexdigest()),
        'set "ARABICPRM_BASE_CAUSE_PREP_EXIT=%ERRORLEVEL%"',
        'if "%ARABICPRM_BASE_CAUSE_PREP_VERIFY_ONLY%"=="1" goto done',
        'if /i "%GITHUB_ACTIONS%"=="true" goto done',
        'echo Share ONLY the NEW share_status.json. Keep detailed logs, approvals and paths private.',
        'pause',':done','endlocal & exit /b %ARABICPRM_BASE_CAUSE_PREP_EXIT%']
    for marker,raw in (('PS',ps),('CAPSULE',payload())):
        lines+=['rem ARABICPRM-BASE-CAUSE-'+marker+' '+s for s in textwrap.wrap(base64.b64encode(raw).decode(),96)]
    assert max(map(len,lines))<8000
    return ('\r\n'.join(lines)+'\r\n').encode('ascii')


def build():
    DIRECTORY.mkdir(exist_ok=True)
    (DIRECTORY/'.gitattributes').write_text('* -text\n')
    release,_=contents();plan=diagnostic.proposal(release)
    for name,value in (('release.json',release),('proposal.json',plan)):
        (DIRECTORY/name).write_text(json.dumps(value,sort_keys=True,ensure_ascii=True,indent=2)+'\n')
    (DIRECTORY/'prepare_base_load_windows_v4_11.ps1').write_bytes(powershell())
    p=DIRECTORY/NAME;p.write_bytes(render())
    p.with_suffix('.cmd.sha256').write_text(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+NAME+'\n')
    print('Proposal SHA256:',diagnostic.digest(plan));print('Release SHA256:',diagnostic.digest(release));print('CMD SHA256:',hashlib.sha256(p.read_bytes()).hexdigest())
    return p


if __name__=='__main__':print(build())
