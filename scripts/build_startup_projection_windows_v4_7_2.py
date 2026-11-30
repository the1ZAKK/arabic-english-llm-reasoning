"""Build a separate NVIDIA-only startup check; retain both earlier releases."""
import base64
import hashlib
import io
import json
import textwrap
import zipfile

import build_startup_probe_windows_v4_7_1 as prior

ROOT = prior.ROOT
DIRECTORY = ROOT / 'research/gpu_fit_startup_v4_7_2'
NAME = 'diagnose_arabicprm_cuda_startup_windows_v4_7_2.cmd'


def source_data():
    data = prior.source_data()
    data['startup_release.json'] = (prior.DIRECTORY / 'startup_release.json').read_bytes()
    for name in ('startup_projection_v4_7_2.py', 'startup_probe_v4_7_2.py', 'startup_probe_worker_v4_7_2.py'):
        data[name] = (ROOT / 'research/prm_arabic_english' / name).read_bytes()
    return data


def release(data):
    return {'schema': 'arabicprm-model-free-startup-release-v4.7.2',
            'files': {n: hashlib.sha256(raw).hexdigest() for n, raw in sorted(data.items())}}


def payload():
    data = source_data()
    data['startup_projection_release.json'] = json.dumps(release(data), sort_keys=True, indent=2).encode('ascii') + b'\n'
    data['__main__.py'] = b'import startup_probe_v4_7_2\nraise SystemExit(startup_probe_v4_7_2.main(["--offer-probe"]))\n'
    output = io.BytesIO()
    with zipfile.ZipFile(output, 'w', compression=zipfile.ZIP_STORED) as z:
        for name, raw in sorted(data.items()):
            info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.create_system = 3; info.external_attr = 0o600 << 16
            z.writestr(info, raw)
    return output.getvalue()


def render():
    raw = payload()
    h = prior.old.HEADER.replace('ARABICPRM_CLEAN', 'ARABICPRM_STARTUP_PROJECTION').replace(
        'ARABICPRM-CLEAN-PAYLOAD', 'ARABICPRM-STARTUP-PROJECTION-PAYLOAD')
    h = h.replace('ArabicPRM separate clean development checkout', 'ArabicPRM separate MODEL-FREE CUDA startup check')
    h = h.replace('Creating a separate development checkout at a verified GitHub commit.',
                  'Prepare a separate MODEL-FREE startup check. Both previous claims and reports stay unchanged.')
    h = h.replace('The original checkout and backup stay untouched. No inference or budget activation.',
                  'Exact NVIDIA-only in-memory Gaudi projection. No model loads, forwards, generation, scoring or downloads.')
    h = h.replace('Clean development helper SHA256 mismatch', 'Startup projection capsule SHA256 mismatch')
    h = h.replace('CLEAN HELPER VERIFIED:', 'STARTUP PROJECTION CAPSULE VERIFIED:')
    h = h.replace("'ArabicPRM-clean-'", "'ArabicPRM-startup-projection-'").replace("+'.py'", "+'.pyz'")
    h = h.replace('Share only share-status.json. Keep report.json private.',
                  'Share ONLY the NEW share_status.json. Keep paths, approvals, denied actions and logs private.')
    lines = h.replace('@HASH@', hashlib.sha256(raw).hexdigest()).splitlines()
    lines += ['rem ARABICPRM-STARTUP-PROJECTION-PAYLOAD ' + s for s in textwrap.wrap(base64.b64encode(raw).decode('ascii'), 96)]
    if max(map(len, lines)) >= 8000:
        raise ValueError('CMD line too long')
    return ('\r\n'.join(lines) + '\r\n').encode('ascii')


def build():
    # Never invoke either previous builder's build function.
    (DIRECTORY / 'startup_projection_release.json').write_text(
        json.dumps(release(source_data()), sort_keys=True, indent=2) + '\n', encoding='ascii', newline='\n')
    raw = render(); p = ROOT / 'research/prm_arabic_english' / NAME
    p.write_bytes(raw)
    p.with_suffix('.cmd.sha256').write_text(hashlib.sha256(raw).hexdigest() + '  ' + NAME + '\n',
                                          encoding='ascii', newline='\n')
    return raw


if __name__ == '__main__':
    print(NAME, hashlib.sha256(build()).hexdigest())
