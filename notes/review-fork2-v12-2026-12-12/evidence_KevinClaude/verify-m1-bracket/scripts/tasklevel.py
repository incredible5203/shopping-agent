"""Task- and agent-level view of 2+ held-back-named questions (broad and strict held sets): how many tasks/agents,
how many tasks with any pacing reply, and the task-mean pacing share. Also the same for 1-held-first stacks."""
import sys, collections, json, os
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-m1-bracket/scripts')
import core, strict
names = {}
for d in ('race49-2026-12-10', 'race50-2026-12-11', 'race51-2026-12-12'):
    for a in json.load(open(f'/work/_tensor/oro/harvest/{d}/raw/race-selection.json'))['agents']:
        names[a['agent_version_id']] = a['agent_name']
for race in (49, 50, 51):
    runs, shape, held_b, _ = core.load(race)
    _, _, held_s = strict.strict_load(race)
    for label, held in (('broad', held_b), ('strict', held_s)):
        per_task = collections.defaultdict(collections.Counter); per_agent = collections.defaultdict(collections.Counter)
        for r in runs:
            for x in r['msgs']:
                named = [p for p in x['asked'] if p in held[r['task']]]
                if len(named) < 2:
                    continue
                k = 'pacing' if x['cls'] == 'pacing' else 'other'
                per_task[(r['task'], 'several' if shape[r['task']] > 1 else 'one-item')][k] += 1
                per_agent[names.get(r['agent'], r['agent'][:8])][k] += 1
        for sh in ('one-item', 'several'):
            ts = [c for (t, s), c in per_task.items() if s == sh]
            if not ts:
                continue
            anyp = sum(1 for c in ts if c['pacing'])
            mean = sum(c['pacing'] / (c['pacing'] + c['other']) for c in ts) / len(ts)
            print(f'race {race} {label:6s} {sh:8s} tasks with 2+ named: {len(ts):3d}  tasks with any pacing reply: {anyp:3d}  task-mean pacing share: {mean:.0%}  messages: {sum(sum(c.values()) for c in ts)}')
        top = sorted(per_agent.items(), key=lambda kv: -sum(kv[1].values()))
        print(f'   race {race} {label}: agents contributing {len(per_agent)}; ' + ', '.join(f"{a} {c['pacing']}/{sum(c.values())}" for a, c in top[:12]))
