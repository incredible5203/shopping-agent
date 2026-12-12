import sys, os, pickle, collections, re
sys.dont_write_bytecode = True
race = int(sys.argv[1])
eps = pickle.load(open(f'/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/E2-2-verify/my_eps{race}.pkl', 'rb'))
if race == 51:
    N = pickle.load(open('/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/e2-veto/needs51.pkl', 'rb'))
else:
    N = pickle.load(open(f'/tmp/claude-0/s/135468745016/scratchpad/fork2-rca/r2-replay/needs{race}.pkl', 'rb'))
by = collections.defaultdict(collections.Counter)
for e in eps:
    for s in e['body']['interaction']:
        r = s.get('shopper_message')
        if r: by[e['task']][r.strip()] += 1
def words(x): return set(re.findall(r'[a-z0-9]+', x.lower()))
miss = collections.Counter(); ex = []
for t, c in by.items():
    rs = N.get(t, {})
    rs1 = rs.get('RS1') or {}
    if isinstance(rs1, str): rs1 = eval(rs1)
    vals = [n.split(':', 1)[1].strip() for v in rs1.values() for n in v]
    props = [n.split(':', 1)[0].strip() for v in rs1.values() for n in v]
    dropped = rs.get('dropped') or []
    refs = rs.get('refs') or []
    for r, n in c.items():
        w = words(r)
        if any(words(v) and words(v) <= w for v in vals):
            continue
        # requirement-looking reply: mentions a property-like phrase followed by a value
        if re.search(r'\b(firm|locked|set on|nothing short|pinned|matching|only accept|drawing the line|holding out|stays firmly|landing on|come out to|comes to|equal to|full stop|not a hair|put .* down as|cannot go past|will not shift|picture|heart set|falls short|comes in as|rule is simple|strict about|line at)\b', r, re.I):
            miss[t] += n
            ex.append((t, n, r[:200], str(dropped)[:120], str(refs)[:120]))
print('race', race, 'tasks', len(by), 'requirement-looking replies not covered by RS1 values:', sum(miss.values()), 'in tasks', len(miss))
for x in ex[:60]:
    print('  ', x)
