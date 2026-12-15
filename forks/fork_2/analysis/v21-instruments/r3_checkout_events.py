"""R3 of the v21 plan: refused checkouts in races 51-54, measured for the replica's checkout events (I10).

A refused checkout in these races answers with the store's usual success flag *and* a `refusal` list of one or more
shopper messages (engine51 reads the `refusal` key first). For each race, with the roles of roles<RACE>.json:
  - runs with a checkout call; runs with a refused checkout; how many refusals a run gets; whether the run's first
    checkout call is the refused one;
  - the grounds, one per message, by wording: stock (the line is gone), budget (a new amount to spend; up or down by
    the wording), price (the suggestion became dearer), drop (a requirement no longer matters), other;
  - how many messages a refusal carries, and which grounds come together;
  - what the run did next (another checkout accepted; with another cart; the run passed), for all agents;
  - every distinct message with its ground, so the classifier can be read (out/r3_messages<RACE>.txt).
Read-only.

usage: python3 -I -B r3_checkout_events.py REPO_ROOT WORK_ROOT RACE [RACE ...]   (WORK_ROOT holds v21-replay<RACE>/)
"""
import collections
import os
import pickle
import re
import sys

sys.dont_write_bytecode = True
root, work_root = sys.argv[1], sys.argv[2]
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, 'replay'))
sys.path.insert(0, os.path.join(root, 'forks/fork_2/analysis/e2-judge/replay'))
import engine51 as E  # noqa: E402
import roles_v21 as R  # noqa: E402

GROUNDS = [
    # a new amount to spend: every such message names a figure (no other ground does in races 51-54)
    ('budget', re.compile(r"\b\d{2,}[\d,.]*\b", re.I)),
    ('price', re.compile(r"gone up|dearer|more expensive|pricier|hike|raised|crept upward|marked higher|asks more money|"
                         r"(?:amount|money|price|sticker|dollar|cost|charge)\b.{0,40}\b(?:altered|not the same|moved|tweaked|different|"
                         r"changed|risen|rose|jumped|climbed|went up|up since|gone up)|costs different money|marked differently", re.I)),
    ('stock', re.compile(r"none left|no more|sold out|out of stock|\bgone\b|bare|bought the last|the last of|taken the final|zero left|"
                         r"run dry|nothing left|vanished|snapped up|all out|stockroom|warehouse|unobtainable|unavailable|"
                         r"disappeared|grabbed the lot", re.I)),
    ('drop', re.compile(r"no need to worry about|can go in the bin|let (?:it )?go|let go of|no longer (?:a requirement|matters|need)|"
                        r"forget (?:about )?the|drop \w+ from|drop the|not fussed|doesn'?t matter|was being (?:a bit )?precious|"
                        r"\baside\b|to one side|release \w+|leave \w+(?: \w+)? off|\bcan go\b|stop filtering|fuss(?:ed)? over|"
                        r"don'?t trouble yourself|loosen(?:ed)? up|off the (?:list|checklist)|widen the net|further afield", re.I)),
]
UP = re.compile(r"good news|topped up|more room|refund|raise|bonus|extra|up to|can now spend more|increased", re.I)


def ground(text):
    for name, rx in GROUNDS:
        if rx.search(text):
            if name == 'budget':
                return 'budget up' if UP.search(text) else 'budget down'
            return name
    return 'other'


for race in [int(r) for r in sys.argv[3:]]:
    work = os.path.join(work_root, f'v21-replay{race}')
    eps = pickle.load(open(os.path.join(work, f'eps{race}.pkl'), 'rb'))
    R.load(E, os.path.join(work, f'roles{race}.json'))
    runs = collections.Counter()
    per_run = collections.Counter()
    grounds = collections.Counter()
    sizes = collections.Counter()
    combos = collections.Counter()
    first = collections.Counter()
    after = collections.Counter()
    by_world = collections.defaultdict(collections.Counter)
    msgs = collections.Counter()
    for e in eps:
        b = e['body']
        if not b:
            continue
        calls = E.calls_of(b)
        buys = [k for k, c in enumerate(calls) if c['role'] == 'buy']
        if not buys:
            continue
        runs['with a checkout call'] += 1
        by_world[b.get('family')]['with a checkout call'] += 1
        refused = [k for k in buys if R.classify(E, calls[k]['obs']) == 'refused']
        if not refused:
            continue
        runs['with a refused checkout'] += 1
        by_world[b.get('family')]['with a refused checkout'] += 1
        per_run[len(refused)] += 1
        first['the first checkout call refused' if refused[0] == buys[0] else 'a later checkout call refused'] += 1
        for k in refused:
            o = E.unwrap(calls[k]['obs'])
            texts = o.get('refusal') if isinstance(o, dict) else None
            texts = texts if isinstance(texts, list) else [texts] if isinstance(texts, str) else []
            texts = [t for t in texts if isinstance(t, str)]
            sizes[len(texts)] += 1
            gs = [ground(t) for t in texts]
            combos[tuple(sorted(set(gs)))] += 1
            for t, g in zip(texts, gs):
                grounds[g] += 1
                msgs[(g, t)] += 1
        k0 = refused[0]
        later = [k for k in buys if k > k0 and R.classify(E, calls[k]['obs']) == 'accepted']
        if later:
            after['then an accepted checkout'] += 1
            if E.cart_at(calls, later[-1]) != E.cart_at(calls, k0):
                after['... with another cart'] += 1
        if b.get('passed'):
            after['the run passed'] += 1
    n = runs['with a checkout call']
    print(f"race {race}: runs with a checkout call {n}; with a refused checkout {runs['with a refused checkout']} "
          f"({runs['with a refused checkout'] / n:.1%}); refusals a run {dict(sorted(per_run.items()))}; {dict(first)}")
    for w, c in sorted(by_world.items()):
        print(f"   world {w}: {c['with a refused checkout']} of {c['with a checkout call']} ({c['with a refused checkout'] / max(1, c['with a checkout call']):.1%})")
    total = sum(grounds.values())
    print(f"   grounds of {total} messages: " + ', '.join(f'{g} {v} ({v / total:.0%})' for g, v in grounds.most_common()))
    print(f"   messages a refusal: {dict(sorted(sizes.items()))}; grounds together: {dict(combos.most_common(8))}")
    print(f"   after the first refusal: {dict(after)}")
    with open(os.path.join(HERE, 'out', f'r3_messages{race}.txt'), 'w') as f:
        for (g, t), v in sorted(msgs.items(), key=lambda kv: (kv[0][0], -kv[1])):
            f.write(f'{g}\t{v}\t{t}\n')
