"""Late swaps before the first finishing call (races 50-52), every agent: a listing A leaves the cart and a listing B
enters, in one write or in two writes at consecutive steps, with fewer than 13 steps left at the swap's first write
(task limit = largest step count of the task). silent_hold (D3) cannot act there; pick_swap (D1) can, and so can a model.
Kinds: reverted (A back before the first finishing call) or kept. Price relation from prices seen in the run.
Race bodies do not show who made a write: signature only.
Usage: python3 -I -B late_swaps.py RAW [RAW ...]"""
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, '/tmp/claude-1001/s/316611170844/scratchpad/v16wf/judge/mirror_new/forks/fork_2/analysis/tools')
sys.path.insert(0, '/tmp/claude-1001/s/316611170844/scratchpad/v16wf/judge/scripts')
import collections, glob, gzip, json, re
import g1_race_measures as G
import endgame_cases as EC

PRICE_KEYS = ('fee', 'price', 'item_amount', 'charge_amount', 'cost', 'unit_price', 'amount_each')


def prices(body):
    p = {}
    for s in body['interaction']:
        for c in s['calls']:
            txt = json.dumps(c.get('observation'))
            for m in re.finditer(r'item_id: (p-[0-9a-f]{12}) \|[^"]*?\| price: (\d+)', txt):
                p.setdefault(m.group(1), int(m.group(2)))
            st = [c.get('observation')]
            while st:
                x = st.pop()
                if isinstance(x, dict):
                    pid = next((v for v in x.values() if isinstance(v, str) and re.fullmatch(r'p-[0-9a-f]{12}', v)), None)
                    pk = next((x[k] for k in PRICE_KEYS if isinstance(x.get(k), int) and not isinstance(x.get(k), bool)), None)
                    if pid and pk is not None:
                        p.setdefault(pid, pk)
                    st.extend(v for v in x.values() if isinstance(v, (dict, list)))
                elif isinstance(x, list):
                    st.extend(v for v in x if isinstance(v, (dict, list)))
    return p


def late_swaps(body, limit):
    cf, ends = EC.sequence(body, EC.cart_of_fixed)
    if not ends:
        return []
    first = ends[0]
    seq = [x for x in cf if (x[0], x[1]) < first[:2]]
    ids = lambda s: {i for i, q in s}
    out = []
    for j in range(1, len(seq)):
        left = ids(seq[j - 1][2]) - ids(seq[j][2])
        if not left:
            continue
        entered = ids(seq[j][2]) - ids(seq[j - 1][2]); start = seq[j][0]
        if not entered and j >= 2 and seq[j][0] - seq[j - 1][0] == 1:
            entered = ids(seq[j - 1][2]) - ids(seq[j - 2][2]); start = seq[j - 1][0]
        if not entered or limit - start >= 13:
            continue
        back = any(left & ids(s) for _, _, s in seq[j + 1:])
        out.append((start + 1, limit - start, sorted(left), sorted(entered), back, first[0] + 1))
    return out


for raw in sys.argv[1:]:
    sel = json.load(open(f'{raw}/race-selection.json'))['agents']
    bodies = []
    for agent in sel:
        doc = json.load(gzip.open(f"{raw}/race/{agent['race_id']}/{agent['agent_version_id']}/problems.json.gz"))
        for group in (doc.get('body') or {}).get('generated_results') or []:
            for item in (group.get('items') or {}).get('items') or []:
                eid = item.get('episode_result_id')
                fs = glob.glob(f'{raw}/feedback/{eid[:2]}/{eid}.json.gz') if eid else []
                if fs:
                    bodies.append((agent['agent_name'], (item.get('validator_hotkey') or '')[:6], json.load(gzip.open(fs[0]))['body']))
    limit = collections.Counter()
    for a, v, b in bodies:
        limit[b['task_id']] = max(limit[b['task_id']], b['step_count'])
    per = collections.defaultdict(collections.Counter)
    print(f'==== {raw.split("/")[-2]}')
    for a, v, b in bodies:
        sw = late_swaps(b, limit[b['task_id']])
        if not sw:
            continue
        pr = prices(b)
        kinds = set()
        for st, lft, A, B, back, ff in sw:
            pa = sum(pr.get(i, 0) for i in A) if all(i in pr for i in A) else None
            pb = sum(pr.get(i, 0) for i in B) if all(i in pr for i in B) else None
            rel = 'B cheaper' if pa is not None and pb is not None and pb < pa else 'B dearer/equal' if pa is not None and pb is not None else 'price unknown'
            kinds.add(('reverted' if back else 'kept', rel))
            if a in ('train', 'sasu_v8'):
                print(f"  {a:8} {b['task_id']} {v} {(b.get('family') or '')[:8]} {'passed' if b.get('passed') else str(b.get('failure_category')):26} swap at {st} (left {lft}) {A}->{B} {rel} ({pa}->{pb}) {'REVERTED' if back else 'kept'}; first finish at {ff}")
        for k in kinds:
            per[a][k] += 1
        per[a]['any'] += 1
    print('  per agent (runs with a late swap): any | reverted & B cheaper | kept & B cheaper | reverted other | kept other')
    rows = []
    for a, c in sorted(per.items(), key=lambda x: (x[0] not in ('train', 'sasu_v8'), x[0])):
        rc, kc = c[('reverted', 'B cheaper')], c[('kept', 'B cheaper')]
        ro = c[('reverted', 'B dearer/equal')] + c[('reverted', 'price unknown')]
        ko = c[('kept', 'B dearer/equal')] + c[('kept', 'price unknown')]
        rows.append((a, c['any'], rc, kc, ro, ko))
        print(f"     {a[:20]:20} {c['any']:3} | {rc:3} | {kc:3} | {ro:3} | {ko:3}")
    agents = {a for a, v, b in bodies}
    for idx, name in ((2, 'reverted & B cheaper'), (3, 'kept & B cheaper')):
        vals = sorted([r[idx] for r in rows if r[0] != 'train'] + [0] * len([x for x in agents if x not in per and x != 'train']))
        print(f'  field (all but train) {name}: {vals}')
