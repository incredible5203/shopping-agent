"""Use the 30 original store groups and their complete physical observations as the comparison."""
from multiprocessing import get_context
from pathlib import Path
import runpy, sys

A = Path(__file__).resolve().parent
S = runpy.run_path(str(A.parent / 'v97-plan/screen-Codex.py'))
R, B, K, L, R0 = [S[k] for k in ('R','B','K','L','R0')]
programs = ('combined','edit','compact')

def evaluate(job):
    arm, name = job
    S['work'].__globals__.update(q=q, arm=arm, name=arm, extra=extra)
    return arm, S['work'](name)

if __name__ == '__main__':
    q = Path(sys.argv[1])
    meta = S['read'](q / 'meta.json')['programs']
    if '--pair' in sys.argv:
        programs = ('pair',)
        split = runpy.run_path(str(A/'split-Codex.py'))
        pieces = split['parts'](*[(q/'arms'/(n+'.py')).read_text() for n in ('compact','combined')])
        meta['pair'] = S['Q']['T']['meta'](pieces['pair'])
    for arm in programs:
        assert S['Q']['T']['meta']((q / 'arms' / (arm+'.py')).read_text()) == meta[arm]
    extra = B['decks']() | dict(limits=(R0['visit'], L['cases']()), fees=(K['visit'], K['cases']()))
    order = sorted(R['doc']['results'], key=lambda n: -R['doc']['results'][n]['n'])
    jobs = [(a,n) for n in order for a in programs if not (q/(a+'-'+n+'.json')).exists()]
    if jobs:
        with get_context('fork').Pool(9,maxtasksperchild=5) as pool:
            list(pool.imap_unordered(evaluate, jobs))
    for arm in programs:
        S['collect'].__globals__.update(arm=arm,name=arm)
        S['collect'](q, {n:S['read'](q/(arm+'-'+n+'.json')) for n in order})
