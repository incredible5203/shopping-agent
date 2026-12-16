"""Failed orders after hearing, part 3: what happens to the other properties of a question the shopper asks to pace.

Some shoppers answer a question that names several properties with a pacing reply ("Pace me a little, please, and
tackle just the first bit", "Hit me with just the opening topic first, and we'll move to the next after"). Such a
reply states nothing and spends one of the run's few messages. This reads, races 50-54 (the builder's v21 replay
folders; read only), for `train`, the source and the best five:
  - **the pacing replies of each race**: a reply the reveal parse does not read as a requirement and whose words ask
    for one question at a time (PACING below). Every reply so classified is printed with its count, to be checked by
    eye; the pipeline's reply lists do not separate pacing from other replies;
  - **for each question answered so**: its first property and its deferred ones (the second on), and whether a later
    question of the run named each deferred property again;
  - **whether a deferred property never named again was held back on that task** (any run's reply stated a requirement
    on it, `ref` reveals included) and never heard by this run; how such runs ended, and how often the other agents'
    runs of the same task passed (all runs of the race on that task, the run's own agent left out).
A question is "What A, B or C would you like / do you want ... for the X?" (also "Which ..."); other forms are not
counted.

usage: python3 -I -B f3_pacing.py REPO_ROOT WORK_ROOT RACE [RACE ...]
"""
import collections
import os
import pickle
import re
import sys

sys.dont_write_bytecode = True
root, work_root = sys.argv[1], sys.argv[2]
sys.path.insert(0, os.path.join(root, 'forks/fork_2/analysis/v21-instruments/replay'))
sys.path.insert(0, os.path.join(root, 'forks/fork_2/analysis/e2-judge/replay'))
import engine51 as E  # noqa: E402
import roles_v21 as R  # noqa: E402

GROUPS = ('train', 'sasu_v8', 'best five')
QUESTION = re.compile(r'^\s*(?:what|which)\s+(.+?)\s+(?:would you like|do you want|would you prefer|do you need)\b', re.I)
PACING = re.compile(r"\b(one (?:at a time|query|question|topic|subject|matter|point|thing|enquiry|per)|lone question|"
                    r"(?:single|solo) (?:question|query|matter|item|point|topic|thing)|apiece|at a time|"
                    r"the first(?: bit| part| matter| question| one| topic| of those| only)|the first(?=[,.] )|"
                    r"(?:ask|do|pick|give me|raise)(?: me)?(?: just| only)? the (?:first|most important)|opening topic|"
                    r"on its own|its own turn|each as it comes|answer each|in order and|"
                    r"in turns?\b|single file|in sequence|separately|separate (?:your|the|these|those) questions|"
                    r"split (?:that|those|them|it)|break (?:those|them|that|it) up|one by one|smaller helpings|"
                    r"space out|spacing (?:those|them|it) out|between questions|"
                    r"too many questions|questions? (?:at once|in one go|all together)|in one go|piling|stacking|"
                    r"don't stack|the top one|pace me|"
                    r"hold the rest|leave the rest|hold back the others|keep the others|the others (?:for|until) later|"
                    r"then the (?:next|second|rest|others)|the next after|before the next|before moving on|"
                    r"(?:ask|only)(?: me)?(?: only| just)? (?:about )?the next (?:thing|bit|one|question))", re.I)


def props_of(text):
    m = QUESTION.match(text or '')
    if not m:
        return []
    return [p.strip().lower() for p in re.split(r',\s*|\s+or\s+', m.group(1)) if p.strip()]


def text_of(args):
    return ' '.join(str(v) for v in (args or {}).values() if isinstance(v, str))


def reply_of(x):
    obs = E.unwrap(x['obs'])
    reply = obs.get('value') if isinstance(obs, dict) else obs
    return reply if isinstance(reply, str) else ''


