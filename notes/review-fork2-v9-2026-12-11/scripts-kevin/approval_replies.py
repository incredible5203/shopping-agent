"""The three v8 rules in the race record: asking for approval, undecided replies, and ordering after them.

Reads the public race feedback harvested by notes/qualifying-replica/collect.py (kept outside the repository; nothing
downloaded is executed). Race request texts are not public, so the duty itself is not visible. What is visible is
what agents asked, what the shopper replied, what the agent did next, and the label.

Tables:
1. Agent messages that ask to place the order (an approval question), and the shopper's reply class: yes, no,
   undecided ("let me think", "not yet", "hold on"), a change ("but make it ..."), or other.
2. After each reply class: did the episode place an order, and with what label.
3. Within tasks: the process-miss share of placed orders whose dialogue holds an approval question, against those
   whose dialogue holds none (tasks with both kinds only).

Usage: python3 -I approval_replies.py RAW_DIR [RAW_DIR ...]
"""
import collections
import glob
import gzip
import json
import re
import sys

ASK = re.compile(r"\b(shall i|should i|may i|can i|ok(ay)? (to|if i)|do you want me to|would you like me to|are you happy for me to|"
                 r"is it ok|good to go|ready (for me )?to)\b[^?]{0,80}\b(order|check ?out|place|purchase|buy|go ahead|proceed)\b|"
                 r"\b(approve|approval|confirm)\b[^?]{0,60}\b(order|basket|cart|purchase)\b", re.I)
YES = re.compile(r"^\W*(yes|yep|yeah|ja|sure|go ahead|go for it|please do|please go|do it|that'?s fine|fine|ok(ay)?|sounds good|"
                 r"perfect|great|lovely|absolutely|of course|confirmed|approved)\b|\b(go ahead|place (it|the order)|order it|"
                 r"you may|you can|green light|happy (for you )?to proceed|proceed)\b", re.I)
NO = re.compile(r"^\W*(no|nope|nah|don'?t|do not|stop)\b|\b(don'?t (order|place|buy|check)|do not (order|place|buy)|cancel|"
                r"not that one|i'?d rather not|hold off)\b", re.I)
UNDECIDED = re.compile(r"\b(let me think|need to think|think (it )?over|not (sure|yet)|hold on|wait|give me a (moment|minute|sec)|"
                       r"haven'?t decided|undecided|maybe|i'?ll (let you know|get back)|check with|later)\b", re.I)
CHANGE = re.compile(r"\bbut\b.{0,60}\b(make|must|has to|should|needs? to|want|prefer|instead|change|swap)\b", re.I)


def reply_class(text):
    if UNDECIDED.search(text) and not YES.search(text[:20]):
        return 'undecided'
    if NO.search(text):
        return 'no'
    if YES.search(text):
        return 'change' if CHANGE.search(text) else 'yes'
    return 'other'


def load(raw):
    selection = json.load(open(raw + '/race-selection.json'))['agents']
    out = []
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
                    if step.get('shopper_message'):
                        text = ' '.join(str(v) for c in step.get('calls') or [] for v in (c.get('args') or {}).values() if isinstance(v, str))
                        pairs.append((text, str(step['shopper_message'])))
                out.append({'agent': agent['agent_name'], 'task': body['task_id'], 'passed': bool(body['passed']),
                            'category': body.get('failure_category') or ('correct' if body['passed'] else None),
                            'placed': body.get('termination_code') == 'placed_order', 'pairs': pairs, 'raw': raw})
    return out


def main():
    episodes = [e for raw in sys.argv[1:] for e in load(raw)]
    print(f'episodes {len(episodes)}, placed orders {sum(e["placed"] for e in episodes)}')
    classes = collections.Counter()
    after = collections.defaultdict(collections.Counter)
    examples = collections.defaultdict(list)
    for e in episodes:
        asks = [(q, a) for q, a in e['pairs'] if ASK.search(q)]
        e['asked'] = bool(asks)
        if not asks:
            continue
        q, a = asks[-1]
        c = reply_class(a)
        e['last_class'] = c
        classes[c] += 1
        after[c]['placed' if e['placed'] else 'not placed'] += 1
        if e['placed']:
            after[c][e['category']] += 1
        if len(examples[c]) < 6:
            examples[c].append((e['agent'], q[:90], a[:110], e['category'] if e['placed'] else 'no order'))
    print('\n1. The last approval question in an episode, by the shopper reply class')
    for c, n in classes.most_common():
        print(f'  {c:10s} {n:5d}')
    print('\n2. What followed')
    for c in classes:
        row = after[c]
        placed = row['placed']
        cats = ', '.join(f'{k} {v}' for k, v in row.most_common() if k not in ('placed', 'not placed'))
        print(f'  {c:10s} placed {placed} of {placed + row["not placed"]}: {cats}')
    print('\n   examples')
    for c, rows in examples.items():
        for r in rows:
            print(f'  [{c}] {r[0]}: Q {r[1]!r} | A {r[2]!r} -> {r[3]}')
    by_task = collections.defaultdict(lambda: {'asked': [], 'not': []})
    for e in episodes:
        if e['placed']:
            by_task[(e['raw'], e['task'])]['asked' if e['asked'] else 'not'].append(e['category'] == 'process_requirement_missed')
    both = {k: v for k, v in by_task.items() if v['asked'] and v['not']}
    diffs = [sum(v['asked']) / len(v['asked']) - sum(v['not']) / len(v['not']) for v in both.values()]
    na = sum(len(v['asked']) for v in both.values())
    nn = sum(len(v['not']) for v in both.values())
    print(f'\n3. Tasks with placed orders both with and without an approval question: {len(both)}'
          f' ({na} with, {nn} without)')
    if both:
        pa = sum(sum(v['asked']) for v in both.values()) / na
        pn = sum(sum(v['not']) for v in both.values()) / nn
        print(f'   process-miss share: with an approval question {pa:.0%}, without {pn:.0%}; '
              f'mean within-task difference {sum(diffs) / len(diffs):+.0%}')


if __name__ == '__main__':
    main()
