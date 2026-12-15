"""R13 for fork_3 v6's race readout: Wesley's R13 readout for v5 (notes/review-fork3-v5-wesley-2026-12-15/scripts/
r13_readout.py) with v6's receipt functions in place of v5's copied check (Wesley's v6-plan review, S3): a several-line
write is put to `_cart_after` and `_receipt` of the v6 file (a whole-cart write needs no prior), and the four verdicts
are counted (VERDICTS, printed at the end); a trigger is a write the store took exactly that v6 does not call taken.
The rest is Wesley's text and logic, below. Pass the v6 file where it says AGENT_V5.

Input: a harvested race (RAW_DIR with race-selection.json, race/<race>/<version>/problems.json.gz, feedback/) and the
agents to read, by name or version-id prefix. v5's receipt check (`Cairn.cart_took`) is copied from AGENT_V5 by syntax
tree and run on a stand-in that holds the listing ids seen before each write (no schemas, no cart view), as in
receipt_on_races.py. Only what a race body shows is used; v5's own messages to its model (such as the checkout it
turns away when its record shows an empty cart) are not in the bodies.

R13a, V1 (several-line writes):
- a V1 write names two or more line objects (one listing id and one whole number each, all above zero), the first
  number above a later one;
- it is a **trigger** when the store's answer lists every written listing with exactly its written count (the store
  took it) and v5's check refuses it;
- per agent: runs, runs with a V1 write, runs with a trigger, and how the triggered runs ended (passed; ordered, not
  passed; declined; stopped without an order);
- a declined triggered run **held a complete cart** when the last cart listing before the end holds every line of the
  last trigger at its count or more;
- rewrites: later writes of the same run that name the same set of listings as its first trigger.

R13b, V4 (removals of some units):
- a removal told by a word in the arguments ("remove", "delete", ...) of one listing, answered with that listing's line
  still listed at a count above zero and below the count the run's previous answer showed (the store took units off;
  v5 calls it refused and keeps its old count);
- per agent: such removals, and how many are followed in the same run by another removal of the same listing.

R13c, V4 (price read first): V1 writes whose answer lines hold another number before the written count in v5's
count-like keys, so that v5 takes them by reading that number; per agent, a count. They hide V1 there.

Control: for the tasks where a subject's run met a trigger, the control agent's runs on the same tasks (passed, of
runs).

usage: python3 -I -B r13_readout_v6.py AGENT_V6 RAW_DIR SUBJECT[,SUBJECT...] [CONTROL]
"""
import ast
import collections
import gzip
import json
import os
import re
import statistics
import sys

agent_v5, raw, subjects = sys.argv[1], sys.argv[2], sys.argv[3].split(',')
control = sys.argv[4] if len(sys.argv) > 4 else None
PID = re.compile(r'p-[0-9a-f]{12}')
COUNT_KEY = re.compile(r'qty|quant|count|unit|piece|number|amount', re.I)
NOT_COUNT = re.compile(r'price|cost|stock|left|avail', re.I)
REMOVE = re.compile(r'^\s*(?:remove|delete|drop|release|minus|decrease|subtract)', re.I)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'v6-build', 'checks'))
from load_agent import load  # noqa: E402
m6 = load(agent_v5, 'agent_v6')
VERDICTS = collections.Counter()


class Stand:
    def cart_took(self, name, args, obs):
        after, ids, whole, _ = m6._cart_after({}, {}, self.rows, False, args)
        expect = {i: after.get(i, 0) for i in ids}
        verdict, _ = m6._receipt(expect, {}, whole, obs, self.rows, {})
        VERDICTS[verdict] += 1
        return verdict == 'taken'

    def __init__(self):
        self.schemas, self.rows, self.roles = {}, {}, {}

    def left(self):
        return 100

    def tail(self):
        return 0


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


def lines_in(node, out=None):
    """Answer line objects: dicts that hold a listing id string."""
    out = [] if out is None else out
    if isinstance(node, dict):
        if any(isinstance(v, str) and PID.fullmatch(v) for v in node.values()):
            out.append(node)
        for v in node.values():
            lines_in(v, out)
    elif isinstance(node, list):
        for v in node:
            lines_in(v, out)
    return out


def ints_of(line):
    return [(k, v) for k, v in line.items() if isinstance(v, int) and not isinstance(v, bool)]


def v5_first(line):
    return next((v for k, v in ints_of(line) if COUNT_KEY.search(str(k)) and not NOT_COUNT.search(str(k))), None)


def held(node):
    """A cart listing: listing id -> the count written beside it, when the answer lists line objects in a list."""
    out = {}
    stack = [node]
    while stack:
        n = stack.pop()
        if isinstance(n, list):
            for one in n:
                if isinstance(one, dict):
                    pid = next((v for v in one.values() if isinstance(v, str) and PID.fullmatch(v)), None)
                    count = v5_first(one)
                    if pid and count is not None:
                        out[pid] = count
            stack += [v for v in n if isinstance(v, (dict, list))]
        elif isinstance(n, dict):
            stack += [v for v in n.values() if isinstance(v, (dict, list))]
    return out


