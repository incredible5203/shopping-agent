"""The 37 w-8e8aeb hold_item observations where cart_lines != the line_count rows; and hold_item's args shape."""
import sys
sys.dont_write_bytecode = True
import collections, glob, gzip, importlib.util, json
S = '/tmp/claude-1001/s/316611170844/scratchpad/v16wf/judge'
spec = importlib.util.spec_from_file_location('m_new', f'{S}/mirror_new/notes/qualifying-replica/membership.py')
NEW = importlib.util.module_from_spec(spec); spec.loader.exec_module(NEW)
c = collections.Counter(); shapes = collections.Counter(); n = 0
for f in glob.glob('/work/_tensor/oro/harvest/race52-2026-12-13/raw2/feedback/*/*.json.gz'):
    b = json.load(gzip.open(f))['body']
    if not (b.get('family') or '').startswith('w-8e8aeb'):
        continue
    for s in b['interaction']:
        for call in s['calls']:
            if call.get('tool_name') != 'hold_item':
                continue
            a = call.get('args') or {}
            shapes[json.dumps({k: type(v).__name__ if not isinstance(v, list) else ['list', sorted(v[0]) if v and isinstance(v[0], dict) else None] for k, v in a.items()})] += 1
            o = call.get('observation')
            inner = o
            if isinstance(o, dict) and len(o) == 2 and any(isinstance(v, list) and v and all(isinstance(x, str) for x in v) for v in o.values()):
                inner = next(v for v in o.values() if isinstance(v, dict))
            if isinstance(inner, dict) and 'contents_lines' in inner:
                rows = inner['contents_lines']
                if NEW.cart_lines(o) != [(r['item_product_id'], r['line_count']) for r in rows]:
                    c[('empty contents_lines' if not rows else 'non-empty', 'cart_lines None' if NEW.cart_lines(o) is None else 'read')] += 1
                    if rows and n < 2:
                        n += 1; print('example', json.dumps(o)[:500])
print('differing:', dict(c))
print('hold_item args shapes:', dict(shapes))
