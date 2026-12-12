import pickle, collections, re, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-M1-6/scripts')
import reqreplies as RQ
OFTHE = re.compile(r"\bof the ([a-z0-9 &/,'-]{2,60}?)(?=[.,;:!?]| (?:is|are|should|must|has|have|to|as|in|at|on|stays|stay|comes|coming|being|be|needs|need|reads|reading|landing|lands|showing|shows|turning|turns|sitting|sits|matching|set|fixed|locked|pinned|sorted|falls|i|that|which|because|so|like|or|and|with|for|from|by|goes|going|gets|getting|simply|nothing|only|please|no|not|wants|want|will|would|can|could|needs)\b|$)", re.I)
for race in (49, 50, 51):
    eps, by, shape, nitems = RQ.load(race)
    cl = RQ.classify(eps)
    labels = {t: RQ.cats_of_task(g) for t, g in by.items()}
    phr = collections.Counter(); phr_lab = collections.Counter(); unmatched = collections.Counter()
    for e, msg, rep, c in cl:
        if c != 'candidate' or shape[e['task']] != 'several':
            continue
        m = OFTHE.search(rep)
        if not m:
            continue
        x = ' '.join(RQ.words(m.group(1)))
        labs = {' '.join(RQ.words(l)) for l in labels[e['task']]}
        ok = any(x == l or x == l + 's' or x + 's' == l or x == l + 'es' for l in labs)
        phr[x] += 1; phr_lab[ok] += 1
        if not ok:
            unmatched[(x, tuple(sorted(labs))[:6])] += 1
    print(f'== race {race}: "of the X" phrases {sum(phr.values())}, equal to a listing category label of the task (+/- plural): {phr_lab[True]}')
    for (x, labs), n in unmatched.most_common(8):
        print(f'     {n:3d} X={x!r}  task labels={labs}')
