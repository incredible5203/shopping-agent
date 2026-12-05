"""Read-only adaptation of published R12/R13 scripts; all outputs stay here.

Inspected before execution: M1 scripts alone have a top-level final write_text;
their imported assessment adapter only writes under guarded main(). M2/M3 and
the imported corpora/tests/harnesses have no active repository output writer.
Only that final M1 writer is removed, with an asserted AST shape. No miner
source is changed; actual run_episode entrypoints and scripted inference run.
"""
import ast
import contextlib
import hashlib
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
PROBES = ROOT / 'notes/review-evidence/wesley-probes'
SCRIPTS = {
    'r13-m1': PROBES / 'round13-ec62c34/multi/r13_m1_heldout_current.py',
    'r12-m1': PROBES / 'round12-6a2e845/multi/r12_m1_heldout_current.py',
    'r13-m2': PROBES / 'round13-ec62c34/multi/r13_m2_answer_label.py',
    'r13-m3': PROBES / 'round13-ec62c34/multi/r13_m3_veto_pairs.py',
}
mode = sys.argv[1]
source = SCRIPTS[mode]
tag = mode + ('-v8' if os.environ.get('MULTI_TARGET_DIR') else '')
tree = ast.parse(source.read_text(), filename=str(source))
removed_writer = None
if mode.endswith('m1'):
    last = tree.body[-1]
    assert isinstance(last, ast.Expr) and isinstance(last.value, ast.Call)
    assert isinstance(last.value.func, ast.Attribute) and last.value.func.attr == 'write_text'
    removed_writer = ast.get_source_segment(source.read_text(), last)
    tree.body.pop()
namespace = {'__name__': '__main__', '__file__': str(source)}
with (HERE / f'{tag}.out').open('w') as stream, contextlib.redirect_stdout(stream):
    exec(compile(tree, str(source), 'exec'), namespace)
if mode.endswith('m1'):
    (HERE / f'{tag}.json').write_text(json.dumps(namespace['K'].RESULTS, indent=2, ensure_ascii=False, default=str) + '\n')
(HERE / f'{tag}.metadata.json').write_text(json.dumps({
    'source': str(source.relative_to(ROOT)),
    'source_sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
    'removed_writer': removed_writer,
    'target_override': os.environ.get('MULTI_TARGET_DIR'),
    'environment': {key: os.environ.get(key) for key in ('PYTHONPATH', 'PYTHONDONTWRITEBYTECODE', 'ORO_PARITY_ARTIFACTS')},
}, indent=2) + '\n')
print(tag, 'complete')
