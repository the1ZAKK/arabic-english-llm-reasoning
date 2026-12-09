"""Exact approved Windows-wheel projection; no installed file is rewritten.

bitsandbytes 0.48.2 unconditionally runs a Gaudi shell query at import time.
On the pinned Windows/CUDA target only, replace its single module-level
GAUDI_SW_VER assignment by None. Every other statement stays identical.
All process creation remains denied by the unchanged v4.7.1 audit policy.
"""
import ast
import hashlib
import importlib.abc
import importlib.machinery
import importlib.metadata
from pathlib import Path
import struct
import sys
import sysconfig

MODULE = 'bitsandbytes.backends.utils'
SOURCE_REVISION = 'b48ecdb3c7fe7bc0c467a015177258b35dfbc3ce'
SOURCE_SHA256 = '88f7a4fb362463367466a1f9fc1456217d879be395eca66a2ee2ade29db51656'
WHEEL_SHA256 = 'a048c285eb6ff53a8d189880e9dfa421d2bfb54e8cab263311757cf5b742d865'
WHEEL_FILENAME = 'bitsandbytes-0.48.2-py3-none-win_amd64.whl'
WHEEL_MEMBER = 'bitsandbytes/backends/utils.py'
LOCK_SHA256 = '572cfb6922df24b9eefd9f3be477ba0966238f1d70bedd68dca4e43142e7e994'
INSTALLED_MEMBER = 'Lib/site-packages/bitsandbytes/backends/utils.py'
ORIGINAL = b'GAUDI_SW_VER = get_gaudi_sw_version()'
PROJECTED = b'GAUDI_SW_VER = None'
SPEC = {'module': MODULE, 'package_version': '0.48.2',
    'comparison_git_revision': SOURCE_REVISION, 'source_sha256': SOURCE_SHA256,
    'identity_origin': 'exact_approved_windows_wheel_member', 'wheel_sha256': WHEEL_SHA256,
    'wheel_filename': WHEEL_FILENAME, 'wheel_member': WHEEL_MEMBER, 'approved_lock_sha256': LOCK_SHA256,
    'source_line_endings': 'CRLF', 'source_bytes': 1892,
    'original_assignment': ORIGINAL.decode('ascii'), 'projected_assignment': PROJECTED.decode('ascii'),
    'scope': 'windows_cpython3119_torch280_cu126_no_hip_no_xpu',
    'installed_files_modified': False, 'subprocesses_allowed': 0}


def check_profile():
    torch = sys.modules.get('torch')
    if (sys.platform != 'win32' or sys.version_info[:3] != (3, 11, 9) or struct.calcsize('P') != 8 or
            torch is None or getattr(torch, '__version__', None) != '2.8.0+cu126' or
            getattr(getattr(torch, 'version', None), 'cuda', None) != '12.6' or
            getattr(getattr(torch, 'version', None), 'hip', None) is not None or
            getattr(getattr(torch, '_C', None), '_has_xpu', True) is not False or
            importlib.metadata.version('bitsandbytes') != '0.48.2'):
        raise ValueError('gaudi_projection_unsupported_profile')


def project(source):
    """Require exact source bytes and exactly one changed AST assignment."""
    if hashlib.sha256(source).hexdigest() != SOURCE_SHA256:
        raise ValueError('gaudi_projection_source_mismatch')
    if source.count(ORIGINAL) != 1:
        raise ValueError('gaudi_projection_assignment_mismatch')
    tree = ast.parse(source)
    targets = [n for n in tree.body if isinstance(n, ast.Assign) and len(n.targets) == 1 and
               isinstance(n.targets[0], ast.Name) and n.targets[0].id == 'GAUDI_SW_VER']
    if (len(targets) != 1 or not isinstance(targets[0].value, ast.Call) or
            not isinstance(targets[0].value.func, ast.Name) or
            targets[0].value.func.id != 'get_gaudi_sw_version' or
            targets[0].value.args or targets[0].value.keywords):
        raise ValueError('gaudi_projection_assignment_mismatch')
    targets[0].value = ast.Constant(value=None)
    output = source.replace(ORIGINAL, PROJECTED, 1)
    if ast.dump(tree, include_attributes=False) != ast.dump(ast.parse(output), include_attributes=False):
        raise ValueError('gaudi_projection_unexpected_ast_change')
    return output


