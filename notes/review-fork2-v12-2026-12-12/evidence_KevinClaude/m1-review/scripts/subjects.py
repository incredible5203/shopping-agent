"""Per race: build each task's held-back (item, property) points and parse every message into ordered (property, item)
asks. Output cached as cache/asks{race}.pkl for the measurement scripts.

- held-back property: a property named by a requirement-class reply (shopper_replies.reply_class) in >= 2 runs;
- point (item, property): in several-item tasks, the category phrase of "<property> of the <category>" in requirement
  replies, kept when the (property, category) pair is stated in >= 2 runs (item_match_probe.py's rule);
- a message's asks: every "what/which <props> would you like/should/do you/... [for <item>]?" clause, in order; props
  split on commas, 'or', 'and'; item from 'for the X' or a leading 'For the X,'.
"""
import collections, pickle, re, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/m1-review/scripts')
import common as C
import pools as PL
sys.path.insert(0, C.TOOLS)
import item_match_probe as IM  # noqa  (CATEGORY regex, words())

QCL = re.compile(r"(?:what|which) (.+?) (?:would you like|would you prefer|do you want|do you prefer|do you need|should|are you after|are you looking for|do you have in mind|did you have in mind|works? for you|suits? you|is your preference|are your preferences)"
                 r"(?: (?:for|on|with|in) (?:the |your |each |these |those |this |that )?([^?]+?))?\s*\?", re.I)
QSH = re.compile(r"(?:what|which) (.+?) should (?:the |your |each |these |those )?([^?]+?) (?:have|be|come with|use|offer|feature)\s*\?", re.I)
LEAD = re.compile(r"^(?:and |also |now |next |)(?:for|regarding|about|on|as for) (?:the |your |each |these |those )?([^,?]{2,60}),", re.I)

def norm(p):
    return ' '.join(re.sub(r'[^a-z0-9 ]+', ' ', p.lower()).split())

def parse(message):
    """[(ordered props list, item words set, item text)] per question clause."""
    out = []
    text = str(message or '')
    for sent in re.split(r'(?<=\?)\s*', text):
        if '?' not in sent:
            continue
        m = QSH.search(sent) or QCL.search(sent)
        if not m:
            continue
        props = [norm(p) for p in re.split(r',\s*(?:or\s+|and\s+)?|\s+or\s+|\s+and\s+|/', m.group(1)) if norm(p)]
        props = [re.sub(r'^(?:the|a|an|your|any|kind of|type of) ', '', p) for p in props]
        item = m.group(2) or ''
        if not item:
            lead = LEAD.match(sent.strip())
            item = lead.group(1) if lead else ''
        out.append((props, IM.words(item), item.strip().lower()))
    return out

def build(race):
    runs = C.load(race)
    by = C.by_task(runs)
    shp = C.shapes(by)
    nitems = C.items_count(by)
    vocab = C.vocab_of(by)
    cm, spread = PL.classmap(race, runs)

    def rclass(reply, task):
        k = C.key(reply)
        if not str(reply or '').strip():
            return 'none', set()
        if k in cm:
            return cm[k], set()
        kind, props = C.S.reply_class(reply, spread, vocab[task])
        if kind in ('pacing', 'confused', 'no preference', 'generic other'):
            # a non-pool text the regex calls generic (spread < 5): keep the regex class, marked
            return {'no preference': 'nopref'}.get(kind, kind) + '?', set()
        return kind, props

    for r in runs:
        r['rc'] = []
        r['heard'] = set()
        r['cats'] = set()
        for msg, reply in r['pairs']:
            kind, props = rclass(reply, r['task'])
            r['rc'].append((kind, props))
            if kind == 'requirement':
                r['heard'] |= props
                for hit in IM.CATEGORY.finditer(reply):
                    inside = C.S.named(hit.group(1), vocab[r['task']])
                    for prop in inside or props:
                        r['cats'].add((prop, hit.group(2).strip().lower()))
    tasks = {}
    for t, g in by.items():
        held = {p for p, n in collections.Counter(p for r in g for p in r['heard']).items() if n >= 2}
        cats = collections.defaultdict(set)
        for pair, n in collections.Counter(c for r in g for c in r['cats']).items():
            if n >= 2 and pair[0] in held:
                cats[pair[0]] |= IM.words(pair[1])
        tasks[t] = {'shape': shp[t], 'items': nitems[t], 'held': held, 'cats': dict(cats),
                    'passrate': sum(r['passed'] for r in g) / len(g), 'limit': max(len(r['pairs']) for r in g)}
    for r in runs:
        r['asks'] = [parse(m) for m, _ in r['pairs']]
    return runs, tasks

if __name__ == '__main__':
    for race in (49, 50, 51):
        runs, tasks = build(race)
        pickle.dump((runs, tasks), open(f'{C.CACHE}/asks{race}.pkl', 'wb'))
        nq = sum(1 for r in runs for a in r['asks'] if a)
        nm = sum(len(r['asks']) for r in runs)
        cls = collections.Counter(k for r in runs for k, _ in r['rc'])
        print(race, 'messages', nm, 'parsed as questions', nq, f'({nq / nm:.0%})', 'reply classes', dict(cls.most_common()))
