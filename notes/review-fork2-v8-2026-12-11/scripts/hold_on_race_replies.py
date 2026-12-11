"""Every race-phase shopper reply of races 47-48, read with each agent's `HOLD_REPLY`.

The race shoppers answered approval questions the way they answered property questions (the v7 review's
`approval_replies.py`: 0 refusals in 67 approval-like replies), so every recorded reply is a reply the approval step
can draw. A match is a reply the agent would read as a refusal: on the code path alone, and on the model path when
the gate model also returns a hold or a stated requirement.

Usage: python3 -I hold_on_race_replies.py RACE_MESSAGES_JSON AGENT_PATH [AGENT_PATH ...]
"""
import ast
import json
import re
import sys
from collections import Counter

rows = json.load(open(sys.argv[1]))
replies = [r['rep'] for r in rows]
print(f'replies {len(replies)}, distinct {len(set(replies))}')
for path in sys.argv[2:]:
    line = next(l for l in open(path).read().splitlines() if l.startswith('HOLD_REPLY = '))
    hold = re.compile(ast.literal_eval(line.split('=', 1)[1].strip()), re.I)
    hits = Counter(r for r in replies if hold.search(r))
    print(f'{path}: {sum(hits.values())} matches, {len(hits)} distinct')
    for reply, n in hits.most_common(20):
        print(f'   {n:4} | {reply[:150]}')
