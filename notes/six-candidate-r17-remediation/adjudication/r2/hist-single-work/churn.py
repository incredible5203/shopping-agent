import sys, json, collections
sys.path.insert(0, '.')
import hs_common as H
MUT = ('put', 'add', 'take', 'remove', 'drop', 'trolley_line', 'basket_line', 'hold')
def muts(e):
    n = 0
    for s in e.get('env_sequence') or []:
        nm = s[0].lower()
        if any(m in nm for m in MUT) and not any(x in nm for x in ('contents', 'view', 'inspect')):
            n += 1
    return n
def ordered(e):
    return bool((e.get('world') or {}).get('orders')) or bool(e.get('terminal_calls'))
if __name__ == '__main__':
    fam = json.load(open(H.SCR + '/hist-family.json'))
    req = [r for r in H.comparison()['records'] if fam[r['key']] in ('SINGLE', 'CROSS') and (r['adjudication_required'] or r['console_changed'])]
    rows = []
    for rec in req:
        idx = rec['index']
        if not rec.get('comparison'):
            continue
        A, B = H.episodes('control', idx), H.episodes('current', idx)
        for ce in rec['comparison']['episodes']:
            if not ce.get('adjudication_required'): continue
            i = ce['index']
            a, b = A[i], B[i]
            if ordered(b): continue
            ma, mb = muts(a), muts(b)
            if mb >= 5 and mb > ma:
                rows.append((idx, i, b['candidate']['identity'][-24:], a['env_steps'], b['env_steps'], ma, mb, ordered(a)))
    c = collections.Counter((r[0], r[2]) for r in rows)
    for k, v in sorted(c.items()): print(k, v)
    json.dump(rows, open('churn.json', 'w'))
