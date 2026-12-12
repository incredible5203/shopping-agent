"""Per race: listing categories shown in each task's runs (dict or 'k: v | k: v' string listings), each task's main
categories (>= 15% of the distinct listings shown in the task), and their overlap across races. Read-only."""
import collections, glob, gzip, json, os, re, sys

ID_KEYS = ('id', 'key', 'catalog_pid', 'catalog_product_id', 'pid_ref', 'product_id', 'pid')
CAT_KEYS = ('category', 'area', 'item_section', 'kind', 'aisle', 'aisle_name', 'section', 'department', 'type')
PAIR = re.compile(r'(?:^|\|)\s*([A-Za-z_ ]+?):\s*([^|]*)')

def from_dict(o):
    pid = next((o[k] for k in ID_KEYS if isinstance(o.get(k), str) and o[k].startswith('p-')), None)
    if not pid:
        return None
    cat = next((o[k] for k in CAT_KEYS if isinstance(o.get(k), str) and o[k].strip()), None)
    return (pid, cat.strip().lower()) if cat else None

def from_str(s):
    if 'p-' not in s or '|' not in s:
        return None
    d = {k.strip(): v.strip() for k, v in PAIR.findall(s)}
    return from_dict(d)

def walk(o, out):
    if isinstance(o, dict):
        r = from_dict(o)
        if r:
            out.append(r)
        for v in o.values():
            walk(v, out)
    elif isinstance(o, list):
        for v in o:
            walk(v, out)
    elif isinstance(o, str):
        r = from_str(o)
        if r:
            out.append(r)

def race(raw):
    per_task = collections.defaultdict(dict)  # task -> pid -> cat
    for f in glob.glob(os.path.join(raw, 'feedback', '*', '*.json.gz')):
        b = json.load(gzip.open(f))['body']
        out = []
        walk(b.get('interaction') or [], out)
        for pid, c in out:
            per_task[b.get('task_id')][pid] = c
    main = {}
    for t, m in per_task.items():
        cnt = collections.Counter(m.values())
        tot = sum(cnt.values())
        main[t] = {c for c, n in cnt.items() if n >= THRESH * tot}
    return main

THRESH = float(os.environ.get("THRESH", "0.15"))
res = {}
for raw in sys.argv[1:]:
    name = os.path.basename(os.path.dirname(raw.rstrip('/')))
    res[name] = race(raw)
    m = res[name]
    print(name, 'tasks with listings', len(m), 'distinct main categories', len(set().union(*m.values())))
names = list(res)
for i in range(len(names)):
    for j in range(len(names)):
        if i == j:
            continue
        a, b = res[names[i]], res[names[j]]
        ca = set().union(*a.values())
        hit = [t for t, cs in b.items() if cs & ca]
        common = set().union(*b.values()) & ca
        print(f'{names[j]} tasks with a main category that is a main category in {names[i]}: {len(hit)} of {len(b)}; common {len(common)}: {sorted(common)[:10]}')

# all categories ever shown, per race
allc = {}
for raw in sys.argv[1:]:
    name = os.path.basename(os.path.dirname(raw.rstrip('/')))
    allc[name] = set().union(*res[name].values())
