import json, collections, sys
STATE = 'not read, not priced or not on the shelf'
R = [json.loads(l) for l in open('replay.jsonl')]
errs = collections.Counter()
for rs in ('RS1', 'RS2'):
    for v in ('v0', 'v8', 'v11'):
        S = [r for r in R if r['rs'] == rs and r['v'] == v]
        lines = ro = ror = gate = st = 0; eps_gate = 0; sound_f = 0; U = set(); Ur = set(); Ug = set(); Tr = set(); Tg = set(); Tall = set(); Uall = set()
        proven = 0; bf = 0
        for r in S:
            gl = {x[0] for x in r['rl']} if isinstance(r['rl'], list) else set()
            if isinstance(r['rl'], str): errs[(rs, v, 'rl')] += 1
            if gl: eps_gate += 1
            if r['sound'] is False: sound_f += 1
            if r.get('bf'): bf += 1
            Tall.add((r['race'], r['task']))
            for l, d in r['lines'].items():
                lines += 1; key = (r['race'], r['task'], l); Uall.add(key)
                if str(d['ro']).startswith('ERR') or str(d['ro_read']).startswith('ERR'): errs[(rs, v, 'ro')] += 1
                if d.get('proven') is True: proven += 1
                if d['ro'] == STATE: st += 1
                elif d['ro']: ro += 1; U.add(key); Tr.add(key[:2])
                if d['ro_read'] and d['ro_read'] != STATE: ror += 1; Ur.add(key)
                if l in gl: gate += 1; Ug.add(key); Tg.add(key[:2])
        print(rs, v, 'eps', len(S), 'lines', lines, '| ruled_out(req)', ro, 'state', st, '| ruled_out_read', ror, '| gate lines', gate, 'in eps', eps_gate,
              '| cart_sound False', sound_f, '| uniq ruled', len(U), 'uniq gate', len(Ug), 'of', len(Uall), '| tasks ruled', len(Tr), 'tasks gate', len(Tg), 'of', len(Tall),
              '| line_proven True', proven, '| basket_faults nonempty', bf)
print('errors', dict(errs))
