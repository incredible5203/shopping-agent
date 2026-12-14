"""Where the held-back needs of a replica episode go: by cell, for one-item tasks and for baskets.

For finding F4 of the v18 review (f4-root-cause.md). Reads run folders CELL-ARM-sSEED, each run once. Every
held-back need of every episode is placed at the first of these stages it did not pass:

   not addressed    no message of the episode went to the need's part (baskets: the replica routes a message to the
                    part whose kind it names; a one-item task has one part);
   not named        messages went to the part, and none listed a name the shopper takes for the need;
   paced            a message listed its name and every such message got a pacing reply (the replica paces a
                    message that holds a comma or the word "or": named_count);
   confused         every such message got a pacing or a confused reply, at least one confused;
   not revealed     a message that listed its name was answered, and the reply did not reveal it;
   heard            a reply revealed it.

Messages are counted too: how many an episode sent, how many got a pacing reply, and how many of those listed one
property only (the "or" or comma is in the item's own name). The replica's own functions classify the names.

Part 3 asks where the need's own name stood in the first message that went to its part: first, second, later, or
not in it. That is the planner's and the lane order's doing, before any reply. Part 4 counts the one-name questions
by whether the item's own name holds "or" or a comma, and how many of each were refused for pace.

usage: python3 -I -B basket_hearing.py [--arms A,B] [--list CELL] ROOT [ROOT ...]
"""
import collections
import glob
import json
import os
import re
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, '/work/_tensor/oro/private/oro/tests')
import r20_replica_world as RW  # noqa: E402

args = sys.argv[1:]


def take(flag):
    if flag in args:
        i = args.index(flag)
        value = args[i + 1]
        del args[i:i + 2]
        return value
    return ''


arms, show = [a for a in take('--arms').split(',') if a], take('--list')
STORE = RW.Store.get()
STAGES = ['not addressed', 'not named', 'paced', 'confused', 'not revealed', 'heard']
names = lambda name, need: RW.SubjectShopper._names(name, need) != 'none'


def revealed(need, replies):
    texts = {need.get('reveal', '')} | set((need.get('reveals') or {}).keys())
    value = str(need.get('value') or '').lower()
    return any(r in texts or (value and value in str(r).lower()) for r in replies)


seen = set()
stage = collections.defaultdict(collections.Counter)
lead = collections.defaultdict(collections.Counter)
orq = collections.defaultdict(collections.Counter)
ITEM = re.compile(r'\bfor (?:the|your|my|a|an|this|that)\s+(.+?)\s*\??\s*$', re.I)
msgs = collections.defaultdict(collections.Counter)
lines = []
for root in args:
    for run in sorted(glob.glob(root.rstrip('/') + '/*-s[0-9]*')):
        real = os.path.realpath(run)
        if real in seen or not os.path.isdir(run) or not os.path.exists(run + '/summary.json'):
            continue
        seen.add(real)
        cell, arm, seed = os.path.basename(run).rsplit('-', 2)
        if arms and arm not in arms:
            continue
        for line in open(run + '/episodes.jsonl'):
            ep = json.loads(line)
            wpath = f"{run}/worlds/{ep['slot']}-{ep['task']}.json"
            if not os.path.exists(wpath):
                continue
            w = json.load(open(wpath))
            parts = ep['task'].split('+')
            sent, replies, log = w.get('messages') or [], w.get('replies') or [], w.get('shopper_log') or []
            kinds = {e.get('message_index'): e.get('kind') for e in log}
            routed = w.get('routed') or [parts[0]] * len(sent)
            key = (cell, arm)
            m = msgs[key]
            m['episodes'] += 1
            m['messages'] += len(sent)
            m['parts'] += len(parts)
            m['parts addressed'] += len(set(routed))
            for i, text in enumerate(sent):
                listed = RW.listed_properties(text)
                m['listing %d' % min(len(listed), 3)] += 1
                if len(listed) == 1:
                    found = ITEM.search(str(text).strip())
                    named = 'holds "or" or a comma' if found and re.search(r',|\bor\b', found.group(1)) else 'plain'
                    o = orq['baskets' if len(parts) > 1 else 'one item', arm, named]
                    o['questions'] += 1
                    o['paced'] += kinds.get(i) == 'pacing'
                    o[found.group(1).lower() if found and named != 'plain' else ''] += 1
                if kinds.get(i) == 'pacing':
                    m['paced'] += 1
                    m['paced, one property listed'] += len(listed) <= 1
                elif kinds.get(i) == 'confused':
                    m['confused'] += 1
                else:
                    m['answered'] += 1
            m['with a part holding a need'] += any(STORE.tasks[t].get('hidden_needs') for t in parts)
            for t in parts:
                for need in STORE.tasks[t].get('hidden_needs') or []:
                    mine = [i for i, r in enumerate(routed) if r == t and i < len(sent)]
                    named = [i for i in mine if any(names(n, need) for n in RW.listed_properties(sent[i]))]
                    if revealed(need, replies):
                        s = 'heard'
                    elif not mine:
                        s = 'not addressed'
                    elif not named:
                        s = 'not named'
                    elif all(kinds.get(i) == 'pacing' for i in named):
                        s = 'paced'
                    elif all(kinds.get(i) in ('pacing', 'confused') for i in named):
                        s = 'confused'
                    else:
                        s = 'not revealed'
                    stage[key][s] += 1
                    if mine:
                        first = RW.listed_properties(sent[mine[0]])
                        at = next((k for k, n in enumerate(first) if names(n, need)), None)
                        lead[key]['first' if at == 0 else 'second' if at == 1 else 'later' if at is not None else 'not in it'] += 1
                        ever = [k for i in mine for k, n in enumerate(RW.listed_properties(sent[i])) if names(n, need)]
                        lead[key]['led some message'] += 0 in ever
                    else:
                        lead[key]['no message to its part'] += 1
                    if show and cell == show:
                        lines.append(f"   {arm:6s} {seed} {t} need {need.get('field')!r}: {s}; messages {[(routed[i][:6], kinds.get(i), sent[i]) for i in range(len(sent))]}")
