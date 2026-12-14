"""After a held-back property is heard: what the next questions do, and what it costs. Races 49-52.

Written for one question (phase 2 study, section 3.7): on a task with two held-back properties an agent asked a key
that names the answered property over again, ahead of the property still open, and the reply went to the old one.
Is that a loss in the races, and what else decides whether the second property is heard?

Reads every question of every run on a task with known held-back properties, in the order asked. A held-back
property is heard from the first reply that states it (the property's words, in a reply that is not a stock reply).
The cached list of held-back names holds every name some reveal carried, and that over-counts: "collar" beside
"collar type", or "pattern" out of a reply that describes another listing. A name that no reply of the task states
without also stating another held-back name is taken as part of that other one and left out (part 0 counts them).

In every question each listed name is related to the task's held-back properties as in spelling_race.py (exact,
wider, spelling, part; the nearest counts) and is one of:
   heard    it names a property already heard in this run, for the same item (on a task of several items the
            question must name the item the property was heard for);
   open     it names a held-back property not yet heard;
   none     it names no held-back property of the task.

  0. Held-back names, and those that are properties of their own.
  1. How often a question lists a heard name, by group, kind of task and how near the name is.
  2. What the reply does with a heard name, by how near it is and where it stands.
  3. Questions with an open name (exact or wider): how often the open property is revealed, by what stands before
     it, with the kind of reply.
  4. Runs on tasks with two or more held-back properties: how they end, and why the failed ones failed.
  5. After a first hearing, where the next question puts the open property.
  6. A reply that reveals one listed property, with an open property listed behind it in the same question.
  7. Runs that heard some and not all: what became of each property left unheard.
  8. A name left behind the answered one in a list of two or three: how often it is an open property, against the
     names the next question asks instead; and how often the next question lists it again.
  9. Lists of two or three before any hearing that get a no-preference reply: how often a held-back property stood
     behind the first name.
 10. With --pairs GROUP: the names that group listed after a hearing that share a word with the heard property.

usage: python3 -I -B reask_heard.py CACHE_DIR [--examples GROUP] [--pairs GROUP]
"""
import collections
import os
import pickle
import re
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/analysis/tools')
import questions as Q  # noqa: E402
import racedata as R  # noqa: E402
import shopper_replies as SR  # noqa: E402

cache = sys.argv[1]
show = sys.argv[sys.argv.index('--examples') + 1] if '--examples' in sys.argv else ''
pairs_of = sys.argv[sys.argv.index('--pairs') + 1] if '--pairs' in sys.argv else ''
ORDER = ['exact', 'wider', 'spelling', 'part']
ITEM = re.compile(r'\bfor (?:the|your|my|a|an|this|that)\s+(.+?)\s*\??\s*$', re.I)
GROUPS = ['train', 'sasu_v8', 'leaders', 'field']
SHAPES = ['one item', 'several items']


def plain(text):
    text = re.sub(r'(?<=[a-z0-9])(?=[A-Z])', ' ', str(text))
    out = []
    for w in re.findall(r'[a-z0-9]+', text.lower()):
        w = re.sub(r'our$', 'or', w)
        out.append(w[:-1] if len(w) > 3 and w.endswith('s') and not w.endswith('ss') else w)
    return tuple(out)


def spelt_alike(a, b):
    p, q = ''.join(a), ''.join(b)
    if not p or not q:
        return False
    if p == q:
        return True
    if min(len(p), len(q)) < 5 or abs(len(p) - len(q)) > 1 or p[0] != q[0] or re.search('[0-9]', p + q):
        return False
    if len(p) == len(q):
        diff = [i for i in range(len(p)) if p[i] != q[i]]
        return len(diff) == 2 and diff[1] == diff[0] + 1 and p[diff[0]] == q[diff[1]] and p[diff[1]] == q[diff[0]]
    s, l = (p, q) if len(p) < len(q) else (q, p)
    i = next((i for i in range(len(s)) if s[i] != l[i]), len(s))
    return len(s) >= 6 and s[i:] == l[i + 1:]


