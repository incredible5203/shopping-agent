"""Failed orders after hearing, part 4: the evidence for the claims of sections 2 and 4 that f1_cases.py does not print.

Added by the builder session (Anthony's) when it finished this record on the user's instruction. Read only: the
builder's v21 replay folders for race 54.
  - t-9dc0b865b9: the questions and replies of `train`'s other run (5DZsey) and of the source's runs;
  - t-077611ada1: `train`'s and the source's RAM queries, with how many pages each reached; and what the listings' own
    pages (open replies) of the ordered RAM (p-0386fcb3a214) and of the passing RAM (p-0426aa472e85) state;
  - t-2233597b60: the step of each of `train`'s calls from its "plug type us speaker" search on, with how many listings
    each search returned;
  - t-0754c1a2ff: what the pages of the phone `train` ordered (p-072ca7454b87) state about the display size.

usage: python3 -I -B f4_checks.py REPO_ROOT WORK_ROOT
"""
import json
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

race = 54
work = os.path.join(work_root, f'v21-replay{race}')
eps = pickle.load(open(os.path.join(work, f'eps{race}.pkl'), 'rb'))
R.load(E, os.path.join(work, f'roles{race}.json'))


def reply_of(x):
    obs = E.unwrap(x['obs'])
    reply = obs.get('value') if isinstance(obs, dict) else obs
    return reply if isinstance(reply, str) else ''


def runs(task, agents):
    for e in eps:
        b = e['body']
        if b and b['task_id'] == task and e['agent'] in agents:
            yield e, b, E.calls_of(b)


def rows_in(obs):
    """The number of listing ids a search reply holds."""
    return len(set(re.findall(r'p-[0-9a-f]{12}', json.dumps(obs))))


def facts(task, ident, pattern):
    """Fragments around `pattern` in every open or compare reply of the task's runs that name the listing."""
    seen = set()
    for _, _, calls in runs(task, {e['agent'] for e in eps}):
        for x in calls:
            if x['role'] not in ('open', 'compare') or x['obs'] is None:
                continue
            text = json.dumps(x['obs'], ensure_ascii=False)
            at = text.find(ident)
            if at < 0:
                continue
            part = text[at:at + 2500]
            nxt = re.search(r'p-[0-9a-f]{12}', part[15:])
            part = part[:15 + nxt.start()] if nxt else part
            for m in re.finditer(pattern, part, re.I):
                seen.add(part[max(0, m.start() - 60):m.end() + 60].replace('\\n', ' '))
    return sorted(seen)


print('=== t-9dc0b865b9: the other runs\' questions')
for e, b, calls in runs('t-9dc0b865b9', {'train', 'sasu_v8'}):
    print(f'   {e["agent"]} {e["val"][:6]}: passed {b.get("passed")}, {b.get("failure_category")}')
    for x in calls:
        if x['role'] == 'ask':
            ask = ' '.join(str(v) for v in x['args'].values() if isinstance(v, str))[:110]
            print(f'      {x["step"]:3d} asks: {ask}')
            print(f'          reply: {reply_of(x)[:110]}')

print('=== t-077611ada1: RAM queries and the pages reached')
for e, b, calls in runs('t-077611ada1', {'train', 'sasu_v8'}):
    pages = {}
    for x in calls:
        if x['role'] in ('search', 'browse'):
            args = dict(x['args'] or {})
            text = next((str(v) for k, v in args.items() if isinstance(v, str) and not re.match(r'^\d+$', str(v))), '')
            if re.search(r'ram|ddr', text, re.I):
                pages[text] = pages.get(text, 0) + 1
    print(f'   {e["agent"]} {e["val"][:6]} (passed {b.get("passed")}): ' + '; '.join(f'"{q}" {n} page(s)' for q, n in pages.items()))
for ident in ('p-0386fcb3a214', 'p-0426aa472e85'):
    page = next((E.unwrap(x['obs']) for _, _, calls in runs('t-077611ada1', {e['agent'] for e in eps}) for x in calls
                 if x['role'] == 'open' and ident in json.dumps(x['args']) and isinstance(E.unwrap(x['obs']), dict)), None)
    f = (page or {}).get('facts') or {}
    keys = ('capacity', 'memory-type', 'form-factor', 'speed', 'warranty-period', 'warranty-type')
    print(f'   {ident} (its own page): price {(page or {}).get("amount")}; ' + '; '.join(f'{k} {f.get(k)}' for k in keys))

print('=== t-2233597b60: train\'s last calls, from its "plug type us speaker" search on')
for e, b, calls in runs('t-2233597b60', {'train'}):
    start = next((n for n, x in enumerate(calls) if 'plug type us' in json.dumps(x['args']).lower()), None)
    if start is None:
        continue
    print(f'   train {e["val"][:6]}: {b.get("step_count")} steps, {b.get("termination_code")}')
    for x in calls[start:]:
        extra = f', listings in the reply {rows_in(x["obs"])}' if x['role'] in ('search', 'browse') else ''
        print(f'      step {x["step"]:3d} {x["role"]} {json.dumps(x["args"], ensure_ascii=False)[:80]}{extra}')

print('=== t-0754c1a2ff: the ordered phone\'s display size')
print('   p-072ca7454b87: ' + ' | '.join(facts('t-0754c1a2ff', 'p-072ca7454b87', r'display|screen|inch')[:6]))
