"""Package read-only host-memory/layout preparation; optional fit needs NEW consent."""
import base64
import hashlib
import io
import json
import sys
import textwrap
import zipfile
import build_base_load_diagnostic_windows_v4_11 as old

ROOT = old.ROOT
DIRECTORY = ROOT/'research/memory_fit_v4_12'
NAME = 'prepare_arabicprm_memory_fit_windows_v4_12.cmd'
sys.path.insert(0, str(ROOT/'research/prm_arabic_english'))
import memory_fit_v4_12 as diagnostic


def contents():
    data = {'approved_base_load_v4_11.pyz': old.payload(),
            'approved_runtime_v4_9_2.pyz': old.old.payload()}
    data.update({n: (ROOT/'research/prm_arabic_english'/n).read_bytes()
                 for n in diagnostic.FILES if n.endswith('.py')})
    release = {'schema': 'arabicprm-memory-fit-release-v4.12',
        'files': {n: hashlib.sha256(b).hexdigest() for n, b in data.items()},
        'maximum_new_reservations': 7, 'automatic_retries': False,
        'change': 'hash-bound meta mmap predicate only; original body/adapter/head/forward code reused'}
    return release, data


def payload():
    release, data = contents(); data = dict(data)
    del data['approved_runtime_v4_9_2.pyz']  # Already inside verified v4.11 capsule.
    data['release.json'] = (json.dumps(release, sort_keys=True, indent=2)+'\n').encode('ascii')
    data['__main__.py'] = b'import memory_fit_v4_12 as diagnostic\nraise SystemExit(diagnostic.main())\n'
    result = io.BytesIO()
    with zipfile.ZipFile(result, 'w', compression=zipfile.ZIP_STORED) as z:
        for name, raw in sorted(data.items()):
            info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.create_system = 3; info.external_attr = 0o600 << 16
            z.writestr(info, raw)
    return result.getvalue()


def powershell():
    ps = old.powershell().decode('ascii')
    ps = ps.replace(hashlib.sha256(old.payload()).hexdigest(), hashlib.sha256(payload()).hexdigest())
    for a, b in (('ARABICPRM_BASE_CAUSE_PREP', 'ARABICPRM_MEMORY_PREP'),
        ('ARABICPRM-BASE-CAUSE', 'ARABICPRM-MEMORY'),
        ('One-base-load preparation', 'Memory-fit preparation'),
        ('BASE LOAD PREPARATION', 'MEMORY FIT PREPARATION'),
        ('one-base-load-preparation', 'memory-fit-preparation')):
        ps = ps.replace(a, b)
    return ps.encode('ascii')


def render():
    ps = powershell()
    lines = ['@echo off', 'setlocal EnableExtensions DisableDelayedExpansion',
        'title ArabicPRM host memory and loading repair - PREPARATION ONLY',
        'echo Read-only RAM, commit and ZIP metadata checks. Zero model operations; no approval created.',
        'echo Original checkpoints, installed packages and all closed claims stay unchanged.',
        'set "ARABICPRM_MEMORY_PREP_SELF=%~f0"',
        '''powershell.exe -NoLogo -NoProfile -Command "$ErrorActionPreference='Stop'; try {$encoded=@(Get-Content -LiteralPath $env:ARABICPRM_MEMORY_PREP_SELF | ForEach-Object {if($_ -match '^rem ARABICPRM-MEMORY-PS ([A-Za-z0-9+/=]+)$'){$Matches[1]}}) -join ''; $bytes=[Convert]::FromBase64String($encoded);$hash=[Security.Cryptography.SHA256]::Create();try {$actual=[BitConverter]::ToString($hash.ComputeHash($bytes)).Replace('-','').ToLowerInvariant()}finally {$hash.Dispose()};if($actual -cne '@PS_HASH@'){throw 'Memory-fit preparation PowerShell SHA256 mismatch; nothing executed.'};& ([scriptblock]::Create([Text.Encoding]::UTF8.GetString($bytes)));exit 0}catch {[Console]::Error.WriteLine($_.Exception.Message);exit 1}"'''.replace('@PS_HASH@', hashlib.sha256(ps).hexdigest()),
        'set "ARABICPRM_MEMORY_PREP_EXIT=%ERRORLEVEL%"',
        'if "%ARABICPRM_MEMORY_PREP_VERIFY_ONLY%"=="1" goto done',
        'if /i "%GITHUB_ACTIONS%"=="true" goto done',
        'echo Share ONLY the NEW share_status.json. Keep approvals, detailed reports and logs private.',
        'pause', ':done', 'endlocal & exit /b %ARABICPRM_MEMORY_PREP_EXIT%']
    for marker, raw in (('PS', ps), ('CAPSULE', payload())):
        lines += ['rem ARABICPRM-MEMORY-'+marker+' '+part
                  for part in textwrap.wrap(base64.b64encode(raw).decode('ascii'), 96)]
    assert max(map(len, lines)) < 8000
    return ('\r\n'.join(lines)+'\r\n').encode('ascii')


def build():
    DIRECTORY.mkdir(exist_ok=True)
    (DIRECTORY/'.gitattributes').write_text('* -text\n')
    release, _ = contents(); plan = diagnostic.proposal(release)
    for name, value in (('release.json', release), ('proposal.json', plan)):
        (DIRECTORY/name).write_text(json.dumps(value, sort_keys=True, indent=2)+'\n')
    (DIRECTORY/'prepare_memory_fit_windows_v4_12.ps1').write_bytes(powershell())
    p = DIRECTORY/NAME; p.write_bytes(render())
    p.with_suffix('.cmd.sha256').write_text(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+NAME+'\n')
    print('Plan SHA256:', diagnostic.digest(plan)); print('Release SHA256:', diagnostic.digest(release))
    print('Launcher SHA256:', hashlib.sha256(p.read_bytes()).hexdigest())
    return p


if __name__ == '__main__': print(build())
