"""Per race: each task's main listing category (most frequent 'category'-like value among listings carted or
ordered, else among listings shown), and overlap of those categories across races. Read-only on harvests."""
import collections, glob, gzip, json, os, sys

CAT_KEYS = ('category', 'area', 'aisle_name', 'aisle', 'department', 'section')

def listing_cats(o, out):
    if isinstance(o, dict):
        pid = o.get('id') or o.get('catalog_pid') or o.get('product_id')
        if isinstance(pid, str) and pid.startswith('p-'):
            for k in CAT_KEYS:
                v = o.get(k)
                if isinstance(v, str) and v.strip():
                    out.append((pid, v.strip().lower()))
                    break
        for v in o.values():
            listing_cats(v, out)
    elif isinstance(o, list):
        for v in o:
            listing_cats(v, out)

def run(raw):
    shown = collections.defaultdict(collections.Counter)   # task -> category counts over shown listings
    for f in glob.glob(os.path.join(raw, 'feedback', '*', '*.json.gz')):
        try:
            b = json.load(gzip.open(f))['body']
        except Exception:
            continue
        task = b.get('task_id')
        out = []
        listing_cats(b.get('interaction') or [], out)
        seen = set()
        for pid, c in out:
            if pid not in seen:
                seen.add(pid)
                shown[task][c] += 1
    return shown

races = {}
for name in sys.argv[1:]:
    shown = run(name)
    # categories that cover >= 20% of distinct listings shown in the task (main categories)
    main = {}
    for t, cnt in shown.items():
        tot = sum(cnt.values())
        main[t] = {c for c, n in cnt.items() if n >= 0.2 * tot}
    races[name] = main
    allc = set().union(*main.values()) if main else set()
    print(os.path.basename(os.path.dirname(name.rstrip('/'))), 'tasks', len(main), 'main categories', len(allc))

names = list(races)
for i in range(len(names)):
    for j in range(i + 1, len(names)):
        a, b = races[names[i]], races[names[j]]
        ca = set().union(*a.values()); cb = set().union(*b.values())
        common = ca & cb
        tasks_b_with_common = sum(1 for t, cs in b.items() if cs & ca)
        print(os.path.basename(os.path.dirname(names[i].rstrip('/'))), 'vs', os.path.basename(os.path.dirname(names[j].rstrip('/'))),
              'common main categories', len(common), sorted(common)[:12],
              '| tasks of second race with a main category seen in the first', tasks_b_with_common, 'of', len(b))
