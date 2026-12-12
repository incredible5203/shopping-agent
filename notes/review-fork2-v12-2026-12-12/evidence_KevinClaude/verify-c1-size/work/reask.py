"""sasu_v8 (and field) after a pacing reply to a stack: is the next message a re-ask of the first label alone, and does
it draw the point when the first label is a held-back subject? Also: what width was the paced stack, and was it the
run's last question (no message left)."""
import collections, pickle, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-c1-size/work')
import indep as I
for race in (49, 50, 51):
    runs, gen, held = I.build(race, None)
    ev = pickle.load(open(f'/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/c1-evidence/work/race{race}.pkl', 'rb'))
    shape = ev['shape']
    out = collections.defaultdict(collections.Counter)
    for r in runs:
        if r['agent'] != 'sasu_v8' or shape.get(r['task'], 0) <= 1:
            continue
        P = r['pairs']
        for i, (m, rep) in enumerate(P):
            q = I.parse_question(m)
            if not q or len(q[0]) < 2:
                continue
            if gen.get(I.key(rep)) != 'pacing':
                continue
            props, item = q
            flags = I.subject_flags(props, item, held.get(r['task'], []))
            sub = 'point first' if flags[0] == 'S' else 'point later' if 'S' in flags else 'no point'
            w = 'w2' if len(props) == 2 else 'w3+'
            nxt = None
            for m2, rep2 in P[i + 1:]:
                q2 = I.parse_question(m2)
                nxt = (m2, rep2, q2)
                break
            if nxt is None:
                out[(w, sub)]['no next message'] += 1
                continue
            m2, rep2, q2 = nxt
            if q2 and len(q2[0]) == 1 and q2[0][0] == props[0] and (q2[1] & item):
                ans = sub == 'point first' and I.reply_kind(rep2, gen, q2[0], I.subject_flags(q2[0], q2[1], held.get(r['task'], []))) == 'answered first subject'
                out[(w, sub)]['re-ask of first label' + (' -> point heard' if ans else '')] += 1
            elif q2:
                out[(w, sub)][f'other question (w{len(q2[0])})'] += 1
            else:
                out[(w, sub)]['non-question message: ' + m2[:40]] += 1
    print(f'== race {race}: sasu_v8 paced stacks in several-item tasks, what came next')
    for k in sorted(out):
        print(f'   {k[0]:3s} {k[1]:12s} ' + ', '.join(f'{a} {b}' for a, b in out[k].most_common()))
