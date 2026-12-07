"""Scratch (R17 r3): diff current-side replay episodes between two runs by execution ordinal.
usage: epdiff17.py OLD_RUN NEW_RUN CASE [CASE...]"""
import gzip, json, re, sys
OLD, NEW = sys.argv[1:3]
IDV = re.compile(r'\.v\d+')
def norm(e):
    e = json.loads(json.dumps(e))
    for k in ('pid', 'thread_main'):
        e.pop(k, None)
    c = e.get('candidate') or {}
    c.pop('external_sha256', None)
    if 'identity' in c: c['identity'] = IDV.sub('.vX', c['identity'] or '')
    return e
def load(run, case):
    d = json.load(gzip.open(f'{run}/current/{case}.json.gz'))
    out = {}
    for cs in d['cases']:
        for e in cs['episodes']:
            out[(cs['label'], e['ordinal'])] = e
    return out
for case in sys.argv[3:]:
    a, b = load(OLD, case), load(NEW, case)
    print('===', case, len(a), len(b))
    for k in sorted(set(a) | set(b), key=str):
        ea, eb = a.get(k), b.get(k)
        if ea is None or eb is None:
            print('  missing', k, ea is None, eb is None); continue
        na, nb = norm(ea), norm(eb)
        if na != nb:
            diffs = sorted(x for x in set(na) | set(nb) if na.get(x) != nb.get(x))
            print('  ', k, (eb.get('candidate') or {}).get('identity'), diffs)
            for x in diffs:
                if x in ('world', 'terminal_calls', 'finished', 'dialogue', 'env_steps', 'inference_calls', 'exceptions'):
                    print('      a.%s=%s' % (x, json.dumps(na.get(x))[:600]))
                    print('      b.%s=%s' % (x, json.dumps(nb.get(x))[:600]))
