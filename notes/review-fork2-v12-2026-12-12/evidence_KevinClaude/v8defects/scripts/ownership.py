"""Several-item ownership ambiguity in placed orders (tracked final carts): 2+ lines whose listing category is the same
(two requested items in one category, or a doubled item), and lines whose category was never shown in the run."""
import collections, json, re, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/v8defects/scripts')
from common import *  # noqa
from situations import track  # noqa
CAT = re.compile(r'id: (p-[0-9a-f]{12}) \|(.*?)(?=", "id: |"\]|"\}|$)')
out = collections.defaultdict(collections.Counter)
for e in load():
    if e['term'] != 'placed_order':
        continue
    n, l, final, b = track(e)
    if not final or len(final['cart']) < 2:
        continue
    cats = {}
    for s in e['steps']:
        if ROLE.get(s['tool']) in ('view', 'search'):
            t = json.dumps(s['obs']) if not isinstance(s['obs'], str) else s['obs']
            for m in CAT.finditer(t):
                cm = re.search(r'\| (?:category|area|item_section|catalog_area|department|aisle|shelf): ([^|"]*)', m.group(2))
                if cm and cm.group(1).strip() not in ('None', ''):
                    cats.setdefault(m.group(1), cm.group(1).strip())
            if isinstance(s['obs'], dict):
                pid = next((v for v in s['obs'].values() if isinstance(v, str) and ID.fullmatch(v)), None)
                for k, v in s['obs'].items():
                    if pid and re.fullmatch(r'(category|area|item_section|catalog_area|department)', k) and v:
                        cats.setdefault(pid, str(v))
    o = out[(e['race'], who(e))]
    o['multi_line_orders'] += 1
    lc = [cats.get(i) for i in final['cart']]
    if any(c is None for c in lc):
        o['line_with_no_category_seen'] += 1
    k = [c for c in lc if c]
    if len(k) != len(set(k)):
        o['two_lines_one_category'] += 1
        o['two_lines_one_category_passed'] += e['passed']
for key in sorted(out):
    print(key, dict(out[key]))
