"""v13's existing text test on the same race-50 task: of the records whose top-level text 'near-holds' 2.5, how
many contain a literal 2.5 (2.5", 2.5-inch) and how many match only through a '25' substring (256GB, 25°C ...)?"""
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/analysis/e2-judge/replay')
import glob, gzip, json, re, collections
import engine51 as E
E.PATHS.update({'v13': '/work/_tensor/oro/private/oro/forks/fork_2/agent_v13.py'})
TID = 't-68a35115f7'
runs = [b for b in (json.load(gzip.open(f)).get('body') or {} for f in glob.glob('/work/_tensor/oro/harvest/race50-2026-12-11/raw/feedback/**/*.json.gz', recursive=True)) if b.get('task_id') == TID and b.get('interaction')]
V = E.Version('v13')
ep, _ = V.loom([c for b in runs for c in E.calls_of(b)], 60)
for b in runs:
    E.feed(ep, E.calls_of(b), len(E.calls_of(b)))
ep.items = [V.m.Item('item', 'item', 1, ['form factor: 2.5'])]
m = V.m
c = collections.Counter()
ex = []
for i, r in ep.full.items():
    text = ' '.join(str(v) for k, v in r.items() if isinstance(v, str))
    if not m._near_holds('2.5', text):
        continue
    lit = bool(re.search(r'2\.5(?!\d)', text))
    sec = E.section_of(ep, i)
    c[(sec, 'literal 2.5' if lit else 'only a 25 substring')] += 1
    if not lit and len(ex) < 5:
        ex.append((i, sec, re.findall(r'\S*25\S*', text)[:3]))
for k, n in sorted(c.items(), key=lambda kv: -kv[1]):
    print(n, k)
print('examples of substring-only hits:', ex)
