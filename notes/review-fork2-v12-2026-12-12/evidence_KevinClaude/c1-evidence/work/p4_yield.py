"""Several-item tasks: held-back properties heard per run and per message, train / Star / sasu_v8, by message index,
on the tasks all three ran; plus the composition of width_within_task's race-49 'single' group."""
import collections, pickle, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/c1-evidence/work')
import labels as L
import statlib as st

for race in (49, 50, 51):
    d = pickle.load(open(f'/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/c1-evidence/work/race{race}.pkl', 'rb'))
    agents = [a for a in ('train', 'Star', 'sasu_v8', 'GLORY', 'MAGIC', 'ORO8') if any(r['agent'] == a for r in d['runs'])]
    print(f'== race {race}: several-item tasks with held-back properties')
    for a in agents:
        rs = [r for r in d['runs'] if r['agent'] == a and d['shape'][r['task']] > 1 and d['held'][r['task']]]
        per_idx = collections.defaultdict(lambda: [0, 0, 0])  # messages, reveal of a held prop, pacing
        heardn = []
        for r in rs:
            H = d['held'][r['task']]
            got = set()
            for i, x in enumerate(r['msgs']):
                c = L.cls(x)
                new = (x['props'] & H) - got if c == 'requirement' else set()
                per_idx[min(i, 3)][0] += 1
                per_idx[min(i, 3)][1] += bool(new)
                per_idx[min(i, 3)][2] += c == 'pacing'
                got |= new
            heardn.append(len(got))
        print(f'   {a:8s} runs {len(rs):3d}  held-back heard per run {st.mean(heardn):.2f}  ' +
              '  '.join(f'msg{i+1}: new reveal {v[1]/v[0]:.0%} pacing {v[2]/v[0]:.0%} (n={v[0]})' for i, v in sorted(per_idx.items()) if v[0] >= 10))
    if race == 49:
        # width_within_task's classification: who is in 'single', and were they paced?
        comp = collections.Counter()
        for r in d['runs']:
            if d['shape'][r['task']] <= 1 or not d['held'][r['task']]:
                continue
            widths = [len(x['asked']) for x in r['msgs'] if x['asked']]
            if not widths:
                continue
            if sum(w == 1 for w in widths) / len(widths) >= 2 / 3:
                fw = widths[0]
                comp[('first stacked' if fw >= 2 else 'first single', 'paced' if any(L.cls(x) == 'pacing' for x in r['msgs']) else 'not paced')] += 1
        print('   width_within_task "single" runs (all several-item tasks with held), by first question and pacing:', dict(comp))
