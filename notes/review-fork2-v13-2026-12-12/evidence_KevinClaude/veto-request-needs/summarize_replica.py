"""Confusion tables and order-weighted net for veto_replica.py output.
Usage: python3 -I summarize_replica.py replica_<tag>.jsonl [detail]"""
import sys
sys.dont_write_bytecode = True
import json, collections, gzip

rows = [json.loads(l) for l in open(sys.argv[1])]
DETAIL = len(sys.argv) > 2
TASKS = json.load(gzip.open('/work/_tensor/oro/private/oro/notes/qualifying-replica/data/tasks.json.gz'))
DECLINE = {t: v['labels'].get('decline', {}).get('category') for t, v in TASKS.items()}


def clause_group(c):
    if not c:
        return ''
    if c.startswith('KEY-ABSENT'):
        return 'key-absent'
    if c.startswith('OWN-VALUE'):
        return 'own-value'
    return 'other:' + c


def kind(r, flags='hold'):
    if r['status'] != 'ok':
        return 'no detail record'
    if not r['owners']:
        return 'not owned (veto cannot apply)'
    ruled = r['ruled_hold'] if flags == 'hold' else r['ruled_finish']
    cl = r['clause'] if flags == 'hold' else r['clause_finish']
    if not ruled:
        raw = any(v[0] for v in cl.values())
        return 'not ruled (overruled: line_proven)' if raw else 'not ruled'
    n = str(ruled[0][1])
    return 'ruled: ' + clause_group(cl[n][0])


def acc(r):
    return 'accepted' if r['category'] == 'correct' else 'rejected:' + r['category']


def table(flags, weight):
    t = collections.defaultdict(collections.Counter)
    for r in rows:
        t[acc(r)][kind(r, flags)] += r['orders'] if weight else 1
    cols = sorted({c for v in t.values() for c in v})
    print(f"\n== flags={flags} ({'read=True' if flags == 'hold' else 'read=False, loose=True'}), {'weighted by real orders' if weight else 'listings'}")
    for a in sorted(t):
        print(f'  {a:32s}', ' | '.join(f'{c}: {t[a][c]}' for c in cols if t[a][c]), '| total', sum(t[a].values()))
    tot = collections.Counter()
    for v in t.values():
        tot.update(v)
    print('  ALL                             ', ' | '.join(f'{c}: {tot[c]}' for c in cols if tot[c]), '| total', sum(tot.values()))


def outcome(r):
    """hold path with room (ruled_hold): code swap when a listing states every need, else hold note then decline."""
    t = r['task']
    if not r.get('ruled_hold'):
        return None
    pick, lab = r.get('hold_pick'), r.get('hold_pick_label')
    if pick:
        return ('swap', lab)
    return ('hold, then decline unless the model re-carts', DECLINE[t])


def late(r):
    t = r['task']
    if not r.get('ruled_hold'):
        return None
    b = r.get('late_basket')
    if b:
        return ('proven basket', r['late_basket_label'][0] if len(b) == 1 else 'multi')
    return ('decline', DECLINE[t])


for flags in ('hold', 'finish'):
    for w in (False, True):
        table(flags, w)

print('\n== hold path with room: what each ruled order becomes (weighted by real orders; listings in brackets)')
net = collections.Counter()
nl = collections.Counter()
for r in rows:
    o = outcome(r)
    if not o:
        continue
    before = r['category']
    after = o[1]
    key = (('accepted' if before == 'correct' else 'rejected'), o[0], after)
    net[key] += r['orders']
    nl[key] += 1
for k in sorted(net):
    print('  ', k, net[k], f'[{nl[k]}]')
harm = sum(v for (b, how, a), v in net.items() if b == 'accepted' and a != 'correct')
rescue = sum(v for (b, how, a), v in net.items() if b == 'rejected' and a == 'correct')
print('  correct -> not correct (hold path):', harm, '| wrong -> correct (hold path):', rescue, '| net', rescue - harm)

print('\n== late path (order_proven -> proven_basket, else decline)')
lt = collections.Counter()
for r in rows:
    o = late(r)
    if o:
        lt[(('accepted' if r['category'] == 'correct' else 'rejected'), o[0], o[1])] += r['orders']
for k in sorted(lt):
    print('  ', k, lt[k])
harm = sum(v for (b, how, a), v in lt.items() if b == 'accepted' and a != 'correct')
rescue = sum(v for (b, how, a), v in lt.items() if b == 'rejected' and a == 'correct')
print('  correct -> not correct (late path):', harm, '| wrong -> correct (late path):', rescue, '| net', rescue - harm)

print('\n== hold note (no code swap): open listings it names, by label (weighted by orders of the held listing)')
hn = collections.Counter()
for r in rows:
    if r.get('ruled_hold') and not r.get('hold_pick'):
        labs = r.get('note_open_label') or []
        hn[(r['task'], r['category'], 'open names: ' + ','.join(labs) if labs else 'no open listing')] += r['orders']
for k in sorted(hn):
    print('  ', k, hn[k])

if DETAIL:
    print('\n== ruled listings')
    for r in rows:
        if r.get('ruled_hold') or r.get('ruled_finish'):
            n = str((r['ruled_hold'] or r['ruled_finish'])[0][1])
            print(' ', r['task'], r['listing'], r['category'], r['orders'], '| hold:', bool(r['ruled_hold']), r['clause'][n][0], '|', r['clause'][n][1][:60],
                  '| finish:', bool(r['ruled_finish']), r['clause_finish'][n][0], '| pick', r.get('hold_pick'), r.get('hold_pick_label'),
                  '| own', r.get('own_values'))
