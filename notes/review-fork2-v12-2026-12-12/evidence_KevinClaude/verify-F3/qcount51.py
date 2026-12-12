import pickle, re, collections
PROP = re.compile(r'^\s*What (.+?) would you like for (?:the|your) (.+?)(?:, for example .*)?\?\s*$', re.S)
runs = pickle.load(open('/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-F3/msgs51.pkl', 'rb'))
choose_tasks = {'t-02e566fc95', 't-36bbeb0166', 't-98a06fa964', 't-bf5645d595', 't-89629fa213', 't-c04f7f9e29', 't-8bbf61b537'}
by = collections.defaultdict(lambda: collections.defaultdict(list))
for r in runs:
    if r['agent'] in ('sasu_v8', 'train'):
        by[r['task']][r['agent']].append(sum(1 for m in r['msgs'] if PROP.match(m['text'] or '')))
c = collections.Counter()
for t, d in by.items():
    if len(d['sasu_v8']) < 1 or len(d['train']) < 1:
        continue
    s = max(d['sasu_v8']); tr = max(d['train'])
    grp = 'choose-msg tasks' if t in choose_tasks else 'other tasks'
    c[(grp, 'tasks')] += 1
    c[(grp, 'train fewer max-q')] += tr < s
    c[(grp, 'equal max-q')] += tr == s
    c[(grp, 'train more max-q')] += tr > s
for k in sorted(c): print(k, c[k])
print('--- other tasks where train asked fewer:')
for t, d in by.items():
    if t in choose_tasks or not d['sasu_v8'] or not d['train']: continue
    if max(d['train']) < max(d['sasu_v8']):
        print(t, 'sasu', d['sasu_v8'], 'train', d['train'])
        for r in runs:
            if r['task'] == t and r['agent'] in ('sasu_v8', 'train'):
                print('   ', r['agent'], r['term'], r['passed'], [ (m['step'], (m['text'] or '')[:90]) for m in r['msgs']])
