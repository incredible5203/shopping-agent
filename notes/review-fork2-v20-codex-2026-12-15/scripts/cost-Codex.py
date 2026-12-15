"""Read saved calls only. Run from fork_2 using python3 -I -B cost-Codex.py [run_parent].

Optional run_parent contains p1/ and p2/ under local-runs/anthony-2026-12-15.
The test loads only local fork candidates with the repository's offline stub.
"""
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
from types import SimpleNamespace

PARENT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path('/work/_tensor/oro/local-runs/anthony-2026-12-15')
LOAD = runpy.run_path('checks/finish.py', run_name='lib')['load']


def agent(version, digest):
    path = Path(f'agent_v{version}.py')
    assert sha256(path.read_bytes()).hexdigest() == digest
    return LOAD(str(path))[0]


V19 = agent(19, '23d81f9c26caa4abba3177b448acdafd4f2784c0a6c20f6b663b899f620e360c')
V20 = agent(20, '5bd97c54a80a862161c51296d7e0b44e52c813ed8b14dcf699e03772a1986b37')


def unmark(req):
    # Recover the string contents before _request inserted cache annotations.
    messages = []
    for msg in req['messages']:
        c = msg.get('content')
        if isinstance(c, list) and len(c) == 1 and c[0].get('type') == 'text':
            msg = dict(msg, content=c[0]['text'])
        messages.append(msg)
    return messages


def load_calls(folder):
    by_episode = defaultdict(list)
    with (folder / 'calls.jsonl').open() as f:
        for line in f:
            call = json.loads(line)
            by_episode[call['episode'].replace(':', '-', 1)].append(call)
    return by_episode


def pair(calls, row):
    # The first two calls can finish in a different order than they were billed.
    found = [i for i, c in enumerate(calls)
             if c['model'] == row['model'] and c['cost'] == row['usd']
             and c['response']['usage']['prompt_tokens'] == row['in']
             and c['response']['usage']['completion_tokens'] == row['out']]
    assert found and (len(found) == 1 or row['call'] != 'loop')
    return calls.pop(found[0])


def probe(old, new, msgs, paid):
    # Counterfactual. Keep everything fixed except the remaining budget.
    left = 0.0065
    results = []
    for ep in (old, new):
        original = ep.cost
        ep.cost = ep.limits.spend_hard - left
        results.append(ep.fits(V20.LIGHT, msgs, 'loop'))
        ep.cost = original
    prior = new.loop_paid
    new.loop_paid = 0
    new.cost = new.limits.spend_hard - left
    results.append(new.fits(V20.LIGHT, msgs, 'loop'))
    new.cost = original
    new.loop_paid = prior
    print(f'  With ${left} left, fits v19/v20/after clearing loop_paid = {results}. '
          f'At recorded charge the excess would be ${paid - left:.9f}.')
    assert results == [False, True, False]


def audit(name, dirs, n):
    assert len(dirs) == n
    counts, unlocked, peak = Counter(), set(), 0.0
    for folder in sorted(dirs):
        calls = load_calls(folder)
        for path in sorted((folder / 'events').glob('*.json')):
            events = json.loads(path.read_text())
            rows = next(e['model'] for e in reversed(events) if e['kind'] == 'calls')
            estimates = [e for i, e in enumerate(events) if e['kind'] == 'loop_guess'
                         and events[i + 1]['kind'] != 'spend_skip']
            episode_calls = calls.pop(path.stem)
            counts['episodes'] += 1
            counts['cuts'] += sum(e['kind'] == 'history_cut' for e in events)
            old, new = (m.Loom({'environment': {'binding': {}, 'policy_view':
                         {'tools': [], 'query': 'test', 'max_steps': 188}}}) for m in (V19, V20))
            for row in rows:
                counts['rows'] += 1
                c = pair(episode_calls, row)
                msgs, model, kind = unmark(c['request']), row['model'], row['call']
                if model == V20.LIGHT and kind == 'loop':
                    counts['loops'] += 1
                    full = old.call_guess(model, msgs, kind)
                    guess = new.call_guess(model, msgs, kind)
                    if guess < full:
                        logged = estimates.pop(0)
                        assert round(guess, 5) == logged['f']
                        assert round(full, 5) == logged.get('full', logged.get('v19'))
                        assert round(new.cost, 5) == logged['cost']
                        counts['reduced'] += 1
                        if new.cost + full > new.limits.spend_hard >= new.cost + guess:
                            counts['unlocked'] += 1
                            unlocked.add((folder, path.stem))
                        if row['usd'] > guess:
                            counts['over'] += 1
                            print(f'{folder.name} {path.stem}, call {c["call"]} at {row["at"]}s')
                            print(f'  v19={full:.12f}, v20={guess:.12f}, actual={row["usd"]:.9f}, '
                                  f'spent={new.cost:.9f}, headroom={new.limits.spend_hard - new.cost:.9f}')
                            probe(old, new, msgs, row['usd'])
                    else:
                        assert guess == full
                for ep in (old, new):
                    ep.note_usage(c['response'], model, SimpleNamespace(kind=kind), row, msgs)
            peak = max(peak, new.cost)
            assert not estimates and not episode_calls and old.cost == new.cost
        assert not calls
    print(f"{name} across {counts['episodes']} episodes, {counts['rows']} calls "
          f"and {counts['loops']} light loops. Above F {counts['over']}/{counts['reduced']}. "
          f"F unlocked {counts['unlocked']} calls across {len(unlocked)} episodes. "
          f"History cuts {counts['cuts']}. Peak spend ${peak:.9f}.")


if __name__ == '__main__':
    audit('P1 K6 and KP6', list((PARENT / 'p1').glob('*-v19f-s?')), 8)
    audit('P2 K6 and KP6', [p for p in (PARENT / 'p2').glob('*-v20-s?') if not p.name.startswith('KL')], 8)
    audit('P2 KL6', list((PARENT / 'p2').glob('KL6-v20-s?')), 4)
    audit('P2 smoke', list(Path('eval').glob('run8[23]-f2v20-*')), 2)
