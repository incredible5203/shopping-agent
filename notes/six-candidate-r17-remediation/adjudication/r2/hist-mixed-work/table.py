"""Scratch: compact table of every adjudication-required MIXED episode (control a vs current b).
usage: python3 -I table.py OUT.jsonl"""
import gzip, json, sys
RUN = '/work/_tensor/oro/private/oro/notes/six-candidate-r17-remediation/paired/release-historical/'
FAM = '/tmp/claude-1000/s/299790369037/scratchpad/r17-adjudication/hist-family.json'
fam = json.load(open(FAM))
c = json.load(open(RUN + 'comparison.json'))


def okey(e):
    w = e.get('world') or {}
    out = []
    for od in w.get('orders') or []:
        if isinstance(od, dict) and 'lines' in od:
            out.append([[l.get('pid') or l.get('id') or l.get('product_id'), l.get('sku') or l.get('variant'),
                         l.get('qty') or l.get('how_many') or l.get('quantity'), l.get('price_at_order') or l.get('price')]
                        for l in od['lines']] + ([['charged', od.get('charged')]] if 'charged' in od else []))
        else:
            out.append(od)
    return out


def msgs(e):
    return len(e.get('dialogue') or [])


out = open(sys.argv[1], 'w')
for rec in c['records']:
    if fam[rec['key']] != 'MIXED' or not (rec['adjudication_required'] or rec['console_changed']):
        continue
    eps = [e for e in ((rec.get('comparison') or {}).get('episodes') or []) if e.get('adjudication_required')]
    if not eps:
        continue
    inv = rec['index']
    A = json.load(gzip.open(f'{RUN}control/{inv:04d}.trace.json.gz'))['episodes']
    B = json.load(gzip.open(f'{RUN}current/{inv:04d}.trace.json.gz'))['episodes']
    for ce in eps:
        i = ce['index']
        a = A[i] if i < len(A) else {}
        b = B[i] if i < len(B) else {}
        row = {'inv': inv, 'i': i, 'cat': ce['category'], 'ida': (a.get('candidate') or {}).get('identity'),
               'idb': (b.get('candidate') or {}).get('identity'), 'fileb': (b.get('candidate') or {}).get('file'),
               'oa': okey(a), 'ob': okey(b), 'ta': [t.get('name') for t in a.get('terminal_calls') or []],
               'tb': [t.get('name') for t in b.get('terminal_calls') or []],
               'st': [a.get('env_steps'), b.get('env_steps')], 'inf': [a.get('inference_calls'), b.get('inference_calls')],
               'ca': a.get('env_counts'), 'cb': b.get('env_counts'), 'm': [msgs(a), msgs(b)],
               'fin': [a.get('finished'), b.get('finished')], 'keys': sorted((ce.get('differences') or {}).keys())}
        out.write(json.dumps(row) + '\n')
