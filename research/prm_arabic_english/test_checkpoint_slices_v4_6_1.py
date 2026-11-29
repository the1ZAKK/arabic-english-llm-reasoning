"""Observed backing-storage limit regression; fabricated data and no Torch."""
import ast
import copy
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

import checkpoint_slices_v4_6_1 as s
from test_checkpoint_compat_v4_6 import checkpoint, encoded, fixture, state

ROOT = Path(__file__).resolve().parents[2]


def large_checkpoint(path):
    # Only ~1.15 MiB of fake backing bytes; the head is still 6144 + 4 bytes.
    count = 300000
    storage = s.legacy.Storage('0', 'F32', 4, count, 'cpu')
    tensors = {'pretrained_model.model.embed_tokens.weight': s.legacy.Tensor(storage, 0, (2, 3), (3, 1)),
               'v_head.summary.weight': s.legacy.Tensor(storage, count - 1537, (1, 1536), (1536, 1)),
               'v_head.summary.bias': s.legacy.Tensor(storage, count - 1, (1,), (1,))}
    with zipfile.ZipFile(path, 'w') as z:
        z.writestr('archive/data.pkl', b'\x80\x02' + encoded(tensors) + b'.')
        z.writestr('archive/byteorder', b'little')
        z.writestr('archive/data/0', bytes((count - 1) * 4) + b'LAST')
    return path


def large_fixture(root):
    path, inventory = fixture(root)
    row = inventory['bases'][0]
    large_checkpoint(Path(row['path_private']) / 'pytorch_model.bin')
    row.update(s.prior.artifact(row['path_private']))
    path.write_text(json.dumps(inventory), encoding='utf-8')
    return path, inventory


class SliceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name); self.path = large_checkpoint(self.root / 'fake.bin')

    def test_observed_v46_storage_limit_is_reproduced_without_real_weights(self):
        with self.assertRaisesRegex(ValueError, '^reward_head_storage_too_large$'):
            s.legacy.archive_metadata(self.path)
        meta = s.archive_metadata(self.path)
        weight = meta['head']['v_head.summary.weight']
        self.assertGreater(weight['storage_nbytes'], s.MAX_HEAD_BYTES)
        self.assertEqual(weight['nbytes'], 6144)
        self.assertEqual(meta['body_namespace'], 'wrapped_pretrained_model')
        self.assertFalse(meta['tensor_values_loaded'])

    def test_inspection_never_opens_storage_members(self):
        original = zipfile.ZipFile.open
        def guarded(archive, name, *args, **kwargs):
            label = name if isinstance(name, str) else name.filename
            if '/data/' in label: raise AssertionError('A tensor storage was opened')
            return original(archive, name, *args, **kwargs)
        with patch.object(zipfile.ZipFile, 'open', guarded):
            self.assertEqual(s.archive_metadata(self.path)['storage_members_read'], 0)

    def test_future_reader_reads_exact_direct_windows_not_backing_storage(self):
        meta = s.archive_metadata(self.path); sha = s.prior.file_sha(self.path)
        reads = []; original = Path.open
        class Reader:
            def __init__(self, handle): self.handle = handle
            def __enter__(self): return self
            def __exit__(self, *args): self.handle.close()
            def seek(self, *args): return self.handle.seek(*args)
            def read(self, count=-1):
                reads.append((self.handle.tell(), count)); return self.handle.read(count)
        def observed(path, *args, **kwargs): return Reader(original(path, *args, **kwargs))
        # Full-file hashing is tested separately. Observe the exact direct reads
        # after metadata validation; no model/tensor library is involved.
        with patch.object(s.prior, 'file_sha', return_value=sha), \
             patch.object(s, 'archive_metadata', return_value=meta), \
             patch.object(Path, 'open', observed), \
             patch.object(zipfile.ZipFile, 'open', side_effect=AssertionError('Storage streaming forbidden')):
            buffers = s.verified_head_buffers(self.path, sha, meta)
        self.assertEqual(reads, [(r['file_offset'], r['nbytes']) for r in meta['head'].values()])
        self.assertEqual(sum(n for _, n in reads), 6148)
        self.assertEqual(buffers['v_head.summary.bias']['bytes'], b'LAST')
        self.assertEqual(buffers['v_head.summary.weight']['bytes'], bytes(6144))

    def test_hash_tampered_manifest_and_file_changes_are_rejected(self):
        meta = s.archive_metadata(self.path); sha = s.prior.file_sha(self.path)
        with self.assertRaisesRegex(ValueError, 'hash_mismatch'):
            s.verified_head_buffers(self.path, '0' * 64, meta)
        changed = copy.deepcopy(meta); changed['head']['v_head.summary.weight']['file_offset'] = 0
        with self.assertRaisesRegex(ValueError, 'metadata_mismatch'):
            s.verified_head_buffers(self.path, sha, changed)
        with patch.object(s.prior, 'file_sha', side_effect=[sha, '0' * 64]):
            with self.assertRaisesRegex(ValueError, 'changed_during_read'):
                s.verified_head_buffers(self.path, sha, meta)

    def test_wrong_shapes_strides_bounds_and_overlap_remain_rejected(self):
        normal = state(); tensor = normal['v_head.summary.weight']
        for value in (s.legacy.Tensor(tensor.storage, 0, (1536, 1), (1, 1)),
                      s.legacy.Tensor(tensor.storage, 0, (1, 1536), (1, 1)),
                      s.legacy.Tensor(tensor.storage, 1, tensor.shape, tensor.stride)):
            checkpoint(self.path, normal | {'v_head.summary.weight': value})
            with self.assertRaises(ValueError): s.archive_metadata(self.path)
        checkpoint(self.path, normal | {'v_head.summary.bias': s.legacy.Tensor(tensor.storage, 0, (1,), (1,))})
        with self.assertRaisesRegex(ValueError, 'overlapping_reward_head_slices'):
            s.archive_metadata(self.path)

    def test_archive_safety_and_nonexecuting_pickle_rules_are_retained(self):
        for extra, compression, order in (([('archive/../escape', b'')], 0, b'little'),
                ([], zipfile.ZIP_DEFLATED, b'little'), ([], 0, b'big')):
            checkpoint(self.path, extra=extra, compression=compression, byteorder=order)
            with self.assertRaises(ValueError): s.archive_metadata(self.path)
        checkpoint(self.path, raw=b'\x80\x02cos\nsystem\n)R.')
        with self.assertRaisesRegex(ValueError, 'unsupported_pickle_global'):
            s.archive_metadata(self.path)


class InvestigationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name); self.path, self.inventory = large_fixture(self.root / 'fixture')

    def test_only_limit_is_resolved_and_all_original_candidates_remain(self):
        original = copy.deepcopy(self.inventory)
        before = s.legacy.investigate(self.inventory)
        self.assertEqual(len(before['issues_private']), 1)
        result = s.investigate(self.inventory)
        self.assertEqual(result['issues_private'], [])
        self.assertEqual(len(result['previous_inspection_issues_private']), 1)
        self.assertEqual(result['inspection_limit_resolved_ids'], ['B001'])
        self.assertTrue(result['bases'][0]['artifact_bytes_reverified'])
        self.assertEqual(self.inventory, original)
        share = s.share_report(result)
        self.assertEqual(share['schema'], 'arabicprm-checkpoint-compat-v4.6.1')
        self.assertEqual(share['model_operations'], 0); self.assertIsNone(share['automatic_checkpoint_selection'])
        self.assertEqual(share['experiment_decision'], 'NO-GO')
        self.assertFalse(share['training_lineage_verified'])
        self.assertEqual(len(share['adapters']), 2); self.assertEqual(len(share['heads']), 2)

    def test_unrelated_hash_rejection_is_not_retried_or_cleared(self):
        path = Path(self.inventory['bases'][0]['path_private']) / 'pytorch_model.bin'
        with path.open('ab') as f: f.write(b'changed')
        with patch.object(s, 'archive_metadata', side_effect=AssertionError('Hash rejection was bypassed')):
            result = s.investigate(self.inventory)
        self.assertEqual(result['inspection_limit_resolved_ids'], [])
        self.assertEqual(len(result['issues_private']), 1)
        self.assertEqual(s.share_report(result)['bases'][0]['blocker_code'], 'inventory_artifact_changed')

    def test_cli_keeps_old_reports_and_creates_only_new_private_and_safe_files(self):
        original = self.path.read_bytes(); output = self.root / 'new-report'
        with patch.object(s, 'verified_head_buffers', side_effect=AssertionError('CLI read tensor bytes')):
            self.assertEqual(s.main(['--inventory', str(self.path), '--output-dir', str(output), '--no-open-report']), 0)
        self.assertEqual(self.path.read_bytes(), original)
        self.assertEqual(set(x.name for x in output.iterdir()), {'report_private.json', 'share_status.json'})
        share = json.loads((output / 'share_status.json').read_text(encoding='utf-8'))
        self.assertFalse(share['active_budget_created']); self.assertFalse(share['tensor_values_loaded'])
        self.assertEqual(share['inspection_limit_resolved_ids'], ['B001'])
        with self.assertRaises(ValueError): s.main(['--inventory', str(self.path), '--output-dir', str(output)])

    def test_safe_report_excludes_private_paths_hashes_and_arbitrary_errors(self):
        result = s.investigate(self.inventory)
        result['bases'][0]['error_private'] = 'private username and exception details'
        raw = json.dumps(s.share_report(result))
        for secret in (str(self.root), 'private username', self.inventory['bases'][0]['sha256']):
            self.assertNotIn(secret, raw)
        self.assertIn('private_details_require_local_review', raw)

    def test_no_model_approval_conversion_or_install_command_exists(self):
        for flag in ('--execute', '--approve', '--install', '--convert', '--score'):
            with self.assertRaises(SystemExit) as exc: s.main([flag])
            self.assertEqual(exc.exception.code, 2)
        tree = ast.parse(Path(s.__file__).read_text(encoding='utf-8'))
        imports = {n.name for x in ast.walk(tree) if isinstance(x, ast.Import) for n in x.names}
        self.assertFalse(imports & {'torch', 'peft', 'pickle', 'requests', 'urllib', 'safetensors'})
        names = {x.func.id for x in ast.walk(tree) if isinstance(x, ast.Call) and isinstance(x.func, ast.Name)}
        self.assertFalse(names & {'exec', 'eval', '__import__'})

    def test_dependency_tampering_stops_before_checkpoint_inspection(self):
        with patch.object(s.legacy.__loader__, 'get_data', return_value=b'changed'):
            with self.assertRaisesRegex(ValueError, 'v46_dependency_hash_mismatch'):
                s.self_check()

    def test_report_folder_opens_only_for_interactive_windows(self):
        output = str(self.root / 'new-report')
        with patch.object(s.os, 'name', 'nt'), patch.object(s.os, 'startfile', create=True) as start:
            with patch.dict(s.os.environ, GITHUB_ACTIONS='true'):
                s.open_report_folder(output); start.assert_not_called()
            with patch.dict(s.os.environ, GITHUB_ACTIONS='false'):
                s.open_report_folder(output); start.assert_called_once_with(output)


