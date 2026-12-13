"""Swap-and-revert (SR) runs of train and sasu_v8, races 50-52: where the swap fell, steps left at it (task limit =
largest step count of the task), prices of the listing that left (A) and the one that entered (B), and whether the
swap was reverted. pick_swap (D1) can fire with any left() > tail()+1; silent_hold (D3) only with left() >= tail()+12.
Race bodies do not show whether code or the model made a write: the class is a signature only.
Usage: python3 -I -B sr_detail.py RAW [RAW ...]"""
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, '/tmp/claude-1001/s/316611170844/scratchpad/v16wf/judge/mirror_new/forks/fork_2/analysis/tools')
sys.path.insert(0, '/tmp/claude-1001/s/316611170844/scratchpad/v16wf/judge/scripts')
import collections, json, re
import g1_race_measures as G
import endgame_null as N

PRICE_KEYS = ('fee', 'price', 'item_amount', 'charge_amount', 'cost', 'unit_price')


def prices(body):
    p = {}
    for s in body['interaction']:
        for c in s['calls']:
            txt = json.dumps(c.get('observation'))
            for m in re.finditer(r'item_id: (p-[0-9a-f]{12})[^"]*?\| price: (\d+)', txt):
                p.setdefault(m.group(1), int(m.group(2)))
            st = [c.get('observation')]
            while st:
                x = st.pop()
                if isinstance(x, dict):
                    pid = next((v for v in x.values() if isinstance(v, str) and G.PID.fullmatch(v)), None)
                    pk = next((x[k] for k in PRICE_KEYS if isinstance(x.get(k), int)), None)
                    if pid and pk is not None:
                        p.setdefault(pid, pk)
                    st.extend(v for v in x.values() if isinstance(v, (dict, list)))
                elif isinstance(x, list):
                    st.extend(v for v in x if isinstance(v, (dict, list)))
    return p


import glob, gzip
for raw in sys.argv[1:]:
    sel = json.load(open(f'{raw}/race-selection.json'))['agents']
    runs = N.runs_of(raw)
    limit = collections.Counter()
    for r in runs:
        limit[r['task']] = max(limit[r['task']], r['steps'])
    print(f'==== {raw.split("/")[-2]}')
    tally = collections.Counter()
    for r in runs:
        if not r['ends']:
            continue
        first = r['ends'][0]
        if not N.sr(r['cf'], first):
            continue
        W = G.WINDOW
        before = [x for x in r['cf'] if x[0] < first[0] - W]
        seq = ([before[-1]] if before else [(-1, 0, frozenset())]) + [x for x in r['cf'] if (x[0], x[1]) < first[:2] and x[0] >= first[0] - W]
        ids = lambda s: {i for i, q in s}
        for j in range(1, len(seq)):
            left = ids(seq[j - 1][2]) - ids(seq[j][2])
            entered = ids(seq[j][2]) - ids(seq[j - 1][2])
            start = seq[j][0]
            if left and not entered and j >= 2 and seq[j][0] - seq[j - 1][0] == 1:
                entered = ids(seq[j - 1][2]) - ids(seq[j - 2][2]); start = seq[j - 1][0]
            if left and entered and any(left & ids(s) for _, _, s in seq[j + 1:]):
                break
        lim = limit[r['task']]
        steps_left = lim - start   # steps left before the swap's first write (1-based step = start+1)
        cls = 'left < 13 (D1 or model; not D3)' if steps_left < 13 else 'left >= 13 (D1, D3 or model)'
        key = (r['agent'], cls)
        tally[key] += 1
        if r['agent'] not in ('train', 'sasu_v8'):
            continue
        # prices need the body again
        b = None
        for agent in sel:
            if agent['agent_name'] != r['agent']:
                continue
        print(f"  {r['agent']:8} {r['task']} {r['v']} {r['world']} {r['term']:14} {str(r['cat']):26} swap at step {start+1} "
              f"(left {steps_left} of {lim}), A {sorted(left)} -> B {sorted(entered)}, first finish at {first[0]+1} ({lim-first[0]-1} left) | {cls}")
    print('  tally (all agents):')
    agents = sorted({a for a, c in tally})
    for a in agents:
        print(f"     {a[:20]:20} " + ', '.join(f"{c}: {tally[(a, c)]}" for c in ('left < 13 (D1 or model; not D3)', 'left >= 13 (D1, D3 or model)')))
    field = [tally[(a, 'left < 13 (D1 or model; not D3)')] for a in {x['agent'] for x in runs} if a != 'train']
    print(f"  field per-agent SR with left < 13: {sorted(field)}; pooled {sum(field)} over {len(field)} agents")
