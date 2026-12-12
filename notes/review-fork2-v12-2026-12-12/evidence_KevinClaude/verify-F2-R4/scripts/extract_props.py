# Per world: product id -> set of property keys (from nested dicts and 'k=v; k=v' strings in product records).
import sys, json, gzip, re, pickle, collections
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-F2-R4/scripts')
from loader import *
KV = re.compile(r'(?:^|;\s*)([A-Za-z][A-Za-z0-9 _\-/]{0,40})=')
def nk(k):
    return re.sub(r'\s+', ' ', k.replace('_', ' ').replace('-', ' ').strip().lower())
race = int(sys.argv[1])
pidprops = collections.defaultdict(lambda: collections.defaultdict(set))
taskpids = collections.defaultdict(set)
for p in feedback_paths(race):
    b = json.load(gzip.open(p))['body']
    fam = b['family']
    for st in b.get('interaction') or []:
        for c in st.get('calls') or []:
            for rec in product_records(c.get('observation')):
                pid = next((v.strip() for v in rec.values() if isinstance(v, str) and PID.match(v.strip())), None)
                if not pid: continue
                taskpids[b['task_id']].add(pid)
                for k, v in rec.items():
                    if isinstance(v, dict):
                        for kk in v: pidprops[fam][pid].add(nk(kk))
                    elif isinstance(v, str) and '=' in v and ';' in v:
                        for kk in KV.findall(v): pidprops[fam][pid].add(nk(kk))
pickle.dump({'pidprops': {f: {p: s for p, s in m.items()} for f, m in pidprops.items()}, 'taskpids': dict(taskpids)},
            open(f'/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-F2-R4/props{race}.pkl', 'wb'))
for f, m in pidprops.items():
    ks = collections.Counter(k for s in m.values() for k in s)
    print(race, f, 'products with props', len(m), 'distinct keys', len(ks), ks.most_common(8))
