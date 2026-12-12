"""Independent loader (r2-chkcohort). Read-only on the race-49/50 harvests.
Per episode: race, agent, run index (generated_results order), task, passed (item verdict and feedback),
first agent->shopper message (first interaction step with non-null 'message', stripped), all messages,
termination, and a reconstructed final cart (distinct product lines) for the item-count band.
Writes ep.pkl next to this script."""
import gzip, json, os, re, pickle, collections, sys
HERE = os.path.dirname(os.path.abspath(__file__))
RACES = {49: '/work/_tensor/oro/harvest/race49-2026-12-10/raw',
         50: '/work/_tensor/oro/harvest/race50-2026-12-11/raw'}
PID = re.compile(r'^p-[0-9a-f]{12}$')
CNT = ('amount_total', 'item_count', 'count', 'item_amount', 'count_total')


def pid_of(d):
    for v in d.values():
        if isinstance(v, str) and PID.match(v):
            return v
    return None


def cnt_of(d):
    for k in CNT:
        if k in d and isinstance(d[k], int) and not isinstance(d[k], bool):
            return d[k]
    return None


def cart_track(inter):
    """Simulate cart: full cart views replace the state; single-line add/set observations update one line.
    Returns (lines at last successful order call or at end, n_full_views, last_event_kind)."""
    cart = {}
    for s in inter or []:
        for c in s.get('calls') or []:
            o = c.get('observation')
            if not isinstance(o, dict):
                continue
            # refusal wrapper: {<key>: {...real obs...}, <key2>: [shopper strings]} (keys may be obfuscated)
            if len(o) == 2 and any(isinstance(v, dict) for v in o.values()) and any(isinstance(v, list) and all(isinstance(x, str) for x in v) for v in o.values()):
                o = [v for v in o.values() if isinstance(v, dict)][0]
            full = None
            for k, v in o.items():
                if isinstance(v, list) and v and isinstance(v[0], dict) and pid_of(v[0]) and cnt_of(v[0]) is not None:
                    full = v
                elif isinstance(v, list) and not v and k in ('basket_lines', 'selection', 'current_selection', 'your_trolley', 'selection_items'):
                    full = []
            if full is not None:
                cart = {pid_of(x): cnt_of(x) for x in full if (cnt_of(x) or 0) > 0}
                continue
            p, n = pid_of(o), cnt_of(o)
            if p and n is not None:
                if n > 0:
                    cart[p] = n
                else:
                    cart.pop(p, None)
                continue
            # 9f10 StashItem style: args list of {ItemNumber/LineNumber}; observation {worked: true}
            a = c.get('args') or {}
            for v in a.values():
                if isinstance(v, list) and v and isinstance(v[0], dict) and pid_of(v[0]) and o.get('worked') is True:
                    # verified on race-49 w-9f10 BagList: the call sets the whole selection (replace semantics)
                    cart = {}
                    for x in v:
                        q = [y for y in x.values() if isinstance(y, int) and not isinstance(y, bool)]
                        if q and q[0] > 0:
                            cart[pid_of(x)] = q[0]
    return len(cart)


out = []
for rn, raw in RACES.items():
    sel = json.load(open(raw + '/race-selection.json'))['agents']
    for a in sel:
        body = json.load(gzip.open(f"{raw}/race/{a['race_id']}/{a['agent_version_id']}/problems.json.gz"))['body']
        groups = body['generated_results']
        assert len(groups) == 2
        for ri, g in enumerate(groups):
            items = g['items']['items']
            assert len(items) == 90, len(items)
            for it in items:
                eid = it['episode_result_id']
                fb = json.load(gzip.open(f"{raw}/feedback/{eid[:2]}/{eid}.json.gz"))['body']
                assert fb['task_id'] == it['item_id']
                p1 = it['verdict_status'] == 'passed'
                assert bool(fb['passed']) == p1
                msgs = [s['message'].strip() for s in fb.get('interaction') or [] if s.get('message')]
                reps = [(s.get('shopper_message') or '').strip() for s in fb.get('interaction') or [] if s.get('message')]
                out.append(dict(race=rn, agent=a['agent_name'], avid=a['agent_version_id'], run=ri,
                                val=g['identity']['validator_hotkey'][:8], task=it['item_id'], family=fb['family'],
                                passed=p1, term=fb.get('termination_code'), msgs=msgs, reps=reps,
                                m1=msgs[0] if msgs else None, cart=cart_track(fb.get('interaction'))))
pickle.dump(out, open(os.path.join(HERE, 'ep.pkl'), 'wb'))
c = collections.Counter((r['race'], r['agent']) for r in out)
print(len(out), sorted(c.items()))
