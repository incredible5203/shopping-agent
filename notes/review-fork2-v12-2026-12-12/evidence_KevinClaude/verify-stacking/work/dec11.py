"""Recompute the December 11 cover_depth and several_items numbers with my own loader and statistics."""
import pickle, collections, statistics, re, sys
sys.path.insert(0, '.')
from stats import mean, t_ci, boot
from pace import key
from pacelabels import pacing_set
# several_items_probe.py's SEGMENT parse and PACING (copied: these define the December 11 classification under test)
PACING = re.compile(
    r"first (bit|matter|question|thing|one)\b|the first,|the first on its own|only (answer|manage) the first|give me the first|"
    r"ask (me )?(only )?the first|ask me only the first|\bone (question|query|subject|matter|thing|enquiry)\b( at a| each| and| then| until|,|\.|$)|"
    r"just the one|singly|split (that|it) up|in turns?\b|one at a (time|go)|hold the rest|don't stack|stack your questions|"
    r"after i've answered|lone query|landing together|then wait|wait for my (answer|reply)|before the next|"
    r"too many (questions|balls)|in a breath|let me reply", re.I)
SEGMENT = re.compile(r"(?:what|which) (.+?)(?: would you like| do you want| should (?:it|they) (?:be|have))? for (?:the |your |a |an )?(.+?)(?=, and (?:what|which)|; and |\? |\?$|$)", re.I)
def parse(message):
    out = []
    for props, item in SEGMENT.findall(message.strip()):
        names = [p.strip() for p in re.split(r',|\bor\b|\band\b', props) if p.strip()]
        out.append((re.sub(r'\W+', ' ', item.lower()).strip(), names))
    return out
for race in (49, 50, 51):
    runs = pickle.load(open(f'mine{race}.pkl', 'rb'))
    P = pacing_set(race, runs)
    rows = []; per = collections.defaultdict(list)
    for r in runs:
        msgs = [(parse(m), rep) for m, rep in r['steps']]
        msgs = [(a, rep) for a, rep in msgs if a]
        its = {i for a, _ in msgs for i, _ in a}
        per[r['task']].append(len(its)); rows.append((r, msgs, its))
    several = {t for t, v in per.items() if statistics.median(v) >= 2}
    ntask = {t: max(1, sorted(per[t])[int(len(per[t]) * 0.9) - 1]) for t in per}
    cells = collections.defaultdict(lambda: collections.defaultdict(list))
    styles = collections.defaultdict(lambda: collections.defaultdict(list))
    styles_hand = collections.defaultdict(lambda: collections.defaultdict(list))
    for r, msgs, its in rows:
        t = r['task']
        if t not in several or not msgs: continue
        cover = 'all' if len(its) >= ntask[t] else 'some'
        depth = 'stacked' if sum(len(p) for a, _ in msgs for _, p in a) > len(msgs) else 'single'
        cells[t][(cover, depth)].append(float(r['passed']))
        first = sum(len(p) for _, p in msgs[0][0])
        allsingle = all(sum(len(p) for _, p in a) == 1 for a, _ in msgs)
        for store, paced in ((styles, any(PACING.search(rep) for _, rep in msgs)), (styles_hand, any(key(rep) in P for m, rep in r['steps']))):
            style = 'single' if allsingle else ('stacked, then pacing' if first >= 2 and paced else 'stacked, no pacing' if first >= 2 else 'single first, later stacked')
            store[t][style].append(float(r['passed']))
    def report(name, diffs):
        m, lo, hi, p = t_ci(diffs); bl, bh = boot(lambda s: mean(s), diffs)
        print(f'   {name:52s} tasks {len(diffs):3d}  {m*100:+5.1f}  t95 [{lo*100:+5.1f},{hi*100:+5.1f}] p={p:.3f}  boot95 [{bl*100:+5.1f},{bh*100:+5.1f}]')
    print(f'== race {race}: several-item tasks (median distinct items >= 2): {len(several)}')
    base = ('all', 'single')
    for k in (('all', 'stacked'), ('some', 'stacked'), ('some', 'single')):
        d = [mean(g[k]) - mean(g[base]) for g in cells.values() if g.get(k) and g.get(base)]
        report(f'cover_depth {k} minus all/single', d)
    for nm, store in (('PACING regex', styles), ('hand pacing set', styles_hand)):
        for s in ('stacked, no pacing', 'stacked, then pacing'):
            d = [mean(g[s]) - mean(g['single']) for g in store.values() if g.get(s) and g.get('single')]
            if d: report(f'several_items [{nm}] {s} minus single', d)
