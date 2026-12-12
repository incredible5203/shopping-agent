import pickle, re, collections
PROP = re.compile(r'^\s*What (.+?) would you like for (?:the|your) (.+?)(?:, for example .*)?\?\s*$', re.S)
runs = pickle.load(open('/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-F3/msgs51.pkl', 'rb'))
old = pickle.load(open('/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/diff-review/work/r51.pkl', 'rb'))
sizes = collections.defaultdict(collections.Counter)
for r in old:
    if str(r.get('placed')) == 'True' and r.get('order'):
        sizes[r['task']][len(r['order'])] += 1
several = {t for t, c in sizes.items() if c.most_common(1)[0][0] > 1}
tasks = ['t-02e566fc95', 't-36bbeb0166', 't-98a06fa964', 't-bf5645d595', 't-89629fa213', 't-c04f7f9e29', 't-8bbf61b537']
for t in tasks:
    row = []
    for a in ('sasu_v8', 'train'):
        rs = [r for r in runs if r['agent'] == a and r['task'] == t]
        row.append(a + ':' + ','.join(f"{sum(1 for m in r['msgs'] if PROP.match(m['text'] or ''))}q+{sum(1 for m in r['msgs'] if not PROP.match(m['text'] or ''))}o/{'P' if r['passed'] else 'F'}" for r in rs))
    print(t, 'several' if t in several else 'one', ' | '.join(row))
