"""Inspect the exact approved wheel as ZIP data; never install/import its code."""
import argparse
import ast
import base64
import csv
import hashlib
import io
import json
from pathlib import Path
import urllib.request
import zipfile

ROOT=Path(__file__).resolve().parents[1]
EVIDENCE=ROOT/'research/checkpoint_wheel_v4_9_1'
LOCK_SHA='572cfb6922df24b9eefd9f3be477ba0966238f1d70bedd68dca4e43142e7e994'


def approved():
    raw=(ROOT/'research/runtime_setup_v4_5/wheel_lock.json').read_bytes()
    if hashlib.sha256(raw).hexdigest()!=LOCK_SHA:raise ValueError('Approved lock changed')
    return next(x for x in json.loads(raw)['wheels'] if x['name']=='bitsandbytes')


def audit(wheel):
    entry=approved();path=Path(wheel)
    if path.stat().st_size!=entry['download_bytes'] or hashlib.sha256(path.read_bytes()).hexdigest()!=entry['sha256']:
        raise ValueError('Approved wheel size/hash mismatch; do not inspect substitutes')
    with zipfile.ZipFile(path) as z:
        member='bitsandbytes/backends/utils.py';raw=z.read(member)
        rows=[r for r in csv.reader(io.StringIO(z.read('bitsandbytes-0.48.2.dist-info/RECORD').decode())) if r[0]==member]
        expected='sha256='+base64.urlsafe_b64encode(hashlib.sha256(raw).digest()).decode().rstrip('=')
        if rows!=[[member,expected,str(len(raw))]]:raise ValueError('Wheel RECORD mismatch')
    if raw!=(EVIDENCE/'evidence/bnb_0482_windows_wheel_utils.py').read_bytes():raise ValueError('Wheel source fixture differs')
    git=(ROOT/'research/gpu_fit_startup_v4_7_2/evidence/bnb_0482_backend_utils.py').read_bytes()
    report={'schema':'arabicprm-approved-wheel-source-evidence-v4.9.1','approved_lock_sha256':LOCK_SHA,
        'wheel':{k:entry[k] for k in ['name','version','filename','sha256','url','download_bytes']},
        'member':{'path':member,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),
            'record_hash':expected,'record_size':str(len(raw)),'crlf_count':raw.count(b'\r\n'),
            'bare_lf_count':raw.count(b'\n')-raw.count(b'\r\n'),'utf8_bom':raw.startswith(b'\xef\xbb\xbf')},
        'git_comparison':{'revision':'b48ecdb3c7fe7bc0c467a015177258b35dfbc3ce',
            'bytes':len(git),'sha256':hashlib.sha256(git).hexdigest(),'crlf_count':git.count(b'\r\n'),
            'bare_lf_count':git.count(b'\n')-git.count(b'\r\n'),
            'identical_after_crlf_to_lf_comparison':raw.replace(b'\r\n',b'\n')==git,
            'identical_AST':ast.dump(ast.parse(raw))==ast.dump(ast.parse(git))},
        'comparison_only_normalization':True,'runtime_accepts_normalized_or_arbitrary_source':False,
        'packages_installed_or_modified':False,'model_operations':0}
    if report!=json.loads((EVIDENCE/'wheel_source_evidence.json').read_bytes()):raise ValueError('Evidence differs from actual approved wheel')
    return report


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    g=p.add_mutually_exclusive_group(required=True);g.add_argument('--wheel',type=Path);g.add_argument('--download-approved-wheel',action='store_true')
    p.add_argument('--output-dir',type=Path);a=p.parse_args(argv)
    path=a.wheel
    if a.download_approved_wheel:
        if a.output_dir is None:raise ValueError('New scratch output directory required')
        a.output_dir.mkdir(exist_ok=False,parents=True)
        entry=approved();path=a.output_dir/entry['filename']
        with urllib.request.urlopen(entry['url'],timeout=45) as response,path.open('xb') as f:
            if not response.url.startswith('https://files.pythonhosted.org/'):raise ValueError('Unexpected wheel source redirect')
            while chunk:=response.read(1024*1024):f.write(chunk)
    r=audit(path)
    print('APPROVED WHEEL SOURCE VERIFIED:',r['wheel']['sha256'],r['member']['sha256'])
    print('CRLF-only difference from frozen Git source; AST identical; zero imports/installations/model operations.')
    return 0


if __name__=='__main__':raise SystemExit(main())
