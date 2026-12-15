"""needs.py of e2-judge/replay with its silent fallback made visible: v21 instrument I5.

The original takes a task's sections from the lines of its passing orders, and when it finds none it falls back to
every section any agent saw (`secs = acc_secs or secs_all`). Run before roles were learned, it found no accepted
order at all on races 53 and 54 (Kevin's Codex v20 review: 0 of 655 and 0 of 776 passing checkouts), so every task
there took the fallback, and a section an agent merely browsed could become an item and a requirement.

Here each task gets a status, kept in its entry as `located`:
  located     sections from the lines of its passing orders (as before);
  unlocated   it has passing orders and none of their lines could be placed: an instrument failure. The task keeps no
              sections and the judge leaves it out;
  no pass     no run passed it. The fallback is kept: with no passing run, no replayed ending there can count as a
              rescue (no accepted line) or a harm (no passing run), so it cannot move a net.
The engine module is the one already in sys.modules, so run it through pipeline_v21.py, which installs the learned
roles first. Everything else is the original, unchanged.
"""
import sys
sys.dont_write_bytecode = True
import os, re, pickle, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine51 as E

MIN_SHARE = 0.6
GENERIC = {'yes', 'no', 'set', 'new', 'model', 'plate', 'laptop', 'led', 'modern', 'item', 'pack', 'size', 'standard', 'other'}
STOP = {'women', "women's", 'womens', 'men', "men's", 'shoes', 'shoe', 'the', 'and', 'for', 'with', 'a', 'of', 'in', 'new', 'brand', 'amazon'}


def norm_key(k):
    return re.sub(r'[_\s]+', ' ', str(k).lower()).strip()


def task_facts(ver, eps_by_task):
    """per task: {section_lower: {key: Counter(values)}} from every episode's observations (agent-parsed)."""
    out = {}
    for t, g in eps_by_task.items():
        facts = collections.defaultdict(lambda: collections.defaultdict(collections.Counter))
        sections = {}
        for e in g:
            calls = E.calls_of(e['body'])
            ep, _ = ver.loom(calls, 60)
            E.feed(ep, calls, len(calls))
            for i, rec in ep.full.items():
                sec = E.section_of(ep, i) or ''
                sections[i] = sec
                for k, v in (ver.m._fact_block(rec) or {}).items():
                    facts[sec.lower()][norm_key(k)][str(v).strip().lower()] += 1
        out[t] = {'facts': {s: {k: dict(c) for k, c in d.items()} for s, d in facts.items()}, 'sections': sections}
    return out


def search_needs(searches, facts, sections_wanted):
    """searches: {agent: [strings]}; facts: {section: {key: {value: n}}}. Returns {section: {key: [values]}}, evidence."""
    agents = [a for a, l in searches.items() if l]
    if not agents:
        return {}, []
    texts = {a: ' | '.join(l) for a, l in searches.items()}
    sec_words = set()
    for s in sections_wanted:
        sec_words |= set(re.findall(r"[a-z0-9']+", s))
    cand = collections.defaultdict(set)   # value -> {(section, key)}
    for s, kd in facts.items():
        if s not in sections_wanted:
            continue
        for k, vals in kd.items():
            for v in vals:
                w = re.findall(r"[a-z0-9.'&/-]+", v)
                if not v or len(w) > 3 or len(v) > 25 or not re.search('[a-z]', v) or v in GENERIC:
                    continue
                if all(x in sec_words or x.rstrip('s') in sec_words or x + 's' in sec_words or x in STOP for x in w):
                    continue
                if re.search(r'model|warranty|weight|number|quantity|count|asin|sku', k):
                    continue
                cand[v].add((s, k))
    out = collections.defaultdict(lambda: collections.defaultdict(list))
    ev = []
    for v, homes in cand.items():
        pat = re.compile(r'(?<![\w-])' + re.escape(v) + r'(?![\w-])')
        users = [a for a in agents if pat.search(texts[a])]
        share = len(users) / len(agents)
        if share < MIN_SHARE:
            continue
        # key: the one whose record value equals v most often (exact equality is how cand was built)
        best = max(homes, key=lambda sk: facts[sk[0]][sk[1]].get(v, 0))
        out[best[0]][best[1]].append(v)
        ev.append((v, best, round(share, 2), len(users), len(agents)))
    return {s: dict(d) for s, d in out.items()}, ev


