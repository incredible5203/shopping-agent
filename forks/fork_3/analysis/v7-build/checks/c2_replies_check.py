"""C2's code-level condition on real shopper replies (Wesley's M4, the opposite error): fork_2's corpus of replies to
approval-like messages in races 49-53 (forks/fork_2/analysis/v21-instruments/out/r2_replies.txt: race, count, kind,
label, reply), labelled `yes` or `unresolved` there. C2 lets the gate model's "done" stand only when the cited reply
does not match NOT_YET (a deferral or a refusal). Bar: every `yes` reply can pass; the `unresolved` replies that pass are
reported (the gate model's own reading decides those).

usage (from private/oro): python3 -I -B forks/fork_3/analysis/v6-build/checks/c2_replies_check.py AGENT
"""
import collections
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from load_agent import load  # noqa: E402

m = load(sys.argv[1])
tally, blocked = collections.Counter(), []
for line in open('forks/fork_2/analysis/v21-instruments/out/r2_replies.txt'):
    parts = line.rstrip('\n').split('\t')
    if len(parts) < 5:
        continue
    race, count, kind, label, reply = parts[:5]
    text = reply.strip(' \'"')
    passes = not re.search(m.NOT_YET, text, re.I) and not re.search(m.FAIL_KEY, text, re.I) and (not hasattr(m, 'YES_WORDS') or bool(re.search(m.YES_WORDS, text, re.I)))
    tally[(label, passes)] += int(count)
    if label == 'yes' and not passes:
        blocked.append((count, reply))
print('replies by label and whether C2 lets them prove an approval (weighted by count):', dict(tally))
print('yes replies C2 would not accept:', len(blocked))
for c, r in blocked[:20]:
    print('  ', c, r)