def inspect_installed(runtime):
    """Read source and the immutable installation manifest, without imports.

    No EOL normalization is performed. Only the exact wheel member can pass.
    The manifest hash is anchored by the original receipt/runtime binding and
    the caller also rechecks the entire environment before this function.
    """
    from gpu_fit_v4_7 import setup
    import json
    if runtime['lock_sha256'] != LOCK_SHA256:
        raise ValueError('gaudi_projection_approved_lock_mismatch')
    path = setup.no_links(Path(runtime['destination_private']) / INSTALLED_MEMBER)
    manifest_path = setup.no_links(runtime['installed_manifest_path_private'])
    if setup.sha(manifest_path) != runtime['installed_manifest_sha256']:
        raise ValueError('gaudi_projection_installation_manifest_changed')
    row = json.loads(manifest_path.read_bytes()).get(INSTALLED_MEMBER)
    source = path.read_bytes()
    actual = {'sha256': hashlib.sha256(source).hexdigest(), 'bytes': len(source)}
    if row != actual:
        raise ValueError('gaudi_projection_installation_manifest_mismatch')
    output = project(source)
    return {'source_path_private': str(path), 'source_sha256': actual['sha256'],
            'source_bytes': len(source), 'source_line_endings': 'CRLF',
            'projected_sha256': hashlib.sha256(output).hexdigest(),
            'installation_manifest_sha256': runtime['installed_manifest_sha256'],
            'matches_installation_manifest': True, 'matches_approved_wheel': True,
            'installed_files_modified': False, 'library_imports': 0, 'model_operations': 0}


class ProjectionLoader(importlib.abc.Loader):
    def __init__(self, path, report):
        self.path = path; self.report = report

    def create_module(self, spec):
        return None

    def exec_module(self, module):
        check_profile()
        source = self.path.read_bytes(); output = project(source)
        # Exclusive evidence prevents replay. No installed source/cache is written.
        from gpu_fit_v4_7 import setup
        setup.write_new(self.report / 'gaudi_projection_private.json',
            {'spec': SPEC, 'source_path_private': str(self.path),
             'projected_sha256': hashlib.sha256(output).hexdigest()})
        exec(compile(output, str(self.path), 'exec', dont_inherit=True), module.__dict__)
        if module.GAUDI_SW_VER is not None:
            raise ValueError('gaudi_projection_postcondition_failed')
        setup.write_new(self.report / 'gaudi_projection_completed.json', {'spec': SPEC})


class ProjectionFinder(importlib.abc.MetaPathFinder):
    def __init__(self, path, report):
        self.path = Path(path).resolve(); self.report = Path(report)

    def find_spec(self, fullname, path=None, target=None):
        if fullname != MODULE:
            return None
        if target is not None:
            raise ValueError('gaudi_projection_reload_forbidden')
        spec = importlib.machinery.PathFinder.find_spec(fullname, path)
        if (spec is None or not isinstance(spec.loader, importlib.machinery.SourceFileLoader) or
                Path(spec.origin).resolve() != self.path or self.path.is_symlink()):
            raise ValueError('gaudi_projection_import_origin_mismatch')
        spec.loader = ProjectionLoader(self.path, self.report)
        spec.cached = None
        return spec


def install(report):
    if MODULE in sys.modules:
        raise ValueError('gaudi_projection_module_already_imported')
    path = Path(sysconfig.get_path('purelib')) / 'bitsandbytes/backends/utils.py'
    finder = ProjectionFinder(path, report)
    sys.meta_path.insert(0, finder)
    return finder
