"""Races 50-52: shopper replies classed as a requirement (the race-52 review workflow's dialect-aware classifier,
cls2, cached in my own session's annotated pickles) whose text carries ' or ' / 'either'. Unique (task, reply)
pairs, then a crude split: alternatives ('either X or Y', 'X or Y is fine/works'), negated lists ('not X or Y'),
and other. Usage: python3 -I -B or_values.py ANN_PKL ..."""
import pickle, sys, re, collections
for path in sys.argv[1:]:
    d = pickle.load(open(path, 'rb'))
    req = {}; orr = {}
    for r in d:
        for m in r['msgs']:
            if m.get('cls2') != 'requirement':
                continue
            key = (r['task'], m['reply'])
            req[key] = m
            if re.search(r'\bor\b|\beither\b', m['reply'], re.I):
                orr[key] = m
    kinds = collections.Counter(); ex = collections.defaultdict(list)
    for (t, reply), m in orr.items():
        low = reply.lower()
        if re.search(r"\b(?:not|no|never|nothing|without|anything but|rather than|instead of)\b[^.;]{0,40}\bor\b", low):
            k = 'negated list / exclusion'
        elif re.search(r'\beither\b|\b\w+ or \w+\b (?:is|are|would be|will) (?:fine|ok|okay|good|acceptable)|\bany of\b|\beither one\b|\bone or the other\b', low):
            k = 'alternatives'
        elif re.search(r'\bor (?:more|higher|above|greater|bigger|larger|longer|less|lower|below|under|smaller|fewer|shorter|so)\b|\bor better\b', low):
            k = 'bound (X or more/less)'
        else:
            k = 'other or'
        kinds[k] += 1
        ex[k].append((t, reply))
    tasks_req = {t for t, _ in req}; tasks_or = collections.defaultdict(set)
    for k, v in ex.items():
        for t, _ in v:
            tasks_or[k].add(t)
    print('==', path.split('/')[-1], '| unique requirement replies', len(req), 'in', len(tasks_req), 'tasks | with or/either', len(orr), dict(kinds))
    print('   tasks with an alternatives reply:', len(tasks_or['alternatives']), '| with other-or:', len(tasks_or['other or']))
    for k in ('alternatives', 'other or', 'bound (X or more/less)', 'negated list / exclusion'):
        for t, reply in ex[k][:6]:
            print(f'   [{k}] {t} | {reply[:170]}')
