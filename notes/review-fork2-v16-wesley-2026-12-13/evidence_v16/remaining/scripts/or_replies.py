"""Shopper replies (to agent messages) that state a firm requirement AND contain ' or ' : unique texts, races 50-52."""
import sys, pickle, re, collections
sys.dont_write_bytecode = True
ASK = {'message', 'BuyerSay', 'ask_shopper', 'say', 'userSay', 'sayBuyer', 'buyerMessage', 'MessageBuyer'}
FIRM = re.compile(r"\b(stay with|locked|firm|fixed|insist|must|has to|have to|only|anchor|stick|keep .{0,30} (?:to|at|as)|non-negotiable|not up for debate|reads|comes out as|stand)\b", re.I)
for path in sys.argv[1:]:
    runs = pickle.load(open(path, 'rb'))['runs']
    seen = collections.Counter()
    for r in runs:
        for e in r['ev']:
            if e[1] in ASK:
                rep = e[3].get('value') if isinstance(e[3], dict) else None
                if rep is None and isinstance(e[3], dict):
                    rep = next((v for v in e[3].values() if isinstance(v, str)), None)
                if isinstance(rep, str) and ' or ' in rep and FIRM.search(rep):
                    seen[rep] += 1
    print('==', path.split('/')[-1], 'unique firm replies with " or ":', len(seen))
    for t, n in seen.most_common(40): print('  ', n, t[:220])