class PackageTests(unittest.TestCase):
    def builder(self):
        sys.path.insert(0, str(ROOT / 'scripts')); self.addCleanup(lambda: sys.path.remove(str(ROOT / 'scripts')))
        import build_checkpoint_slices_windows_v4_6_1 as b
        return b

    def test_package_is_reproducible_across_windows_defaults_and_preserves_v46(self):
        b = self.builder(); expected = b.render(); original = zipfile.ZipInfo
        class WindowsInfo(original):
            def __init__(self, *args, **kwargs): super().__init__(*args, **kwargs); self.create_system = 0
        with patch.object(b.zipfile, 'ZipInfo', WindowsInfo): self.assertEqual(b.render(), expected)
        path = ROOT / 'research/prm_arabic_english' / b.NAME
        self.assertEqual(path.read_bytes(), expected)
        self.assertEqual(hashlib.sha256(expected).hexdigest(), path.with_suffix('.cmd.sha256').read_text().split()[0])
        s.self_check()
        old = path.with_name('inspect_arabicprm_checkpoints_windows_v4_6.cmd')
        self.assertEqual(hashlib.sha256(old.read_bytes()).hexdigest(),
                         '2aa6cec80feeee7d19fb42dc62e5a6e98a93ff3d84855181a12efe346e701e8e')

    def test_isolated_package_uses_large_synthetic_backing_without_any_model(self):
        b = self.builder()
        with tempfile.TemporaryDirectory() as d:
            root = Path(d); app = root / 'check.pyz'; app.write_bytes(b.payload())
            inv, _ = large_fixture(root / 'fixture')
            env = dict(os.environ, LOCALAPPDATA=str(root / 'local'), GITHUB_ACTIONS='true',
                       ARABICPRM_CHECKPOINT_INVENTORY=str(inv))
            run = subprocess.run([sys.executable, '-I', '-S', '-B', str(app)], env=env,
                                 capture_output=True, text=True)
            self.assertEqual(run.returncode, 0, run.stderr)
            reports = list((root / 'local').rglob('share_status.json')); self.assertEqual(len(reports), 1)
            share = json.loads(reports[0].read_text(encoding='utf-8'))
            self.assertEqual(share['inspection_limit_resolved_ids'], ['B001'])
            self.assertEqual(share['model_operations'], 0)


if __name__ == '__main__':
    if len(sys.argv) == 3 and sys.argv[1] == '--make-launcher-fixture':
        path, _ = large_fixture(Path(sys.argv[2])); print(path)
    else:
        unittest.main()
