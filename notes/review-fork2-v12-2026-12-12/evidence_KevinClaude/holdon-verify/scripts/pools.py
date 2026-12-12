"""Are confused templates drawn from per-task sub-pools? Group each race's 30 confused templates by the set of tasks
they occur in; report the sub-pool holding the HOLD_REPLY-matching template, its size, and that template's share
within the sub-pool's tasks."""
import collections, pickle, re, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/holdon-verify/scripts')
from roles import ROLE, HOLD_REPLY
from templates import CONFUSED
eps = pickle.load(open(sys.argv[1], 'rb'))
H = re.compile(HOLD_REPLY, re.I)
for race in ('49', '50', '51'):
    tasks_of = collections.defaultdict(set); n_in_task = collections.Counter()
    for e in eps:
        if e['race'] != race: continue
        for s in e['steps']:
            if ROLE.get((race, s['tool'])) == 'message' and s['reply'] in CONFUSED[race]:
                tasks_of[s['reply']].add(e['task']); n_in_task[(e['task'], s['reply'])] += 1
    # tasks with any confused reply, and which templates each task uses
    task_tmpls = collections.defaultdict(set)
    for t, ts in tasks_of.items():
        for k in ts: task_tmpls[k].add(t)
    groups = collections.Counter(frozenset(v) for v in task_tmpls.values())
    print('RACE', race, 'tasks with confused replies', len(task_tmpls), 'distinct template sets per task', len(groups),
          'set sizes', sorted(len(g) for g in groups))
    hold = [t for t in CONFUSED[race] if H.search(t)][0]
    ht = tasks_of[hold]
    print('  Hold-on template tasks', len(ht))
    for g, n in groups.items():
        if hold in g:
            tot = sum(n_in_task[(k, t)] for k in ht for t in g)
            print('  sub-pool with Hold-on: size', len(g), 'tasks', n, 'confused replies in those tasks', tot,
                  'Hold-on', sum(n_in_task[(k, hold)] for k in ht), 'share', round(sum(n_in_task[(k, hold)] for k in ht) / tot, 3))
