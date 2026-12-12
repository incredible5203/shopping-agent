"""Where a race's process misses come from: tasks, dialogue and the shopper's replies.

Reads the public race feedback harvested by notes/qualifying-replica/collect.py (kept outside the repository). Nothing
downloaded is executed. Every table is computed from the agents' own messages and the shopper's replies, which the
feedback carries; the request texts are not public, so the tables measure associations, not the grader's rule.

Tables:
1. process misses by task: the share of a task's placed orders labelled process_requirement_missed, and the groups
   "near-universal" (90% or more), "clean" (10% or less) and "mixed";
2. process misses by agent, on placed orders;
3. tested explanations: a message naming a listing id, more messages than any passed episode of the task, stacked
   questions (several properties in one message);
4. requirements heard: whether the shopper stated, in some reply, each requirement the task's shopper states to at
   least two episodes ("<property> of the <item>"), by task group;
5. reply classes per agent (confused, pacing, no preference, requirement, acknowledgement, other);
6. after a confused reply to a property question, whether the agent's next message asks a property of that question
   again (for the agents named with --follow).

Usage: python3 -I race_process_probe.py RAW_DIR [--follow NAME ...]
"""
import argparse
import collections
import glob
import gzip
import json
import re

ID = re.compile(r'p-[0-9a-f]{12}')
CONFUSED = re.compile(r"again|more simply|plain(er)? (language|words)|lost (my bearings|the sense|the thread)|greek|went by like|"
                      r"didn't (follow|catch)|don't follow|can't pick|confus|puzzl|tangled|untangle|squint|half-listening|jumble|"
                      r"one ear|break it down|put it another way|which bit|what was that|driving at|no help|struggling|clue what|"
                      r"rephrase|simpler", re.I)
PACING = re.compile(r"one question|first (thing|matter|question)|singly|in sequence|hold the rest|don't stack|just the one|"
                    r"one at a time|then wait|between overs", re.I)
GENERIC = re.compile(r"no (real )?(opinion|leaning|preference|favourite)|any option|anything works|open on that|leave that open|"
                     r"whatever|surprise me|free hit|which (one )?would you|what would you pick|choose for|pick whichever|"
                     r"blank page|fill it in|tick the box|doesn't matter|not fussed|won't be fussed|why would i mind|"
                     r"happy to leave|sensible choice|nothing about it troubles", re.I)
FIRM = re.compile(r"fixed|locked|only (accept|consider|want|take)|i want|i need|still need|must|no negotiating|nothing else|"
                  r"settled|firm|won't (shift|budge)|filter|up for debate|non-negotiable|has to|have to|straight bat|expect|"
                  r"insist|ruled out|nothing but|stick to|holding firm", re.I)
ACK = re.compile(r"thanks|wonderful|lovely|great|in the bag|noted|cheers|perfect|sounds good|that's fine|fine by me", re.I)
PROP = re.compile(r"\b((?:[a-z/-]+ ){0,4}[a-z/-]+) of (?:the|my|these|those|that|this) ", re.I)
STOP = set("i i'd i'm need needs only consider so that clear clients expect away is shifted on the my and but still want "
           "wants keep must where when as for with about want to be has have got just really a an any everything else "
           "ruled out under firm holding stick sorted locked fixed settled say early it its it's i've i'll we our you your "
           "concerned regards regarding comes come came".split())
VAGUE = {'sense', 'rest', 'line', 'thread', 'bit', 'one', 'part', 'end', 'top', 'front', 'back', 'price', 'cost', 'lot', 'kind'}


def reply_class(text):
    for name, pattern in (('pacing', PACING), ('confused', CONFUSED), ('no preference', GENERIC), ('requirement', FIRM),
                          ('acknowledgement', ACK)):
        if pattern.search(text):
            return name
    return 'other'


def heard(replies):
    out = set()
    for text in replies:
        if GENERIC.search(text):
            continue
        for match in PROP.finditer(text):
            words = [w for w in match.group(1).lower().split() if w not in STOP]
            key = ' '.join(words[-2:]) if words else None
            if key and key not in VAGUE:
                out.add(key)
    return out


def stacked(message):
    if message.count('?') > 1:
        return True
    question = message.split('?')[0]
    return bool(re.search(r'\bor\b', question) or re.search(r'\w+, \w+', question))


def asked_properties(message):
    match = re.search(r'(?:what|which) (.+?) (?:would you like|should|do you)', message.split('?')[0].lower())
    return {p.strip() for p in re.split(r',| or ', match.group(1)) if p.strip()} if match else set()


def load(raw):
    selection = json.load(open(raw + '/race-selection.json'))['agents']
    names = {a['agent_version_id']: a['agent_name'] for a in selection}
    episodes = []
    for agent in selection:
        doc = json.load(gzip.open(f"{raw}/race/{agent['race_id']}/{agent['agent_version_id']}/problems.json.gz"))
        for group in (doc.get('body') or {}).get('generated_results') or []:
            for item in (group.get('items') or {}).get('items') or []:
                eid = item.get('episode_result_id')
                paths = glob.glob(f"{raw}/feedback/{eid[:2]}/{eid}.json.gz") if eid else []
                if not paths:
                    continue
                body = json.load(gzip.open(paths[0]))['body']
                pairs = []
                for step in body.get('interaction') or []:
                    if not step.get('shopper_message'):
                        continue
                    text = ' '.join(str(v) for c in step.get('calls') or [] for v in (c.get('args') or {}).values() if isinstance(v, str))
                    pairs.append((text, str(step['shopper_message'])))
                episodes.append({'agent': names[agent['agent_version_id']], 'task': body['task_id'], 'passed': bool(body['passed']),
                                 'category': body.get('failure_category') or ('correct' if body['passed'] else None),
                                 'placed': body.get('termination_code') == 'placed_order', 'pairs': pairs})
    return episodes


