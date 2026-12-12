"""Per race and world family: the keys of listing dicts (id starting p-), to find the category-like key."""
import collections, glob, gzip, json, os, sys

def listings(o, out):
    if isinstance(o, dict):
        pid = o.get('id')
        if isinstance(pid, str) and pid.startswith('p-') and len(o) > 3:
            out.append(o)
        for v in o.values():
            listings(v, out)
    elif isinstance(o, list):
        for v in o:
            listings(v, out)

raw = sys.argv[1]
fam_keys = collections.defaultdict(collections.Counter)
fam_tasks = collections.defaultdict(set)
files = glob.glob(os.path.join(raw, 'feedback', '*', '*.json.gz'))
for f in files[: int(sys.argv[2]) if len(sys.argv) > 2 else None]:
    b = json.load(gzip.open(f))['body']
    fam = b.get('family')
    fam_tasks[fam].add(b.get('task_id'))
    out = []
    listings(b.get('interaction') or [], out)
    for o in [x for x in out if len(x) >= 6][:30]:
        fam_keys[fam][tuple(sorted(o.keys()))] += 1
for fam, c in fam_keys.items():
    print(fam, 'tasks', len(fam_tasks[fam]))
    for k, n in c.most_common(3):
        print('   ', n, k)
