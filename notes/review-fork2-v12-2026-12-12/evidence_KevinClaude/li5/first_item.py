# LI-5 verification: is the first interview question about the same item, train vs sasu_v8, in several-item tasks?
# Independent of the finding's scripts: the item of a question is mapped to a store category label seen by that run
# (label word overlap, else the run's own search for that item phrase). Read-only on the public race harvest.
import sys, json, gzip, glob, re, collections, itertools
sys.dont_write_bytecode = True
RAW = {'r50': '/work/_tensor/oro/harvest/race50-2026-12-11/raw', 'r51': '/work/_tensor/oro/harvest/race51-2026-12-12/raw'}
VID = {'train': {'r50': '06b1a93e-1129-7e5d-8000-8f587de472cd', 'r51': '06b1c18e-4993-77b8-8000-9f3b3fb20d6a'},
       'sasu_v8': {'r50': '06b18422-cab0-7988-8000-c61201e76116', 'r51': '06b18422-cab0-7988-8000-c61201e76116'}}
SHAPES = json.load(open('/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/li5/shapes.json'))
CATKEYS = ('category', 'item_section')
STOP = {'the', 'and', 'for', 'with', 'your', 'set', 'sets', 'pair', 'pairs', 'one', 'each', 'some', 'other', 'new'}
QITEM = re.compile(r"would you like for (?:the|your) (.+?)(?:, for example|\?)", re.I)


def stem(w):
    if w.endswith('ies') and len(w) > 5:
        return w[:-3] + 'y'
    if w.endswith('es') and len(w) > 5 and w[-3] in 'sxz':
        return w[:-2]
    if w.endswith('s') and len(w) > 3 and not w.endswith('ss'):
        return w[:-1]
    return w


def words(t):
    return {stem(w) for w in re.findall(r'[a-z0-9]+', str(t).lower()) if len(w) > 2 and w not in STOP}


def cats_in(obs):
    """[(product id, category label)] in an observation (dict rows or 'k: v | k: v' strings)."""
    out = []

    def walk(x):
        if isinstance(x, dict):
            pid = x.get('id') or x.get('catalog_product_id') or x.get('product_id') or x.get('item_id')
            for k in CATKEYS:
                if isinstance(x.get(k), str):
                    out.append((pid, x[k]))
                    break
            for v in x.values():
                walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)
        elif isinstance(x, str) and ' | ' in x:
            parts = dict(p.split(': ', 1) for p in x.split(' | ') if ': ' in p)
            for k in CATKEYS:
                if k in parts:
                    out.append((parts.get('id'), parts[k].strip()))
                    break
    walk(obs)
    return out


def text_args(args):
    return [v for v in (args or {}).values() if isinstance(v, str) and ' ' in v.strip() or (isinstance(v, str) and re.fullmatch(r'[A-Za-z][A-Za-z\- ]{2,}', v or '') and not re.match(r'p-[0-9a-f]{6}', v))]


def runs(race, agent):
    raw = RAW[race]
    vid = VID[agent][race]
    sel = json.load(open(raw + '/race-selection.json'))['agents']
    rid = next(a['race_id'] for a in sel if a['agent_version_id'] == vid)
    doc = json.load(gzip.open(f'{raw}/race/{rid}/{vid}/problems.json.gz'))
    for group in doc['body'].get('generated_results') or []:
        for item in (group.get('items') or {}).get('items') or []:
            eid = item['episode_result_id']
            p = glob.glob(f'{raw}/feedback/{eid[:2]}/{eid}.json.gz')
            if p:
                yield item['validator_hotkey'], json.load(gzip.open(p[0]))['body']


def first_item(body):
    labels = collections.Counter()
    searches = []
    for s in body.get('interaction') or []:
        msg = s.get('message')
        if msg:
            hit = QITEM.search(str(msg))
            if hit:
                phrase = hit.group(1).strip()
                return phrase, map_item(phrase, labels, searches)
        for c in s.get('calls') or []:
            found = cats_in(c.get('observation'))
            for _, lab in found:
                labels[lab] += 1
            q = ' '.join(v for v in (c.get('args') or {}).values() if isinstance(v, str) and not re.match(r'p-[0-9a-f]{6}', v))
            if found and q.strip():
                searches.append((q, collections.Counter(l for _, l in found)))
    return None, None


def map_item(phrase, labels, searches):
    pw = words(phrase)
    scored = sorted(((len(pw & words(l)), n, l) for l, n in labels.items()), reverse=True)
    if scored and scored[0][0] > 0 and (len(scored) == 1 or scored[1][0] < scored[0][0]):
        return scored[0][2]
    sq = sorted(((len(pw & words(q)) / max(1, len(pw | words(q))), i) for i, (q, _) in enumerate(searches)), reverse=True)
    if sq and sq[0][0] > 0:
        return searches[sq[0][1]][1].most_common(1)[0][0]
    if scored and scored[0][0] > 0:
        return scored[0][2] + ' (tie)'
    return None


def main():
    res = {}
    for race in ('r50', 'r51'):
        first = collections.defaultdict(dict)
        unm = collections.Counter()
        for agent in ('train', 'sasu_v8'):
            for val, body in runs(race, agent):
                phrase, lab = first_item(body)
                t = body['task_id']
                first[t][(agent, val[:8])] = (phrase, lab)
                unm[(agent, 'no question' if phrase is None else 'unmapped' if lab is None else 'mapped')] += 1
        res[race] = {t: {f'{a}|{v}': x for (a, v), x in d.items()} for t, d in first.items()}
        print('==', race, dict(unm))
        vals = collections.Counter(v for d in first.values() for (a, v) in d if a == 'train')
        print('   train validators', dict(vals))
        for excl in (set(), {('train', '5E2LP6En')}):
            st = collections.defaultdict(lambda: [0, 0])
            for t, d in first.items():
                if SHAPES[race][t] != 'several':
                    continue
                keys = [k for k in d if k not in excl and d[k][1] is not None]
                for a, b in itertools.combinations(sorted(keys), 2):
                    kind = 'cross' if a[0] != b[0] else 'within ' + a[0]
                    st[kind][0] += 1
                    st[kind][1] += d[a][1] == d[b][1]
            print('   excluding', excl or 'none')
            for k, (n, s) in sorted(st.items()):
                print(f'     {k:16s} pairs {n:4d} same first item {s}/{n} = {s / max(1, n):.1%}')
    json.dump(res, open('/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/li5/first_item.json', 'w'))


main()