def episodes(who):
    sel = json.load(open(os.path.join(raw, 'race-selection.json')))['agents']
    chosen = [a for a in sel if a.get('agent_name') == who or str(a.get('agent_version_id', '')).startswith(who)]
    for a in chosen:
        path = os.path.join(raw, 'race', a['race_id'], a['agent_version_id'], 'problems.json.gz')
        if not os.path.exists(path):
            continue
        for g in json.load(gzip.open(path))['body'].get('generated_results') or []:
            for it in g['items']['items']:
                e = it.get('episode_result_id')
                f = os.path.join(raw, 'feedback', e[:2], f'{e}.json.gz') if e else ''
                if e and os.path.exists(f):
                    yield a.get('agent_name'), json.load(gzip.open(f))['body']


def read(who):
    out = {'runs': 0, 'v1_runs': 0, 'trigger_runs': 0, 'ends': collections.Counter(), 'held_declines': 0,
           'rewrites': [], 'partial': 0, 'partial_repeated': 0, 'price_first': 0, 'tasks': set(), 'name': None}
    for name, body in episodes(who):
        out['name'] = name
        out['runs'] += 1
        calls = [c for s in body.get('interaction') or [] for c in s.get('calls') or []]
        stand, last_count, cart = Stand(), {}, {}
        v1 = triggers = 0
        first_set, last_trigger, rewrites = None, None, 0
        partial = []
        for at, c in enumerate(calls):
            args = c.get('args') if isinstance(c.get('args'), dict) else {}
            obs = c.get('observation')
            name_ = str(c.get('tool_name') or '')
            lines = write_lines(args)
            if lines and first_set is not None and {i for i, _ in lines} == first_set:
                rewrites += 1
            if len(lines) >= 2 and all(q > 0 for _, q in lines) and any(lines[0][1] > q for _, q in lines[1:]):
                v1 += 1
                answer = {}
                for line in lines_in(obs):
                    pid = next(v for v in line.values() if isinstance(v, str) and PID.fullmatch(v))
                    answer.setdefault(pid, []).append(line)
                written = dict(lines)
                exact = all(any(any(v == written[i] for _, v in ints_of(line)) for line in answer.get(i, [])) for i in written)
                if exact and not stand.cart_took(name_, args, obs):
                    triggers += 1
                    if first_set is None:
                        first_set = set(written)
                    last_trigger = written
                elif exact and any(v5_first(line) not in (None, written.get(next(v for v in line.values() if isinstance(v, str) and PID.fullmatch(v)))) for i in written for line in answer.get(i, [])):
                    out['price_first'] += 1
            words = [v for v in args.values() if isinstance(v, str) and REMOVE.search(v)]
            ids = [v for v in args.values() if isinstance(v, str) and PID.fullmatch(v)]
            if words and len(ids) == 1:
                now = held(obs).get(ids[0])
                if now is None:
                    now = next((v5_first(line) for line in lines_in(obs) if ids[0] in line.values()), None)
                before = last_count.get(ids[0])
                if now and before and 0 < now < before:
                    partial.append(ids[0])
                elif partial and ids[0] in partial:
                    out['partial_repeated'] += 1
            listing = held(obs)
            if listing:
                cart = listing
            for line in lines_in(obs):
                pid = next(v for v in line.values() if isinstance(v, str) and PID.fullmatch(v))
                count = v5_first(line)
                if count is not None:
                    last_count[pid] = count
            for i in PID.findall(json.dumps(obs)):
                stand.rows[i] = True
        out['partial'] += len(partial)
        if v1:
            out['v1_runs'] += 1
        if triggers:
            out['trigger_runs'] += 1
            out['tasks'].add(body.get('task_id'))
            code = body.get('termination_code')
            end = 'passed' if body.get('passed') else {'placed_order': 'ordered, not passed', 'declined': 'declined'}.get(code, 'stopped without an order')
            out['ends'][end] += 1
            if code == 'declined' and last_trigger and all((cart.get(i) or 0) >= q for i, q in last_trigger.items()):
                out['held_declines'] += 1
            out['rewrites'].append(rewrites)
    return out


print(f'R13 readout on {raw}; v5 check from {agent_v5}')
results = {}
for who in subjects:
    r = read(who)
    results[who] = r
    print(f"\n{who} ({r['name']}): {r['runs']} runs")
    print(f"   R13a: runs with a V1 write {r['v1_runs']}; runs with a trigger {r['trigger_runs']} on {len(r['tasks'])} tasks")
    if r['trigger_runs']:
        print(f"         triggered runs ended: {dict(r['ends'])}; declines that held a complete cart: {r['held_declines']}")
        print(f"         rewrites of the first trigger's listings, per triggered run: median {statistics.median(r['rewrites'])}, largest {max(r['rewrites'])}")
    print(f"   R13b: removals of some units the store took {r['partial']}; followed by another removal of the same listing {r['partial_repeated']}")
    print(f"   R13c: V1 writes taken because another number is read first {r['price_first']}")
if control:
    tasks = set().union(*(r['tasks'] for r in results.values()))
    runs = [b for _, b in episodes(control) if b.get('task_id') in tasks]
    print(f"\ncontrol {control} on the {len(tasks)} triggered tasks: {sum(bool(b.get('passed')) for b in runs)} passed of {len(runs)} runs;"
          f" declined {sum(b.get('termination_code') == 'declined' for b in runs)}")
print('v6 receipt verdicts on the several-line writes of the subjects read:', dict(VERDICTS))
