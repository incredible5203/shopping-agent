"""Compare fork_2's recorded-input summaries at fixed replica run cutoffs.

The vocabulary probe stops after its input-dependent sections. Its independent
synthetic cases and catalogue sweep are deliberately outside this comparison.
"""

from contextlib import redirect_stdout
import glob
import io
from pathlib import Path
import re
import runpy
import sys
from unittest.mock import patch

BASE = Path.cwd() / 'forks/fork_2'
REAL = glob.glob


class RecordedSummaryReady(Exception):
    pass


def stop_before_synthetic_cases(*args):
    raise RecordedSummaryReady


def compare(check, cutoff):
    def recorded(pattern, *args, **kwargs):
        rows = REAL(pattern, *args, **kwargs)
        if pattern.endswith('run*-replica'):
            rows = [r for r in rows if int(re.search(r'run(\d+)', Path(r).name).group(1)) <= cutoff]
        return rows

    path = BASE / f'checks/{check}.py'
    results = []
    for version in (12, 13):
        run = runpy.run_path(str(path), run_name='review')['main']
        if check == 'vocab_binding':
            run.__globals__['synthetic_cases'] = stop_before_synthetic_cases
        args = [check, str(BASE / f'agent_v{version}.py')]
        stream = io.StringIO()
        with patch.object(glob, 'glob', recorded), patch.object(sys, 'argv', args), redirect_stdout(stream):
            try:
                run()
            except RecordedSummaryReady:
                assert check == 'vocab_binding'
        rows = stream.getvalue().splitlines()
        results.append(rows)
        print(check, 'through', cutoff, 'on v' + str(version))
        for row in rows:
            if row.startswith('requirements read') or '(correct)' in row:
                print(row)
    print('identical recorded outputs', results[0] == results[1])


if __name__ == '__main__':
    for name in ('d123_replay', 'vocab_binding'):
        for limit in (62, 64, 66):
            compare(name, limit)
