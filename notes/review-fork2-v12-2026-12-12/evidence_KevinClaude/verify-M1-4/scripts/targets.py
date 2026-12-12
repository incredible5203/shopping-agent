"""Independent recomputation of the M1-4 finding's race numbers (my own aggregation; reply classes from the repo's
dialect-free reader shopper_replies.reply_class, property parsing from race_process_probe.asked_properties).
Persona (pacing) = task has >= 3 pacing-class replies across the field (my definition, same threshold as the finding)."""
import collections, pickle, sys
TOOLS = '/work/_tensor/oro/private/oro/forks/fork_2/analysis/tools'
sys.path.insert(0, TOOLS)
import shopper_replies as S  # noqa
import race_process_probe as P  # noqa
CACHE = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-M1-4/cache'
AGENTS = {49: ['sasu_v8'], 50: ['train', 'sasu_v8', 'Star'], 51: ['train', 'sasu_v8', 'Star']}

def prep(race):
    runs = pickle.load(open(f'{CACHE}/runs{race}.pkl', 'rb'))
    by = collections.defaultdict(list)
    for r in runs:
        by[r['task']].append(r)
    vocab = {t: sorted({p for r in g for m, _ in r['pairs'] for p in P.asked_properties(m) if 2 < len(p) < 40}, key=len, reverse=True) for t, g in by.items()}
    spread = S.reply_spread(runs)
    for r in runs:
        r['heard'] = set(); r['cls'] = []
        for _, reply in r['pairs']:
            kind, props = S.reply_class(reply, spread, vocab[r['task']])
            r['cls'].append(kind)
            if kind == 'requirement':
                r['heard'] |= props
    held = {t: {p for p, n in collections.Counter(p for r in g for p in r['heard']).items() if n >= 2} for t, g in by.items()}
    shape = {}
    for t, g in by.items():
        sizes = collections.Counter(len(r['order']) for r in g if r['placed'] and r['order'])
        shape[t] = 'several' if sizes and sizes.most_common(1)[0][0] > 1 else 'one'
    pacing = {t: sum(k == 'pacing' for r in g for k in r['cls']) >= 3 for t, g in by.items()}
    return runs, by, held, shape, pacing

def never_asked_dialogue(runs, by, held, name, validator=''):
    out = collections.Counter()
    for r in runs:
        if r['agent'] != name or r['passed'] or not r['validator'].startswith(validator):
            continue
        passers = [x for x in by[r['task']] if x['passed'] and x is not r]
        if not passers:
            continue
        usual = {p for p in held[r['task']] if sum(p in x['heard'] for x in passers) * 2 > len(passers)}
        lacking = usual - r['heard']
        if not lacking:
            continue
        forms = [P.asked_properties(m) for m, _ in r['pairs']]
        hows = set()
        for p in lacking:
            hows.add('alone' if any(f == {p} for f in forms) else 'in a stack' if any(p in f for f in forms) else 'never')
        worst = sorted(hows, key=['never', 'in a stack', 'alone'].index)[0]
        out['dialogue'] += 1
        out[worst] += 1
    return out

if __name__ == '__main__':
    for race in (49, 50, 51):
        runs, by, held, shape, pacing = prep(race)
        print(f'===== race {race}: tasks {len(by)}, several {sum(v == "several" for v in shape.values())}, several pacing-persona {sum(1 for t in by if shape[t] == "several" and pacing[t])}')
        # field-wide confused share by shape
        for sh in ('one', 'several'):
            c_all = collections.Counter(); c_np = collections.Counter()
            for r in runs:
                if shape[r['task']] != sh:
                    continue
                for (m, _), k in zip(r['pairs'], r['cls']):
                    a = P.asked_properties(m)
                    if not a:
                        continue
                    c_all[k] += 1
                    if not (a & held[r['task']]):
                        c_np[k] += 1
            n1, n2 = sum(c_all.values()), sum(c_np.values())
            print(f'   field {sh:7s} property questions n={n1:5d} confused {c_all["confused"] / n1:5.1%} | naming no held-back n={n2:5d} confused {c_np["confused"] / n2:5.1%} nopref {c_np["no preference"] / n2:5.1%} pacing {c_np["pacing"] / n2:5.1%}')
        for name in AGENTS[race]:
            for part in ('all', 'pacing', 'no pacing'):
                mine = [r for r in runs if r['agent'] == name and shape[r['task']] == 'several' and (part == 'all' or pacing[r['task']] == (part == 'pacing'))]
                if not mine:
                    continue
                nq = single = 0; kinds = collections.Counter(); ks = collections.Counter(); kst = collections.Counter(); props = []; hshare = []
                for r in mine:
                    asked = set()
                    for (m, _), k in zip(r['pairs'], r['cls']):
                        a = P.asked_properties(m)
                        if not a:
                            continue
                        nq += 1; single += len(a) == 1; asked |= a; kinds[k] += 1
                        (ks if len(a) == 1 else kst)[k] += 1
                    props.append(len(asked))
                    if held[r['task']]:
                        hshare.append(len(r['heard'] & held[r['task']]) / len(held[r['task']]))
                ns, nst = sum(ks.values()), sum(kst.values())
                print(f'   {name:8s} {part:9s} runs {len(mine):3d} pass {sum(r["passed"] for r in mine):3d} | single {single / max(nq, 1):4.0%} | props/run {sum(props) / len(props):4.2f} | held-back heard {sum(hshare) / max(len(hshare), 1):4.0%} (runs {len(hshare)}) | confused: all {kinds["confused"] / max(nq,1):4.0%}, single {ks["confused"] / max(ns,1):4.0%} (n={ns}), stacked {kst["confused"] / max(nst,1):4.0%} (n={nst})')
            # one-item props/run
            one = [r for r in runs if r['agent'] == name and shape[r['task']] == 'one']
            pr = [len(set().union(*[P.asked_properties(m) for m, _ in r['pairs']])) if r['pairs'] else 0 for r in one]
            print(f'   {name:8s} one-item props/run {sum(pr) / len(pr):.2f} ({len(pr)} runs)')
            na = never_asked_dialogue(runs, by, held, name)
            print(f'   {name:8s} dialogue-stage failures {na["dialogue"]} (never asked {na["never"]}, in a stack {na["in a stack"]}, alone {na["alone"]})')
            if race == 51:
                vals = collections.Counter(r['validator'][:8] for r in runs if r['agent'] == name)
                print(f'   {name:8s} validators {dict(vals)}')
