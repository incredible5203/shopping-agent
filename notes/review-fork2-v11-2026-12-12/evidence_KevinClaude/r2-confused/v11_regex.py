"""Coverage of v11 CONFUSED_REPLY (v11:174) and v8/v11 HOLD_REPLY (v8:165, v11:175) on the 60 race confused templates and on
non-confused race replies (false positives), counted per template and per reply occurrence."""
import sys, re, ast, pickle, collections
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-rca/r2-confused')
import classify as K
src = open('/work/_tensor/oro/private/oro/forks/fork_2/agent_v11.py').read().split('\n')
CR = ast.literal_eval(src[173].split('=', 1)[1].strip()); HR = ast.literal_eval(src[174].split('=', 1)[1].strip())
for race in (50, 49):
    E = pickle.load(open(f'/tmp/claude-0/s/135468745016/scratchpad/fork2-rca/r2-confused/e{race}.pkl', 'rb'))
    K.build_fixed(race, E)
    occ = collections.Counter(a for e in E for (s, q, a) in e['msgs'])
    T = K.CONFUSED[race]
    cm = [t for t in T if re.search(CR, t, re.I)]; hm = [t for t in T if re.search(HR, t, re.I)]
    print(f'race {race}: CONFUSED_REPLY matches {len(cm)}/30 templates = {sum(occ[t] for t in cm)}/{sum(occ[t] for t in T)} confused replies; HOLD_REPLY matches {len(hm)}/30 templates = {sum(occ[t] for t in hm)} replies')
    print('   CONFUSED_REPLY misses:', [t[:60] for t in T if t not in cm][:30])
    print('   HOLD_REPLY hits:', hm)
    fp = collections.Counter()
    for a, n in occ.items():
        if a in T: continue
        if re.search(CR, a, re.I): fp[(K.kind(race, a), 'CR')] += n
        if re.search(HR, a, re.I): fp[(K.kind(race, a), 'HR')] += n
    print('   matches on non-confused replies:', dict(fp))
