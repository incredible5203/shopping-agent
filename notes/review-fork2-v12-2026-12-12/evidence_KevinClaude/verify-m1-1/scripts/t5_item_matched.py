"""T5. Several-item questions naming two or more item-matched points (held-back property asked of the item the shopper
ties it to), own implementation: which one is answered (first listed, later), or which generic reply.
- point categories: "<prop> of the <category>" in requirement-class replies, (prop, category words) stated in >= 2 runs;
- a question: first '?' clause "what/which <p1, p2 or p3> would you like/should/do you ... [for the <item>]", or a
  leading "For the <item>," ; properties in listed order (split as race_process_probe.asked_properties does);
- item-matched point: property held back in the task and the item words share a content word with its category."""
import collections, re, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-m1-1/scripts')
import base as B
import t4_personas as T4  # noqa  (extra pool regexes; module runs its report on import, output discarded below)
CAT = re.compile(r"\b([a-z][a-z0-9 /&'-]{1,40}?) of the ([a-z][a-z0-9 /&'-]{1,60}?)(?=[.,;:!?]|$| (?:is|are|stays|should|must|"
                 r"to|as|when|in|at|that|which|because|so|like|or|and|has|have|wants|comes|gets|goes|set|down|i|kept|locked|"
                 r"pinned|sorted|matching|simply|falls|department|concerned|landing|coming|needs|will|please|for)\b)", re.I)
Q = re.compile(r"(?:what|which) (.+?) (?:would you like|should|do you)(?:.*? (?:for|on|with|in) (?:the |your |each |these |those )?(.+))?$", re.I)
LEAD = re.compile(r"^\W*(?:and |also |now |next |)(?:for|regarding|about|as for) (?:the |your |each |these |those )?([^,?]{2,60}),", re.I)
STOP = {'the', 'and', 'for', 'your', 'set', 'sets', 'pair', 'pairs', 'item', 'items', 'one', 'each', 'these', 'those', 'new',
        'some', 'you', 'like', 'would', 'what', 'which', 'with'}

def words(text):
    out = set()
    for w in re.findall(r'[a-z]+', str(text or '').lower()):
        if w in STOP or len(w) < 3:
            continue
        out.add(w[:-1] if w.endswith('s') and len(w) > 4 else w)
    return out

def parse(msg):
    first = str(msg).split('?')[0]
    m = Q.search(first)
    if not m:
        return [], set()
    props = [p.strip() for p in re.split(r',| or ', m.group(1).lower()) if p.strip()]
    item = m.group(2) or ''
    if not item:
        lead = LEAD.match(str(msg))
        item = lead.group(1) if lead else ''
    return props, words(item)

def main():
    for race in (49, 50, 51):
        runs, by, spread, vocab, held, shape, size = B.prepare(race)
        pairs = collections.defaultdict(collections.Counter)
        for r in runs:
            if shape[r['task']] != 'several':
                continue
            got = set()
            for (msg, rep), (kind, props) in zip(r['pairs'], r['cls']):
                if kind != 'requirement':
                    continue
                for hit in CAT.finditer(rep):
                    inside = B.S.named(hit.group(1), vocab[r['task']]) or props
                    for p in inside:
                        got.add((p, frozenset(words(hit.group(2)))))
            pairs[r['task']].update(got)
        cats = collections.defaultdict(lambda: collections.defaultdict(set))
        for t, c in pairs.items():
            for (p, cw), n in c.items():
                if n >= 2 and p in held[t]:
                    cats[t][p] |= cw
        out = collections.Counter()
        tasks = collections.Counter()
        prop_level = collections.Counter()
        for r in runs:
            t = r['task']
            if shape[t] != 'several':
                continue
            for (msg, rep), (kind, props), k2 in zip(r['pairs'], r['cls'], (T4.cls(k, rp) for (k, _), (_, rp) in zip(r['cls'], r['pairs']))):
                plist, iw = parse(msg)
                pts = [p for p in plist if p in held[t] and iw & cats[t].get(p, set())]
                if len(pts) < 2:
                    continue
                if kind == 'requirement':
                    k = ('first-listed answered' if pts[0] in props else
                         'later point answered' if set(pts[1:]) & props else 'other requirement')
                else:
                    k = k2
                out[k] += 1
                tasks[t] += 1
        print(f'== race {race}: several-item questions naming 2+ item-matched points: {B.dist(out)}')
        print(f'   from {len(tasks)} tasks: ' + ', '.join(f'{t} {n}' for t, n in tasks.most_common()))

if __name__ == '__main__':
    main()
