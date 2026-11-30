"""Build the separate model-free diagnostic; never rebuild the approved v4.7."""
import base64
import hashlib
import io
import json
import textwrap
import zipfile

import build_gpu_fit_windows_v4_7 as old

ROOT = old.ROOT
DIRECTORY = ROOT / 'research/gpu_fit_startup_v4_7_1'
NAME = 'diagnose_arabicprm_startup_windows_v4_7_1.cmd'


def source_data():
    data = old.source_data()
    data['fit_release.json'] = (old.DIRECTORY / 'fit_release.json').read_bytes()
    for name in ('startup_policy_v4_7_1.py', 'startup_probe_v4_7_1.py', 'startup_probe_worker_v4_7_1.py'):
        data[name] = (ROOT / 'research/prm_arabic_english' / name).read_bytes()
    return data


def release(data):
    return {'schema': 'arabicprm-model-free-startup-release-v4.7.1',
            'files': {n: hashlib.sha256(raw).hexdigest() for n, raw in sorted(data.items())}}


def payload():
    data = source_data()
    data['startup_release.json'] = json.dumps(release(data), sort_keys=True, indent=2).encode('ascii') + b'\n'
    data['__main__.py'] = b'import startup_probe_v4_7_1\nraise SystemExit(startup_probe_v4_7_1.main(["--offer-probe"]))\n'
    output = io.BytesIO()
    with zipfile.ZipFile(output, 'w', compression=zipfile.ZIP_STORED) as z:
        for name, raw in sorted(data.items()):
            info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.create_system = 3; info.external_attr = 0o600 << 16
            z.writestr(info, raw)
    return output.getvalue()


def render():
    raw = payload()
    h = old.HEADER.replace('ARABICPRM_CLEAN', 'ARABICPRM_STARTUP_PROBE').replace(
        'ARABICPRM-CLEAN-PAYLOAD', 'ARABICPRM-STARTUP-PROBE-PAYLOAD')
    h = h.replace('ArabicPRM separate clean development checkout', 'ArabicPRM separate MODEL-FREE startup diagnosis')
    h = h.replace('Creating a separate development checkout at a verified GitHub commit.',
                  'Prepare a separate MODEL-FREE startup probe. Original fit claim and records stay unchanged.')
    h = h.replace('The original checkout and backup stay untouched. No inference or budget activation.',
                  'No tokenizer, model weights, forwards, generation, scoring, installation or downloads.')
    h = h.replace('Clean development helper SHA256 mismatch', 'Startup probe capsule SHA256 mismatch')
    h = h.replace('CLEAN HELPER VERIFIED:', 'STARTUP CAPSULE VERIFIED:')
    h = h.replace("'ArabicPRM-clean-'", "'ArabicPRM-startup-probe-'").replace("+'.py'", "+'.pyz'")
    h = h.replace('Share only share-status.json. Keep report.json private.',
                  'Share ONLY the NEW share_status.json. Keep all paths, denials, approvals and logs private.')
    lines = h.replace('@HASH@', hashlib.sha256(raw).hexdigest()).splitlines()
    lines += ['rem ARABICPRM-STARTUP-PROBE-PAYLOAD ' + s for s in textwrap.wrap(base64.b64encode(raw).decode('ascii'), 96)]
    if max(map(len, lines)) >= 8000:
        raise ValueError('CMD line too long')
    return ('\r\n'.join(lines) + '\r\n').encode('ascii')


def build():
    # Deliberately do NOT call old.build(): all approved fit bytes remain intact.
    (DIRECTORY / 'startup_release.json').write_text(json.dumps(release(source_data()), sort_keys=True, indent=2) + '\n',
                                                  encoding='ascii', newline='\n')
    raw = render(); p = ROOT / 'research/prm_arabic_english' / NAME
    p.write_bytes(raw)
    p.with_suffix('.cmd.sha256').write_text(hashlib.sha256(raw).hexdigest() + '  ' + NAME + '\n', encoding='ascii', newline='\n')
    return raw


if __name__ == '__main__':
    print(NAME, hashlib.sha256(build()).hexdigest())
