"""v4.6.1: model-free metadata support for bounded views of larger storage.

The v4.6 symbolic pickle VM, fingerprint/config checks and output boundaries are
reused unchanged. No tensor library, checkpoint conversion, selection, approval
or model execution is part of the inspection command.
"""
import argparse
import copy
import hashlib
import json
import math
import os
from pathlib import Path, PurePosixPath
import re
import struct
import sys
import uuid
import zipfile

import checkpoint_compat_v4_6 as legacy

prior = legacy.prior
check = legacy.check
pickle_metadata = legacy.pickle_metadata
MAX_METADATA = legacy.MAX_METADATA
MAX_HEAD_BYTES = 1024 * 1024
LEGACY_SHA256 = 'efe14b779b75b63ca0df502e615724f0a3ce77d414824ae2917ff855188785d3'
LIMIT_CODE = 'reward_head_storage_too_large'
PUBLIC_CODES = {LIMIT_CODE, 'inventory_artifact_changed', 'unsupported_pickle_global',
    'unsupported_pickle_opcode', 'unsupported_pickle_protocol', 'unsupported_state_dict',
    'unsupported_reward_head_layout', 'pretrained_reward_head_missing',
    'unsupported_archive_layout', 'unsupported_byteorder', 'missing_or_wrong_storage_size',
    'reward_head_slice_outside_storage', 'overlapping_reward_head_slices',
    'invalid_archive_record_bounds', 'archive_local_name_mismatch', 'tensor_outside_storage',
    'checkpoint_hash_mismatch', 'checkpoint_metadata_mismatch', 'reward_head_slice_too_large'}


# This ZIP-layout validator is copied at the version boundary from immutable
# v4.6. All archive/pickle/dtype/shape/stride/bounds checks remain. Only the
# requested slice is capped; the backing storage is never materialized.
def archive_metadata(path, head_prefix='v_head.summary.'):
    """Read data.pkl/byteorder only. No storage member is read by this function."""
    path = prior.plain(path)
    with zipfile.ZipFile(path) as archive:
        entries = archive.infolist()
        check(0 < len(entries) <= 10000, 'archive_entry_limit')
        names = [r.filename for r in entries]
        check(len(set(names)) == len(names), 'duplicate_archive_member')
        for row in entries:
            parts = PurePosixPath(row.filename).parts
            check(parts and len(parts) >= 2 and not row.filename.startswith(('/', '\\')) and
                  '\\' not in row.filename and all(p not in ('..', '.') for p in row.filename.split('/')) and
                  not (row.flag_bits & 1) and row.compress_type == zipfile.ZIP_STORED and
                  row.file_size <= 8 * 1024**3, 'unsupported_archive_layout')
        pkls = [n for n in names if n.endswith('/data.pkl')]
        check(len(pkls) == 1 and len(PurePosixPath(pkls[0]).parts) == 2,
              'unsupported_archive_root')
        prefix = pkls[0][:-len('data.pkl')]
        check(all(n.startswith(prefix) for n in names), 'mixed_archive_roots')
        # ZIP directory sizes alone do not prove the storage is physically in
        # the archive. Validate local headers/ranges without reading any payload.
        spans = []; data_offsets = {}
        with path.open('rb') as source:
            for row in entries:
                check(0 <= row.header_offset < archive.start_dir and
                      row.compress_size == row.file_size, 'invalid_archive_record_bounds')
                source.seek(row.header_offset); raw_header = source.read(30)
                check(len(raw_header) == 30, 'invalid_archive_local_header')
                sig, _, flags, method, _, _, _, _, _, namesize, extrasize = struct.unpack('<4s5H3I2H', raw_header)
                check(sig == b'PK\x03\x04' and flags == row.flag_bits and method == 0,
                      'invalid_archive_local_header')
                local_name = source.read(namesize).decode('utf-8' if flags & 0x800 else 'cp437')
                check(local_name == row.filename, 'archive_local_name_mismatch')
                data_offset = row.header_offset + 30 + namesize + extrasize
                data_offsets[row.filename] = data_offset
                end = data_offset + row.file_size
                check(end <= archive.start_dir, 'invalid_archive_record_bounds')
                spans.append((row.header_offset, end))
        spans.sort()
        check(all(a[1] <= b[0] for a, b in zip(spans, spans[1:])), 'overlapping_archive_records')
        check(archive.getinfo(pkls[0]).file_size <= MAX_METADATA, 'metadata_size_limit')
        check(prefix + 'byteorder' in names and archive.getinfo(prefix + 'byteorder').file_size <= 16,
              'missing_or_invalid_byteorder')
        check(archive.read(prefix + 'byteorder') == b'little', 'unsupported_byteorder')
        state = pickle_metadata(archive.read(pkls[0]))
        stores = {}
        for tensor in state.values():
            storage = tensor.storage
            check(storage.key not in stores or stores[storage.key] == storage, 'conflicting_storage_metadata')
            stores[storage.key] = storage
            member = prefix + 'data/' + storage.key
            check(member in names and archive.getinfo(member).file_size == storage.count * storage.itemsize,
                  'missing_or_wrong_storage_size')
        required = {head_prefix + 'weight': (1, 1536), head_prefix + 'bias': (1,)}
        check(set(required) <= set(state), 'pretrained_reward_head_missing')
        if head_prefix == 'summary.':
            check(set(state) == set(required), 'unexpected_reward_head_parameters')
        result = {}
        for name, shape in required.items():
            t = state[name]
            check(t.shape == shape and t.storage.dtype in ('F16', 'BF16', 'F32') and
                  t.stride == ((1536, 1) if len(shape) == 2 else (1,)), 'unsupported_reward_head_layout')
            nbytes = math.prod(t.shape) * t.storage.itemsize
            offset_bytes = t.offset * t.storage.itemsize
            check(0 < nbytes <= MAX_HEAD_BYTES, 'reward_head_slice_too_large')
            check(0 <= offset_bytes and offset_bytes + nbytes <= t.storage.count * t.storage.itemsize,
                  'reward_head_slice_outside_storage')
            result[name] = {'dtype': t.storage.dtype, 'shape': list(t.shape),
                'storage_member': prefix + 'data/' + t.storage.key,
                'storage_nbytes': t.storage.count * t.storage.itemsize,
                'offset_bytes': offset_bytes, 'nbytes': nbytes,
                'file_offset': data_offsets[prefix + 'data/' + t.storage.key] + offset_bytes}
        weight, bias = result[head_prefix + 'weight'], result[head_prefix + 'bias']
        check(weight['storage_member'] != bias['storage_member'] or
              weight['offset_bytes'] + weight['nbytes'] <= bias['offset_bytes'] or
              bias['offset_bytes'] + bias['nbytes'] <= weight['offset_bytes'],
              'overlapping_reward_head_slices')
        body_namespace = ('qwen2_causal_lm' if 'model.embed_tokens.weight' in state else
                          'wrapped_pretrained_model' if 'pretrained_model.model.embed_tokens.weight' in state
                          else 'not_established')
        return {'format': 'pytorch_zip_state_dict_bounded_slices', 'metadata_sha256': prior.digest(result),
                'tensor_metadata_entries': len(state), 'head': result,
                'state_dict_keys_private': sorted(state), 'body_namespace': body_namespace,
                'tensor_values_loaded': False, 'storage_members_read': 0}


