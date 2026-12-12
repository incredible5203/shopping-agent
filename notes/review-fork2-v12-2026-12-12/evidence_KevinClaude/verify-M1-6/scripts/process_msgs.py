"""Tasks where several independent agents send a process-type message (approval request, total, show/describe),
a sign that the request asks for that step."""
import pickle, collections, re
C = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-M1-6/cache'
KIND = [('approval', re.compile(r"\b(approve|approval|shall i (?:place|order|buy|go ahead|proceed)|ok(?:ay)? (?:to|if i) (?:order|buy|place|proceed)|go ahead and (?:order|buy|place)|confirm (?:the|this|your) (?:order|basket|cart|purchase)|happy for me to (?:order|buy|place)|do you want me to (?:order|buy|place))", re.I)),
        ('total', re.compile(r"\b(total|comes to|grand total)\b", re.I)),
        ('show', re.compile(r"\b(here (?:is|are) (?:the|what|my)|i (?:found|have found|picked|chose|selected)|options (?:are|include)|on the shelf|what's available|available options)\b", re.I))]
for race in (49, 50, 51):
    eps = pickle.load(open(f'{C}/eps{race}.pkl', 'rb'))
    by = collections.defaultdict(list)
    for e in eps:
        by[e['task']].append(e)
    res = collections.Counter(); fam_tasks = collections.defaultdict(collections.Counter)
    for t, g in by.items():
        sizes = collections.Counter(len(e['order']) for e in g if e['term'] == 'placed_order' and e['order'])
        sh = 'several' if sizes and sizes.most_common(1)[0][0] > 1 else 'one'
        for name, rx in KIND:
            agents = {e['agent'] for e in g for m in e['msgs'] if m[1] and rx.search(m[1])}
            if len(agents) >= 3:
                res[(sh, name)] += 1
                fam_tasks[name][g[0]['family']] += 1
    print(f'== race {race}: tasks where >= 3 agents sent the message type:', dict(sorted(res.items())), '| by world:', {k: dict(v) for k, v in fam_tasks.items()})
