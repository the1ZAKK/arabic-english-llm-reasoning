"""Versioned denial semantics and private audit evidence; no ML imports.

Install BEFORE the unchanged v4.7 worker sandbox. Process creation remains
denied. PermissionError lets CPython 3.11's Windows-version query fall back to
native metadata instead of treating an expected denial as an uncaught runtime
failure. This policy is used by a separately consented MODEL-FREE probe only.
"""
import json
import os
from pathlib import Path
import sys

PROCESS_EVENTS = frozenset(('subprocess.Popen', 'os.system', 'os.posix_spawn',
    'os.posix_spawnp', 'os.spawn', 'os.exec', 'os.fork', 'os.forkpty',
    'os.startfile', 'os.startfile/2'))
NETWORK_EVENTS = frozenset(('socket.connect', 'socket.bind', 'socket.getaddrinfo',
    'socket.gethostbyname', 'socket.gethostbyname_ex', 'socket.gethostbyaddr',
    'socket.sendto', 'socket.sendmsg'))
MODEL_SUFFIXES = ('.safetensors', '.pt', '.pth', '.pth.tar', '.ckpt', '.bin',
                  '.gguf', '.onnx', '.tflite', '.h5')


def frame_records():
    rows = []; frame = sys._getframe(2)
    while frame is not None and len(rows) < 40:
        rows.append({'module_private': str(frame.f_globals.get('__name__', '')),
            'file_private': frame.f_code.co_filename, 'line': frame.f_lineno,
            'function_private': frame.f_code.co_name})
        frame = frame.f_back
    return rows


def public_event(row):
    """No paths, hostnames, addresses, argv, environment or identities escape."""
    frames = row.get('frames_private', [])
    known = []
    for f in frames:
        module = f.get('module_private', '')
        group = ('stdlib.platform' if module == 'platform' or module.endswith('_platform_fixture') else
                 'stdlib.subprocess' if module == 'subprocess' else
                 'torch' if module == 'torch' or module.startswith('torch.') else
                 'bitsandbytes' if module == 'bitsandbytes' or module.startswith('bitsandbytes.') else
                 'startup_probe' if module in ('startup_policy_v4_7_1', 'startup_probe_worker_v4_7_1') else None)
        if group and group not in known:
            known.append(group)
    return {'event': row['event'], 'exception': row['exception'], 'caller_groups': known,
        'windows_version_query_caller': any(f.get('function_private') == '_syscmd_ver' and
            (f.get('module_private') == 'platform' or f.get('module_private', '').endswith('_platform_fixture')) for f in frames)}


class DenialRecorder:
    def __init__(self, report):
        self.directory = Path(report) / 'denied_actions_private'
        self.directory.mkdir(exist_ok=False)
        self.count = 0

    def record(self, name, args, exception):
        if self.count >= 64:
            raise RuntimeError('startup_denial_evidence_limit_reached')
        # Environment dictionaries are deliberately NOT captured. Argument text
        # stays private and bounded; it is never included in the shareable file.
        row = {'event': name, 'exception': exception, 'frames_private': frame_records()}
        if name == 'subprocess.Popen':
            row['executable_private'] = repr(args[0])[:2048]
            row['argv_private'] = repr(args[1])[:8192]
        elif name in NETWORK_EVENTS:
            row['arguments_private'] = '[network arguments withheld]'
        elif name in PROCESS_EVENTS:
            row['arguments_private'] = repr(args[:2])[:8192]
        path = self.directory / f'{self.count:04d}.json'
        with path.open('x', encoding='utf-8') as handle:
            json.dump(row, handle, ensure_ascii=True, sort_keys=True, indent=2)
            handle.flush(); os.fsync(handle.fileno())
        self.count += 1

    def __call__(self, name, args):
        if name in PROCESS_EVENTS:
            self.record(name, args, 'PermissionError')
            raise PermissionError('startup_process_creation_denied_no_launch')
        if name in NETWORK_EVENTS:
            self.record(name, args, 'RuntimeError')
            raise RuntimeError('startup_network_access_denied')
        if name == 'open' and args and isinstance(args[0], (str, bytes, os.PathLike)):
            if os.fsdecode(args[0]).lower().endswith(MODEL_SUFFIXES):
                self.record('model_file_access', (), 'RuntimeError')
                raise RuntimeError('startup_model_file_access_denied')


def install(report):
    recorder = DenialRecorder(report)
    sys.addaudithook(recorder)
    return recorder