def verified_head_buffers(path, expected_sha256, expected_metadata, head_prefix='v_head.summary.'):
    """Future-loader primitive, synthetic-tested only; never called by the CLI.

    Read exact small physical byte ranges from a hash-bound STORED archive.
    Do not seek through, decompress or allocate the complete backing storage.
    No tensors are created. This function grants no model-operation authority.
    """
    path = prior.plain(path)
    check(re.fullmatch(r'[0-9a-f]{64}', expected_sha256 or '') and
          prior.file_sha(path) == expected_sha256, 'checkpoint_hash_mismatch')
    check(archive_metadata(path, head_prefix) == expected_metadata, 'checkpoint_metadata_mismatch')
    result = {}
    with path.open('rb') as source:
        for name, row in expected_metadata['head'].items():
            check(type(row['nbytes']) is int and 0 < row['nbytes'] <= MAX_HEAD_BYTES,
                  'reward_head_slice_too_large')
            source.seek(row['file_offset']); raw = source.read(row['nbytes'])
            check(len(raw) == row['nbytes'], 'head_slice_incomplete')
            result[name] = {'dtype': row['dtype'], 'shape': row['shape'], 'bytes': raw,
                            'sha256': hashlib.sha256(raw).hexdigest()}
    check(prior.file_sha(path) == expected_sha256, 'checkpoint_changed_during_read')
    return result


