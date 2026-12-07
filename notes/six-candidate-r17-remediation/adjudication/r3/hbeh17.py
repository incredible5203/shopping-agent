"""Scratch (R17 r3): for historical invocations whose current-side episodes changed since round 2, print per changed
ordinal: control (round 3), current round 2, current round 3 -- identity, orders/declines/finished, steps, inference
calls, terminal calls, last messages.  usage: hbeh17.py OLD_RUN NEW_RUN HCLASS.json [INDEX...]"""
import gzip, json, sys
OLD, NEW, HC = sys.argv[1:4]
only = set(int(x) for x in sys.argv[4:])
c1 = {r['key']: r for r in json.load(open(OLD + '/comparison.json'))['records']}
c2 = {r['key']: r for r in json.load(open(NEW + '/comparison.json'))['records']}
hc = json.load(open(HC))
def eps(run, side, idx):
    try:
        t = json.load(gzip.open(f'{run}/{side}/{idx:04d}.trace.json.gz'))
    except FileNotFoundError:
        return {}
    return {e['ordinal']: e for e in t['episodes']}
def summ(e):
    if e is None:
        return None
    w = e.get('world') or {}
    keep = {k: w.get(k) for k in ('orders', 'purchases', 'declines', 'finished', 'outcome', 'cart') if k in w}
    msgs = [d.get('text', '')[:140] for d in (e.get('dialogue') or [])][-2:]
    return {'id': (e.get('candidate') or {}).get('identity'), 'file': (e.get('candidate') or {}).get('file'), 'steps': e.get('env_steps'), 'inf': e.get('inference_calls'),
            'term': [t if isinstance(t, str) else (t.get('name') if isinstance(t, dict) else str(t))[:60] for t in (e.get('terminal_calls') or [])][:3],
            'world': json.dumps(keep, sort_keys=True)[:500], 'msgs': msgs, 'exc': [str(x)[:120] for x in (e.get('exceptions') or [])][:2],
            'seq': ' '.join(s[0] if isinstance(s, list) else str(s)[:20] for s in (e.get('env_sequence') or []))[:300]}
for k, v in sorted(hc.items(), key=lambda kv: kv[1]['index']):
    if not v['episode_diffs_vs_round2'] or (only and v['index'] not in only):
        continue
    i2, i1 = c2[k]['index'], c1[k]['index']
    ctl3, cur2, cur3 = eps(NEW, 'control', i2), eps(OLD, 'current', i1), eps(NEW, 'current', i2)
    print('#####', v['index'], v['script'], ' '.join(v['arguments']), 'category=', v['category'], 'old_required=', v['old_required'])
    for o in v['episode_diffs_vs_round2']:
        o = int(o)
        print('  -- ordinal', o)
        for lab, e in (('ctl3', ctl3.get(o)), ('cur2', cur2.get(o)), ('cur3', cur3.get(o))):
            print('    ', lab, json.dumps(summ(e))[:1100])
