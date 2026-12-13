"""How often do heard requirement values (races 49-51 parsed shopper replies) take the forms that F1 matches too
loosely: yes/no/true/false, a bare number, a value of one to three letters, a value with a negation word."""
import sys
sys.dont_write_bytecode = True
import pickle, re, collections
out = collections.Counter(); ex = collections.defaultdict(set); total = 0
for r in (49, 50, 51):
    _, P, _ = pickle.load(open(f'/tmp/claude-1001/s/316611170844/scratchpad/v14wf/ev/work/race{r}/parsed{r}.pkl', 'rb'))
    vals = {(k[0], x['prop'], x['value']) for k, x in P.items() if x and not x.get('ref') and x.get('value')}
    for t, p, v in vals:
        total += 1
        s = v.strip().lower()
        kinds = []
        if s in ('yes', 'no', 'true', 'false', 'none'):
            kinds.append('yes/no')
        if re.fullmatch(r'[\d.]+', s):
            kinds.append('bare number')
        if re.fullmatch(r'[a-z0-9]{1,3}', s):
            kinds.append('1-3 chars')
        if re.search(r'\b(no|not|non|without|never)\b', s):
            kinds.append('negation word')
        for k in kinds:
            out[k] += 1; ex[k].add(f'{r}:{p}={v}')
print('distinct (race, task, prop, value) heard needs:', total)
for k, n in out.most_common():
    print(f'  {k}: {n}', sorted(ex[k])[:12])

# forms F1 leaves silent whatever the facts say (the whole value must be held by one fact value)
alt = collections.Counter(); exs = collections.defaultdict(list)
for r in (49, 50, 51):
    _, P, _ = pickle.load(open(f'/tmp/claude-1001/s/316611170844/scratchpad/v14wf/ev/work/race{r}/parsed{r}.pkl', 'rb'))
    for t, p, v in {(k[0], x['prop'], x['value']) for k, x in P.items() if x and not x.get('ref') and x.get('value')}:
        s = v.lower()
        k = 'alternatives (or)' if re.search(r'\bor\b', s) else 'bound (at least/most, under, over, up to)' if re.search(r'\b(at least|at most|under|over|up to|or more|or less|minimum|maximum)\b', s) else None
        if k:
            alt[k] += 1; exs[k].append(f'{r}:{p}={v}')
for k, n in alt.items():
    print(f'  {k}: {n}', exs[k][:8])