cells = sorted({c for c, _ in stage} | {c for c, _ in msgs}, key=lambda c: (c[0] == 'K', c))
print('1. held-back needs by the first stage they did not pass')
print(f"   {'cell':5s} {'arm':7s} {'needs':>5s}  " + '  '.join(f'{s:>13s}' for s in STAGES))
for cell in cells:
    for arm in sorted({a for c, a in stage if c == cell}):
        c = stage[cell, arm]
        total = sum(c.values())
        print(f"   {cell:5s} {arm:7s} {total:5d}  " + '  '.join(f'{c[s]:6d} ({c[s] / max(total, 1):4.0%})' for s in STAGES))
print('\n2. messages: per episode, how they were answered, and the parts they reached')
print(f"   {'cell':5s} {'arm':7s} {'episodes':>8s} {'messages':>9s} {'answered':>9s} {'paced':>6s} {'of them one property':>21s} {'confused':>9s} {'lists of 1/2/3+':>16s} {'parts reached of':>17s}")
for cell in cells:
    for arm in sorted({a for c, a in msgs if c == cell}):
        m = msgs[cell, arm]
        print(f"   {cell:5s} {arm:7s} {m['episodes']:8d} {m['messages'] / max(m['episodes'], 1):9.2f} {m['answered']:9d} {m['paced']:6d} {m['paced, one property listed']:21d} {m['confused']:9d}"
              f" {m['listing 1']:6d}/{m['listing 2']}/{m['listing 3']:<5d} {m['parts addressed']:8d} of {m['parts']:<5d}")
print("\n3. the need's own name in the first message to its part")
print(f"   {'cell':5s} {'arm':7s} {'needs':>5s} {'first':>12s} {'second':>12s} {'later':>10s} {'not in it':>12s} {'no message':>12s} {'led some message':>18s}")
for cell in cells:
    for arm in sorted({a for c, a in lead if c == cell}):
        c = lead[cell, arm]
        total = sum(v for k, v in c.items() if k != 'led some message')
        print(f"   {cell:5s} {arm:7s} {total:5d} " + ' '.join(f"{c[k]:5d} ({c[k] / max(total, 1):4.0%})" for k in ('first', 'second', 'later', 'not in it', 'no message to its part'))
              + f"   {c['led some message']:5d} ({c['led some message'] / max(total, 1):4.0%})")
print("\n4. one-name questions by the item's own name (cells whose shopper paces show the refusals)")
for key in sorted(orq):
    o = orq[key]
    names_seen = {k: v for k, v in o.items() if k not in ('questions', 'paced', '')}
    print(f"   {key[0]:8s} {key[1]:7s} the item's name {key[2]:22s} questions {o['questions']:5d}, refused for pace {o['paced']:4d}" + (f"   {dict(sorted(names_seen.items(), key=lambda kv: -kv[1])[:5])}" if names_seen else ''))
for line in lines:
    print(line[:600])
