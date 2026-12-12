import pickle, collections, re, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-M1-6/scripts')
import reqreplies as RQ
STRICT = re.compile(r'\b(total|totals|altogether|combined|in all|overall|budget|spend|spending|cents?|dollars?|price|prices|cost|costs|whole (?:order|basket|lot)|both (?:of them|items|together))\b', re.I)
for race in (49, 50, 51):
    eps, by, shape, nitems = RQ.load(race)
    cl = RQ.classify(eps)
    c = collections.Counter(); ex = collections.Counter()
    for e, msg, rep, k in cl:
        if k != 'candidate' or shape[e['task']] != 'several' or not re.search(r'\bof the\b', rep, re.I):
            continue
        c['n'] += 1
        m = STRICT.search(rep)
        if m:
            c['hit'] += 1; ex[(m.group(0).lower(), rep[:170])] += 1
    print(race, dict(c))
    for (w, r), n in ex.most_common(5):
        print('   ', n, w, '|', r)
