"""Per world: property questions per run, other messages, unused messages, re-ask after a pacing/unanswered reply
(next message lists the first property of the previous question first), train vs sasu_v8. Usage: msg_by_world.py RAW"""
import collections, os, re, sys
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import runs as R  # noqa: E402


def ordered(message):
    m = re.search(r'(?:what|which) (.+?) (?:would you like|should|do you)', message.split('?')[0].lower())
    return [p.strip() for p in re.split(r',| or ', m.group(1)) if p.strip()] if m else []


runs = R.load(sys.argv[1])
by_task, vocab, held, shape, budget, accepted, passable, family = R.annotate(runs)
UN = {'pacing', 'confused', 'generic other', 'unclassed'}
t = collections.defaultdict(collections.Counter)
for r in runs:
    if r['agent'] not in ('train', 'sasu_v8'):
        continue
    for key in ((r['agent'], family[r['task']][:6]), (r['agent'], 'all')):
        c = t[key]
        c['runs'] += 1
        c['budget'] += budget[r['task']]
        qs = [ordered(m) for m, _ in r['pairs']]
        c['property q'] += sum(bool(q) for q in qs)
        c['other msg'] += sum(not q for q in qs)
        c['unused'] += budget[r['task']] - len(r['pairs'])
        for i in range(len(qs) - 1):
            if len(qs[i]) >= 2 and r['classes'][i] in UN:
                c['stacked q unanswered, a message follows'] += 1
                nxt = qs[i + 1]
                c['  next lists its first property first'] += bool(nxt) and nxt[0] == qs[i][0]
                c['  next is a non-property message'] += not nxt
        last = len(qs) - 1
        if last >= 0 and len(qs[last]) >= 2 and r['classes'][last] in UN:
            c['last message was an unanswered stack'] += 1
        c['passed'] += r['passed']
print(f'== {os.path.basename(os.path.dirname(sys.argv[1].rstrip("/")))}')
for key in sorted(t):
    c = t[key]
    print(f'   {key[0]:8s} {key[1]:6s} runs {c["runs"]:3d} passed {c["passed"]:3d} budget {c["budget"]:3d} property q {c["property q"]:3d} other {c["other msg"]:2d} unused {c["unused"]:2d} | '
          f'unanswered stack then a message {c["stacked q unanswered, a message follows"]:2d}: re-ask first {c["  next lists its first property first"]:2d}, non-property next {c["  next is a non-property message"]:2d} | last msg unanswered stack {c["last message was an unanswered stack"]:2d}')
