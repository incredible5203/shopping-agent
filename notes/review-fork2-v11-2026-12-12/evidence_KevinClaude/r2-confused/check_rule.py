import sys, pickle, collections, re
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-rca/r2-confused')
import classify as K
BROAD = re.compile(r"again|simpl|plain|lost|greek|follow|catch|caught|confus|puzzl|tangl|one ear|break (it|that) down|another way|what was that|struggl|rephrase|everyday|come again|pardon|scrambl|maths|coffee|holiday|technical|mean|year (four|six)|register|at sea|dutch|long words|squint|translator|clever|jumble|drum solo|whizzed|bearings|repeat|untangle|clearer", re.I)
for race in (50, 49):
    E = pickle.load(open(f'/tmp/claude-0/s/135468745016/scratchpad/fork2-rca/r2-confused/e{race}.pkl', 'rb'))
    fixed = K.build_fixed(race, E)
    allr = collections.Counter(a for e in E for (s, q, a) in e['msgs'])
    missing = [t for t in K.CONFUSED[race] | K.PACING[race] | K.ACK[race] if t not in allr]
    print('race', race, 'templates not observed:', missing)
    print('  confused templates', len(K.CONFUSED[race]), 'pacing', len(K.PACING[race]), 'ack', len(K.ACK[race]), 'nopref(fixed rest)', len(K.NOPREF_FIXED[race]))
    # broad regex hits outside the confused set
    hits = collections.Counter()
    for a, n in allr.items():
        if a in K.CONFUSED[race]: continue
        if BROAD.search(a) and K.kind(race, a) in ('nopref', 'answer'): hits[a] += n
    print('  broad-regex hits outside confused set (nopref/answer):', len(hits), sum(hits.values()))
    for a, n in hits.most_common(25): print('    ', n, K.kind(race, a), '|', a[:160])
    nm = [a for a in K.CONFUSED[race] if not BROAD.search(a)]
    print('  confused templates missed by broad regex:', nm)
    print('  nopref fixed set:')
    for a in sorted(K.NOPREF_FIXED[race]): print('     ', allr[a], a)
    print('  kinds', collections.Counter(K.kind(race, a) for e in E for (s, q, a) in e['msgs']))
