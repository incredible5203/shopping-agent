"""Measured per-call usage from the recorded real-model calls (no paid calls). Usage: python3 real_usage.py <real-inference-repro dir>"""
import json, sys, collections, statistics as st
base = sys.argv[1]
rows = []
for run in ('run1', 'run2', 'run3'):
    for line in open(f'{base}/{run}/calls.jsonl'):
        r = json.loads(line); resp = r.get('response') if isinstance(r.get('response'), dict) else {}
        u = resp.get('usage') or {}; ch = (resp.get('choices') or [{}])[0]
        rows.append(dict(run=run, slot=r['episode'].split(':')[0], goal=r['episode'].split(':')[1], model=r['model'].split('/')[-1],
                         pin=u.get('prompt_tokens'), pout=u.get('completion_tokens'), cost=r.get('cost') or u.get('cost') or 0.0,
                         finish=ch.get('finish_reason'), cap=(r.get('request') or {}).get('max_tokens')))
print(f"recorded calls: {len(rows)}; total cost ${sum(x['cost'] for x in rows):.4f}")
print(f"\n{'model':22s} {'calls':>5s} {'in tok mean':>11s} {'out tok mean':>12s} {'out max':>7s} {'$/call mean':>11s} {'length-stops':>12s} caps")
for m in sorted({x['model'] for x in rows}):
    g = [x for x in rows if x['model'] == m]
    print(f"{m:22s} {len(g):5d} {st.mean(x['pin'] or 0 for x in g):11.0f} {st.mean(x['pout'] or 0 for x in g):12.0f} {max(x['pout'] or 0 for x in g):7d} {st.mean(x['cost'] for x in g):11.4f} {sum(x['finish']=='length' for x in g):>5d}/{len(g):<5d} {sorted({x['cap'] for x in g})}")
print(f"\n{'slot':5s} {'calls':>5s} {'episodes':>8s} {'$ total':>8s} {'$/episode':>9s} {'length-stops':>12s} models")
for s in sorted({x['slot'] for x in rows}):
    g = [x for x in rows if x['slot'] == s]; eps = {x['goal'] for x in g}
    print(f"{s:5s} {len(g):5d} {len(eps):8d} {sum(x['cost'] for x in g):8.4f} {sum(x['cost'] for x in g)/len(eps):9.4f} {sum(x['finish']=='length' for x in g):12d} {dict(collections.Counter(x['model'] for x in g))}")
print("\nlength-stopped calls: slot/goal/model/out tokens/cap")
for x in rows:
    if x['finish'] == 'length': print(f"  {x['slot']} {x['goal']} {x['model']} out={x['pout']} cap={x['cap']}")
