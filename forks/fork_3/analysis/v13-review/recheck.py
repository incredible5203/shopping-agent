"""Reproduce the existing three public panels in memory, without replacing their records."""
import contextlib
import hashlib
import io
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
PUBLIC = HERE.parent / 'v13-build' / 'independent'
PIN = '2a7e0061b98e589f43812a4d013662f0c3dc6bceb3f1a04c624ee6f84d660ddc'
sys.path.insert(0, str(PUBLIC))
import compare
import postpin
import finalcheck


def check(path):
    results = {}
    for panel, run in (('comparison', compare.compare), ('postpin', postpin.compare_cases),
                       ('finalcheck', finalcheck.collect)):
        expected = json.loads((PUBLIC / f'{panel}-{PIN}.json').read_text())
        with contextlib.redirect_stdout(io.StringIO()):
            actual = run(path, PIN)
        digest = hashlib.sha256((json.dumps(actual, indent=2) + '\n').encode()).hexdigest()
        assert actual['sources'] == expected['sources']
        assert actual['summary'] == expected['summary']
        assert digest == expected['full_report_sha256'], (panel, digest)
        results[panel] = dict(full_sha256=digest, v13=actual['summary']['candidate'],
                              cases=len(actual['cases']), losses=actual['summary']['losses'])
    return results


if __name__ == '__main__':
    print(json.dumps(check(Path(sys.argv[1])), indent=2))
