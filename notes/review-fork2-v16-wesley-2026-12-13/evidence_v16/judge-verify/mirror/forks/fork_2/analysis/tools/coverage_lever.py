"""How many properties an episode names per item, and whether it named the held-back one and passed.

First draft (December 12, 2026), kept for the record. Its reply phrase lists undercount race 51's stated
requirements; shopper_replies.py and field_divergence.py supersede it.

Uses failure_mechanisms.py's loader and its field estimate of each task's held-back (item, property) pairs. For every
episode of every harvested agent on tasks with a known held-back pair:
- **breadth:** distinct properties the episode's messages named for the item that holds the pair;
- **named:** whether some message named the held-back property for that item;
- **passed:** the episode's outcome.

It reports P(named) and P(passed) by breadth, all agents pooled and per agent, and the per-message width each agent
used. A task-level comparison (episodes of one task only) controls for the task.

Usage: python3 -I coverage_lever.py RAW_DIR [RAW_DIR ...]
"""
import collections
import os
import runpy
import sys

FM = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'failure_mechanisms.py'), run_name='lib')


def item_match(a, b):
    return not a or not b or a == b or a in b or b in a


def main():
    for raw in sys.argv[1:]:
        episodes = FM['load'](raw)
        held = FM['held_back'](episodes)
        by_breadth = collections.defaultdict(lambda: [0, 0, 0])
        by_agent = collections.defaultdict(lambda: [0, 0, 0, 0, 0])
        within = []
        task_rows = collections.defaultdict(list)
        for e in episodes:
            pairs = held.get(e['task']) or set()
            if not pairs:
                continue
            named_props = collections.defaultdict(set)
            widths = []
            for message, _ in e['turns']:
                for item, props in FM['asked'](message):
                    named_props[item] |= set(props)
                    widths.append(len(props))
            for item, prop in pairs:
                breadth = len(set().union(*[ps for it, ps in named_props.items() if item_match(item, it)] or [set()]))
                named = any(prop in ps for it, ps in named_props.items() if item_match(item, it))
                b = min(breadth, 8)
                by_breadth[b][0] += 1
                by_breadth[b][1] += named
                by_breadth[b][2] += e['passed']
                task_rows[(e['task'], item, prop)].append((breadth, named, e['passed']))
            a = by_agent[e['agent']]
            a[0] += 1
            a[1] += e['passed']
            a[2] += sum(widths)
            a[3] += len(widths)
            a[4] += sum(len(ps) for ps in named_props.values())
        print(f'== {os.path.basename(os.path.dirname(raw.rstrip("/")))}')
        print('   breadth (properties named for the held-back item)  pairs  P(named)  P(passed)')
        for b in sorted(by_breadth):
            n, named, passed = by_breadth[b]
            print(f'   {b if b < 8 else "8+":>3}  {n:5d}  {named / n:6.0%}  {passed / n:6.0%}')
        diffs = []
        for key, rows in task_rows.items():
            wide = [r for r in rows if r[0] >= 4]
            narrow = [r for r in rows if r[0] <= 2]
            if wide and narrow:
                diffs.append((sum(r[1] for r in wide) / len(wide) - sum(r[1] for r in narrow) / len(narrow),
                              sum(r[2] for r in wide) / len(wide) - sum(r[2] for r in narrow) / len(narrow)))
        if diffs:
            print(f'   within a task and pair, breadth 4+ against 0-2 ({len(diffs)} pairs): P(named) {sum(d[0] for d in diffs) / len(diffs):+.0%}, '
                  f'P(passed) {sum(d[1] for d in diffs) / len(diffs):+.0%}')
        print('   per agent: episodes on tasks with a held-back pair, passed, mean properties per question, mean properties named per episode')
        for agent, (n, passed, width, questions, props) in sorted(by_agent.items(), key=lambda kv: -kv[1][1] / max(kv[1][0], 1)):
            print(f'     {agent[:22]:22s} {n:4d}  {passed / n:5.0%}  {width / max(questions, 1):4.2f}  {props / n:5.2f}')


if __name__ == '__main__':
    main()