def relation(label, held):
    a, h = plain(label), plain(held)
    if not a or not h:
        return None
    if a == h or sorted(a) == sorted(h):
        return 'exact'
    if set(h) < set(a):
        return 'wider'
    if spelt_alike(a, h):
        return 'spelling'
    if set(a) & set(h):
        return 'part'
    return None


def nearest(prop, held):
    found = sorted((ORDER.index(relation(prop, h)), h) for h in held if relation(prop, h))
    return (ORDER[found[0][0]], found[0][1]) if found else (None, None)


def item_of(question):
    m = ITEM.search(str(question).strip())
    return frozenset(plain(m.group(1))) if m else frozenset()


def same_item(a, b):
    return not a or not b or bool(a & b)


def needs_of(runs, meta, reply_tasks):
    """per task: every held-back name, and the names that some reply states on their own"""
    stated_in = collections.defaultdict(lambda: collections.defaultdict(set))
    names = {}
    for r in runs:
        m = meta.get((r['agent'], r['task'], r['validator']))
        if not m or not m.get('held_spread'):
            continue
        names[r['task']] = sorted(m['held_spread'])
        for _, q, a in r['msgs']:
            text = ' '.join(str(a).lower().split())
            if len(reply_tasks[text]) >= 5:
                continue
            aw = Q.words(a)
            for h in names[r['task']]:
                if Q.words(h) and Q.words(h) <= aw:
                    stated_in[r['task']][h].add(text)
    kept = {}
    for task, held in names.items():
        sets = stated_in[task]
        kept[task] = [h for h in held if not [o for o in held if o != h and sets[h] <= sets[o]
                                              and (sets[h] < sets[o] or len(Q.words(o)) > len(Q.words(h)) or (len(Q.words(o)) == len(Q.words(h)) and o < h))]]
    return names, kept


