"""How often races 50-54 met the shape that makes fork_3 v5's receipt check refuse a write the store took: a cart tool
that writes several lines in one call, on a task whose lines carry different counts.

Per race, from every harvested body: the worlds whose recorded cart writes name two or more listings in one call (with
every whole number above zero), and the tasks in those worlds where some such write carries different counts on its
lines. A task counts once, whoever wrote it. "Larger first" marks a write whose first line's count is above a later
line's: v5 refuses that write when the store answers with the lines (receipt_breakdown.out), and its own wrap-up writes
its lines in the task's item order (whole_cart_probe.out).

usage: python3 -I -B whole_cart_incidence.py RACE=RAW_DIR[,RAW_DIR] ...
"""
import collections
import glob
import gzip
import json
import os
import re
import sys

PID = re.compile(r'p-[0-9a-f]{12}')
VIEW = re.compile(r'view|show|look|detail|open|compare|contrast|line_up|weigh|inspect|search|find|locate|hunt|summary|my_items|bag$|list(?!ing)', re.I)


def lines_of(args):
    """(id, count) per line of a write that lists line objects."""
    out = []
    for value in args.values():
        if isinstance(value, list):
            for one in value:
                if isinstance(one, dict):
                    ids = PID.findall(json.dumps(one))
                    counts = [v for v in one.values() if isinstance(v, int) and not isinstance(v, bool)]
                    if len(ids) == 1 and len(counts) == 1:
                        out.append((ids[0], counts[0]))
    return out


print('race: tasks; worlds; worlds with several-line cart writes; tasks there; tasks with different counts on one write; of them with the larger count first in some write')
for spec in sys.argv[1:]:
    race, dirs = spec.split('=', 1)
    tasks, worlds, multi_worlds = set(), set(), set()
    multi_tasks, diff_tasks, larger_first = set(), set(), set()
    runs_in = collections.Counter()
    for raw in dirs.split(','):
        for path in glob.glob(os.path.join(raw, 'feedback', '*', '*.json.gz')):
            body = json.load(gzip.open(path)).get('body') or {}
            task, world = str(body.get('task_id')), str(body.get('family'))
            tasks.add(task)
            worlds.add(world)
            for s in body.get('interaction') or []:
                for c in s.get('calls') or []:
                    args = c.get('args') if isinstance(c.get('args'), dict) else {}
                    if VIEW.search(str(c.get('tool_name') or '')):
                        continue
                    lines = lines_of(args)
                    if len(lines) >= 2 and all(q > 0 for _, q in lines):
                        multi_worlds.add(world)
                        multi_tasks.add(task)
                        counts = [q for _, q in lines]
                        if len(set(counts)) > 1:
                            diff_tasks.add(task)
                            if any(counts[0] > q for q in counts[1:]):
                                larger_first.add(task)
    print(f'   race {race}: {len(tasks)} tasks; {len(worlds)} worlds; {len(multi_worlds)} with several-line writes;'
          f' {len(multi_tasks)} tasks there; {len(diff_tasks)} with different counts; {len(larger_first)} with the larger count first')
