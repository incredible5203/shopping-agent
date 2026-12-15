"""v21's consent reader (`CartGate.reply_holds`, C2's veto2) on every shopper reply of races 49-54, and the shapes of
the message tool's replies (for `note_reply`'s failed-delivery test).

For the v21 review. In v21 a reply holds the order (the basket is recorded as refused by the shopper, and no checkout
of it follows) when `reply_holds` returns text. v21 reads it on more replies than v20 did: on every reply to a message
sent inside the order gate, and on the code's own approval question. The builder's R2 read it on the 185
approval-like questions of races 49-54 and found that it holds none. This reads it on every reply to every message any
agent sent, which is a superset of the replies the order gate can meet, so that a holding wording can be seen at all,
with the agent's question beside it.

It also lists the keys of the message tool's replies, world by world: `note_reply` treats a reply as a failed
delivery only when it is a dict with a true `error` key (then v21 sends again while messages remain, and holds the
order when none remain).

The cart total that a condition with a figure is tested against is not known here, so each condition reply is read
twice: with the total unknown (v21 then holds) and with a total of 1,000 (cents); both are shown.

usage: python3 -I -B reply_reading.py REPO_ROOT WORK_ROOT AGENT_COPY RACE [RACE ...]
"""
import collections
import json
import os
import pickle
import sys

sys.dont_write_bytecode = True
root, work_root, agent = sys.argv[1], sys.argv[2], os.path.realpath(sys.argv[3])
races = [int(r) for r in sys.argv[4:]]
sys.path.insert(0, os.path.join(root, 'forks/fork_2/analysis/v21-instruments/replay'))
sys.path.insert(0, os.path.join(root, 'forks/fork_2/analysis/e2-judge/replay'))
import engine51 as E  # noqa: E402
import harness as H  # noqa: E402
import roles_v21 as R  # noqa: E402

m, _ = H.load(agent)


class Cart:
    def __init__(self, total):
        self.total = total

    def cart_total(self):
        return self.total


def holds(text, total):
    return m.CartGate.reply_holds(Cart(total), text)


replies = collections.Counter()
asked = {}
shapes = collections.defaultdict(collections.Counter)
errors = collections.Counter()
for race in races:
    work = os.path.join(work_root, f'v21-replay{race}')
    eps = pickle.load(open(os.path.join(work, f'eps{race}.pkl'), 'rb'))
    R.load(E, os.path.join(work, f'roles{race}.json'))
    for e in eps:
        b = e['body']
        if not b:
            continue
        number = 0
        for c in E.calls_of(b):
            if c['role'] != 'ask':
                continue
            number += 1
            obs = E.unwrap(c['obs'])
            if isinstance(obs, dict) and 'error' in obs:
                errors[(race, str(b.get('family'))[:10], e['agent'], str(obs.get('error'))[:60], number)] += 1
            shapes[(race, str(b.get('family'))[:10], c['tool'])][tuple(sorted(obs)) if isinstance(obs, dict) else type(obs).__name__] += 1
            text = obs.get('value') if isinstance(obs, dict) and isinstance(obs.get('value'), str) else (obs if isinstance(obs, str) else json.dumps(obs))
            question = ' '.join(str(v) for v in (c['args'] or {}).values() if isinstance(v, str))
            replies[(race, text)] += 1
            asked.setdefault((race, text), question)
    del eps

print('the message tool\'s replies, by world: keys of the reply (counts)')
for key, c in sorted(shapes.items()):
    print(f'   race {key[0]} {key[1]} {key[2]}: {dict(c.most_common(6))}')
print('\nmessage replies holding an error key: race, world, agent, the error, the message\'s number in its run (counts)')
for key, n in sorted(errors.items()):
    print(f'   {n:3d}  race {key[0]} {key[1]} {key[2]}: {key[3]!r}, message {key[4]}')
total = sum(replies.values())
held = {k: v for k, v in replies.items() if holds(k[1], 1000.0) or holds(k[1], None)}
print(f'\nreplies read: {total} ({len(replies)} distinct texts); held by reply_holds: {sum(held.values())} ({len(held)} distinct)')
for (race, text), n in sorted(held.items(), key=lambda kv: -kv[1]):
    a, b = bool(holds(text, None)), bool(holds(text, 1000.0))
    print(f'   {n:4d} race {race} [total unknown: {"hold" if a else "go"}; total 1000: {"hold" if b else "go"}] {text[:170]!r}')
    print(f'         to: {asked[(race, text)][:170]!r}')