def investigate(inventory):
    """Revisit only v4.6's storage-limit stop; preserve every other rejection."""
    result = legacy.investigate(inventory)
    result['previous_inspection_issues_private'] = copy.deepcopy(result['issues_private'])
    resolved = set()
    for kind in ('bases', 'heads'):
        source_rows = inventory['bases'] if kind == 'bases' else inventory['checkpoints']['heads']
        rows = {r['id']: r for r in source_rows}
        for entry in result[kind]:
            if entry.get('error_private') != LIMIT_CODE:
                continue
            row = rows[entry['id']]
            entry['previous_error_private'] = LIMIT_CODE
            try:
                legacy.fresh(row)
                path = Path(row['path_private'])
                weight = path / 'pytorch_model.bin' if kind == 'bases' else path
                prefix = 'v_head.summary.' if kind == 'bases' else 'summary.'
                metadata = archive_metadata(weight, prefix)
                legacy.fresh(row)
                entry['checkpoint'] = metadata
                entry['checkpoint_file_sha256'] = next(f['sha256'] for f in row['files']
                    if f['name'] == ('pytorch_model.bin' if kind == 'bases' else path.name))
                entry['artifact_bytes_reverified'] = True
                entry['bounded_slice_extension_applied'] = True
                entry.pop('error_private', None)
                resolved.add((kind, entry['id']))
            except (ValueError, OSError, KeyError, TypeError, zipfile.BadZipFile) as exc:
                entry['artifact_bytes_reverified'] = False
                entry['error_private'] = str(exc)
    result['issues_private'] = [i for i in result['issues_private'] if (i['kind'], i['id']) not in resolved]
    result['inspection_limit_resolved_ids'] = sorted(i for _, i in resolved)
    return result


def share_report(result):
    share = legacy.share_report(result)
    share['schema'] = 'arabicprm-checkpoint-compat-v4.6.1'
    share['inspection_limit_resolved_ids'] = result.get('inspection_limit_resolved_ids', [])
    for kind in ('bases', 'heads'):
        private = {r['id']: r for r in result[kind]}
        for row in share[kind]:
            item = private[row['id']]
            row['bounded_slice_extension_applied'] = item.get('bounded_slice_extension_applied', False)
            error = item.get('error_private')
            row['blocker_code'] = None if error is None else error if error in PUBLIC_CODES else 'private_details_require_local_review'
    if result.get('helper_sha256'):
        share['helper_sha256'] = result['helper_sha256']
    return share


def self_check():
    check(hashlib.sha256(legacy.__loader__.get_data(legacy.__file__)).hexdigest() == LEGACY_SHA256,
          'v46_dependency_hash_mismatch')
    check(hashlib.sha256(prior.__loader__.get_data(prior.__file__)).hexdigest() == legacy.PRIOR_SHA256,
          'frozen_inspector_hash_mismatch')
    legacy.schema()


def open_report_folder(output):
    if os.name == 'nt' and os.environ.get('GITHUB_ACTIONS', '').lower() != 'true':
        try:
            os.startfile(str(output))
        except OSError:
            print('Open the printed report folder in File Explorer.')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--inventory', default=os.environ.get('ARABICPRM_CHECKPOINT_INVENTORY'))
    parser.add_argument('--output-dir')
    parser.add_argument('--self-check', action='store_true')
    parser.add_argument('--no-open-report', action='store_true')
    args = parser.parse_args(argv)
    self_check()
    if args.self_check:
        print('CHECKPOINT SLICE SELF-CHECK: exact dependencies; zero model operations.')
        return 0
    check(args.inventory, 'inventory_path_required')
    input_sha = prior.file_sha(prior.plain(args.inventory))
    inventory = prior.load_json(args.inventory)
    parent = Path(os.environ.get('LOCALAPPDATA', str(Path.home()))) / 'ArabicPRM/checkpoint-compat-v4-6-1/reports'
    output = legacy.output_boundary(args.output_dir or parent / uuid.uuid4().hex, inventory, args.inventory)
    print('Read-only hashes and bounded ZIP metadata. No tensors, model operations or conversion.')
    result = investigate(inventory)
    check(prior.file_sha(args.inventory) == input_sha, 'input_inventory_changed_during_inspection')
    result['input_inventory_sha256_private'] = input_sha
    result['helper_sha256'] = hashlib.sha256(__loader__.get_data(__file__)).hexdigest()
    result['v46_dependency_sha256'] = LEGACY_SHA256
    result['prior_inspector_sha256'] = legacy.PRIOR_SHA256
    result['peft_schema_sha256'] = legacy.SCHEMA_SHA256
    share = share_report(result)
    legacy.output_boundary(output, inventory, args.inventory)
    output.mkdir(parents=True, exist_ok=False)
    for name, value in (('report_private.json', result), ('share_status.json', share)):
        with (output / name).open('x', encoding='utf-8') as f:
            json.dump(value, f, ensure_ascii=False, indent=2, allow_nan=False)
    print('STATUS: ' + share['status'])
    print('Private report folder: ' + str(output))
    print('Upload ONLY: ' + str(output / 'share_status.json'))
    if not args.no_open_report:
        open_report_folder(output)
    return 1 if result['issues_private'] else 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (ValueError, OSError, KeyError, TypeError, zipfile.BadZipFile):
        print('CHECKPOINT SLICE INSPECTION STOPPED: input, hash, format or output boundary failed. '
              'Preserve all files; zero model operations.', file=sys.stderr)
        sys.exit(1)
