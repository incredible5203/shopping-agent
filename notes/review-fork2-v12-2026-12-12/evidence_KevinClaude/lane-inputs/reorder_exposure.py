# Exposure of reorder_lane, where v12's lane_rank (agent_v12.py:7924, 8019-8022) differs from the source's
# (control/agent_v8.py:7494-7507). Under the source schedule it is reached only after a stacked question whose reply
# both paces and states a need, or on a list longer than three (wide mode, set when one reply answers two or more
# listed labels: agent_v12.py:7872-7874, 8001-8004). Counts such replies to sasu_v8's stacked questions, races 50-51.
import sys, collections, re
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/lane-inputs/tools')
import core
PACE = re.compile(r"one at a|single|first (?:matter|thing|question|bit)|apiece|in turn|one question|singly|on its own", re.I)
for name in ('r50', 'r51'):
    runs = core.load(name); task, _ = core.prepare(runs)
    c = collections.Counter()
    for r in runs:
        if r['agent'] != 'sasu_v8':
            continue
        for (m, reply), (kind, props) in zip(r['pairs'], r['classes']):
            qs = core.questions(m)
            if not qs or len(qs[0][0]) < 2:
                continue
            c['stacked questions'] += 1
            if kind == 'requirement' and len([p for p in qs[0][0] if p in props]) >= 2:
                c['reply states 2+ listed properties (wide_ok)'] += 1
            if kind == 'requirement' and PACE.search(reply):
                c['requirement reply with pacing words'] += 1
    print(name, dict(c))
