"""Qualifying exposure of the A3 groups (R20 replica data, read-only): request duty cues in the 30 tasks, and the
4,453 recorded qualifying episodes' contract shapes (situation notes, cart-add counts)."""
import gzip, json, re, collections
D = '/work/_tensor/oro/private/oro/notes/qualifying-replica/data'
tasks = json.load(gzip.open(D + '/tasks.json.gz'))
APPROVAL = re.compile(r"\b(approv|confirm|check with me|ask me (?:first|before)|before (?:you|I) (?:buy|order|place|check)|sign off|ok with me|run it by me|green light)", re.I)
c = collections.Counter()
for t, v in tasks.items():
    g = v['goal_text']
    c['tasks'] += 1
    c['approval_cue'] += bool(APPROVAL.search(g))
    c['hidden_needs_tasks'] += bool(v.get('hidden_needs'))
    c['budget_total_cue'] += bool(re.search(r'spend \d+ US cents|\d+ US cents to spend|got \d+ US cents', g))
    c['each_cue'] += bool(re.search(r'\beach\b|\bper (?:item|unit)\b|apiece', g, re.I))
    c['message_limit_3'] += v.get('message_limit') == 3
print(dict(c))
n = 0; notes = 0; qty = collections.Counter()
with gzip.open(D + '/episodes.jsonl.gz', 'rt') as f:
    for line in f:
        e = json.loads(line); n += 1
        s = json.dumps(e)
        notes += '"refusal"' in s
        for m in re.finditer(r'"count_needed": (\d+)', s):
            qty[m.group(1)] += 1
print({'episodes': n, 'episodes_with_refusal_notes': notes, 'count_needed': dict(qty)})