place_of = lambda k, n: 'alone' if n == 1 else ('first of several' if k == 0 else 'second or later')
count0 = collections.Counter()
dropped = collections.Counter()
freq, reply2, block, ends, nextq, behind, fate, left8, nopref = (collections.defaultdict(collections.Counter) for _ in range(9))
lost_by_race = collections.defaultdict(collections.Counter)
pair_names = collections.Counter()
examples = []
for race in R.RACES:
    runs, _, _ = R.load(race, cache)
    meta = {(m['agent'], m['task'], m['validator']): m for m in pickle.load(open(f'{cache}/runs{race}.pkl', 'rb'))}
    reply_tasks = collections.defaultdict(set)
    for r in runs:
        for _, q, a in r['msgs']:
            reply_tasks[' '.join(str(a).lower().split())].add(r['task'])
    names, kept = needs_of(runs, meta, reply_tasks)
    shape_of = {r['task']: ('one item' if meta[(r['agent'], r['task'], r['validator'])]['shape'] == 'one' else 'several items')
                for r in runs if (r['agent'], r['task'], r['validator']) in meta and r['task'] in names}
    for task in names:
        sh = shape_of[task]
        count0['tasks', sh] += 1
        count0['names', sh] += len(names[task])
        count0['kept', sh] += len(kept[task])
        count0['two names', sh] += len(names[task]) >= 2
        count0['two kept', sh] += len(kept[task]) >= 2
        for h in names[task]:
            if h not in kept[task]:
                dropped[h + ' (beside ' + ', '.join(kept[task]) + ')'] += 1
    for r in runs:
        m = meta.get((r['agent'], r['task'], r['validator']))
        if m and not kept.get(r['task']) and m['shape'] == 'one':
            # part 9 counts every one-item run: the agent cannot know that a task holds nothing back
            for _, q, a in r['msgs']:
                if 2 <= len(Q.listed(q)) <= 3:
                    c9 = nopref[R.group_of(r['agent'])]
                    c9['lists'] += 1
                    c9['kind: ' + Q.reply_kind(str(a), False, SR.generic_class)] += 1
        if not m or not kept.get(r['task']):
            continue
        held = kept[r['task']]
        group = R.group_of(r['agent'])
        shape = 'one item' if m['shape'] == 'one' else 'several items'
        heard = {}             # property -> the items it was heard for
        led = taken = False
        log, story, pending = [], {}, []
        left_behind = None     # names left behind the answered one in the last question, when that was a list of two or three
        first_after = True
        freq[group, shape]['runs'] += 1
        for idx, (_, q, a) in enumerate(r['msgs']):
            props = Q.listed(q)
            item = item_of(q)
            stock = len(reply_tasks[' '.join(str(a).lower().split())]) >= 5
            aw = Q.words(a)
            stated = [h for h in held if (not stock) and Q.words(h) and Q.words(h) <= aw]
            fresh = [h for h in stated if h not in heard]
            open_now = [h for h in held if h not in heard]
            kind = 'revealed' if fresh else ('restated' if stated else Q.reply_kind(str(a), False, SR.generic_class))
            marks = []
            for p in props:
                rel, h = nearest(p, held)
                was = h is not None and h in heard and (shape == 'one item' or any(same_item(item, it) for it in heard[h]))
                marks.append((p, rel, h, 'none' if h is None else ('heard' if was else 'open')))
            heard_marks = [(k, mk) for k, mk in enumerate(marks) if mk[3] == 'heard']
            open_marks = [(k, mk) for k, mk in enumerate(marks) if mk[3] == 'open' and mk[1] in ('exact', 'wider') and mk[2] not in heard]
            log.append(f"      {'/'.join((mk[3][0] + ':' + mk[0]) for mk in marks) or '(no list)':70s} -> {kind:13s} {' '.join(str(a).split())[:70]}")
            # part 8: the question straight after a reply that left names behind the answered one
            if left_behind is not None and props and shape == 'one item':
                c8 = left8[group]
                c8['questions straight after such a reply'] += 1
                c8['   their first name is an open property'] += bool(open_marks) and open_marks[0][0] == 0
                c8['   their second name is an open property'] += any(k == 1 for k, _ in open_marks)
                c8['   a name left behind is listed again'] += any(Q.words(p) == Q.words(b) for p in props for b in left_behind)
            left_behind = None
            if fresh and 2 <= len(props) <= 3 and shape == 'one item':
                ks = [k for k, mk in enumerate(marks) if mk[2] in fresh]
                if ks and ks[0] < len(props) - 1:
                    rest = [mk for mk in marks[ks[0] + 1:] if mk[2] not in stated]
                    c8 = left8[group]
                    c8['lists of two or three whose reply revealed a name with names behind it'] += 1
                    c8['   names left behind, not revealed by that reply'] += len(rest)
                    c8['   of them an open property'] += sum(1 for mk in rest if mk[3] == 'open' and mk[1] in ('exact', 'wider'))
                    left_behind = [mk[0] for mk in rest]
            # part 9: a no-preference reply to a list of two or three before any hearing
            if 2 <= len(props) <= 3 and not heard and shape == 'one item':
                c9 = nopref[group]
                c9['lists'] += 1
                c9['kind: ' + kind] += 1
                if kind == 'no preference':
                    where = [k for k, _ in open_marks]
                    c9['no preference: a held-back property stood second or third'] += bool(where) and where[0] > 0
                    c9['no preference: a held-back property stood first'] += bool(where) and where[0] == 0
            if props and heard:
                c = freq[group, shape]
                c['questions after a first hearing'] += 1
                c['of them, with a property still open'] += bool(open_now)
                if heard_marks:
                    k, (p, rel, h, _) = heard_marks[0]
                    c['listing a heard name'] += 1
                    c['near: ' + rel] += 1
                    c['listing a heard name with a property still open'] += bool(open_now)
                    key = (rel, place_of(k, len(props)))
                    again = h in stated
                    other = bool(fresh)
                    reply2[key]['questions'] += 1
                    reply2[key]['kind: ' + ('restated' if again and not other else kind)] += 1
                    if open_now and again and not fresh:
                        taken = True
                    if open_now and (len(props) == 1 or not open_marks or k < open_marks[0][0]):
                        led = True
                    if group == pairs_of and shape == 'one item':
                        for k2, mk in heard_marks:
                            if mk[1] == 'part':
                                pair_names[mk[2], mk[0], 'first' if k2 == 0 else 'later', kind] += 1
                if open_now and first_after:
                    first_after = False
                    n = nextq[group, shape]
                    n['cases'] += 1
                    if not open_marks:
                        n['not listed'] += 1
                        n['not listed, a heard name is'] += bool(heard_marks)
                    else:
                        ko = open_marks[0][0]
                        n['listed first' if ko == 0 else 'listed second or later'] += 1
                        if ko:
                            n['behind a heard name'] += any(mk[3] == 'heard' for mk in marks[:ko])
            for k, mk in enumerate(marks):
                if mk[3] == 'open' and mk[1] in ('exact', 'wider') and mk[2] not in stated:
                    first_fresh = next((j for j, other in enumerate(marks) if other[2] in fresh), None)
                    if first_fresh is not None and first_fresh < k:
                        what = 'listed behind the property the reply revealed'
                    elif first_fresh is not None:
                        what = 'listed before the property the reply revealed'
                    elif any(o[3] == 'heard' for o in marks[:k]):
                        what = 'listed behind a heard name: ' + kind
                    else:
                        what = ('asked alone: ' if len(props) == 1 else ('listed first: ' if k == 0 else 'listed behind other names: ')) + kind
                    story.setdefault(mk[2], []).append(what)
            for h0, size in pending:
                if any(mk[2] == h0 and mk[1] in ('exact', 'wider') for mk in marks):
                    c6 = behind[group, 'short' if size <= 3 else 'long']
                    c6['listed again later'] += 1
                    c6['revealed when listed again'] += h0 in stated
            pending = [(h0, size) for h0, size in pending if not any(mk[2] == h0 and mk[1] in ('exact', 'wider') for mk in marks)]
            if fresh and props:
                ks = [k for k, mk in enumerate(marks) if mk[2] in fresh]
                if ks:
                    for k, mk in enumerate(marks):
                        if k > ks[0] and mk[3] == 'open' and mk[1] in ('exact', 'wider') and mk[2] not in heard:
                            c6 = behind[group, 'short' if len(props) <= 3 else 'long']
                            c6['cases'] += 1
                            c6['revealed by the same reply'] += mk[2] in stated
                            if mk[2] not in stated:
                                pending.append((mk[2], len(props)))
            if open_marks:
                ko, (po, relo, ho, _) = open_marks[0]
                before = [mk for k, mk in heard_marks if k < ko]
                after = [mk for k, mk in heard_marks if k > ko]
                if before:
                    what = 'a heard name before it: ' + min((mk[1] for mk in before), key=ORDER.index)
                elif after:
                    what = 'a heard name after it'
                elif heard:
                    what = 'no heard name, after a first hearing'
                else:
                    what = 'no heard name, before any hearing'
                where = 'alone' if len(props) == 1 else ('first' if ko == 0 else 'second or later')
                b = block[what, where]
                b['questions'] += 1
                b['the open property revealed'] += ho in stated
                b['kind: ' + ('the open property' if ho in stated else kind)] += 1
            for h in stated:
                heard.setdefault(h, []).append(item)
        for h0, size in pending:
            c6 = behind[group, 'short' if size <= 3 else 'long']
            c6['never listed again'] += 1
            c6['never listed again, and unheard at the end'] += h0 not in heard
        if len(held) >= 2:
            e = ends[group, shape]
            state = 'heard all' if len(heard) == len(held) else ('heard some' if heard else 'heard none')
            e['runs'] += 1
            e[state] += 1
            e[state + ', passed'] += r['passed']
            ends['all groups', shape][state] += 1
            ends['all groups', shape][state + ', passed'] += r['passed']
            ends['all groups', shape][state + ', category: ' + str(r['category'])] += 1
            lost_by_race[race][group, shape, 'runs'] += 1
            if state == 'heard some':
                e['heard some: a question led with a heard name'] += led
                e['heard some: a reply went to a heard property'] += taken
                lost_by_race[race][group, shape, 'heard some'] += 1
                used = sum(1 for _, q, _ in r['msgs'] if Q.listed(q))
                for h0 in held:
                    if h0 in heard:
                        continue
                    steps = story.get(h0) or []
                    if not steps:
                        what = 'never listed'
                    elif steps[-1] == 'listed behind the property the reply revealed':
                        what = 'last listed behind the property the reply revealed, and not again'
                    elif steps[-1].startswith('listed behind a heard name'):
                        what = 'last listed behind a name of a property already heard (reply: ' + steps[-1].split(': ')[1] + ')'
                    else:
                        what = 'last ' + steps[-1].replace(': ', ' (reply: ') + ')'
                    fate[group, shape][what] += 1
                    fate[group, shape]['properties left unheard'] += 1
                    fate[group, shape]['in runs that used every message'] += bool(m.get('budget')) and used >= (m.get('budget') or 0)
                if led and show == group and len(examples) < 40:
                    examples.append(f"   race {race} {r['agent']} {r['task']} ({shape}; held back {held}; heard {sorted(heard)}; passed {r['passed']})\n" + '\n'.join(log))

