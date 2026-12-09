"""Package the separate wheel-bound repair without rebuilding any old release."""
import base64
import hashlib
import io
import json
import textwrap
import zipfile
import build_checkpoint_backend_windows_v4_9 as old

ROOT=old.ROOT
DIRECTORY=ROOT/'research/checkpoint_wheel_v4_9_1'
NAME='prepare_arabicprm_checkpoint_fit_windows_v4_9_1.cmd'


def source_data():
    data=old.source_data()
    data['checkpoint_backend_release.json']=(old.DIRECTORY/'checkpoint_backend_release.json').read_bytes()
    for name in ('startup_wheel_projection_v4_9_1.py','checkpoint_backend_v4_9_1.py',
                 'checkpoint_fit_v4_9_1.py','checkpoint_fit_worker_v4_9_1.py'):
        data[name]=(ROOT/'research/prm_arabic_english'/name).read_bytes()
    return data


def release(data):
    return {'schema':'arabicprm-checkpoint-wheel-release-v4.9.1',
            'files':{n:hashlib.sha256(b).hexdigest() for n,b in sorted(data.items())}}


def payload():
    data=source_data()
    data['checkpoint_wheel_release.json']=json.dumps(release(data),sort_keys=True,indent=2).encode()+b'\n'
    # Delivery is preparation-only. There is no automatic offer, approval or model operation.
    data['__main__.py']=b'import checkpoint_fit_v4_9_1\nraise SystemExit(checkpoint_fit_v4_9_1.main([]))\n'
    out=io.BytesIO()
    with zipfile.ZipFile(out,'w',compression=zipfile.ZIP_STORED) as z:
        for n,b in sorted(data.items()):
            i=zipfile.ZipInfo(n,date_time=(1980,1,1,0,0,0));i.create_system=3;i.external_attr=0o600<<16
            z.writestr(i,b)
    return out.getvalue()


def render():
    raw=payload()
    header=old.old.prior.old.HEADER
    h=header.replace('ARABICPRM_CLEAN','ARABICPRM_WHEEL_PREP').replace(
        'ARABICPRM-CLEAN-PAYLOAD','ARABICPRM-WHEEL-PREP-PAYLOAD')
    h=h.replace('ArabicPRM separate clean development checkout','ArabicPRM v4.9.1 read-only wheel-source preparation')
    h=h.replace('Creating a separate development checkout at a verified GitHub commit.',
        'Read-only preparation: verify the approved wheel source against the original installation manifest.')
    h=h.replace('The original checkout and backup stay untouched. No inference or budget activation.',
        'Old files and claims stay untouched. ZERO model imports, operations, approvals, downloads or installation.')
    h=h.replace('Clean development helper SHA256 mismatch','Wheel preparation capsule SHA256 mismatch')
    h=h.replace('CLEAN HELPER VERIFIED:','WHEEL PREPARATION CAPSULE VERIFIED:')
    h=h.replace("'ArabicPRM-clean-'","'ArabicPRM-wheel-preparation-'").replace("+'.py'","+'.pyz'")
    h=h.replace('Share only share-status.json. Keep report.json private.',
        'Share ONLY the new share_status.json. Keep private paths, old failures and detailed reports local.')
    lines=h.replace('@HASH@',hashlib.sha256(raw).hexdigest()).splitlines()
    lines+=['rem ARABICPRM-WHEEL-PREP-PAYLOAD '+x for x in textwrap.wrap(base64.b64encode(raw).decode(),96)]
    if max(map(len,lines))>=8000:raise ValueError('CMD line too long')
    return ('\r\n'.join(lines)+'\r\n').encode('ascii')


def build():
    DIRECTORY.mkdir(exist_ok=True)
    (DIRECTORY/'checkpoint_wheel_release.json').write_text(json.dumps(release(source_data()),sort_keys=True,indent=2)+'\n',encoding='ascii',newline='\n')
    raw=render();p=ROOT/'research/prm_arabic_english'/NAME;p.write_bytes(raw)
    p.with_suffix('.cmd.sha256').write_text(hashlib.sha256(raw).hexdigest()+'  '+NAME+'\n',encoding='ascii',newline='\n')
    return raw


if __name__=='__main__':print(NAME,hashlib.sha256(build()).hexdigest())
