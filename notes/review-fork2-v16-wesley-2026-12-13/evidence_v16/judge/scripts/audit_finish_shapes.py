"""Finishing-call observation shapes (races 49-52): has_note (g1_race_measures) against acceptance (engine51.ok_finish)
and against whether the run continued after the call; key shapes of refused finishing calls without a note."""
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, '/tmp/claude-1001/s/316611170844/scratchpad/v16wf/judge/mirror_new/forks/fork_2/analysis/tools')
import collections, glob, gzip, json
import g1_race_measures as G
E = G.E
H = '/work/_tensor/oro/harvest'
RAWS = {49: f'{H}/race49-2026-12-10/raw', 50: f'{H}/race50-2026-12-11/raw', 51: f'{H}/race51-2026-12-12/raw',
        52: f'{H}/race52-2026-12-13/raw2'}


def shape(o):
    if isinstance(o, dict):
        return '{' + ','.join(f'{k}:{type(v).__name__}' if not isinstance(v, dict) else f'{k}:{shape(v)}' for k, v in sorted(o.items())) + '}'
    return type(o).__name__


for race, raw in RAWS.items():
    T = collections.Counter(); shapes = collections.Counter(); ex = {}
    for f in glob.glob(f'{raw}/feedback/*/*.json.gz'):
        b = json.load(gzip.open(f))['body']
        w = (b.get('family') or '')[:8]
        it = b['interaction']
        first = True
        for si, s in enumerate(it):
            for c in s['calls']:
                r = G.role_of(c)
                if r not in ('buy', 'refuse'):
                    continue
                o = c.get('observation')
                note, ok = G.has_note(o), E.ok_finish(o)
                last = si == len(it) - 1
                T[(w, c['tool_name'], r, 'first' if first else 'later', 'note' if note else 'no note',
                   'accepted' if ok else 'not accepted', 'last step' if last else 'run went on')] += 1
                if not note and not ok and not last:
                    shapes[(w, c['tool_name'], r, shape(o))] += 1
                if note and (ok or last):
                    ex.setdefault((w, c['tool_name'], r, ok, last), json.dumps(o)[:300])
                first = False
    print(f'======== race {race}')
    for k, v in sorted(T.items()):
        print('  ', k, v)
    print('  refused-looking finishing calls without a note (not accepted, run went on): shapes')
    for k, v in sorted(shapes.items(), key=lambda x: -x[1])[:25]:
        print('     ', k, v)
    for k, v in ex.items():
        print('  example note on an accepted/last call', k, v)
