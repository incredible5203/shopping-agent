"""Where each failed race episode first went wrong: the failure-mechanism ledger.

First draft (December 12, 2026), kept for the record. Its reply phrase lists undercount race 51's stated
requirements; shopper_replies.py and field_divergence.py supersede it.

Reads a public race harvest made by notes/qualifying-replica/collect.py (kept outside the repository; nothing
downloaded is executed). Race request texts are not public, so a task's held-back requirements are estimated from
the field: a (item, property) pair counts as held back when the shopper revealed it, in reply to a question naming
it, in at least two episodes of the task across every harvested agent.

For every episode of the agents named, the ledger records, per held-back pair:
- **never asked:** no message of the episode named the property for that item;
- **asked, blocked:** a message named it and the reply was a no-preference reply (another subject took the message);
- **asked, confused or pacing:** the reply was a confused or pacing reply;
- **asked, other:** the reply was something else and did not reveal it;
- **revealed.**

A failed episode gets its first mechanism, in this order:
1. **inference failure:** the episode shows model-call failure (an `observable_issues` entry naming inference);
2. **never asked:** a held-back pair was never asked;
3. **asked, not revealed:** asked but blocked, confused, paced or otherwise unrevealed;
4. **heard, declined:** every pair revealed, no order placed, and the field has a passed order for the task;
5. **heard, wrong order:** every pair revealed, an order placed, and the order is not one any agent passed with;
6. **heard, failed otherwise:** every pair revealed, the order was one the field passed with, still failed (the
   grader's other checks: process steps, best option);
7. **no held-back pair known:** the field revealed none for the task.

Usage: python3 -I failure_mechanisms.py RAW_DIR --agents NAME=VERSION_ID [NAME=VERSION_ID ...] [--json OUT]
"""
import argparse
import collections
import glob
import gzip
import json
import re

CONFUSED = re.compile(r"can't follow|another way|missed the sense|simplif|not following|technical bits|lost my place|back up a bit|didn't register|double dutch|what did you mean|what did that mean|quite at sea|what do you mean|come again|greek|lost you|pardon|muddle|break (that|it) down|explain|one ear|easier way|everyday language|long words|caught half|scrambled|run that past|try again|give me (that|it) (again|once more)|didn't follow|didn't catch|say that again|put it again|simpler|plain english|what was that|struggling here|in english|over my head|lost me|went over|baffled|confus|not with you|jargon|riddle|that one again|once more|lost my bearings|more simply|plainer|smaller words|other words", re.I)
PACING = re.compile(r"answer the first|just the first bit|page by page|questions in a breath|two questions|first on its own|one query|give me the first|one subject|one matter|one thing at a|split that up|in turns|after i've answered|put the next one|wait for my answer|one at a time|one question at|one by one|one go|one topic|answer this first|one after the other|take them one|bit at a time|single question|one bite|piecemeal|one item at|separately|singly|space them out|in sequence|in turn", re.I)
NOPREF = re.compile(r"leave that open|zero opinion|no bother which|haven't really thought|nowt in my head|more opinions on that|anything'll do|nothing springs to mind|not fussed|no particular wish|neither here nor there|leave it open|pick freely|happy with|whatever|no opinion|anything goes|any of them|no say|don't mind|can't say i mind|not got a favourite|i'm open|no preference|pick whichever|no strong|i'm easy|up to you|your call|surprise me|choose|blank page|no real opinion|haven't a favourite|anything works|not casting|tick the box", re.I)
QUESTION = re.compile(r"(?:what|which) (.+?) (?:would you like|do you want|should|are you after|do you prefer)(?: for (?:the |your |each )?(.+?))?\?", re.I)
ID = re.compile(r'p-[0-9a-f]{12}')


def norm(text):
    return re.sub(r'[^a-z0-9 ]+', ' ', str(text or '').lower()).strip()


def asked(message):
    """(item words, [properties]) for each question in a message."""
    out = []
    for hit in QUESTION.finditer(str(message or '')):
        props = [norm(p) for p in re.split(r',\s*(?:or\s+)?|\s+or\s+|\s+and\s+', hit.group(1)) if norm(p)]
        out.append((norm(hit.group(2) or ''), props))
    return out


def reply_kind(reply, props):
    low = norm(reply)
    named = [p for p in props if p and re.search(r'\b' + re.escape(p) + r'\b', low)]
    if named and not NOPREF.search(reply or ''):
        return 'revealed', named
    if PACING.search(reply or ''):
        return 'pacing', []
    if CONFUSED.search(reply or ''):
        return 'confused', []
    if NOPREF.search(reply or ''):
        return 'blocked', []
    return 'other', []


def load(raw):
    selection = json.load(open(raw + '/race-selection.json'))['agents']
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
                turns, bought, issues = [], [], [str(x) for x in body.get('observable_issues') or []]
                keys = set()
                for step in body.get('interaction') or []:
                    for call in step.get('calls') or []:
                        text = json.dumps(call.get('observation'))
                        keys |= {norm(k) for k in re.findall(r'(?:\\n|\||\{|, |^)\s*"?([A-Za-z][A-Za-z _/-]{1,40})"?\s*[:=]', text)}
                    if step.get('message') is not None or step.get('shopper_message') is not None:
                        turns.append((str(step.get('message') or ''), str(step.get('shopper_message') or '')))
                    for call in step.get('calls') or []:
                        name = str(call.get('tool_name') or '')
                        if re.search(r'order|checkout|purchase|buy|finali', name) and isinstance(call.get('observation'), dict):
                            bought.append(json.dumps(call.get('observation'))[:2000])
                episodes.append({'agent': agent.get('agent_name'), 'version': agent['agent_version_id'], 'task': body['task_id'],
                                 'passed': bool(body.get('passed')), 'category': body.get('failure_category') or ('correct' if body.get('passed') else None),
                                 'placed': body.get('termination_code') == 'placed_order', 'turns': turns, 'issues': issues,
                                 'order_ids': sorted(set(ID.findall(' '.join(bought)))), 'steps': body.get('step_count'), 'keys': keys})
    return episodes