print('0. held-back names, and those that are properties of their own')
for sh in SHAPES:
    print(f"   {sh:14s} tasks with held-back names {count0['tasks', sh]:3d}; names {count0['names', sh]:3d}, properties of their own {count0['kept', sh]:3d}; "
          f"tasks with two or more names {count0['two names', sh]:3d}, with two or more properties {count0['two kept', sh]:3d}")
print('   names left out: ' + '; '.join(sorted(dropped))[:900])
print('\n1. questions asked after a first hearing, and those that list a name of a property already heard (for the same item)')
for g in GROUPS:
    for s in SHAPES:
        c = freq[g, s]
        n = max(c['questions after a first hearing'], 1)
        print(f"   {g:8s} {s:14s} runs {c['runs']:5d}; questions after a first hearing {c['questions after a first hearing']:5d} ({c['of them, with a property still open']:4d} with a property still open); "
              f"listing a heard name {c['listing a heard name']:4d} ({c['listing a heard name'] / n:4.0%}): " + ', '.join(f"{rel} {c['near: ' + rel]}" for rel in ORDER)
              + f"; with a property still open {c['listing a heard name with a property still open']}")
KINDS = ['restated', 'revealed', 'no preference', 'pacing', 'confused', 'other']
print('\n2. what the reply does when the question lists a heard name (the first such name of the question), all groups')
print('   how near the name is    where it stands        questions   | reply: states the heard property again / reveals another / no preference / pacing / confused / other')
for rel in ORDER:
    for where in ('alone', 'first of several', 'second or later'):
        c = reply2[rel, where]
        if c['questions']:
            n = c['questions']
            print(f"   {rel:22s}  {where:20s}  {n:6d}      | " + ' / '.join(f"{c['kind: ' + k] / n:4.0%}" for k in KINDS))