def build_needs(race, ver=None):
    eps = pickle.load(open(f'eps{race}.pkl', 'rb'))
    by = collections.defaultdict(list)
    for e in eps:
        if e['body']:
            by[e['task']].append(e)
    ver = ver or E.Version('v12')
    TF = task_facts(ver, by)
    canon, parsed, bad = pickle.load(open(f'parsed{race}.pkl', 'rb'))
    S = pickle.load(open(f'search{race}.pkl', 'rb'))
    res = {}
    for t, g in by.items():
        # sections of the field-accepted lines (passed placed orders)
        acc_secs = set()
        for e in g:
            b = e['body']
            if b['passed'] and b['termination_code'] == 'placed_order':
                calls = E.calls_of(b)
                k = E.final_buy(calls)
                if k is None:
                    continue
                for line in E.cart_at(calls, k):
                    s = TF[t]['sections'].get(line)
                    if s:
                        acc_secs.add(s.lower())
        secs_all = set(TF[t]['facts']) - {''}
        passing = any(e['body']['passed'] and e['body']['termination_code'] == 'placed_order' for e in g)
        located = 'located' if acc_secs else 'unlocated' if passing else 'no pass'
        secs = acc_secs if acc_secs else (set() if passing else secs_all)
        facts = TF[t]['facts']
        # RS1: revealed
        rev = collections.defaultdict(list); dropped = []; refs = []
        seen = set()
        for (tt, r), x in parsed.items():
            if tt != t:
                continue
            key = (x['prop'], x['item'], x['value'])
            if key in seen:
                continue
            seen.add(key)
            if x['ref']:
                refs.append(key)
                continue
            home = None
            if x['item']:
                home = next((s for s in secs if s == x['item'] or s.startswith(x['item']) or x['item'].startswith(s)), None)
                if home is None and x['item'] in secs_all:
                    home = x['item']
            elif len(secs) == 1:
                home = next(iter(secs))
            else:
                having = [s for s in secs if any(norm_key(k) == norm_key(x['prop']) for k in facts.get(s, {}))]
                home = having[0] if len(having) == 1 else None
            if home is None:
                dropped.append(key)
                continue
            rev[home].append(f"{x['prop']}: {x['value']}")
        # RS2: search-inferred opening needs
        sn, ev = search_needs(S.get(t, {}), facts, secs)
        # accepted listings' own facts (as observed) per section, to drop inferred needs the field contradicts
        acc_facts = collections.defaultdict(list)
        for e in g:
            b = e['body']
            if b['passed'] and b['termination_code'] == 'placed_order':
                calls = E.calls_of(b); k = E.final_buy(calls)
                if k is None:
                    continue
                epx, _ = ver.loom(calls, 60); E.feed(epx, calls, k)
                for line in E.cart_at(calls, k):
                    rec = epx.full.get(line)
                    if rec is not None:
                        acc_facts[(TF[t]['sections'].get(line) or '').lower()].append({norm_key(a): str(b2).lower() for a, b2 in (ver.m._fact_block(rec) or {}).items()})
        contradicted = []
        for s_, kd in list(sn.items()):
            for k_, vals in list(kd.items()):
                bad = [f[k_] for f in acc_facts.get(s_, []) if k_ in f and not any(ver.m._near_holds(v, f[k_]) for v in vals)]
                if bad:
                    contradicted.append((s_, k_, vals, bad[:3]))
                    del kd[k_]
        both = collections.defaultdict(list)
        for s, l in rev.items():
            both[s] += l
        inferred = collections.defaultdict(list)
        for s, kd in sn.items():
            for k, vals in kd.items():
                # skip if a revealed need on the same key already covers one of these values
                if any(n.split(':', 1)[0].strip() == k and any(v in n for v in vals) for n in rev.get(s, [])):
                    continue
                need = f"{k}: {' or '.join(sorted(vals))}"
                inferred[s].append(need)
                both[s].append(need)
        res[t] = {'located': located, 'sections': sorted(secs), 'RS1': {s: list(v) for s, v in rev.items()}, 'RS2': {s: list(v) for s, v in both.items()},
                  'inferred': {s: list(v) for s, v in inferred.items()}, 'evidence': ev, 'contradicted': contradicted, 'dropped': dropped, 'refs': refs,
                  'line_sections': TF[t]['sections']}
    return res


if __name__ == '__main__':
    race = int(sys.argv[1])
    res = build_needs(race)
    pickle.dump(res, open(f'needs{race}.pkl', 'wb'))
    n1 = sum(len(v) for r in res.values() for v in r['RS1'].values())
    n2 = sum(len(v) for r in res.values() for v in r['inferred'].values())
    print('race', race, 'tasks by status', dict(collections.Counter(r['located'] for r in res.values())))
    print('race', race, 'tasks', len(res), 'revealed needs', n1, 'search-inferred needs', n2, 'inferred dropped as field-contradicted', sum(len(r['contradicted']) for r in res.values()),
          'dropped (item undecided)', sum(len(r['dropped']) for r in res.values()), 'reference needs excluded', sum(len(r['refs']) for r in res.values()))
    for t in sorted(res):
        r = res[t]
        print(t, '| secs', r['sections'], '| RS1', dict(r['RS1']), '| inferred', dict(r['inferred']), '| dropped', r['dropped'], '| refs', len(r['refs']))
