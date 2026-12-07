"""Scratch (R17): digest every adjudication-required episode of a paired test/replay comparison.
usage: digest17.py RUN_DIR OUT.jsonl"""
import json, sys
from collections import Counter
P = sys.argv[1].rstrip('/') + '/'
c = json.load(open(P + 'comparison.json'))

def family(node, cand):
    f = (cand or {}).get('file') or ''
    ident = (cand or {}).get('identity') or ''
    for key, fam in (('single', 'single'), ('multi', 'multi'), ('mixed', 'mixed')):
        if key in f or key in ident:
            return fam
    low = node.lower()
    for key, fam in (('single', 'single'), ('multi', 'multi'), ('mixed', 'mixed')):
        if key in low:
            return fam
    return 'other'

rows = []
for k, v in c['changed'].items():
    for e in v.get('episodes', []):
        if not e['adjudication_required']:
            continue
        d = e['differences'] or {}
        cand = e.get('candidate') or {}
        r = {'node': k, 'index': e['index'], 'cat': e['category'], 'file': cand.get('file'), 'identity': cand.get('identity'),
             'family': family(k, cand), 'outcomes': v.get('outcomes'), 'diff_keys': sorted(d), 'tags': v.get('tags')}
        if 'order' in d: r['order'] = d['order']
        if 'world' in d:
            wa, wb = d['world']['a'] or {}, d['world']['b'] or {}
            r['world_keys'] = sorted(x for x in set(wa) | set(wb) if wa.get(x) != wb.get(x))
            r['world_b'] = {x: wb.get(x) for x in r['world_keys']}
            r['world_a'] = {x: wa.get(x) for x in r['world_keys']}
        if 'terminal_calls' in d: r['terminal'] = d['terminal_calls']
        if 'dialogue' in d:
            r['dlg_a'] = [(x.get('text'), x.get('reply')) for x in (d['dialogue']['a'] or [])]
            r['dlg_b'] = [(x.get('text'), x.get('reply')) for x in (d['dialogue']['b'] or [])]
        if 'resources' in d:
            ra, rb = d['resources']['a'] or {}, d['resources']['b'] or {}
            r['res'] = {'steps': [ra.get('env_steps'), rb.get('env_steps')], 'inf': [ra.get('inference_calls'), rb.get('inference_calls')],
                        'counts': [ra.get('env_counts'), rb.get('env_counts')]}
        if 'sequence' in d:
            r['seq_a'] = [s[0] + (':' + json.dumps(s[1], sort_keys=True)[:100]) for s in (d['sequence']['a'] or [])]
            r['seq_b'] = [s[0] + (':' + json.dumps(s[1], sort_keys=True)[:100]) for s in (d['sequence']['b'] or [])]
        for key in ('exceptions', 'env_events', 'events', 'finished', 'candidate_file'):
            if key in d: r[key] = d[key]
        rows.append(r)
with open(sys.argv[2], 'w') as f:
    for r in rows:
        f.write(json.dumps(r, sort_keys=True, default=str) + '\n')
print(len(rows), Counter(r['cat'] for r in rows), Counter(r['family'] for r in rows))
print(json.dumps(c.get('summary'))[:2000])
