"""Questions and replies of the public race bodies, read for the held-back properties they list and reveal.

instances(cache): one record per (question, held-back property it lists): the race, world, agent group, task shape,
the number of properties listed, the property's place, whether the reply stated it, whether the reply was a stock
reply, the message number, and the run and property keys. A reply states a property when it names the property's
words and is not a stock reply (a reply text that recurs in five or more tasks of the race).
"""
import collections
import os
import pickle
import re
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import racedata as R  # noqa: E402

words = lambda s: set(re.findall(r'[a-z0-9]+', str(s).lower()))
LIST = (re.compile(r'\b(?:what|which)\s+(.*?)\s+(?:would|do|should|are|is|might|could)\b', re.I),
        re.compile(r'preference (?:on|for)\s+(.*?)(?:\?|$| for )', re.I), re.compile(r'particular\s+(.*?)(?:\?|$| for |\. )', re.I))


def listed(text):
    for pattern in LIST:
        m = pattern.search(str(text))
        if m and m.group(1).strip():
            parts = [re.sub(r'^(?:a|an|the|any)\s+', '', p.strip(' ,.?').lower()) for p in re.split(r',|\bor\b|\band\b|/', m.group(1))]
            return [p for p in parts if p]
    return []


def instances(cache):
    rows = []
    for race in R.RACES:
        runs, _, _ = R.load(race, cache)
        meta = {(m['agent'], m['task'], m['validator']): m for m in pickle.load(open(f'{cache}/runs{race}.pkl', 'rb'))}
        reply_tasks = collections.defaultdict(set)
        for r in runs:
            for _, q, a in r['msgs']:
                reply_tasks[' '.join(str(a).lower().split())].add(r['task'])
        for r in runs:
            m = meta.get((r['agent'], r['task'], r['validator']))
            if not m or not m.get('held_spread'):
                continue
            held = m['held_spread']
            order = 0
            for idx, (_, q, a) in enumerate(r['msgs']):
                props = listed(q)
                if not props:
                    continue
                stock = len(reply_tasks[' '.join(str(a).lower().split())]) >= 5
                aw = words(a)
                held_places = [k for k, p in enumerate(props) if any(words(h) and words(h) <= words(p) for h in held)]
                for k in held_places:
                    h = next(h for h in held if words(h) and words(h) <= words(props[k]))
                    revealed = (not stock) and words(h) <= aw
                    other = (not stock) and not revealed and any(words(x) and words(x) <= aw for j, x in enumerate(props) if j != k)
                    rows.append(dict(race=race, group=R.group_of(r['agent']), agent=r['agent'], shape=m['shape'], n=len(props), place=k + 1, revealed=revealed, stock=stock,
                                     other=other, msg=idx + 1, world=r['world'], run=(race, r['agent'], r['task'], r['validator']), prop=h, rank=order + k + 1,
                                     held_n=len(held), passed=r['passed'], budget=m.get('budget'), n_held_listed=len(held_places),
                                     reply=' '.join(str(a).split())[:160]))
                order += len(props)
    return rows


MORE_PACING = re.compile(r"single file|single (?:matter|item|question|thing|query|enquiry)|(?:just|only) (?:the )?(?:one|a single|the first|the next)|on its own|one (?:thing|matter|question|query) (?:at|per|now|each)|"
                         r"don't stack|not stack|stack your|hold (?:back )?the (?:rest|others)|hold the rest|separate your|space (?:out|them)|between questions|each as it comes|first (?:matter|question|thing|one)|"
                         r"in order|slow down|take it gently|per round|one in front|queue|too many (?:questions|sails|things)|before the second|crowded plate", re.I)
MORE_CONFUSED = re.compile(r"haven't a clue|what you meant|what you're getting at|give it (?:me )?(?:another go|again)|puzzle out|slipped through|didn't (?:catch|follow)|did not (?:catch|follow)|lost me|"
                           r"make (?:head|sense)|beyond me|over my head|can't make out|couldn't make out|say (?:it|that) again|run that by me", re.I)


def reply_kind(text, revealed, generic_class):
    """revealed / pacing / confused / no preference / other, with fork_2's classifier first and wider patterns after it
    (the classifier's patterns miss about half of the pacing wordings of races 49-52)."""
    if revealed:
        return 'revealed'
    kind = generic_class(text)
    if kind:
        return kind
    if MORE_PACING.search(text):
        return 'pacing'
    if MORE_CONFUSED.search(text):
        return 'confused'
    return 'other'
