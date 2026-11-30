"""Deterministic, self-contained fit-review CMD; never execute a model here."""
import base64
import hashlib
import io
import json
from pathlib import Path
import textwrap
import zipfile

from build_windows_clean_development import ROOT, HEADER

NAME = 'review_arabicprm_gpu_fit_windows_v4_7.cmd'
DIRECTORY = ROOT / 'research/gpu_fit_v4_7'
MODULES = ('gpu_fit_v4_7.py', 'gpu_fit_worker_v4_7.py', 'checkpoint_slices_v4_6_1.py',
           'checkpoint_compat_v4_6.py', 'runtime_recovery_v4_3.py', 'runtime_setup_v4_5.py')


def source_data():
    data = {n: (ROOT / 'research/prm_arabic_english' / n).read_bytes() for n in MODULES}
    data.update({'selection.json': (DIRECTORY / 'selection.json').read_bytes(),
        'setup_bundle.json': (ROOT / 'research/runtime_setup_v4_5/setup_bundle.json').read_bytes(),
        'peft_018_schema.json': (ROOT / 'research/checkpoint_compat_v4_6/peft_018_schema.json').read_bytes()})
    b = json.loads(data['setup_bundle.json'])
    for n, r in b['legacy_sources'].items():
        raw = base64.b64decode(r['base64'], validate=True)
        if hashlib.sha256(raw).hexdigest() != r['sha256']:
            raise ValueError('Frozen legacy source changed')
        data[n] = raw
    data['model_utils/__init__.py'] = b''
    return data


def release(data):
    return {'schema': 'arabicprm-fit-release-v4.7',
            'files': {n: hashlib.sha256(v).hexdigest() for n, v in sorted(data.items())}}


def payload():
    data = source_data()
    data['fit_release.json'] = json.dumps(release(data), sort_keys=True, indent=2).encode('ascii') + b'\n'
    # The command offers separately bounded LOCAL consent. CLI defaults prepare-only.
    data['__main__.py'] = b'import gpu_fit_v4_7\nraise SystemExit(gpu_fit_v4_7.main(["--offer-fit"]))\n'
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, 'w', compression=zipfile.ZIP_STORED) as z:
        for name, raw in sorted(data.items()):
            info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.create_system = 3; info.external_attr = 0o600 << 16
            z.writestr(info, raw)
    return stream.getvalue()


def render():
    raw = payload()
    header = HEADER.replace('ARABICPRM_CLEAN', 'ARABICPRM_GPU_FIT')
    header = header.replace('ARABICPRM-CLEAN-PAYLOAD', 'ARABICPRM-GPU-FIT-PAYLOAD')
    header = header.replace('ArabicPRM separate clean development checkout', 'ArabicPRM separate synthetic GPU fit authorization')
    header = header.replace('Creating a separate development checkout at a verified GitHub commit.',
        'Read-only preparation first. Synthetic model operations require your separate typed confirmation.')
    header = header.replace('The original checkout and backup stay untouched. No inference or budget activation.',
        'Original files stay untouched. No generation, experiment scoring, training, downloads or retries.')
    header = header.replace('Clean development helper SHA256 mismatch', 'GPU fit capsule SHA256 mismatch')
    header = header.replace('CLEAN HELPER VERIFIED:', 'GPU FIT CAPSULE VERIFIED:')
    header = header.replace("'ArabicPRM-clean-'", "'ArabicPRM-gpu-fit-'").replace("+'.py'", "+'.pyz'")
    header = header.replace('Share only share-status.json. Keep report.json private.',
        'Share ONLY the new share_status.json. Keep approvals, receipts, paths and logs private.')
    lines = header.replace('@HASH@', hashlib.sha256(raw).hexdigest()).splitlines()
    lines += ['rem ARABICPRM-GPU-FIT-PAYLOAD ' + s for s in textwrap.wrap(base64.b64encode(raw).decode('ascii'), 96)]
    if max(map(len, lines)) >= 8000:
        raise ValueError('CMD line too long')
    return ('\r\n'.join(lines) + '\r\n').encode('ascii')


def build():
    manifest = release(source_data())
    (DIRECTORY / 'fit_release.json').write_text(json.dumps(manifest, sort_keys=True, indent=2) + '\n', encoding='ascii', newline='\n')
    raw = render(); target = ROOT / 'research/prm_arabic_english' / NAME
    target.write_bytes(raw)
    target.with_suffix('.cmd.sha256').write_text(hashlib.sha256(raw).hexdigest() + '  ' + NAME + '\n', encoding='ascii', newline='\n')
    return raw


if __name__ == '__main__':
    print(NAME, hashlib.sha256(build()).hexdigest())
