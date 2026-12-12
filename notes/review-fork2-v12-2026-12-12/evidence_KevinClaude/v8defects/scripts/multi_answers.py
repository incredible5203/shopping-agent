"""Do race shoppers answer two or more subjects in one reply? Replies to single vs stacked questions (races 49-51),
classed with the dialect-free reader (shopper_replies.py); 'multi' = a requirement-class reply naming 2+ of the asked properties,
or carrying 2+ '<property> of the <item>' clauses. Also: several-item tasks only (2+ items asked in the run)."""
import collections, re, runpy, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/v8defects/scripts')
from common import *  # noqa
from exposure import text_args  # noqa
SR = runpy.run_path('/work/_tensor/oro/private/oro/forks/fork_2/analysis/tools/shopper_replies.py', run_name='lib')
FM = SR['FM']
eps = load()
res = collections.defaultdict(collections.Counter)
ex = []
for r in '49 50 51'.split():
    R = [e for e in eps if e['race'] == r]
    spread = SR['reply_spread']([{'task': e['task'], 'pairs': [(s['msg'], s['reply']) for s in e['steps'] if s['reply']]} for e in R])
    for e in R:
        items = set()
        qs = []
        for s in e['steps']:
            if ROLE.get(s['tool']) == 'message' and s['reply']:
                q = text_args(s) or str(s['msg'] or '')
                asked = FM['asked'](q)
                props = [p for _, ps in asked for p in ps]
                for it, _ in asked:
                    if it:
                        items.add(it)
                qs.append((q, str(s['reply']), props))
        several = len(items) >= 2
        g = who(e)
        for q, a, props in qs:
            if not props:
                continue
            width = 'single' if len(props) == 1 else 'stacked'
            cls, named = SR['reply_class'](a, spread, props)
            ofs = len(re.findall(r"\b[a-z][a-z0-9 /&'-]{1,40}? of the [a-z]", a, re.I))
            hit = [p for p in props if re.search(r'\b' + re.escape(p) + r'\b', a.lower())]
            multi = cls == 'requirement' and (len(hit) >= 2 or ofs >= 2)
            k = (r, 'several' if several else 'one', width)
            res[k]['replies'] += 1
            res[k][cls] += 1
            res[k]['multi'] += multi
            if multi and len(ex) < 12:
                ex.append((r, g, q[:110], a[:160]))
for k in sorted(res):
    c = res[k]
    print(k, 'replies', c['replies'], '| requirement', c['requirement'], '| multi-subject requirement', c['multi'],
          '| pacing', c['pacing'], 'confused', c['confused'], 'no pref', c['no preference'])
print()
for x in ex:
    print(x)
