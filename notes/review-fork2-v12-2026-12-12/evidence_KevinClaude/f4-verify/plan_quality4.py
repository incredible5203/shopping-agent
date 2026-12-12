"""Do train's question-plan picks in long several-item race tasks (where fork_2's light plan would act) name held-back
properties less often than sasu_v8's, relative to short several-item tasks (where both plan on Sonnet)?
Reads my own pickles of the public race harvest; uses the fork's dialect-free reply reader as a library."""
import collections, pickle, re, sys, statistics
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/analysis/tools')
import shopper_replies as S  # noqa: E402
TRAIN = {'06b1a93e-1129-7e5d-8000-8f587de472cd', '06b1c18e-4993-77b8-8000-9f3b3fb20d6a'}
SASU = '06b18422-cab0-7988-8000-c61201e76116'
Q = re.compile(r'(?:what|which) (.+?) (?:would you like|should|do you)')

def props_in_order(message):
    m = Q.search(message.split('?')[0].lower())
    if not m:
        return []
    return [p.strip() for p in re.split(r',| or ', m.group(1)) if p.strip()]

def norm(p):
    return ' '.join(w[:-1] if w.endswith('s') and len(w) > 4 else w for w in re.findall(r'[a-z]+', p.lower()))

def same(a, b):
    a, b = norm(a), norm(b)
    return bool(a) and bool(b) and (a == b or a in b or b in a)

for n in (50, 51):
    runs = pickle.load(open(f'/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/f4-verify/data/r{n}o.pkl', 'rb'))
    for r in runs:
        pairs = []
        for s in r['steps']:
            if s['shopper']:
                text = ' '.join(str(v) for _, args, _ in s['calls'] for v in (args or {}).values() if isinstance(v, str))
                pairs.append((text, str(s['shopper'])))
        r['pairs'] = pairs
    spread = S.reply_spread(runs)
    by = collections.defaultdict(list)
    for r in runs:
        by[r['task']].append(r)
    cls, held = {}, {}
    for t, g in by.items():
        c = collections.Counter(len(r['order']) for r in g if r['order'])
        k = c.most_common(1)[0][0] if c else 0
        mx = max(r['step_count'] or 0 for r in g)
        cls[t] = 'one' if k <= 1 else ('short several' if (k == 2 or mx <= 52) else ('long several' if (k >= 4 and mx > 70) else 'mid'))
        vocab = sorted({p for r in g for m, _ in r['pairs'] for p in props_in_order(m) if 2 < len(p) < 40}, key=len, reverse=True)
        heard = collections.Counter()
        for r in g:
            got = set()
            for _, reply in r['pairs']:
                kind, ps = S.reply_class(reply, spread, vocab)
                if kind == 'requirement':
                    got |= ps
            heard.update(got)
        held[t] = {p for p, m in heard.items() if m >= 2}
    print(f'race {n}')
    for group in ('short several', 'long several'):
        for who, test in (('train', lambda r: r['agent_id'] in TRAIN), ('sasu', lambda r: r['agent_id'] == SASU)):
            sel = [r for r in runs if cls[r['task']] == group and test(r) and held[r['task']]]
            first_hit = named_any = 0
            per_msg_first = []
            named_held = []
            nmsg = 0
            for r in sel:
                H = held[r['task']]
                firsts = [props_in_order(m)[0] for m, _ in r['pairs'] if props_in_order(m)]
                if firsts and any(same(firsts[0], h) for h in H):
                    first_hit += 1
                per_msg_first += [any(same(f, h) for h in H) for f in firsts]
                allp = {p for m, _ in r['pairs'] for p in props_in_order(m)}
                nh = sum(1 for h in H if any(same(p, h) for p in allp))
                named_held.append(nh / len(H))
                named_any += nh > 0
                nmsg += len(r['pairs'])
            k = len(sel)
            if not k:
                continue
            print(f'   {group:14s} {who:5s} runs {k:3d} (tasks with a known held-back property {len({r["task"] for r in sel})}): '
                  f'first question names a held-back property {first_hit}/{k} ({first_hit/k:.0%}); '
                  f'first-named property of a message is held-back {sum(per_msg_first)}/{len(per_msg_first)} ({(sum(per_msg_first)/len(per_msg_first) if per_msg_first else 0):.0%}); '
                  f'runs naming >=1 held-back {named_any}/{k}; mean share of held-back named {statistics.mean(named_held):.2f}; msgs/run {nmsg/k:.2f}')
