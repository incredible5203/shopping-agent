"""Race shoppers' replies to approval-like messages, read against v7's two hold signals.

Input: the race-phase message table (one row per message: task, msg, rep), built from the race 47-48 harvest, and an
agent source to take `HOLD_REPLY` from.

A message is approval-like when it asks to place, confirm or approve the order, or announces the end (the same words
for every miner's message). Each reply is printed with:
- `hold`: `HOLD_REPLY` matches it (v7's code path then records a refusal for the basket);
- `firm`: it states a firm requirement (v7's model path counts a stated requirement as a refusal, `told`);
- `confused`: it asks for the message again;
- `refuse`: it declines or holds the order (word cues; every line is printed, so the cues can be checked by eye).

Usage: python3 -I approval_replies.py RACE_MESSAGES_JSON AGENT_PATH
"""
import ast
import json
import re
import sys
from collections import Counter

rows = json.load(open(sys.argv[1]))
source = open(sys.argv[2]).read()
line = next(l for l in source.splitlines() if l.startswith('HOLD_REPLY = '))
HOLD = re.compile(ast.literal_eval(line.split("=", 1)[1].strip()), re.I)
APPROVAL = re.compile(r'\b(place (the|your|this) order|go ahead|proceed|check ?out|confirm|approv|ok(ay)? to (order|buy)|shall i (order|buy)|ready to (order|buy)|purchase)\b', re.I)
FIRM = re.compile(r'\b(requirement|must|has to|have to|need|fixed|only .* will do|nothing else)\b', re.I)
CONFUSED = re.compile(r'\b(again|restate|repeat|once more|lost on|not clear|could not decode|did not land|cannot follow|too dense|too technical|break it down)\b', re.I)
REFUSE = re.compile(r"\b(don'?t|do not) (order|buy|proceed|place|go ahead)|\bnot yet\b|\bhold on\b|\bwait\b|\bstop\b|\bcancel\b|^\s*no[,.!]", re.I)

seen = [r for r in rows if APPROVAL.search(r['msg'])]
count = Counter()
for r in seen:
    rep = r['rep']
    marks = [name for name, rx in (('hold', HOLD), ('firm', FIRM), ('confused', CONFUSED), ('refuse', REFUSE)) if rx.search(rep)]
    count.update(marks or ['none'])
    print(f"{','.join(marks) or '-':16} | {r['task']} | {r['msg'][:90]!r} -> {rep[:150]!r}")
print(f'approval-like messages {len(seen)} in {len({r["ep"] for r in seen})} episodes; marks {dict(count)}')
