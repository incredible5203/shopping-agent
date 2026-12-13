"""Print train/sasu_v8 messages that are not of the interview question form, with position (before/after first cart write).
Usage: python3 -I -B peek_msgs.py PKL"""
import sys, pickle, re, collections
sys.dont_write_bytecode = True
QRE = re.compile(r'^\s*(?:what|which) (.+?) would you like for (?:the |your |a |an |each )?(.+?)\s*\?\s*$', re.I | re.S)
runs = pickle.load(open(sys.argv[1], 'rb'))
c = collections.Counter()
for r in runs:
    if r['agent'] not in ('train', 'sasu_v8'):
        continue
    fw = (r['writes'][0][0], r['writes'][0][1]) if r['writes'] else (10**6, 0)
    for i, m in enumerate(r['msgs']):
        q = QRE.match(m['text'])
        pos = 'pre' if (m['step'], m['ci']) < fw else 'post'
        c[(r['agent'], 'q' if q else 'nonq', pos)] += 1
        if not q:
            print(f"{r['agent']:8s} {r['world'][:6]} {r['task']} {r['validator']} m{i+1}/{len(r['msgs'])} {pos} {'P' if r['passed'] else '.'} | {m['text'][:160]!r} -> {m['reply'][:90]!r}")
print(sorted(c.items()))
