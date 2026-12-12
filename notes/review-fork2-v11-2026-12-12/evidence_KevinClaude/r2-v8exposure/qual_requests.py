"""Procedure-like sentences in the public qualifying request texts (suites 140-160)."""
import json, glob, re, collections
reqs = {}
for f in sorted(glob.glob('/work/_tensor/oro/private/oro/winners/raw/suite-1[4-6]*-problems.json')):
    d = json.load(open(f))
    for p in d['problems']:
        m = p.get('metadata') or {}
        if m.get('goal_text'): reqs[(f.split('/')[-1][6:9], m['task_id'])] = m['goal_text']
SENT = re.compile(r'(?<=[.!?])\s+')
PROC = re.compile(r"\b(ask me|tell me|show me|let me know|check with me|run (?:it|them) (?:past|by) me|confirm|approv|sign off|my ok|my okay|go-ahead|go ahead|before (?:you|placing|ordering|buying|checking|choosing|picking|deciding)|total|message me|send me|give me|walk me|list (?:them|the)|what the shelf|options|run me through|ping me|say so)\b", re.I)
if __name__ == '__main__':
    print('requests', len(reqs), 'distinct texts', len(set(reqs.values())))
    c = collections.Counter(); per = collections.Counter()
    for k, t in reqs.items():
        hits = [s for s in SENT.split(t) if PROC.search(s)]
        for s in hits: c[s.strip()] += 1
    for s, n in c.most_common():
        if 'Nothing found? Just say so' in s: continue
        print(n, '|', s[:220])