BK = ['the open property', 'restated', 'no preference', 'pacing', 'confused', 'other']
print('\n3. a question with an open name (exact or wider): is the open property revealed? all groups')
print('   what else the question holds                    the open name stands   questions   revealed   | reply: the open property / a heard property again / no preference / pacing / confused / other')
for key in sorted(block):
    c = block[key]
    n = c['questions']
    if n >= 10:
        print(f"   {key[0]:46s} {key[1]:18s}   {n:6d}     {c['the open property revealed'] / n:6.0%}     | " + ' / '.join(f"{c['kind: ' + k] / n:4.0%}" for k in BK))
print('\n4. runs on tasks with two or more held-back properties')
for g in GROUPS:
    for s in SHAPES:
        e = ends[g, s]
        if not e['runs']:
            continue
        pr = lambda state: f"{e[state]:4d} (passed {e[state + ', passed']:3d})"
        print(f"   {g:8s} {s:14s} runs {e['runs']:5d}: heard all {pr('heard all')}; heard some {pr('heard some')}; heard none {pr('heard none')}; "
              f"of heard some: a question led with a heard name while a property was open {e['heard some: a question led with a heard name']}, a reply went to a heard property {e['heard some: a reply went to a heard property']}")
for s in SHAPES:
    e = ends['all groups', s]
    for state in ('heard all', 'heard some', 'heard none'):
        cats = {k.split('category: ')[1]: v for k, v in e.items() if k.startswith(state + ', category: ') and 'None' not in k}
        print(f"   all groups {s:14s} {state:11s} runs {e[state]:5d}, passed {e[state + ', passed']:4d}; failed as: " + ', '.join(f'{k} {v}' for k, v in sorted(cats.items(), key=lambda kv: -kv[1])))
