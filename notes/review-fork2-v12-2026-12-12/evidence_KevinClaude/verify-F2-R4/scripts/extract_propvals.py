# Per world: product id -> {property key: value} (nested dicts and 'k=v; k=v' strings).
import sys, json, gzip, re, pickle, collections
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-F2-R4/scripts')
from loader import *
KV = re.compile(r'(?:^|;\s*)([A-Za-z][A-Za-z0-9 _\-/]{0,40})=([^;]*)')
def nk(k):
    return re.sub(r'\s+', ' ', k.replace('_', ' ').replace('-', ' ').strip().lower())
race = int(sys.argv[1])
pv = collections.defaultdict(dict)
for p in feedback_paths(race):
    b = json.load(gzip.open(p))['body']
    fam = b['family']
    for st in b.get('interaction') or []:
        for c in st.get('calls') or []:
            for rec in product_records(c.get('observation')):
                pid = next((v.strip() for v in rec.values() if isinstance(v, str) and PID.match(v.strip())), None)
                if not pid: continue
                d = pv[fam].setdefault(pid, {})
                for k, v in rec.items():
                    if isinstance(v, dict):
                        for kk, vv in v.items(): d[nk(kk)] = str(vv).strip().lower()
                    elif isinstance(v, str) and '=' in v and ';' in v:
                        for kk, vv in KV.findall(v): d[nk(kk)] = vv.strip().lower()
pickle.dump(dict(pv), open(f'/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-F2-R4/propvals{race}.pkl', 'wb'))
print(race, {f: len(m) for f, m in pv.items()})
