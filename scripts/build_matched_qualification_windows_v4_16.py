"""Reproducible preparation-only wrapper; no GPU operation on double click."""
import base64
import hashlib
import io
import json
import sys
import textwrap
import zipfile
import build_attention_repair_windows_v4_15 as old

ROOT = old.ROOT
DIRECTORY = ROOT/'research/matched_qualification_v4_16'
NAME = 'prepare_arabicprm_matched_qualification_windows_v4_16.cmd'
sys.path.insert(0, str(ROOT/'research/prm_arabic_english'))
import matched_qualification_v4_16 as diagnostic


def contents():
    data = {'approved_attention_repair_v4_15.pyz': old.payload()}
    data['retained_success_evidence.json'] = (DIRECTORY/'retained_success_evidence.json').read_bytes()
    data.update({n: (ROOT/'research/prm_arabic_english'/n).read_bytes()
                 for n in diagnostic.FILES if n.endswith('.py')})
    release = {'schema': 'arabicprm-matched-qualification-release-v4.16',
        'files': {n: hashlib.sha256(b).hexdigest() for n, b in data.items()},
        'maximum_new_reservations': 7, 'automatic_retries': False,
        'arithmetic_change_from_v4_15': False, 'attention_component_sha256': data['attention_scores_v4_15.py'] and hashlib.sha256(data['attention_scores_v4_15.py']).hexdigest(),
        'change': 'matched base/original and adapted A002/H002, 32/1024 each; unchanged v4.15 attention; inactive seven-reservation qualification'}
    return release, data


def payload():
    release, data = contents(); data = dict(data)
    data['release.json'] = (json.dumps(release, sort_keys=True, indent=2)+'\n').encode('ascii')
    data['__main__.py'] = b'import matched_qualification_v4_16 as diagnostic\nraise SystemExit(diagnostic.main())\n'
    result = io.BytesIO()
    with zipfile.ZipFile(result, 'w', compression=zipfile.ZIP_STORED) as archive:
        for name, raw in sorted(data.items()):
            item = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            item.create_system = 3; item.external_attr = 0o600 << 16
            archive.writestr(item, raw)
    return result.getvalue()


def powershell():
    ps = old.powershell().decode('ascii')
    ps = ps.replace(hashlib.sha256(old.payload()).hexdigest(), hashlib.sha256(payload()).hexdigest())
    for a, b in (('ARABICPRM_ATTENTION_REPAIR_PREP', 'ARABICPRM_MATCHED_QUALIFICATION_PREP'),
        ('ARABICPRM-ATTENTION-REPAIR', 'ARABICPRM-MATCHED-QUALIFICATION'), ('Attention-repair preparation', 'Matched-qualification preparation'),
        ('ATTENTION REPAIR PREPARATION', 'MATCHED QUALIFICATION PREPARATION'), ('attention-repair-preparation', 'matched-qualification-preparation')):
        ps = ps.replace(a, b)
    return ps.encode('ascii')


def render():
    ps = powershell()
    lines = ['@echo off', 'setlocal EnableExtensions DisableDelayedExpansion',
        'title ArabicPRM matched qualification - READ ONLY PREPARATION',
        'echo Read-only successful receipt and matched head-byte checks. No model operations or approval.',
        'echo The successful v4.15 claim and all spent reservations, checkpoint bytes and original releases stay unchanged.',
        'set "ARABICPRM_MATCHED_QUALIFICATION_PREP_SELF=%~f0"',
        '''powershell.exe -NoLogo -NoProfile -Command "$ErrorActionPreference='Stop'; try {$encoded=@(Get-Content -LiteralPath $env:ARABICPRM_MATCHED_QUALIFICATION_PREP_SELF | ForEach-Object {if($_ -match '^rem ARABICPRM-MATCHED-QUALIFICATION-PS ([A-Za-z0-9+/=]+)$'){$Matches[1]}}) -join ''; $bytes=[Convert]::FromBase64String($encoded);$hash=[Security.Cryptography.SHA256]::Create();try {$actual=[BitConverter]::ToString($hash.ComputeHash($bytes)).Replace('-','').ToLowerInvariant()}finally {$hash.Dispose()};if($actual -cne '@PS_HASH@'){throw 'Matched-qualification preparation PowerShell SHA256 mismatch; nothing executed.'};& ([scriptblock]::Create([Text.Encoding]::UTF8.GetString($bytes)));exit 0}catch {[Console]::Error.WriteLine($_.Exception.Message);exit 1}"'''.replace('@PS_HASH@', hashlib.sha256(ps).hexdigest()),
        'set "ARABICPRM_MATCHED_QUALIFICATION_PREP_EXIT=%ERRORLEVEL%"',
        'if "%ARABICPRM_MATCHED_QUALIFICATION_PREP_VERIFY_ONLY%"=="1" goto done',
        'if /i "%GITHUB_ACTIONS%"=="true" goto done',
        'echo Share ONLY the NEW share_status.json. Keep detailed tensor/head evidence and approvals private.',
        'pause', ':done', 'endlocal & exit /b %ARABICPRM_MATCHED_QUALIFICATION_PREP_EXIT%']
    for marker, raw in (('PS', ps), ('CAPSULE', payload())):
        lines += ['rem ARABICPRM-MATCHED-QUALIFICATION-'+marker+' '+part
                  for part in textwrap.wrap(base64.b64encode(raw).decode('ascii'), 96)]
    assert max(map(len, lines)) < 8000
    return ('\r\n'.join(lines)+'\r\n').encode('ascii')


def build():
    DIRECTORY.mkdir(exist_ok=True); (DIRECTORY/'.gitattributes').write_text('* -text\n')
    release, _ = contents(); plan = diagnostic.proposal(release)
    for name, value in (('release.json', release), ('proposal.json', plan)):
        (DIRECTORY/name).write_text(json.dumps(value, sort_keys=True, indent=2)+'\n')
    (DIRECTORY/'prepare_matched_qualification_windows_v4_16.ps1').write_bytes(powershell())
    target = DIRECTORY/NAME; target.write_bytes(render())
    target.with_suffix('.cmd.sha256').write_text(hashlib.sha256(target.read_bytes()).hexdigest()+'  '+NAME+'\n')
    print('Plan SHA256:', diagnostic.digest(plan)); print('Release SHA256:', diagnostic.digest(release))
    print('Launcher SHA256:', hashlib.sha256(target.read_bytes()).hexdigest()); return target


if __name__ == '__main__': print(build())
