"""v10's reply patterns on every recorded shopper reply: what an approval question could draw.

Two populations:
- every race-phase shopper reply of races 47-48 (the race-phase message table, outside the repository);
- every recorded answer of the qualifying shopper (`notes/qualifying-replica/data/tasks.json.gz`, `shopper.qa`).

Race and qualifying shoppers answered approval questions the way they answered property questions (the v7 review's
`approval_replies.py`; the v10 plan's section 2), so every recorded reply is one the approval step can draw.

For each pattern of the agent (`DEFER_REPLY`, `CONFUSED_REPLY`, `HOLD_REPLY`), the matching replies are printed with
their counts:
- a `DEFER_REPLY` match at the order stage is re-asked once, then becomes a recorded refusal even when the gate model
  reads no hold;
- a `CONFUSED_REPLY` match is re-asked once in plain words.

Usage: python3 -I reply_patterns.py RACE_MESSAGES_JSON AGENT_PATH
"""
import gzip
import json
import re
import runpy
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
LIB = runpy.run_path(str(ROOT / 'forks/fork_2/checks/finish.py'), run_name='lib')
m, _ = LIB['load'](sys.argv[2])
race = [r['rep'] for r in json.load(open(sys.argv[1]))]
qual = []
for t in json.load(gzip.open(ROOT / 'notes/qualifying-replica/data/tasks.json.gz')).values():
    for row in (t.get('shopper') or {}).get('qa') or []:
        qual += [row['a']] * int(row.get('n', 1))
for name in ('DEFER_REPLY', 'CONFUSED_REPLY', 'HOLD_REPLY'):
    rx = re.compile(getattr(m, name), re.I)
    for label, pop in (('races 47-48', race), ('qualifying record', qual)):
        hits = Counter(r for r in pop if rx.search(r))
        print(f'{name} on {label}: {sum(hits.values())} of {len(pop)} replies, {len(hits)} distinct')
        for reply, n in hits.most_common(12):
            print(f'   {n:5} | {reply[:140]}')
