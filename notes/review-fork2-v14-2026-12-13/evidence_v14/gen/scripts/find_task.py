"""Print, for one task, the family, pass rate, shopper replies mentioning a word, and the raw records of ordered lines.
Usage: python3 -I find_task.py RAW_DIR TASK WORD"""
import collections, gzip, json, os, re, sys
raw, task, word = sys.argv[1], sys.argv[2], sys.argv[3].lower()
PID = re.compile(r'p-[0-9a-f]{12}')
bodies = []
for root, _, fs in os.walk(os.path.join(raw, 'feedback')):
    for f in fs:
        if f.endswith('.json.gz'):
            try:
                b = json.load(gzip.open(os.path.join(root, f)))['body']
            except Exception:
                continue
            if b and b.get('task_id') == task:
                bodies.append(b)
print('episodes', len(bodies), 'families', collections.Counter(b['family'] for b in bodies))
print('passed', sum(b['passed'] for b in bodies), 'terminations', collections.Counter(b['termination_code'] for b in bodies))
replies = collections.Counter()
for b in bodies:
    for s in b['interaction']:
        r = s.get('shopper_message')
        if r and word in r.lower():
            replies[r] += 1
for r, n in replies.most_common(6):
    print('REPLY', n, r[:300])
# raw records mentioning the word, from read tools, deduplicated per id
seen = {}
for b in bodies:
    for s in b['interaction']:
        for c in s.get('calls') or []:
            o = json.dumps(c.get('observation'))
            if word in o.lower():
                for m in set(PID.findall(o)):
                    seen.setdefault((c['tool_name'], m), 0)
                    seen[(c['tool_name'], m)] += 1
print('tool/id pairs whose observation mentions the word:', len(seen))
shown = 0
for b in bodies:
    for s in b['interaction']:
        for c in s.get('calls') or []:
            o = c.get('observation')
            t = json.dumps(o)
            if word in t.lower() and shown < 3 and len(PID.findall(t)) <= 2:
                print('---', c['tool_name'], json.dumps(c.get('args')), '\n', t[:1800])
                shown += 1
