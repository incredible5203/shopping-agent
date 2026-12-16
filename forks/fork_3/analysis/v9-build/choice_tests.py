"""A single two-sided terminal selector may have an arbitrary parameter name."""
import hashlib
import json
from pathlib import Path
import runpy
import sys
import tempfile

FILE = Path(__file__).with_name('ending_tests.py')
PROBES = runpy.run_path(str(FILE))
FIXTURE = runpy.run_path(str(PROBES['PUBLIC']))['FIXTURE']


def cases():
    mode = dict(type='string', enum=['no_order', 'purchase'])
    for route in ['act', 'finish']:
        for key in ['command', 'disposition', 'selection', 'verb']:
            payload = {key: mode}
            for value, expected in [('purchase', 'order'), ('no_order', 'decline')]:
                yield f'{key} {expected}', route, payload, {key: value}, expected, {}
        for key in ['status', 'reason', 'comment', 'message', 'note']:
            yield key, route, {key: mode}, {key: 'no_order'}, 'block', dict(optional=True)
        for key in ['action', 'state']:
            alternate = {key: dict(type='string', enum=['X', 'Y'], default='X'), 'hint': mode}
            yield key+' omitted', route, alternate, dict(hint='no_order'), 'block', dict(optional=True)
        yield 'one-sided value', route, dict(hint=dict(type='string', enum=['no_order', 'unknown'])), dict(hint='no_order'), 'block', {}


def main():
    _, source, expected, output = sys.argv
    path = Path(source).resolve()
    assert hashlib.sha256(path.read_bytes()).hexdigest() == expected
    sys.argv = [sys.argv[0], str(path)]
    f = runpy.run_path(str(FIXTURE), run_name='choice_fixture')
    tests = [PROBES['check'](f, *args) for args in cases()]
    failed = [r['case'] for r in tests if r['errors']]
    print(len(tests) - len(failed), '/', len(tests), failed)
    report = dict(sha256=expected, count=len(tests), tests=tests, failed=failed)
    with Path(output).open('x') as out:
        json.dump(report, out, indent=2)
        out.write('\n')
    return int(bool(failed))


if __name__ == '__main__':
    if not __debug__:
        sys.exit('Assertions required')
    with tempfile.TemporaryDirectory() as work:
        tempfile.tempdir = work
        sys.exit(main())
