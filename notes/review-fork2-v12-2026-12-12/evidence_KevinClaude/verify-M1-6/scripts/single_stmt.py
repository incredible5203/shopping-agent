"""Are several-item requirement replies single (item, property) statements? Count replies with 2+ 'of the' phrases,
2+ distinct category labels, money/total words, or cross-item words."""
import pickle, collections, re, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-M1-6/scripts')
import reqreplies as RQ
import catnaming as CN
C = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-M1-6/cache'
MONEY = re.compile(r'\b(total|totals|altogether|combined|together|in all|overall|budget|spend|cents?|dollars?|price|pric(?:ey|ier)|cheap\w*|cost\w*|both|each other|the rest|whole (?:order|basket|lot)|everything)\b', re.I)
TIE = re.compile(r'\b(match(?:es|ing)?|same as|go(?:es)? with|fit(?:s|ting)?|suit(?:s|ing)?|compatible|work(?:s)? with|pair(?:s|ed)? with)\b', re.I)
for race in (49, 50, 51):
    eps, by, shape, nitems = RQ.load(race)
    cl = RQ.classify(eps)
    per_task, texts = pickle.load(open(f'{C}/labels{race}.pkl', 'rb'))
    c = collections.Counter(); ex = collections.defaultdict(list)
    for e, msg, rep, k in cl:
        if k != 'candidate' or shape[e['task']] != 'several':
            continue
        if not re.search(r'\bof the\b', rep, re.I):
            continue
        c['n'] += 1
        n_of = len(re.findall(r'\bof the\b', rep, re.I))
        labs = set()
        low = ' ' + ' '.join(RQ.words(rep.replace('&', ' and '))) + ' '
        for lab in per_task.get(e['task'], ()):
            if any(' ' + f + ' ' in low for f in CN.forms(lab)):
                labs.add(lab)
        # collapse labels that are substrings of each other
        labs = {l for l in labs if not any(l != m and l in m for m in labs)}
        if n_of >= 2:
            c['2+ of the'] += 1; ex['2+ of the'].append(rep)
        if len(labs) >= 2:
            c['2+ labels'] += 1; ex['2+ labels'].append((rep, sorted(labs)))
        m = MONEY.search(rep)
        if m:
            c['money/total word'] += 1; ex['money'].append((m.group(0), rep))
        t = TIE.search(rep)
        if t:
            c['tie word'] += 1; ex['tie'].append((t.group(0), rep))
    print(f'== race {race}:', dict(c))
    for k in ('2+ of the', '2+ labels', 'money', 'tie'):
        for x in ex[k][:4]:
            print(f'     {k}: {str(x)[:230]}')
