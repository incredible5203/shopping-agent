"""A message may accompany a selector. A second possible operation cannot be ignored."""
import hashlib
import json
from pathlib import Path
import runpy
import sys
import tempfile

TOOLS = runpy.run_path(str(Path(__file__).with_name('choice_tests.py')))


def trials():
    selector = dict(type='string', enum=['no_order', 'buy'])
    text = dict(type='string')
    for route in ['act', 'finish']:
        for field in ['verb', 'selection']:
            for note in ['message', 'note', 'reason', 'NoteNote', 'commentMessage']:
                schema = {field: selector, note: text}
                no, yes = {field: 'no_order', note: 'Unavailable'}, {field: 'buy', note: 'Confirmed'}
                for target, role in [(no, 'decline'), (yes, 'order')]:
                    yield f'{field} {note} {role}', route, schema, target, role, dict(blocks=(yes, no))
            for companion in ['state', 'action', 'instruction']:
                schema = {field: selector, companion: dict(type='string', default='X')}
                args = {field: 'no_order'}
                yield f'competing {field} {companion}', route, schema, args, 'block', dict(optional=True)


if __name__ == '__main__':
    _, source, expected, output = sys.argv
    path = Path(source).resolve()
    if not __debug__ or hashlib.sha256(path.read_bytes()).hexdigest() != expected:
        sys.exit('Check source and enable assertions.')
    sys.argv = [sys.argv[0], str(path)]
    with tempfile.TemporaryDirectory() as work:
        tempfile.tempdir = work
        f = runpy.run_path(str(TOOLS['FIXTURE']), run_name='sibling_fixture')
        tests = [TOOLS['PROBES']['check'](f, *args) for args in trials()]
    failed = [r['case'] for r in tests if r['errors']]
    print(len(tests) - len(failed), '/', len(tests), failed)
    report = dict(sha256=expected, count=len(tests), tests=tests, failed=failed)
    with Path(output).open('x') as out:
        json.dump(report, out, indent=2)
        out.write('\n')
    sys.exit(int(bool(failed)))
