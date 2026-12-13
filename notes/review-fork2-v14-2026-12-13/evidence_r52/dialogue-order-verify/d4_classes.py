"""D4: frozen shopper_replies classes vs verifier classes on race-52 property-question replies (whole field)."""
import sys, pickle, collections
sys.dont_write_bytecode = True
sys.path.insert(0, '/tmp/claude-1001/s/316611170844/scratchpad/r52wf/dialogue-order-verify')
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/analysis/tools')
import vcls
import shopper_replies as S
import race_process_probe as P
runs = [r for r in pickle.load(open(sys.argv[1], 'rb')) if not r['missing']]
sp, by, vocab, cnt = vcls.annotate(runs)
for r in runs:
    r['pairs'] = [(m['text'], m['reply']) for m in r['msgs']]
spread = S.reply_spread(runs)
fv = {t: sorted({p for r in g for m, _ in r['pairs'] for p in P.asked_properties(m) if 2 < len(p) < 40}, key=len, reverse=True) for t, g in by.items()}
tab = collections.defaultdict(collections.Counter)
ex = collections.defaultdict(list)
for r in runs:
    for m in r['msgs']:
        if not m['q']: continue
        k, _ = S.reply_class(m['reply'], spread, fv[r['task']])
        tab[r['world'][:6]][(m['cls'], k)] += 1
        tab['ALL'][(m['cls'], k)] += 1
        if m['cls'] == 'req' and k != 'requirement' and len(ex[(r['world'][:6], k)]) < 4:
            ex[(r['world'][:6], k)].append(m['reply'][:150])
for w in sorted(tab):
    tot = sum(tab[w].values())
    mine = collections.Counter(); orig = collections.Counter()
    for (a, b), n in tab[w].items(): mine[a] += n; orig[b] += n
    print(f'== {w}: {tot} property-question replies')
    print('   verifier classes:', {k: f'{v} ({100*v/tot:.0f}%)' for k, v in mine.most_common()})
    print('   frozen classes:  ', {k: f'{v} ({100*v/tot:.0f}%)' for k, v in orig.most_common()})
    print('   verifier req -> frozen class:', {b: n for (a, b), n in tab[w].items() if a == 'req'})
    print('   verifier pacing -> frozen class:', {b: n for (a, b), n in tab[w].items() if a == 'pacing'})
for k, v in sorted(ex.items()):
    print(k); [print('     ', x) for x in v]
