"""Apply each engine's own deterministic money-source check to the budget sentence of all 30 live qualifying goals."""
import sys, re, json, types, importlib.util
for n in ("src", "src.agent"): sys.modules.setdefault(n, types.ModuleType(n))
stub = types.ModuleType("src.agent.proxy_client"); stub.ProxyClient = object; sys.modules["src.agent.proxy_client"] = stub
def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec); sys.modules[name] = m; spec.loader.exec_module(m); return m
goals = json.load(open(sys.argv[1]))['response']['qualifying_tasks']
mods = {label: load(path, 'm_'+label) for label, path in (a.split('=',1) for a in sys.argv[2:])}
def sentences(goal):
    s = [x.strip() for x in re.split(r'(?<=[.!?])\s+', goal) if re.search(r'\bUS cents\b', x)]
    return s[0] if s else None
tot = {k: [0, 0] for k in mods}
for t in goals:
    full = sentences(t['goal_text'])
    short = re.match(r'(.*?\bover\b(?: that| it)?)', full).group(1) if re.search(r'\bover\b', full) else full
    row = []
    for k, m in mods.items():
        r_full = m.verified_money_relation(full, 'US cents'); r_short = m.verified_money_relation(short, 'US cents')
        ok = bool(r_full or r_short); tot[k][0] += ok; tot[k][1] += 1
        row.append(f"{k}:{'ok' if ok else 'NONE'}")
    print(t['task_id'], ' '.join(row), '|', full)
print('recognised:', {k: f'{a}/{b}' for k, (a, b) in tot.items()})
