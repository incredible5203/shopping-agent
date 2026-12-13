import re, collections
def norm(t):
    t = (t or '').lower()
    t = re.sub(r'p-[0-9a-f]{12}', 'P', t)
    t = re.sub(r'[^a-z ]+', ' ', t)
    return ' '.join(t.split())
def spread(runs):
    s = collections.defaultdict(set)
    for r in runs:
        for m in r.get('msgs', []):
            s[norm(m['reply'])].add(r['task'])
    return {k: len(v) for k, v in s.items()}
