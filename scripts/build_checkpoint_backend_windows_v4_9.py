"""Separate immutable loader/fit capsule. Never rebuild any historical release."""
import base64
import hashlib
import io
import json
import textwrap
import zipfile

import build_startup_projection_windows_v4_7_2 as old

ROOT=old.ROOT
DIRECTORY=ROOT/'research/checkpoint_backend_v4_9'
NAME='review_arabicprm_checkpoint_fit_windows_v4_9.cmd'


def source_data():
    data=old.source_data()
    data['startup_projection_release.json']=(old.DIRECTORY/'startup_projection_release.json').read_bytes()
    for n in ('checkpoint_backend_v4_9.py','checkpoint_fit_v4_9.py','checkpoint_fit_worker_v4_9.py'):
        data[n]=(ROOT/'research/prm_arabic_english'/n).read_bytes()
    return data


def release(data):
    return {'schema':'arabicprm-checkpoint-loader-release-v4.9',
        'files':{n:hashlib.sha256(raw).hexdigest() for n,raw in sorted(data.items())}}


def payload():
    data=source_data()
    data['checkpoint_backend_release.json']=json.dumps(release(data),sort_keys=True,indent=2).encode()+b'\n'
    data['__main__.py']=b'import checkpoint_fit_v4_9\nraise SystemExit(checkpoint_fit_v4_9.main(["--offer-new-fit"]))\n'
    out=io.BytesIO()
    with zipfile.ZipFile(out,'w',compression=zipfile.ZIP_STORED) as z:
        for n,raw in sorted(data.items()):
            i=zipfile.ZipInfo(n,date_time=(1980,1,1,0,0,0));i.create_system=3;i.external_attr=0o600<<16
            z.writestr(i,raw)
    return out.getvalue()


def render():
    raw=payload()
    h=old.prior.old.HEADER.replace('ARABICPRM_CLEAN','ARABICPRM_CHECKPOINT_FIT').replace(
        'ARABICPRM-CLEAN-PAYLOAD','ARABICPRM-CHECKPOINT-FIT-PAYLOAD')
    h=h.replace('ArabicPRM separate clean development checkout','ArabicPRM NEW bounded checkpoint fit review')
    h=h.replace('Creating a separate development checkout at a verified GitHub commit.',
        'Read-only preparation first. A NEW seven-reservation fit needs its own typed local authorization.')
    h=h.replace('The original checkout and backup stay untouched. No inference or budget activation.',
        'Old claims and files stay unchanged. No candidate generation, experiment scoring, downloads, training or retries.')
    h=h.replace('Clean development helper SHA256 mismatch','New checkpoint fit capsule SHA256 mismatch')
    h=h.replace('CLEAN HELPER VERIFIED:','NEW CHECKPOINT FIT CAPSULE VERIFIED:')
    h=h.replace("'ArabicPRM-clean-'","'ArabicPRM-checkpoint-fit-'").replace("+'.py'","+'.pyz'")
    h=h.replace('Share only share-status.json. Keep report.json private.',
        'Share ONLY the NEW share_status.json. Keep plans, actual identities, receipts and detailed logs private.')
    lines=h.replace('@HASH@',hashlib.sha256(raw).hexdigest()).splitlines()
    lines+=['rem ARABICPRM-CHECKPOINT-FIT-PAYLOAD '+s for s in textwrap.wrap(base64.b64encode(raw).decode(),96)]
    if max(map(len,lines))>=8000:raise ValueError('CMD line too long')
    return ('\r\n'.join(lines)+'\r\n').encode('ascii')


def build():
    DIRECTORY.mkdir(exist_ok=True)
    (DIRECTORY/'checkpoint_backend_release.json').write_text(json.dumps(release(source_data()),sort_keys=True,indent=2)+'\n',
        encoding='ascii',newline='\n')
    raw=render();p=ROOT/'research/prm_arabic_english'/NAME;p.write_bytes(raw)
    p.with_suffix('.cmd.sha256').write_text(hashlib.sha256(raw).hexdigest()+'  '+NAME+'\n',encoding='ascii',newline='\n')
    return raw


if __name__=='__main__':print(NAME,hashlib.sha256(build()).hexdigest())
