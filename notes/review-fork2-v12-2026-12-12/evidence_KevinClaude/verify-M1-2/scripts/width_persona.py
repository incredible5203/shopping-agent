"""Within-task single-minus-stacked comparison (several-item tasks), split by pacing (world and task level) and pool.
My own definitions: width from lib.width; held-back = property (suffix before ' of the ' matched to the task's asked
vocabulary) stated in a specific reply in >= 2 runs; run single if >= 2/3 of its parsed questions have width 1, stacked
if <= 1/3."""
import sys, collections, re, statistics, random
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-M1-2/scripts')
import lib

def nprop(p):
    p = ' '.join(re.sub(r'[^a-z0-9 ]+', ' ', p.lower()).split())
    return re.sub(r'^(?:the|a|an|your|any|kind of|type of) ', '', p)

def asked(m):
    out = []
    text = lib.norm(m)
    for sent in re.split(r'(?<=\?)\s+', text):
        if '?' in sent:
            ps = lib.props_of_sentence(sent)
            if ps:
                out += [nprop(p) for p in ps if nprop(p)]
    return out

def heard_props(rep, vocab):
    out = set()
    low = ' '.join(re.sub(r'[^a-z0-9& ]+', ' ', rep.lower()).split())
    for mm in re.finditer(r' of the ', low):
        before = low[:mm.start()]
        best = None
        for v in vocab:
            if before.endswith(' ' + v) or before == v:
                if best is None or len(v) > len(best):
                    best = v
        if best:
            out.add(best)
    return out

def analyse(race, seed=None):
    runs = lib.load(race)
    gen, fam, cnt, tasks = lib.pools(runs)
    shape, nitems, by = lib.shapes(runs)
    famof = {t: g[0]['family'] for t, g in by.items()}
    pacing_fams = {fam[k] for k, v in gen.items() if v == 'pacing'}
    per = collections.defaultdict(collections.Counter)
    for r in runs:
        for _, m, rep in r['pairs']:
            per[r['task']][lib.rclass(rep, gen)] += 1
    res = collections.defaultdict(list)
    for t, g in by.items():
        if shape[t] != 'several':
            continue
        vocab = {p for r in g for _, m, rep in r['pairs'] if m for p in asked(m) if 2 < len(p) < 40}
        heard = {}
        for r in g:
            h = set()
            for _, m, rep in r['pairs']:
                if lib.rclass(rep, gen) == 'specific':
                    h |= heard_props(rep, vocab)
            heard[r['eid']] = h
        c = collections.Counter(p for r in g for p in heard[r['eid']])
        held = {p for p, n in c.items() if n >= 2}
        if not held:
            continue
        grp = {'single': [], 'stacked': []}
        for r in g:
            ws = [lib.width(m) for _, m, rep in r['pairs'] if m]
            ws = [w for w in ws if w]
            if not ws:
                continue
            s = sum(w == 1 for w in ws) / len(ws)
            if s >= 2 / 3: grp['single'].append(r)
            elif s <= 1 / 3: grp['stacked'].append(r)
        if not grp['single'] or not grp['stacked']:
            continue
        def rates(rs):
            return (statistics.mean(len(heard[r['eid']] & held) / len(held) for r in rs), statistics.mean(r['passed'] for r in rs))
        a, b = rates(grp['single']), rates(grp['stacked'])
        d = (a[0] - b[0], a[1] - b[1], len(grp['single']), len(grp['stacked']))
        pw = famof[t] in pacing_fams
        pt = per[t]['pacing'] >= 3
        pool = 'confused' if per[t]['confused'] >= per[t]['nopref'] and per[t]['confused'] >= 3 else 'nopref'
        res['all'].append(d)
        res['pacing world' if pw else 'non-pacing world'].append(d)
        res['pacing task (>=3)' if pt else 'no-pacing task (<3)'].append(d)
        res[pool + ' pool'].append(d)
    return res

for race in (49, 50, 51):
    res = analyse(race)
    print(f'== race {race}')
    for k in ('all', 'pacing world', 'non-pacing world', 'pacing task (>=3)', 'no-pacing task (<3)', 'confused pool', 'nopref pool'):
        d = res.get(k)
        if not d:
            print(f'   {k:22s} none'); continue
        hs = [x[0] for x in d]; ps = [x[1] for x in d]
        neg = sum(1 for x in hs if x < 0); pos = sum(1 for x in hs if x > 0)
        print(f'   {k:22s} tasks {len(d):3d} single runs {sum(x[2] for x in d):4d} stacked runs {sum(x[3] for x in d):4d} | heard {statistics.mean(hs):+.0%} (tasks +{pos}/-{neg}) passed {statistics.mean(ps):+.0%}')
