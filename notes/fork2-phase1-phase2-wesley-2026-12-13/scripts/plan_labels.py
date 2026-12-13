"""Property names the planner model writes itself: how many of its picks name no attribute key the agent had read,
whether such names are asked, and what the shopper answers.

Reads run folders CELL-ARM-sSEED (made by run_cell.sh) under the root given; one-item tasks only. For every episode:
the first plan (the model's picks and the lane built from them), the attribute keys on the listing records read
before the first message, the questions sent and the replica shopper's own log.

A pick is "listed" when its words are the words of a key read before the plan (plural endings and -our/-or
spellings aside), "near" when its words are part of such a key's words or hold them all, and "own" when no key read
shares its words that way. A reply reveals a need when it is one of the task's recorded reveal texts for a
held-back need or states that need's value.

usage: python3 -I -B plan_labels.py RUN_ROOT ARM [ARM ...]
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

root, arms = sys.argv[1].rstrip('/'), sys.argv[2:]
STORE = RW.Store.get()


def plain(text):
    text = re.sub(r'(?<=[a-z0-9])(?=[A-Z])', ' ', str(text))
    out = []
    for w in re.findall(r'[a-z0-9]+', text.lower()):
        w = re.sub(r'our$', 'or', w)
        out.append(w[:-1] if len(w) > 3 and w.endswith('s') and not w.endswith('ss') else w)
    return tuple(out)


def fact_keys(node, out):
    if isinstance(node, dict):
        facts = node.get('facts')
        if isinstance(facts, dict):
            out.update(plain(k) for k in facts)
        for v in node.values():
            fact_keys(v, out)
    elif isinstance(node, list):
        for v in node:
            fact_keys(v, out)


def klass(label, keys):
    mine = plain(label)
    if not mine:
        return 'own'
    if mine in keys:
        return 'listed'
    s = set(mine)
    if any(k and (s <= set(k) or set(k) <= s) for k in keys):
        return 'near'
    return 'own'


def cut(label):
    return re.split(r'\s+(?:and|or)\s+|[/,;(]', str(label or ''))[0].strip().rstrip('?.')


picks = collections.defaultdict(collections.Counter)      # arm -> counters
asked = collections.defaultdict(lambda: collections.defaultdict(collections.Counter))   # arm -> class -> outcome
needs_on = collections.defaultdict(collections.Counter)
own_rows = collections.defaultdict(list)
episodes = collections.Counter()
for run in sorted(glob.glob(root + '/*-s[0-9]*')):
    if not os.path.isdir(run) or not os.path.exists(run + '/summary.json'):
        continue
    cell, arm, seed = os.path.basename(run).rsplit('-', 2)
    if arm not in arms:
        continue
    for line in open(run + '/episodes.jsonl'):
        ep = json.loads(line)
        task = ep['task']
        wp = f"{run}/worlds/{ep['slot']}-{task}.json"
        if '+' in task or not os.path.exists(wp):
            continue
        w = json.load(open(wp))
        trace = [e for e in json.load(open(f"{run}/events/{ep['slot']}-{task}.json")) if isinstance(e, dict)]
        plan = next((e for e in trace if e.get('kind') == 'plan'), None)
        if plan is None:
            picks[arm]['episodes without a plan'] += 1
            continue
        episodes[arm] += 1
        msgs = w.get('messages') or []
        first_msg = len(w['canonical_calls'])
        if msgs:
            for i, c in enumerate(w['canonical_calls']):
                if msgs[0] in [v for v in (c.get('args') or {}).values() if isinstance(v, str)]:
                    first_msg = i
                    break
        keys, every = set(), set()
        fact_keys(w['canonical_observations'][:first_msg], keys)
        fact_keys(w['canonical_observations'], every)
        needs = STORE.tasks[task].get('hidden_needs') or []
        for need in needs:
            needs_on[arm]['held-back needs'] += 1
            needs_on[arm]['on a key read before the plan: ' + klass(need['field'], keys)] += 1
            needs_on[arm]['on a key read in the episode: ' + klass(need['field'], every)] += 1
        ask = [p for p in (plan.get('ask') or []) if isinstance(p, dict)]
        seen_own = top_own = False
        for place, p in enumerate(ask, 1):
            label = cut(p.get('label'))
            if not label or len(label.split()) > 5:
                picks[arm]['picks dropped by the code (empty or over five words)'] += 1
                continue
            k = klass(label, keys)
            hinted = bool(str(p.get('hint') or '').strip())
            picks[arm]['picks'] += 1
            picks[arm][k] += 1
            picks[arm]['hinted'] += hinted
            picks[arm][k + ', hinted'] += hinted
            if k == 'own':
                seen_own = True
                top_own |= place <= 3
                lane = [plain(x) for x in (plan.get('lanes') or {}).get('1', [])]
                names_need = any(RW.SubjectShopper._names(label, need) != 'none' for need in needs)
                own_rows[arm].append((task, label, str(p.get('hint') or '')[:60], place, (lane.index(plain(label)) + 1) if plain(label) in lane else 0, names_need, cell, seed))
        picks[arm]['episodes with an own-named pick'] += seen_own
        picks[arm]['episodes with an own-named pick in the first three'] += top_own
        log = {e.get('message_index'): e.get('kind') for e in w.get('shopper_log') or []}
        for i, q in enumerate(msgs):
            labels = RW.listed_properties(q)
            if not labels:
                asked[arm]['no property read']['questions'] += 1
                continue
            reply = (w.get('replies') or [''] * len(msgs))[i]
            revealed = False
            for need in needs:
                texts = {need.get('reveal', '')} | set((need.get('reveals') or {}).keys())
                value = str(need.get('value') or '').lower()
                revealed |= reply in texts or bool(value and value in str(reply).lower())
            kind = log.get(i)
            outcome = 'reveal' if revealed else 'pacing' if kind == 'pacing' else 'confused' if kind == 'confused' else 'no preference'
            k = klass(labels[0], keys)
            asked[arm][k]['questions'] += 1
            asked[arm][k][outcome] += 1
            asked[arm][k]['alone'] += len(labels) == 1
            if any(RW.SubjectShopper._names(labels[0], need) != 'none' for need in needs):
                asked[arm][k]['names a held-back need'] += 1

for arm in arms:
    c = picks[arm]
    n = max(c['picks'], 1)
    print(f'=== {arm}: {episodes[arm]} one-item episodes with a plan ({c["episodes without a plan"]} without) ===')
    print(f'planner picks {c["picks"]} ({c["picks"] / max(episodes[arm], 1):.1f} per episode); dropped by the code {c["picks dropped by the code (empty or over five words)"]}')
    for k in ('listed', 'near', 'own'):
        print(f'   {k:7s} {c[k]:5d} ({c[k] / n:5.1%})   with a hint text {c[k + ", hinted"]:4d}')
    print(f'   episodes with an own-named pick {c["episodes with an own-named pick"]} ({c["episodes with an own-named pick"] / max(episodes[arm], 1):.0%}); in the first three picks {c["episodes with an own-named pick in the first three"]}')
    no = needs_on[arm]
    print(f'held-back needs {no["held-back needs"]}: ' + '; '.join(f'{k} {v}' for k, v in sorted(no.items()) if k != 'held-back needs'))
    print('first-listed property of each question, by class:   questions   alone   names a held-back need   reveal   no preference   pacing   confused')
    for k in ('listed', 'near', 'own', 'no property read'):
        a = asked[arm][k]
        if a['questions']:
            print(f'   {k:17s} {a["questions"]:5d}   {a["alone"]:5d}   {a["names a held-back need"]:5d}   {a["reveal"]:5d}   {a["no preference"]:5d}   {a["pacing"]:5d}   {a["confused"]:5d}')
    tally = collections.Counter((label.lower(), task) for task, label, *_ in own_rows[arm])
    print(f'own-named picks: {len(own_rows[arm])}; distinct (label, task) {len(tally)}; picks that name a held-back need {sum(1 for r in own_rows[arm] if r[5])}; in the lane\'s first eight {sum(1 for r in own_rows[arm] if r[4])}')
    for (label, task), count in tally.most_common(40):
        rows = [r for r in own_rows[arm] if r[1].lower() == label and r[0] == task]
        places = sorted(r[3] for r in rows)
        lanes = sorted(r[4] for r in rows)
        print(f'   {count:3d}x  {task}  {label!r:38s} hint {rows[0][2]!r:44s} pick place {places[0]}-{places[-1]}  lane place {lanes[0]}-{lanes[-1]}  names a need: {rows[0][5]}')
    print()
