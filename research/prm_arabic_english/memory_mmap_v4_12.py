"""Hash-bound, scoped meta-mmap repair. No ML imports at module import time.

Transformers already mmaps CPU ZIP loads. Only its preliminary meta load
unnecessarily reads entire backing storages. Installed sources stay unchanged.
"""
import ast
from contextlib import contextmanager
import copy
import ctypes
import hashlib
import json
from pathlib import Path
import sys
import zipfile

SOURCE_SHA256 = 'bf1c6b2a43cf7c36fb79f37c981424dd6ae78eb863fcaa5d2a37e76c9828611d'
GIB = 1024**3
HOST_BUDGET = {'minimum_available_physical_bytes': 6*GIB,
               'minimum_commit_headroom_bytes': 8*GIB}
SPEC = {'transformers': '4.57.3', 'torch': '2.8.0+cu126',
        'modeling_utils_sha256': SOURCE_SHA256,
        'change': 'remove only map_location != meta from existing ZIP mmap predicate',
        'weights_only': True, 'installed_source_modified': False,
        'host_budget': HOST_BUDGET}


def check(ok, message):
    if not ok:
        raise ValueError(message)


def project(raw):
    """Return one function AST, with exactly one predicate operand removed."""
    check(hashlib.sha256(raw).hexdigest() == SOURCE_SHA256, 'transformers_source_mismatch')
    tree = ast.parse(raw)
    functions = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'load_state_dict']
    check(len(functions) == 1, 'meta_mmap_function_mismatch')
    original = functions[0]
    node = copy.deepcopy(original)
    expected = ast.parse("isinstance(checkpoint_file, str) and map_location != 'meta' and is_zipfile(checkpoint_file)", mode='eval').body
    matches = [n for n in ast.walk(node) if isinstance(n, ast.If) and
               ast.dump(n.test) == ast.dump(expected)]
    check(len(matches) == 1, 'meta_mmap_predicate_mismatch')
    matches[0].test.values.pop(1)
    # Reinsert the exact operand and prove every other statement is unchanged.
    restored = copy.deepcopy(node)
    changed = [n for n in ast.walk(restored) if isinstance(n, ast.If) and
               ast.dump(n.test) == ast.dump(matches[0].test)]
    check(len(changed) == 1, 'meta_mmap_projection_ambiguous')
    changed[0].test.values.insert(1, copy.deepcopy(expected.values[1]))
    check(ast.dump(restored) == ast.dump(original), 'unrelated_loader_statement_changed')
    return ast.fix_missing_locations(ast.Module(body=[node], type_ignores=[]))


def storage_layout(path):
    """Reuse the bounded pickle VM and ZIP validators; never read data/* payloads."""
    import checkpoint_slices_v4_6_1 as slices
    metadata = slices.archive_metadata(path)
    with zipfile.ZipFile(path) as archive:
        member = next(n for n in archive.namelist() if n.endswith('/data.pkl'))
        state = slices.pickle_metadata(archive.read(member))
    stores = {}
    for tensor in state.values():
        storage = tensor.storage
        check(storage.key not in stores or stores[storage.key] == storage, 'conflicting_storage_metadata')
        stores[storage.key] = storage
    sizes = sorted(s.count*s.itemsize for s in stores.values())
    return {'tensor_entries': len(state), 'unique_storages': len(stores),
            'total_storage_bytes': sum(sizes), 'largest_storage_bytes': max(sizes),
            'shared_storage_present': len(stores) < len(state),
            'storage_payloads_read': 0, 'zip_stored_little_endian_validated': True,
            'head_metadata': metadata}


