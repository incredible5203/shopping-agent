"""Where agents put a stated price limit on race tasks of several items, read from the search tool's price cap.

For finding F2 of the v18 review (f2-root-cause.md). Race request texts are not public, so how a race request
words a price limit cannot be read. One world of race 53 has a search tool with a price-cap argument, and every
agent's calls are public: a limit the request states shows up as the same cap in many agents' searches, on the
searches for the item it belongs to. (Caps that are one below a listing's price come from hunts for a cheaper
listing; they are told apart here by being round: a multiple of 50.)

Prints, for every task of two items or more in that world with a round cap that at least MIN agents used:
the cap, how many agents used it, the searches (aisle or words) all agents put it on, and the same for each run of
the two agents named. A limit misread as the whole order's would show as that cap on the searches of other items.

usage: python3 -I -B race_price_caps.py HARVEST_RAW SIZES_JSON WORLD_PREFIX TOOL CAP_ARGUMENT [--min 8] [--agents train,sasu_v8]
"""
import collections
import gzip
import json
import os
import sys

sys.dont_write_bytecode = True
args = sys.argv[1:]


def take(flag, default):
    if flag in args:
        i = args.index(flag)
        value = args[i + 1]
        del args[i:i + 2]
        return value
    return default


least = int(take('--min', '8'))
named = take('--agents', 'train,sasu_v8').split(',')
raw, sizes, world, tool, cap_arg = args[:5]
size = json.load(open(sizes))['size']
bodies = collections.defaultdict(list)
for a in json.load(open(raw.rstrip('/') + '/race-selection.json'))['agents']:
    path = f"{raw}/race/{a['race_id']}/{a['agent_version_id']}/problems.json.gz"
    if not os.path.exists(path):
        continue
    for g in json.load(gzip.open(path))['body'].get('generated_results') or []:
        for it in g['items']['items']:
            e = it.get('episode_result_id')
            f = f"{raw}/feedback/{e[:2]}/{e}.json.gz" if e else ''
            if e and os.path.exists(f):
                b = json.load(gzip.open(f))['body']
                if str(b.get('family')).startswith(world):
                    bodies[b['task_id']].append((a['agent_name'], b))


def capped(b):
    out = []
    for st in b.get('interaction') or []:
        for c in st.get('calls') or []:
            call = c.get('args') or {}
            if c.get('tool_name') == tool and isinstance(call.get(cap_arg), (int, float)) and call[cap_arg] > 0:
                words = next((str(v) for k, v in sorted(call.items()) if isinstance(v, str) and k != 'Way' and not str(v).startswith('galo')), '')
                out.append((call[cap_arg], words[:36]))
    return out


agents = {a for rs in bodies.values() for a, _ in rs}
print(f'world {world}: {len(bodies)} tasks, {len(agents)} agents; a stated limit is taken to be a round cap (a multiple of 50) that at least {least} agents used')
tasks_with = runs = 0
for t in sorted(bodies, key=lambda t: (size.get(t, 0), t)):
    if size.get(t, 0) < 2:
        continue
    users = collections.defaultdict(set)
    for agent, b in bodies[t]:
        for cap, _ in capped(b):
            users[cap].add(agent)
    stated = sorted(c for c, who in users.items() if c % 50 == 0 and len(who) >= least)
    if not stated:
        continue
    tasks_with += 1
    print(f'\n{t} ({size[t]} items): ' + ', '.join(f'{c} (used by {len(users[c])} of {len(agents)} agents)' for c in stated))
    where = collections.Counter(w for _, b in bodies[t] for cap, w in capped(b) if cap in stated)
    print('   all agents put it on: ' + '; '.join(f'{w} x{n}' for w, n in where.most_common(5)))
    for agent in named:
        for name, b in bodies[t]:
            if name == agent:
                runs += agent == named[0]
                mine = collections.Counter(w for cap, w in capped(b) if cap in stated)
                end = 'passed' if b.get('passed') else f"{b.get('termination_code')}, {b.get('failure_category')}"
                print(f"   {agent:8s} {end:42s} put it on: " + ('; '.join(f'{w} x{n}' for w, n in mine.most_common(5)) or 'no search'))
print(f'\ntasks of two items or more with such a limit: {tasks_with}; runs of {named[0]} on them: {runs}')
