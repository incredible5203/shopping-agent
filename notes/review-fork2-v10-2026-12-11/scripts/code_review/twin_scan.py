"""F5: every key pair the v10 twin rule could pair (same core words once TWIN_GENERIC is removed, one measured and one
categorical), per catalogue aisle, and how often twin_evidence passes on all listings and on random read subsets."""
import gzip, json, collections, random, re, runpy, sys
import os as _os
ROOT = _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', '..', '..'))
LIB = runpy.run_path(ROOT + '/forks/fork_2/checks/finish.py', run_name='lib')
m, _ = LIB['load'](ROOT + '/forks/fork_2/agent_v10.py')
W, S, MV, GEN, AGREE = m._words, m._spelled, m.MEASURED_VALUE, m.TWIN_GENERIC, m.TWIN_AGREE
aisles = collections.defaultdict(list)
with gzip.open(ROOT + '/notes/qualifying-replica/data/catalogue.jsonl.gz', 'rt') as f:
    for line in f:
        r = json.loads(line)
        d = r.get('detail') or {}
        if d.get('facts'):
            facts = {}
            for k, v in d['facts'].items():
                if str(v).strip():
                    facts.setdefault(W(k), ' '.join(str(v).lower().split()))
            aisles[d.get('aisle_name')].append(facts)
def evidence(listings, measured, categorical):
    groups = collections.defaultdict(collections.Counter)
    for facts in listings:
        if measured in facts and categorical in facts:
            groups[facts[measured]][facts[categorical]] += 1
    rep = [c for c in groups.values() if sum(c.values()) >= 2]
    seen = sum(sum(c.values()) for c in rep)
    ok = len(rep) >= 2 and len({c.most_common(1)[0][0] for c in rep}) >= 2 and sum(max(c.values()) for c in rep) >= AGREE * seen
    agree = sum(max(c.values()) for c in rep) / seen if seen else 0
    return ok, agree, len(rep)
random.seed(1)
for aisle, listings in sorted(aisles.items(), key=lambda kv: -len(kv[1])):
    values = collections.defaultdict(list)
    for facts in listings:
        for k, v in facts.items():
            if v not in values[k]: values[k].append(v)
    kinds = {k: sum(1 for v in vs if re.match(MV, v)) * 2 > len(vs) for k, vs in values.items()}
    pairs = set()
    for a in kinds:
        core = S(a) - GEN
        for b in kinds:
            if a < b and core and S(b) - GEN == core and S(a) != S(b) and kinds[a] != kinds[b]:
                pairs.add((a, b) if kinds[a] else (b, a))
    for meas, cat in sorted(pairs):
        ok, agree, rep = evidence(listings, meas, cat)
        both = sum(1 for f in listings if meas in f and cat in f)
        rates = []
        for n in (4, 6, 8, 12):
            if n >= len(listings): rates.append('  - '); continue
            hits = sum(evidence(random.sample(listings, n), meas, cat)[0] for _ in range(400))
            rates.append(f'{hits / 400:4.2f}')
        print(f'{str(aisle)[:28]:28s} n={len(listings):3d} both={both:3d}  measured={meas!r:28s} categorical={cat!r:22s} all: pass={ok!s:5s} agree={agree:.2f} groups={rep:2d} | pass@4,6,8,12 read: {" ".join(rates)}')
