"""Reuse original fifty-record provenance/arithmetic/ledger checks in new scope."""
import ast
import copy
import hashlib
from pathlib import Path
import annotation_extension_audit_v4_11 as previous
from native_study_v1 import require


def validate(rows, selection, originals, ledger):
    raw=Path(previous.__file__).read_bytes()
    require(hashlib.sha256(raw).hexdigest()=='d86f92b629ca45a6a8c7d32646e3a59a66d22054491f8b492a28fcf656582a19',
            'original fifty-record audit source changed')
    # Keep every original check; change only three versioned scope literals.
    tree=ast.parse(raw);node=copy.deepcopy(next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='validate'))
    replacements={'AI_annotation_recorded_v4_11':'AI_annotation_recorded_v4_16',
                  'AI_annotation_revised_v4_11':'AI_annotation_revised_v4_16',
                  'development_only_additional50_v4_11':'development_only_additional50_v4_16'}
    count=0
    for n in ast.walk(node):
        if isinstance(n,ast.Constant) and isinstance(n.value,str) and n.value in replacements:
            n.value=replacements[n.value];count+=1
    require(count==3,'original fifty-record audit contract changed')
    namespace=dict(previous.__dict__)
    exec(compile(ast.fix_missing_locations(ast.Module(body=[node],type_ignores=[])),
                 '<arabicprm-annotation-audit-v4.16>','exec'),namespace)
    return namespace['validate'](rows,selection,originals,ledger)
