import pickle, re, collections
vals = set()
for r in (49, 50, 51):
    _, P, _ = pickle.load(open(f'/tmp/claude-1001/s/316611170844/scratchpad/v14wf/ev/work/race{r}/parsed{r}.pkl', 'rb'))
    for (tid, reply), x in P.items():
        if x and not x.get('ref') and x.get('prop') and x.get('value'):
            vals.add((r, tid, x['prop'].strip().lower(), x['value'].strip().lower()))
uniq = {(p, v) for _, _, p, v in vals}
pv = {(tid, p, v) for r, tid, p, v in vals}
print('distinct (task, prop, value):', len(pv), '; distinct (prop, value):', len(uniq))
V = [v for _, p, v in pv]
yn = [v for v in V if v in ('yes', 'no', 'true', 'false', 'none')]
num = [v for v in V if re.fullmatch(r'[\d.]+', v)]
short = [v for v in V if len(v) <= 3]
bound = [v for v in V if re.search(r'\b(at least|at most|under|over|less than|more than|up to|or more|or less|minimum|maximum|below|above|between)\b', v)]
digit = [v for v in V if re.search(r'\d', v)]
print('yes/no:', len(yn), yn[:5]); print('bare numbers:', len(num), num); print('<=3 chars:', len(short), sorted(short)); print('bounds:', len(bound)); print('with a digit:', len(digit))
