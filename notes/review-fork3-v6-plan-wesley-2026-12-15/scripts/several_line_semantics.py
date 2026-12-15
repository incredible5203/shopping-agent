"""Do the race worlds' several-line cart tools replace the cart, merge into it, or add to it? This tests the assumption
fork_3's `note_cart` makes (a write that lists line objects replaces the whole cart, `whole`), which the v6 plan's C1
makes the model of every write.

For each world tool of races 50-54 that wrote two or more line objects in one call (one listing id and one whole number
each), the cart view just before the write and the next cart view after it are compared, with no other write in
between. A cart view is a call whose arguments name no listing, whose tool name speaks of a cart, bag, basket,
selection, trolley or summary and not of seeking, querying, searching, finding, browsing, weighing or comparing,
and whose answer lists line objects with listing ids. Search and comparison answers also list listings (and some
search tools are named like `SeekItems`), which is why the tool name is required.
Counts are compared by membership: a line "holds n" when n is one of its whole numbers.
- **replace**: the view after holds exactly the written listings, each at its written count;
- **merge**: the view after holds the written listings at their written counts, and also every listing of the view
  before that the write did not name;
- **add**: some written listing that the view before held is held after at the sum of before and written;
- **other**: none of these.
Writes with no view before (an empty cart is not shown) count only when replace and merge cannot differ: they are
listed apart as "no view before". A write of no lines (an emptied cart) ends the view before.

usage: python3 -I -B several_line_semantics.py RACE=RAW_DIR[,RAW_DIR] ...
"""
import collections
import glob
import gzip
import json
import os
import re
import sys

PID = re.compile(r'p-[0-9a-f]{12}')
CARTISH = re.compile(r'cart|bag|basket|selection|trolley|summary|my_', re.I)
SEARCHISH = re.compile(r'seek|query|search|find|locate|browse|weigh|compare|listings', re.I)


def write_lines(args):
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


def view_lines(node, out=None):
    """listing id -> the whole numbers of its line object, for line objects inside lists."""
    out = {} if out is None else out
    if isinstance(node, list):
        for one in node:
            if isinstance(one, dict):
                ids = [v for v in one.values() if isinstance(v, str) and PID.fullmatch(v)]
                if len(ids) == 1:
                    out[ids[0]] = [v for v in one.values() if isinstance(v, int) and not isinstance(v, bool)]
            view_lines(one, out)
    elif isinstance(node, dict):
        for v in node.values():
            view_lines(v, out)
    return out


def judge(before, written, after):
    holds = lambda view, i, n: i in view and n in view[i]
    if set(after) == set(written) and all(holds(after, i, n) for i, n in written.items()):
        exact = True
    else:
        exact = False
    if before is None:
        return 'replace or merge (no view before)' if exact else 'other (no view before)'
    kept = set(before) - set(written)
    if any(i in before and any(holds(after, i, b + n) for b in before[i]) and not holds(after, i, n) for i, n in written.items()):
        return 'add'
    if exact and not kept:
        return 'replace or merge (nothing else held before)'
    if exact:
        return 'replace'
    if all(holds(after, i, n) for i, n in written.items()) and kept <= set(after) and set(after) <= set(written) | kept:
        return 'merge'
    return 'other'


print('race, world, tool: writes with a view after; verdicts')
for spec in sys.argv[1:]:
    race, dirs = spec.split('=', 1)
    table = collections.defaultdict(collections.Counter)
    for raw in dirs.split(','):
        for path in glob.glob(os.path.join(raw, 'feedback', '*', '*.json.gz')):
            body = json.load(gzip.open(path))['body']
            world = str(body.get('family'))[:12]
            calls = [c for s in body.get('interaction') or [] for c in s.get('calls') or []]
            last_view, pending = None, None
            for c in calls:
                args = c.get('args') if isinstance(c.get('args'), dict) else {}
                lines = write_lines(args)
                named = PID.findall(json.dumps(args))
                if len(lines) >= 2 and all(q > 0 for _, q in lines):
                    pending = (str(c.get('tool_name')), dict(lines), last_view)
                    continue
                if not named and any(isinstance(v, list) and (not v or all(isinstance(x, dict) for x in v)) for v in args.values()):
                    pending, last_view = None, None  # a write of no lines (an emptied cart): the view before no longer holds
                    continue
                if named:
                    if any(isinstance(v, int) and not isinstance(v, bool) for v in args.values()) or lines:
                        pending, last_view = None, None
                    continue
                view = view_lines(c.get('observation')) if CARTISH.search(str(c.get('tool_name') or '')) and not SEARCHISH.search(str(c.get('tool_name') or '')) else {}
                if view:
                    if pending:
                        tool, written, before = pending
                        table[(world, tool)][judge(before, written, view)] += 1
                        pending = None
                    last_view = view
    for (world, tool), row in sorted(table.items()):
        shown = ', '.join(f'{k} {v}' for k, v in sorted(row.items()))
        print(f'   race {race} {world} {tool:16s}: {sum(row.values()):4d}; {shown}')