rows = []
for race in [int(r) for r in sys.argv[3:]]:
    work = os.path.join(work_root, f'v21-replay{race}')
    eps = pickle.load(open(os.path.join(work, f'eps{race}.pkl'), 'rb'))
    R.load(E, os.path.join(work, f'roles{race}.json'))
    _, parsed, _ = pickle.load(open(os.path.join(work, f'parsed{race}.pkl'), 'rb'))
    passes = collections.Counter(e['agent'] for e in eps if e['body'] and e['body'].get('passed'))
    best = {a for a, _ in sorted(((a, n) for a, n in passes.items() if a not in ('train', 'sasu_v8')), key=lambda x: -x[1])[:5]}
    held = collections.defaultdict(set)
    for (t, _), x in parsed.items():
        held[t].add(str(x.get('prop')).lower())
    task_runs = collections.defaultdict(list)
    for e in eps:
        if e['body']:
            task_runs[e['body']['task_id']].append((e['agent'], bool(e['body'].get('passed'))))
    # the pacing replies of this race, from every agent's runs
    seen = collections.Counter()
    for e in eps:
        b = e['body']
        if not b:
            continue
        for x in E.calls_of(b):
            reply = reply_of(x) if x['role'] == 'ask' else ''
            if reply and not parsed.get((b['task_id'], reply)) and PACING.search(reply):
                seen[reply] += 1
    pacing = set(seen)
    print(f'race {race}: {len(pacing)} reply texts read as pacing ({sum(seen.values())} replies):')
    for reply, n in seen.most_common():
        print(f'   {n:4d} {reply}')
    for e in eps:
        b = e['body']
        if not b:
            continue
        group = 'train' if e['agent'] == 'train' else 'sasu_v8' if e['agent'] == 'sasu_v8' else 'best five' if e['agent'] in best else None
        if not group:
            continue
        t = b['task_id']
        asks = [x for x in E.calls_of(b) if x['role'] == 'ask']
        heard = set()
        for x in asks:
            p = parsed.get((t, reply_of(x)))
            if p:
                heard.add(str(p.get('prop')).lower())
        events = []
        for n, x in enumerate(asks):
            named = props_of(text_of(x['args']))
            if len(named) < 2 or reply_of(x) not in pacing:
                continue
            later = ' '.join(text_of(y['args']).lower() for y in asks[n + 1:])
            deferred = named[1:]
            dropped = [p for p in deferred if p not in later]
            lost = [p for p in dropped if p in held[t] and p not in heard]
            kept = [p for p in deferred if p not in dropped and p in held[t]]
            events.append((named[0], deferred, dropped, lost, kept))
        if b.get('passed'):
            end = 'passed'
        elif b.get('failure_category') == 'process_requirement_missed':
            end = 'process miss'
        else:
            end = 'other failure'
        others = [won for agent, won in task_runs[t] if agent != e['agent']]
        rows.append({'race': race, 'group': group, 'task': t, 'events': events, 'end': end, 'messages': len(asks),
                     'others': sum(others) / len(others) if others else 0.0})
    del eps

pickle.dump(rows, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'out', 'f3_rows.pkl'), 'wb'))
print()
print('Runs of races ' + ', '.join(sys.argv[3:]) + ' (best five: totals)')
for g in GROUPS:
    rs = [r for r in rows if r['group'] == g]
    paced = [r for r in rs if r['events']]
    ev = [x for r in paced for x in r['events']]
    deferred = sum(len(x[1]) for x in ev)
    dropped = sum(len(x[2]) for x in ev)
    lost = [r for r in paced if any(x[3] for x in r['events'])]
    print(f'   {g:9s} runs {len(rs):5d}; runs with a paced question {len(paced):4d} ({len(paced) / max(1, len(rs)):.0%}); paced questions {len(ev)}; '
          f'deferred properties {deferred}, never named again {dropped} ({dropped / max(1, deferred):.0%})')
    print(f'      runs where a dropped property was held back on the task and never heard: {len(lost)}; how they ended: '
          + ', '.join(f'{k} {v}' for k, v in collections.Counter(r['end'] for r in lost).most_common())
          + f'; the other agents passed those tasks at {sum(r["others"] for r in lost) / max(1, len(lost)):.0%} (sum {sum(r["others"] for r in lost):.1f})')
    others = [r for r in paced if not any(x[3] for x in r['events'])]
    print(f'      the other paced runs ({len(others)}) ended: ' + ', '.join(f'{k} {v}' for k, v in collections.Counter(r['end'] for r in others).most_common()))
    by_race = collections.Counter(r['race'] for r in lost)
    print('      by race: ' + ', '.join(f'{k}: {v}' for k, v in sorted(by_race.items())))
    kept = [r for r in paced if any(x[4] for x in r['events']) and not any(x[3] for x in r['events'])]
    print(f'      runs that named a held-back deferred property again (and dropped none): {len(kept)}; how they ended: '
          + ', '.join(f'{k} {v}' for k, v in collections.Counter(r['end'] for r in kept).most_common())
          + f'; the other agents passed those tasks at {sum(r["others"] for r in kept) / max(1, len(kept)):.0%}')
