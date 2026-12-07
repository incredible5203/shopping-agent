"""Scratch (R17 rounds 4+; candidate hashes from candhash17): for every adjudication-required or console-changed invocation of a historical paired run, compare
the NEW run with the OLD run (same key): control raw console + trace must be unchanged, and the current side is compared
after normalizing temp paths, object addresses, engine identity versions and the repaired candidates' file SHA-256.
usage: hepdiff17.py OLD_RUN NEW_RUN OUT.json
Per key: class 'same' (current normalized console and every traced episode by ordinal identical to OLD),
'changed' (lists differing ordinals with the differing fields and the normalized stdout/stderr diff), or 'new' (key not
required in OLD)."""
import difflib, gzip, json, re, sys
OLD, NEW, OUT = sys.argv[1:4]
ADDR = re.compile(r'0x[0-9a-f]{6,}')
TMP = re.compile(r'/tmp/[^\s"\']*')
sys.path.insert(0, '/tmp/claude-1000/s/299790369037/scratchpad/r17-adjudication/r4')
import candhash17  # noqa: E402
_cand = candhash17.normalizer(OLD, NEW)
def n(s):
    return _cand(TMP.sub('<TMP>', ADDR.sub('0xADDR', s)))
def raw(run, side, idx, kind):
    try:
        return gzip.open(f'{run}/{side}/{idx:04d}.{kind}.gz', 'rt', errors='replace').read()
    except FileNotFoundError:
        return None
def episodes(run, side, idx):
    t = raw(run, side, idx, 'trace.json')
    if t is None:
        return None
    out = {}
    for e in json.loads(t).get('episodes', []):
        e = dict(e); e.pop('pid', None); e.pop('thread_main', None)
        out[e['ordinal']] = json.loads(n(json.dumps(e, sort_keys=True)))
    return out
c1, c2 = json.load(open(OLD + '/comparison.json')), json.load(open(NEW + '/comparison.json'))
old = {r['key']: r for r in c1['records']}
res = {}
for r in c2['records']:
    if not (r['adjudication_required'] or r['console_changed']):
        continue
    k, i = r['key'], r['index']
    o = old.get(k)
    entry = {'index': i, 'category': r['category'], 'script': r['script'], 'arguments': r['arguments'],
             'old_required': bool(o and (o['adjudication_required'] or o['console_changed']))}
    if o is None:
        entry['class'] = 'new'; res[k] = entry; continue
    j = o['index']
    ctl_same = all(raw(OLD, 'control', j, kd) == raw(NEW, 'control', i, kd) for kd in ('stdout', 'stderr', 'trace.json'))
    sd = {}
    for kd in ('stdout', 'stderr'):
        a, b = n(raw(OLD, 'current', j, kd) or ''), n(raw(NEW, 'current', i, kd) or '')
        if a != b:
            sd[kd] = [l[:300] for l in difflib.unified_diff(a.splitlines(), b.splitlines(), lineterm='', n=0) if not l.startswith(('---', '+++', '@@'))][:60]
    ea, eb = episodes(OLD, 'current', j), episodes(NEW, 'current', i)
    eds = {}
    if (ea is None) != (eb is None):
        eds['trace'] = 'present on one side only'
    elif ea is not None:
        for ordn in sorted(set(ea) | set(eb)):
            x, y = ea.get(ordn), eb.get(ordn)
            if x != y:
                eds[ordn] = sorted(f for f in set(x or {}) | set(y or {}) if (x or {}).get(f) != (y or {}).get(f))
    entry.update({'control_unchanged': ctl_same, 'console_diff': sd, 'episode_diffs': {str(k2): v for k2, v in eds.items()},
                  'process': [o['sides']['current'].get('process_outcome'), r['sides']['current'].get('process_outcome')],
                  'class': 'same' if (ctl_same and not sd and not eds) else 'changed'})
    res[k] = entry
json.dump(res, open(OUT, 'w'), indent=1)
from collections import Counter
print(len(res), Counter(v['class'] for v in res.values()), 'control changed:', sum(1 for v in res.values() if v.get('control_unchanged') is False))
for k, v in res.items():
    if v['class'] != 'same':
        print(v['class'], v['index'], v['script'], ' '.join(v['arguments']), 'ord-diffs=', list(v.get('episode_diffs', {}))[:12], 'console=', list(v.get('console_diff', {})))