def share(group, test):
    return sum(1 for e in group if test(e)) / len(group) if group else 0.0


def line(name, group):
    missed = share(group, lambda e: e['category'] == 'process_requirement_missed')
    passed = share(group, lambda e: e['passed'])
    return f'  {name:58s} n={len(group):5d}  process missed {missed:4.0%}  passed {passed:4.0%}'


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('raw')
    parser.add_argument('--follow', nargs='*', default=[])
    args = parser.parse_args()
    episodes = load(args.raw)
    placed = [e for e in episodes if e['placed']]
    by_task = collections.defaultdict(list)
    for e in episodes:
        by_task[e['task']].append(e)
    task_share = {}
    for task, group in by_task.items():
        orders = [e for e in group if e['placed']]
        if orders:
            task_share[task] = share(orders, lambda e: e['category'] == 'process_requirement_missed')
    near = {t for t, s in task_share.items() if s >= 0.9}
    clean = {t for t, s in task_share.items() if s <= 0.1}
    groups = {'near-universal': near, 'mixed': set(task_share) - near - clean, 'clean': clean}

    print(f'episodes {len(episodes)}, placed orders {len(placed)}, tasks with a placed order {len(task_share)}')
    print('\n1. Tasks by the share of their placed orders labelled process_requirement_missed')
    histogram = collections.Counter(round(s, 1) for s in task_share.values())
    print('  ' + ', '.join(f'{k:.1f}: {v}' for k, v in sorted(histogram.items())))
    print(f'  all placed orders missed: {sum(1 for s in task_share.values() if s == 1.0)} tasks; near-universal (90% or more): '
          f'{len(near)}; clean (10% or less): {len(clean)}; mixed: {len(groups["mixed"])}')

    print('\n2. Placed orders by agent')
    for agent in sorted({e['agent'] for e in placed}):
        print(line(agent, [e for e in placed if e['agent'] == agent]))

    print('\n3. Tested explanations (placed orders)')
    print(line('a message names a listing id', [e for e in placed if any(ID.search(m) for m, _ in e['pairs'])]))
    print(line('no message names a listing id', [e for e in placed if not any(ID.search(m) for m, _ in e['pairs'])]))
    over = total = 0
    for task, group in by_task.items():
        passes = [len(e['pairs']) for e in group if e['placed'] and e['passed']]
        if passes:
            for e in group:
                if e['placed'] and e['category'] == 'process_requirement_missed':
                    total += 1
                    over += len(e['pairs']) > max(passes)
    print(f'  process misses sending more messages than any passed episode of the task: {over} of {total}')
    for name, tasks in groups.items():
        group = [e for e in placed if e['task'] in tasks]
        print(line(f'{name}: every message asks one thing', [e for e in group if e['pairs'] and not any(stacked(m) for m, _ in e['pairs'])]))
        print(line(f'{name}: some message stacks several things', [e for e in group if any(stacked(m) for m, _ in e['pairs'])]))

    print('\n4. Requirements the shopper stated (to at least two episodes of the task), by task group')
    for name, tasks in groups.items():
        rows = collections.defaultdict(list)
        stated_tasks = 0
        for task in tasks:
            group = by_task[task]
            counts = collections.Counter(p for e in group for p in heard(r for _, r in e['pairs']))
            hidden = {p for p, n in counts.items() if n >= 2}
            stated_tasks += bool(hidden)
            for e in group:
                if not e['placed']:
                    continue
                got = heard(r for _, r in e['pairs'])
                key = ('no requirement stated in the task' if not hidden else 'heard every one' if hidden <= got
                       else 'heard some' if got & hidden else 'heard none')
                rows[key].append(e)
        print(f'  {name}: {len(tasks)} tasks, {stated_tasks} with a stated requirement')
        for key in ('heard every one', 'heard some', 'heard none', 'no requirement stated in the task'):
            if rows[key]:
                print('  ' + line(key, rows[key]))

    print('\n5. Shopper reply classes by agent (share of replies)')
    for agent in sorted({e['agent'] for e in episodes}):
        group = [e for e in episodes if e['agent'] == agent]
        counts = collections.Counter(reply_class(r) for e in group for _, r in e['pairs'])
        total = sum(counts.values()) or 1
        print(f'  {agent:12s} replies per episode {total / len(group):4.2f}  ' +
              '  '.join(f'{k} {v / total:4.0%}' for k, v in counts.most_common()))
    for agent in args.follow:
        group = [e for e in episodes if e['agent'] == agent and e['task'] in near]
        counts = collections.Counter(reply_class(r) for e in group for _, r in e['pairs'])
        total = sum(counts.values()) or 1
        print(f'  {agent} on near-universal tasks: ' + '  '.join(f'{k} {v / total:4.0%}' for k, v in counts.most_common()))

    print('\n6. After a confused reply to a property question')
    for agent in args.follow:
        counts = collections.Counter()
        for e in episodes:
            if e['agent'] != agent:
                continue
            for i, (message, reply) in enumerate(e['pairs']):
                if reply_class(reply) != 'confused':
                    continue
                props = asked_properties(message)
                if not props:
                    counts['reply to a message that asked no property'] += 1
                elif i + 1 >= len(e['pairs']):
                    counts['no message left'] += 1
                else:
                    counts['next message asks it again' if props & asked_properties(e['pairs'][i + 1][0]) else 'next message moves on'] += 1
        print(f'  {agent}: ' + ', '.join(f'{k} {v}' for k, v in counts.most_common()))


if __name__ == '__main__':
    main()
