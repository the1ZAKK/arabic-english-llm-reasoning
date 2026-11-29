"""Package the separate v4.6.1 model-free slice inspector; retain v4.6 bytes."""
import base64
import hashlib
import io
import textwrap
import zipfile

import build_checkpoint_compat_windows_v4_6 as base

ROOT = base.ROOT
NAME = 'inspect_arabicprm_checkpoints_windows_v4_6_1.cmd'
MODULE = 'checkpoint_slices_v4_6_1.py'


def payload():
    with zipfile.ZipFile(io.BytesIO(base.payload())) as old:
        data = {n: old.read(n) for n in old.namelist()}
    data['__main__.py'] = b'import runpy\nrunpy.run_module("checkpoint_slices_v4_6_1", run_name="__main__")\n'
    data[MODULE] = (ROOT / 'research/prm_arabic_english' / MODULE).read_bytes()
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, 'w', compression=zipfile.ZIP_STORED) as z:
        for name, raw in sorted(data.items()):
            info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o600 << 16
            z.writestr(info, raw)
    return stream.getvalue()


def render():
    raw = payload()
    header = base.HEADER.replace('ARABICPRM_CLEAN', 'ARABICPRM_CHECKPOINT_SLICES')
    header = header.replace('ARABICPRM-CLEAN-PAYLOAD', 'ARABICPRM-CHECKPOINT-SLICES-PAYLOAD')
    header = header.replace('ArabicPRM separate clean development checkout', 'ArabicPRM v4.6.1 bounded checkpoint metadata')
    header = header.replace('Creating a separate development checkout at a verified GitHub commit.',
                            'Inspecting bounded head metadata and exact hashes. No model operations or conversion.')
    header = header.replace('Clean development helper SHA256 mismatch', 'Checkpoint slice payload SHA256 mismatch')
    header = header.replace('CLEAN HELPER VERIFIED:', 'CHECKPOINT SLICE HELPER VERIFIED:')
    header = header.replace("$paths=@(Get-Command", base.PICKER + "$paths=@(Get-Command")
    header = header.replace("'ArabicPRM-clean-'", "'ArabicPRM-checkpoint-slices-'").replace("+'.py'", "+'.pyz'")
    header = header.replace('Share only share-status.json. Keep report.json private.',
                            'Upload only the NEW share_status.json. Keep every private report and checkpoint local.')
    lines = header.replace('@HASH@', hashlib.sha256(raw).hexdigest()).splitlines()
    lines += ['rem ARABICPRM-CHECKPOINT-SLICES-PAYLOAD ' + s for s in
              textwrap.wrap(base64.b64encode(raw).decode('ascii'), 96)]
    if max(map(len, lines)) >= 8000:
        raise ValueError('CMD line length exceeded')
    return ('\r\n'.join(lines) + '\r\n').encode('ascii')


def build():
    raw = render(); p = ROOT / 'research/prm_arabic_english' / NAME
    p.write_bytes(raw)
    p.with_suffix('.cmd.sha256').write_text(hashlib.sha256(raw).hexdigest() + '  ' + NAME + '\n',
                                          encoding='ascii', newline='\n')
    return raw


if __name__ == '__main__':
    print(NAME, hashlib.sha256(build()).hexdigest())