print('   by race, runs on such tasks / runs that heard some and not all:')
for race in sorted(lost_by_race):
    c = lost_by_race[race]
    print(f'      race {race}: ' + '; '.join(f"{g} {s}: {c[g, s, 'runs']} / {c[g, s, 'heard some']}" for g in GROUPS for s in SHAPES if c[g, s, 'runs']))
print('\n5. the first question after a first hearing, while a property is still open: where it puts the open property')
for g in GROUPS:
    for s in SHAPES:
        n = nextq[g, s]
        t = n['cases']
        if t:
            print(f"   {g:8s} {s:14s} {t:5d}: listed first {n['listed first']:4d} ({n['listed first'] / t:4.0%}); second or later {n['listed second or later']:4d} "
                  f"(behind a heard name {n['behind a heard name']}); not listed {n['not listed']:4d} (a heard name listed instead: {n['not listed, a heard name is']})")
print('\n6. a reply reveals one listed property, and an open property stands behind it in the same question')
for g in GROUPS:
    for size in ('short', 'long'):
        c6 = behind[g, size]
        n = c6['cases']
        if n:
            left = n - c6['revealed by the same reply']
            print(f"   {g:8s} lists of {'two or three' if size == 'short' else 'four or more':13s} {n:4d}: revealed by the same reply {c6['revealed by the same reply']:3d} ({c6['revealed by the same reply'] / n:4.0%}); "
                  f"of the other {left}: listed again later {c6['listed again later']} (revealed then {c6['revealed when listed again']}), never listed again {c6['never listed again']} "
                  f"(unheard at the end {c6['never listed again, and unheard at the end']})")
print('\n7. runs that heard some and not all: what became of each property left unheard')
for g in GROUPS:
    for sh in SHAPES:
        c7 = fate[g, sh]
        n = c7['properties left unheard']
        if n:
            print(f"   {g:8s} {sh:14s} properties left unheard {n:4d} ({c7['in runs that used every message']} in runs that used every message): "
                  + '; '.join(f'{k} {v}' for k, v in c7.most_common() if k not in ('properties left unheard', 'in runs that used every message')))
print('\n8. one-item tasks: a name left behind the answered one in a list of two or three, and the question that follows')
for g in GROUPS:
    c8 = left8[g]
    n = c8['lists of two or three whose reply revealed a name with names behind it']
    if n:
        k = max(c8['   names left behind, not revealed by that reply'], 1)
        q = max(c8['questions straight after such a reply'], 1)
        print(f"   {g:8s} such replies {n:4d}; names left behind {c8['   names left behind, not revealed by that reply']:4d}, of them an open property {c8['   of them an open property']:3d} ({c8['   of them an open property'] / k:5.1%}) | "
              f"the next question ({c8['questions straight after such a reply']}): its first name is an open property {c8['   their first name is an open property']} ({c8['   their first name is an open property'] / q:5.1%}), "
              f"its second {c8['   their second name is an open property']} ({c8['   their second name is an open property'] / q:5.1%}); it lists a name left behind again in {c8['   a name left behind is listed again']} ({c8['   a name left behind is listed again'] / q:4.0%})")
print('\n9. one-item tasks, with or without a known held-back property: lists of two or three before any hearing')
for g in GROUPS:
    c9 = nopref[g]
    n = c9['lists']
    if n:
        print(f"   {g:8s} lists {n:5d}; replies: " + ', '.join(f"{k} {c9['kind: ' + k]}" for k in ('revealed', 'no preference', 'pacing', 'confused', 'other'))
              + f" | of the no-preference replies: a held-back property stood second or third in {c9['no preference: a held-back property stood second or third']}, first in {c9['no preference: a held-back property stood first']}")
if pair_names:
    print(f'\n10. {pairs_of}, one-item tasks: (heard property, name listed later that shares a word with it, place, reply): questions')
    for key, n in pair_names.most_common(40):
        print(f'   {n:3d}  {key}')
if examples:
    print(f'\nruns of {show} that heard some and not all, with a question led by a heard name while a property was open (h: heard name, o: open name, n: neither):')
    print('\n'.join(examples))
