"""Scratch: print compact table rows for invocations. usage: python3 -I show.py INV[,INV...]"""
import json, sys
want = {int(x) for x in sys.argv[1].split(',')}
for line in open('/tmp/claude-1000/s/299790369037/scratchpad/r17-adjudication/hist-mixed-work/table.jsonl'):
    r = json.loads(line)
    if r['inv'] not in want:
        continue
    def o(x):
        def ln(l):
            return f'{l[0]}/{l[1]}x{l[2]}@{l[3]}' if isinstance(l, list) and len(l) == 4 else json.dumps(l)[:50]
        return ';'.join('+'.join(ln(l) for l in od) if isinstance(od, list) else json.dumps(od)[:80] for od in x) or '-'
    print(r['inv'], r['i'], r['cat'][:12], (r['idb'] or '')[-5:], o(r['oa']), '->', o(r['ob']), 'st', r['st'], 'inf', r['inf'], 'm', r['m'],
          'fin', r['fin'], r['ta'] if r['ta'] != r['tb'] else '', r['tb'] if r['ta'] != r['tb'] else '')
