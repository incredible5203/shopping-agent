"""Second cache: per episode, listing records seen (id -> attribute pairs + text) and the final basket, from the raw
harvest (read-only). Generic over the six race-49/50 worlds."""
import json, gzip, os, pickle, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cache import ROLE
PID = re.compile(r'p-[0-9a-f]{12}')
DICTS = ('facts', 'item_properties', 'properties_table', 'features_map', 'attributes', 'specs')
IDK = ('id', 'catalog_product_id', 'catalog_pid', 'pid_ref')
def record(obs):
    """return (id, pairs{key:value}, text) or None for a single-listing observation"""
    if isinstance(obs, dict) and isinstance(obs.get('value'), str) and ' | ' in obs['value']:
        s = obs['value']; parts = [p.split(': ', 1) for p in s.split(' | ')]
        d = {k.strip(): (v if len(kv) > 1 else '') for kv in parts for k, v in [kv + [''] * (2 - len(kv))]}
        rid = next((d[k] for k in IDK if d.get(k, '').startswith('p-')), None)
        pairs = {}
        for k in DICTS:
            if d.get(k):
                for kv in d[k].split('; '):
                    if '=' in kv: a, b = kv.split('=', 1); pairs[a.strip()] = b.strip()
        return (rid, pairs, s) if rid else None
    if isinstance(obs, dict):
        rid = next((obs[k] for k in IDK if isinstance(obs.get(k), str) and obs[k].startswith('p-')), None)
        if not rid: return None
        pairs = {}
        for k in DICTS:
            if isinstance(obs.get(k), dict): pairs.update({str(a): str(b) for a, b in obs[k].items()})
        text = ' '.join(str(v) for v in obs.values() if isinstance(v, (str, int, float))) + ' ' + ' '.join(f'{a} {b}' for a, b in pairs.items())
        return rid, pairs, text
    return None
LINES = ('basket_lines', 'selection', 'your_trolley', 'selection_items', 'current_selection')
QTY = ('count', 'amount_total', 'item_count', 'count_total', 'item_amount')
def basket(obs):
    if not isinstance(obs, dict): return None
    for k in LINES:
        if isinstance(obs.get(k), list):
            out = {}
            for l in obs[k]:
                if not isinstance(l, dict): continue
                rid = next((l[x] for x in IDK if isinstance(l.get(x), str)), None)
                q = next((l[x] for x in QTY if isinstance(l.get(x), (int, float))), 1)
                if rid and q: out[rid] = q
            return out
    return None
def load(raw):
    sel = json.load(open(raw + '/race-selection.json'))['agents']
    out = {}
    for a in sel:
        if a['agent_name'] not in ('train', 'sasu_v8', 'ORO8', 'WinWinWin', 'Tidewater', 'Star'): continue
        doc = json.load(gzip.open(f"{raw}/race/{a['race_id']}/{a['agent_version_id']}/problems.json.gz"))['body']
        for run_i, g in enumerate(doc.get('generated_results') or []):
            for it in g['items']['items']:
                eid = it.get('episode_result_id'); p = f"{raw}/feedback/{eid[:2]}/{eid}.json.gz" if eid else None
                if not p or not os.path.exists(p): continue
                b = json.load(gzip.open(p))['body']
                recs, bask, last_mut, last_view, buy_step = {}, None, -1, -1, None
                mut_ids = {}
                for st in b.get('interaction') or []:
                    for c in st.get('calls') or []:
                        role = ROLE.get(c['tool_name'], 'other'); obs = c.get('observation')
                        r = record(obs)
                        if r and role in ('open', 'other', 'compare'): recs[r[0]] = (r[1], r[2])
                        if role == 'cart':
                            last_mut = st['step_index']
                            for pid in PID.findall(json.dumps(c.get('args'))): mut_ids[pid] = 0 if re.search(r'"(?:remove|delete)"|: 0[,}]', json.dumps(c.get('args'))) else 1
                            bb = basket(obs)
                            if bb is not None: bask = bb; last_view = st['step_index']
                        if role == 'view':
                            bb = basket(obs)
                            if bb is not None: bask = bb; last_view = st['step_index']
                        if role == 'buy': buy_step = st['step_index']
                final = bask if (bask is not None and last_view >= last_mut) else {k: v for k, v in mut_ids.items() if v}
                out[(a['agent_name'], run_i, b['task_id'])] = dict(recs=recs, basket=final, buy_step=buy_step, steps=b.get('step_count'), passed=bool(b['passed']), term=b.get('termination_code'))
    return out
if __name__ == '__main__':
    o = load(sys.argv[1]); pickle.dump(o, open(sys.argv[2], 'wb')); print(len(o))
