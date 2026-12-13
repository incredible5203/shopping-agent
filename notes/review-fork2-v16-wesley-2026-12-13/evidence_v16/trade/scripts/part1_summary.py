"""Part 1 summary over out/swap_events.json: per task, pick_swap events by class (rescue, probable rescue, neutral
kept, reverted, harm), by agent version, whether the replica labels call the task cheapest-pick, and the brief's
pick at the swap (from the episode's brief event: precondition read right or not).
Usage: python3 -I -B part1_summary.py"""
import sys; sys.dont_write_bytecode = True
import collections, glob, json, os
OUT = '/tmp/claude-1001/s/316611170844/scratchpad/v16wf/trade/out/'
EV = '/work/_tensor/oro/private/oro/forks/fork_2/eval/'
ev = json.load(open(OUT + 'swap_events.json'))
def cls(r):
    if r['run'].startswith('run69') and r['part'] == 't-32cbbe307e':
        return 'harm'
    if r['final'] == 'kept swap':
        if r['lab_old'].startswith('correct') and r['lab_new'].startswith('correct'):
            return 'neutral kept'
        if r['lab_new'].startswith('correct') and r['lab_old'].startswith('unjudged'):
            return 'probable rescue'
        return 'rescue' if r['lab_new'].startswith('correct') else 'kept other'
    return 'reverted'
by = collections.defaultdict(collections.Counter); vers = collections.defaultdict(set)
for r in ev:
    c = cls(r); by[r['part']][c] += 1; by[r['part']]['n'] += 1; vers[r['part']].add(r['ver'].replace('forks/fork_2/agent.py:', 'dev:'))
    by['ALL'][c] += 1; by['ALL']['n'] += 1
    by['ALL']['precondition false (task not cheapest by labels)'] += not r['task_cheapest']
for t, c in sorted(by.items(), key=lambda x: -x[1]['n']):
    print(f"{t:14s} n={c['n']:2d} " + ' '.join(f'{k}={v}' for k, v in sorted(c.items()) if k != 'n') + ('' if t == 'ALL' else f" | cheapest-by-labels={next(r['task_cheapest'] for r in ev if r['part'] == t)} | versions {sorted(vers[t])}"))