@contextmanager
def installed(checkpoint, *, witness=None):
    """Scope the projection to this verified checkpoint; restore it even on error.

    Caller first verifies checkpoint/model/runtime hashes and installs the
    existing security policy. No global torch.load replacement is used.
    """
    import transformers.modeling_utils as mu
    target = Path(checkpoint).resolve()
    raw = mu.__loader__.get_data(mu.__file__)
    tree = project(raw)
    original = mu.load_state_dict
    check(original.__code__.co_filename == mu.__file__ and
          original.__module__ == mu.__name__, 'loader_already_replaced')
    namespace = dict(mu.__dict__)
    exec(compile(tree, mu.__file__, 'exec'), namespace)
    replacement = namespace['load_state_dict']

    def scoped(checkpoint_file, is_quantized=False, map_location='cpu', weights_only=True):
        check(type(checkpoint_file) is str and Path(checkpoint_file).resolve() == target,
              'meta_mmap_unapproved_checkpoint')
        check(weights_only is True, 'weights_only_must_remain_true')
        check(map_location in ('meta', 'cpu', None), 'unsupported_checkpoint_map_location')
        check(mu.is_zipfile(checkpoint_file), 'meta_mmap_requires_zip_checkpoint')
        if witness:
            witness({'path_type': 'str', 'map_location': map_location,
                     'zip_eligible': True, 'mmap': True, 'weights_only': True})
        return replacement(checkpoint_file, is_quantized=is_quantized,
                           map_location=map_location, weights_only=True)
    mu.load_state_dict = scoped
    try:
        yield
    finally:
        unchanged = mu.load_state_dict is scoped
        mu.load_state_dict = original
        check(unchanged, 'loader_changed_during_scope')


def windows_memory():
    """Read physical RAM and system commit separately; no pagefile changes."""
    check(sys.platform == 'win32', 'windows_memory_evidence_required')
    class Performance(ctypes.Structure):
        _fields_ = [('cb', ctypes.c_ulong)] + [(n, ctypes.c_size_t) for n in
            ('CommitTotal', 'CommitLimit', 'CommitPeak', 'PhysicalTotal',
             'PhysicalAvailable', 'SystemCache', 'KernelTotal', 'KernelPaged',
             'KernelNonpaged', 'PageSize')] + [(n, ctypes.c_ulong) for n in
             ('HandleCount', 'ProcessCount', 'ThreadCount')]
    row = Performance(); row.cb = ctypes.sizeof(row)
    fn = ctypes.windll.psapi.GetPerformanceInfo
    fn.argtypes = [ctypes.POINTER(Performance), ctypes.c_ulong]; fn.restype = ctypes.c_int
    check(fn(ctypes.byref(row), row.cb), 'windows_commit_metadata_unavailable')
    return {'available_physical_bytes': row.PhysicalAvailable*row.PageSize,
            'total_physical_bytes': row.PhysicalTotal*row.PageSize,
            'commit_used_bytes': row.CommitTotal*row.PageSize,
            'commit_limit_bytes': row.CommitLimit*row.PageSize,
            'commit_headroom_bytes': (row.CommitLimit-row.CommitTotal)*row.PageSize,
            'model_operations': 0}


def qualify_memory(row):
    check(row['available_physical_bytes'] >= HOST_BUDGET['minimum_available_physical_bytes'],
          'insufficient_physical_ram_for_new_fit')
    check(row['commit_headroom_bytes'] >= HOST_BUDGET['minimum_commit_headroom_bytes'],
          'insufficient_windows_commit_for_new_fit')
    return row


def engine_class(previous, report):
    """Subclass only at the new release boundary; quant/head/forward code reused."""
    class Engine(previous.Engine):
        def load_condition(self, adapted):
            row = windows_memory(); qualify_memory(row)
            name = 'adapter' if adapted else 'base'
            with (Path(report)/('host_memory_'+name+'_private.json')).open('x') as f:
                json.dump(row, f, sort_keys=True)
            calls = []
            try:
                checkpoint = Path(self.artifact('B001')['path_private'])/'pytorch_model.bin'
                with installed(checkpoint, witness=calls.append):
                    return super().load_condition(adapted)
            finally:
                with (Path(report)/('loader_calls_'+name+'.json')).open('x') as f:
                    json.dump(calls, f, sort_keys=True)
    return Engine
