"""Label-specific yield of a LEAD property, field-wide: the reply states that very property (requirement class naming it).
Lead kinds, by the property's history in the run for the same item:
  fresh            never named before;
  pool-left pos2+  named before in a non-first position of a stack whose reply was no preference / confused;
  pool-first       named before as the first property of such a stack;
  hit-left         named before in a stack whose reply stated ANOTHER property (the 'capture' case);
  pacing-left      named before in a stack that drew a pacing reply.
Also: position of the stated property in stacked questions with a requirement reply.
Shape = modal final-cart size of placed runs of the task (several if > 1). Usage: python3 -I -B label_yield.py FPKL"""
import pickle, re, sys, collections
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/analysis/tools')
import race_process_probe as P
import shopper_replies as S
FOR = re.compile(r'would you like for (?:the |your )?(.+?)\?', re.I)
def ordered(message):
    m = re.search(r'(?:what|which) (.+?) (?:would you like|should|do you)', message.split('?')[0].lower())
    if not m: return []
    out = []
    for p in re.split(r',| or ', m.group(1)):
        p = p.strip()
        if p and p not in out: out.append(p)
    return out
def item_of(m):
    x = FOR.search(m); return x.group(1).strip().lower() if x else None
runs = pickle.load(open(sys.argv[1], 'rb'))
by = collections.defaultdict(list)
for r in runs: by[r['task']].append(r)
vocab = {t: sorted({p for r in g for m, _ in r['pairs'] for p in P.asked_properties(m) if 2 < len(p) < 40}, key=len, reverse=True) for t, g in by.items()}
spread = S.reply_spread(runs)
shape = {}
for t, g in by.items():
    sizes = collections.Counter(r['ncart'] for r in g if r['placed'] and r['ncart'])
    shape[t] = 'several' if sizes and sizes.most_common(1)[0][0] > 1 else 'one'
tab = collections.defaultdict(lambda: [0, 0]); pos = collections.defaultdict(collections.Counter)
agents_kind = collections.defaultdict(collections.Counter)
aw = collections.defaultdict(lambda: [0, 0])
def stated(p, props): return any(p == h or p in h or h in p for h in props)
for r in runs:
    hist = {}
    for m, rep in r['pairs']:
        q = ordered(m); it = item_of(m)
        k, props = S.reply_class(rep, spread, vocab[r['task']])
        props = props if k == 'requirement' else set()
        c = 'requirement' if k == 'requirement' else 'pool' if k in ('no preference', 'confused') else 'pacing' if k == 'pacing' else 'other'
        if q:
            lead = q[0]
            kind = hist.get((it, lead), 'fresh')
            if kind != 'stated':
                for sh in (shape[r['task']], 'all'):
                    t = tab[(sh, kind, 'stack' if len(q) > 1 else 'single')]; t[0] += 1; t[1] += stated(lead, props)
                agents_kind[kind][r["agent"]] += 1; aw[(r["agent"], kind, "stack" if len(q) > 1 else "single")][0] += 1; aw[(r["agent"], kind, "stack" if len(q) > 1 else "single")][1] += stated(lead, props)
            if len(q) > 1 and c == 'requirement':
                hits = [i for i, p in enumerate(q) if stated(p, props)]
                if hits: pos[shape[r['task']]][min(hits) + 1 if min(hits) < 3 else '4+'] += 1
            for i, p in enumerate(q):
                if stated(p, props): hist[(it, p)] = 'stated'; continue
                if hist.get((it, p)) == 'stated': continue
                if len(q) == 1: hist[(it, p)] = 'single-' + c; continue
                if c == 'pool': hist[(it, p)] = 'pool-first' if i == 0 else 'pool-left pos2+'
                elif c == 'requirement': hist[(it, p)] = 'hit-left'
                elif c == 'pacing': hist[(it, p)] = 'pacing-left'
                else: hist[(it, p)] = 'other-left'
print('==', sys.argv[1])
for sh in ('one', 'several', 'all'):
    print(' ', sh)
    for key in sorted(k for k in tab if k[0] == sh):
        n, y = tab[key]
        if n >= 10: print(f"     lead {key[1]:16s} ({key[2]:6s}) n={n:5d} states the lead {y/n:5.1%}")
for sh in ('one', 'several'):
    n = sum(pos[sh].values()); print(f"  {sh}: stacked questions with a requirement: stated property's position " + ', '.join(f"{k}: {v/n:.0%}" for k, v in sorted(pos[sh].items(), key=str)) + f" (n={n})")
for kind in ('pool-left pos2+', 'hit-left'):
    print(f"  agents leading with {kind}: " + ', '.join(f"{a} {v}" for a, v in agents_kind[kind].most_common(6)))

print("  within agent (stacked leads): agents with >=8 pool-left or hit-left stacked leads")
for kind in ('pool-left pos2+', 'hit-left'):
    tot = [0, 0, 0, 0]
    for a in sorted({k[0] for k in aw}):
        n, y = aw[(a, kind, 'stack')]; fn, fy = aw[(a, 'fresh', 'stack')]
        if n >= 8 and fn:
            print(f"     {kind:16s} {a:20s} re-ask n={n:4d} {y/n:5.1%} | own fresh n={fn:5d} {fy/fn:5.1%}")
            tot[0] += n; tot[1] += y; tot[2] += fn; tot[3] += fy
    if tot[0]: print(f"     {kind:16s} POOLED over those agents: re-ask {tot[1]}/{tot[0]} = {tot[1]/tot[0]:.1%} | their fresh {tot[3]}/{tot[2]} = {tot[3]/tot[2]:.1%}")