def held_back(episodes):
    seen = collections.defaultdict(collections.Counter)
    for e in episodes:
        got = set()
        for message, reply in e['turns']:
            for item, props in asked(message):
                kind, named = reply_kind(reply, props)
                for p in named:
                    got.add((item, p))
        for pair in got:
            seen[e['task']][pair] += 1
    return {t: {pair for pair, n in c.items() if n >= 2} for t, c in seen.items()}


def ledger(e, held):
    status = {}
    for pair in held:
        status[pair] = 'never asked'
    for message, reply in e['turns']:
        for item, props in asked(message):
            kind, named = reply_kind(reply, props)
            for pair in held:
                if pair[1] in props and (not pair[0] or not item or pair[0] == item or pair[0] in item or item in pair[0]):
                    now = 'revealed' if pair[1] in named else ('asked, another revealed' if kind == 'revealed' else f'asked, {kind}')
                    if status[pair] != 'revealed':
                        status[pair] = now
    return status


def mechanism(e, status, accepted, field_passed):
    if any(re.search(r'inference|model|provider|credit|rate limit', x, re.I) for x in e['issues']):
        return 'inference failure'
    if not status:
        return 'no held-back pair known'
    states = set(status.values())
    if 'never asked' in states:
        return 'never asked'
    if any(s.startswith('asked') for s in states):
        worst = sorted(s for s in states if s.startswith('asked'))
        return 'asked, not revealed (' + ', '.join(w[7:] for w in worst) + ')'
    if not e['placed']:
        return 'heard, declined' if field_passed else 'heard, declined (no field pass)'
    if e['order_ids'] and accepted and not set(e['order_ids']) & accepted:
        return 'heard, wrong order'
    return 'heard, failed otherwise'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('raw')
    ap.add_argument('--agents', nargs='+', required=True)
    ap.add_argument('--json')
    args = ap.parse_args()
    wanted = dict(a.split('=', 1) for a in args.agents)
    episodes = load(args.raw)
    held = held_back(episodes)
    accepted = collections.defaultdict(set)
    passed_task = collections.Counter()
    for e in episodes:
        if e['passed']:
            passed_task[e['task']] += 1
            accepted[e['task']] |= set(e['order_ids'])
    rows = []
    for name, version in wanted.items():
        mine = [e for e in episodes if e['version'] == version]
        mech = collections.Counter()
        pair_status = collections.Counter()
        for e in mine:
            status = ledger(e, held.get(e['task'], set()))
            for s in status.values():
                pair_status[s] += 1
            if not e['passed']:
                m = mechanism(e, status, accepted[e['task']], passed_task[e['task']] > 0)
                mech[m] += 1
                rows.append({'agent': name, 'task': e['task'], 'category': e['category'], 'mechanism': m, 'placed': e['placed'],
                             'held_back': {f'{k[0]}|{k[1]}': v for k, v in status.items()}, 'messages': len(e['turns'])})
        print(f'== {name}: {len(mine)} episodes, {sum(e["passed"] for e in mine)} passed')
        print('   held-back pairs over all episodes:', dict(pair_status.most_common()))
        print('   first mechanism of each failed episode:')
        for m, n in mech.most_common():
            print(f'     {n:3d}  {m}')
        cats = collections.Counter(e['category'] for e in mine if not e['passed'])
        print('   grader categories of the failures:', dict(cats.most_common()))
        most = collections.Counter()
        for e in episodes:
            most[e['task']] = max(most[e['task']], len(e['turns']))
        never = collections.Counter()
        for e in mine:
            if e['passed']:
                continue
            status = ledger(e, held.get(e['task'], set()))
            items_asked = {item for message, _ in e['turns'] for item, _ in asked(message)}
            props_asked = {p for message, _ in e['turns'] for _, props in asked(message) for p in props}
            for (item, prop), st in status.items():
                if st != 'never asked':
                    continue
                covered = any(item and (item == i or item in i or i in item) for i in items_asked) or not item
                seen = prop in e['keys'] or any(prop in k or k in prop for k in e['keys'] if len(k) >= 4)
                spare = len(e['turns']) < most[e['task']]
                never[('item asked' if covered else 'item never asked', 'key seen in records' if seen else 'key not seen', 'messages to spare' if spare else 'messages used up')] += 1
        print('   held-back pairs never asked in failed episodes, by item coverage / key visibility / message use:')
        for k, n in never.most_common():
            print(f'     {n:3d}  ' + ' / '.join(k))
    print(f'\ntasks {len({e["task"] for e in episodes})}; tasks with a held-back pair known {sum(1 for t in held if held[t])}; '
          f'episodes {len(episodes)} from {len({e["version"] for e in episodes})} agents')
    if args.json:
        json.dump(rows, open(args.json, 'w'), indent=1)


if __name__ == '__main__':
    main()
