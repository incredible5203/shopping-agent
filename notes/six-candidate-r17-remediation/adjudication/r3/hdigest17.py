"""Scratch: digest every adjudication-required episode of the R16 historical release."""
import json, sys
from collections import Counter
P = sys.argv[1]
c = json.load(open(P + '/comparison.json'))
out = open(sys.argv[2], 'w')
for rec in c['records']:
    if not (rec['adjudication_required'] or rec['console_changed']):
        continue
    for e in ((rec.get('comparison') or {}).get('episodes') or []):
        if not e.get('adjudication_required'):
            continue
        d = e.get('differences') or {}
        r = {'inv': rec['index'], 'script': rec['script'], 'args': rec['arguments'], 'i': e['index'], 'cat': e['category'],
             'id': (e.get('candidate') or {}).get('identity'), 'file': (e.get('candidate') or {}).get('file'), 'keys': sorted(d)}
        if 'order' in d:
            r['oa'], r['ob'] = d['order'].get('a'), d['order'].get('b')
        if 'resources' in d:
            a, b = d['resources']['a'] or {}, d['resources']['b'] or {}
            r['steps'] = [a.get('env_steps'), b.get('env_steps')]; r['inf'] = [a.get('inference_calls'), b.get('inference_calls')]
            r['same_counts'] = a.get('env_counts') == b.get('env_counts')
        if 'dialogue' in d:
            r['dlg'] = [[(x.get('text'), x.get('reply')) for x in (d['dialogue'].get(s) or [])] for s in ('a', 'b')]
        if 'candidate_file' in d:
            r['cf'] = d['candidate_file']
        out.write(json.dumps(r, default=str) + '\n')
