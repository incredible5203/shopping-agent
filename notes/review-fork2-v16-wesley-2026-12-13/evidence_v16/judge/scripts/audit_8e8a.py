"""Race 52 w-8e8aeb hold_item rows: is line_count the count and item_amount the unit price?
Checks sum(item_amount*line_count) == cart_running_total, and the post-repair cart_lines against the call's args.
Also race 51 w-4b2b46 itemsBag rows (charge_amount, pieces): unread by both readers?"""
import sys
sys.dont_write_bytecode = True
import collections, glob, gzip, importlib.util, json
S = '/tmp/claude-1001/s/316611170844/scratchpad/v16wf/judge'
spec = importlib.util.spec_from_file_location('m_new', f'{S}/mirror_new/notes/qualifying-replica/membership.py')
NEW = importlib.util.module_from_spec(spec); spec.loader.exec_module(NEW)
c = collections.Counter(); ex = []
argc = collections.Counter()
for f in glob.glob('/work/_tensor/oro/harvest/race52-2026-12-13/raw2/feedback/*/*.json.gz'):
    b = json.load(gzip.open(f))['body']
    if not (b.get('family') or '').startswith('w-8e8aeb'):
        continue
    for s in b['interaction']:
        for call in s['calls']:
            if call.get('tool_name') != 'hold_item':
                continue
            o = call.get('observation')
            inner = o
            if isinstance(o, dict) and len(o) == 2 and any(isinstance(v, list) and v and all(isinstance(x, str) for x in v) for v in o.values()):
                inner = next(v for v in o.values() if isinstance(v, dict))
            if not isinstance(inner, dict) or 'contents_lines' not in inner:
                c['no contents_lines: ' + (','.join(sorted(inner)) if isinstance(inner, dict) else type(inner).__name__)] += 1
                continue
            rows = inner['contents_lines']
            tot = sum(r['item_amount'] * r['line_count'] for r in rows)
            c['total == sum(item_amount*line_count)' if tot == inner.get('cart_running_total') else 'total differs'] += 1
            lines = NEW.cart_lines(o)
            c['cart_lines == line_count rows' if lines == [(r['item_product_id'], r['line_count']) for r in rows] else 'cart_lines differs'] += 1
            a = call.get('args') or {}
            pid = next((v for v in a.values() if isinstance(v, str) and v.startswith('p-')), None)
            n = next((v for v in a.values() if isinstance(v, int) and not isinstance(v, bool)), None)
            got = dict(lines or [])
            argc[('arg count present' if n is not None else 'no arg count', 'line matches arg' if n is not None and got.get(pid, 0) == n else 'line absent (n=0)' if n == 0 and pid not in got else 'other')] += 1
            if len(ex) < 2 and n is not None and got.get(pid, 0) != n:
                ex.append((json.dumps(a), json.dumps(o)[:400]))
print('race 52 w-8e8aeb hold_item:', dict(c))
print('   args vs read line:', dict(argc))
for e in ex: print('   example', e)
# race 51 w-4b2b46
c2 = collections.Counter(); ex2 = None
for f in glob.glob('/work/_tensor/oro/harvest/race51-2026-12-12/raw/feedback/*/*.json.gz'):
    b = json.load(gzip.open(f))['body']
    if not (b.get('family') or '').startswith('w-4b2b46'):
        continue
    for s in b['interaction']:
        for call in s['calls']:
            o = call.get('observation')
            if call.get('tool_name') in ('itemsBag', 'selectionAdd'):
                c2[(call['tool_name'], 'read' if NEW.cart_lines(o) is not None else 'unread')] += 1
                if call['tool_name'] == 'itemsBag' and ex2 is None and isinstance(o, dict) and len(json.dumps(o)) > 60:
                    ex2 = json.dumps(o)[:500]
            if call.get('tool_name') == 'selectionAdd' and 'sa' not in c2:
                c2['sa'] = 1; print('   race 51 selectionAdd example', json.dumps(call.get('args')), json.dumps(o)[:300])
print('race 51 w-4b2b46:', dict(c2))
print('   itemsBag example', ex2)
