"""Non-property messages (no 'What/Which X would you like' question) per agent, timed against the first cart write.
Usage: python3 -I -B npm_timing_any.py RAW_DIR"""
import sys, re, collections
sys.dont_write_bytecode = True
sys.path.insert(0, '/tmp/claude-1001/s/316611170844/scratchpad/r52wf/dialogue')
import load52
from extract import cart_lines, whole_rows, QRE
runs = load52.load(sys.argv[1])
c = collections.defaultdict(collections.Counter)
for r in runs:
    if r['agent'] not in ('train', 'sasu_v8', 'Curlew2'):
        continue
    first_cart = None
    msgs = []
    for i, s in enumerate(r['steps']):
        for cl in s['calls']:
            lines = cart_lines(cl['obs'])
            rows = whole_rows(cl['args'])
            if first_cart is None and ((lines is not None and any(q > 0 for _, q in lines)) or (rows and isinstance(cl['obs'], dict) and any(v is True for v in cl['obs'].values()))):
                first_cart = i
        if s['shopper']:
            msgs.append((i, ' '.join(str(v) for cl in s['calls'] for v in (cl['args'] or {}).values() if isinstance(v, str))))
    for k, (i, t) in enumerate(msgs):
        if QRE.search(t.split('?')[0].lower()):
            continue
        when = 'before first cart write' if first_cart is None or i < first_cart else 'after a cart write'
        c[r['agent']][when] += 1
        if r['agent'] == 'train' and when.startswith('before'):
            print(f"  train {r['world'][:6]} {r['task']} {r['validator'][:6]} {'P' if r['passed'] else '.'} msg {k + 1}/{len(msgs)}: {t[:100]}")
for a, cc in c.items():
    print(a, dict(cc))
