"""Held-back requirement replies whose value is read from another listing ('the page of ...', 'the listing for ...',
'from the seller ...'), several- and one-item tasks; tasks and runs; whether the referenced category is another
category the shopper names as an item of the same task."""
import pickle, collections, re, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-M1-6/scripts')
import reqreplies as RQ
import catnaming as CN
C = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-M1-6/cache'
LOOK = re.compile(r"\b(?:the page (?:of|for)|on the page|the listing (?:for|of|that)|value (?:shown|for)|from the seller|'s shelves|listing it (?:defers|names|points|hands)|chasing its page)", re.I)
for race in (49, 50, 51):
    eps, by, shape, nitems = RQ.load(race)
    cl = RQ.classify(eps)
    per_task, texts = pickle.load(open(f'{C}/labels{race}.pkl', 'rb'))
    c = collections.Counter(); tasks = collections.defaultdict(set); ex = {}
    for e, msg, rep, k in cl:
        if k != 'candidate':
            continue
        sh = shape[e['task']]
        if sh == 'several' and not re.search(r'\bof the\b', rep, re.I):
            continue
        c[(sh, 'req')] += 1
        if LOOK.search(rep):
            c[(sh, 'lookup')] += 1
            tasks[sh].add(e['task'])
            ex.setdefault((sh, e['task']), rep)
    print(f'== race {race}: ' + ', '.join(f'{sh}: lookup-type {c[(sh, "lookup")]} of {c[(sh, "req")]} requirement replies in {len(tasks[sh])} tasks' for sh in ('several', 'one')))
    for (sh, t), rep in list(ex.items())[:6]:
        print(f'     {sh} {t} items={nitems[t]}: {rep[:260]!r}')
