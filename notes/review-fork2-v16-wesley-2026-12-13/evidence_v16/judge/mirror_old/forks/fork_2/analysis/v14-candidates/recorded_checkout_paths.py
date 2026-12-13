"""v14 candidates 1-2, measured on fork_2's own recorded paid runs (forks/fork_2/eval/run*/events, episodes.jsonl).

For every recorded episode:
- **Candidate 1 (negative review kept in force).** A `check` event with ok false, then the episode ordered exactly
  the cart that check judged. The episode's verdict tells whether holding that order would have mattered:
  - a correct order means a hold would have cost a right purchase;
  - a wrong order means a hold could have helped.
- **Candidate 2 (`pick_swap`, `silent_hold`).** Episodes with a `pick_swap` or `silent_search` event that moved a
  line, by the episode's verdict.

Single-task replica runs give one verdict per episode. Basket runs give one per goal, and an episode counts as
correct only when every goal is correct.

Usage: python3 -I recorded_checkout_paths.py   (from the repository root)
"""
import collections
import glob
import json
import os

ROOT = 'forks/fork_2/eval'


def verdict_of(ep):
    v = ep.get('verdict')
    if isinstance(v, str):
        return v
    if isinstance(v, dict):
        if v.get('details') and isinstance(v['details'], list) and isinstance(v['details'][0], dict) and 'parts' in v['details'][0]:
            parts = [p.get('category') for d in v['details'] for p in d.get('parts') or []]
            return 'correct' if parts and all(p == 'correct' for p in parts) else ('declined' if not parts else 'wrong')
        return v.get('category') or ('correct' if v.get('correct') else 'wrong')
    return str(v)


def ordered_ids(ep):
    ids = set()
    for o in ep.get('orders') or []:
        for line in o.get('lines') or []:
            if (line.get('how_many') or line.get('quantity') or 1) > 0:
                ids.add(line.get('id') or line.get('item_id'))
    return ids


def slot_agents(run):
    try:
        plan = json.load(open(f'{run}/plan.json'))
    except (OSError, ValueError):
        return {}
    return {slot: os.path.basename(art[0]) for slot, art in (plan.get('artifacts') or {}).items()}


def problem_class(text):
    t = text.lower()
    if 'cheap' in t or 'lower price' in t or 'costs less' in t:
        return 'cheaper listing'
    if 'not state' in t or 'never state' in t or 'no ' in t and 'attribute' in t or 'does not list' in t or 'unstated' in t or 'not stated' in t:
        return 'requirement not stated'
    if 'quantity' in t or 'units' in t or 'how many' in t:
        return 'quantity'
    if 'stock' in t:
        return 'stock'
    return 'other'


def main():
    c1 = collections.Counter()
    by_agent = collections.Counter()
    by_class = collections.Counter()
    c1_examples = []
    c2 = collections.Counter()
    runs = sorted(glob.glob(f'{ROOT}/run*'))
    for run in runs:
        epath = f'{run}/episodes.jsonl'
        if not os.path.exists(epath):
            continue
        agents = slot_agents(run)
        for line in open(epath):
            ep = json.loads(line)
            agent = agents.get(ep.get('slot'), '?')
            name = ep.get('episode', '')
            files = glob.glob(f"{run}/events/{name.replace(':', '-')}*.json")
            if not files:
                continue
            ev = json.load(open(files[0]))
            tr = ev if isinstance(ev, list) else ev.get('trace') or []
            verdict = verdict_of(ep)
            good = verdict == 'correct'
            bought = ordered_ids(ep)
            neg_events = [e for e in tr if e.get('kind') == 'check' and isinstance(e.get('got'), dict)
                          and str(e['got'].get('ok')).lower() == 'false']
            negatives = [set(e.get('cart') or []) for e in neg_events]
            if negatives:
                c1['episodes with a negative check'] += 1
                if bought and any(n == bought for n in negatives):
                    key = 'same cart ordered after a negative check: ' + ('correct' if good else 'wrong')
                    c1[key] += 1
                    by_agent[(agent, 'correct' if good else 'wrong')] += 1
                    last = [e for e in neg_events if set(e.get('cart') or []) == bought][-1]
                    probs = [str(p) for p in last['got'].get('problems') or []]
                    by_class[(problem_class(probs[0]) if probs else 'no text', 'correct' if good else 'wrong')] += 1
                    if len(c1_examples) < 12:
                        c1_examples.append((os.path.basename(run), agent, name.split(':')[-1][:40], verdict))
            for kind in ('pick_swap', 'silent_search'):
                moved = [e for e in tr if e.get('kind') == kind and e.get('moved')]
                if moved:
                    c2[(kind, 'moved', 'correct' if good else 'wrong')] += 1
                fired = [e for e in tr if e.get('kind') == kind]
                if fired and not moved:
                    c2[(kind, 'fired, no move', 'correct' if good else 'wrong')] += 1
    print(f'recorded runs: {len(runs)}')
    print('candidate 1:', dict(c1))
    for x in c1_examples:
        print('   ', x)
    print('candidate 1 by agent:')
    for k, v in sorted(by_agent.items()):
        print('   ', k, v)
    print('candidate 1 by the first problem of the last negative check on the bought cart:')
    for k, v in sorted(by_class.items()):
        print('   ', k, v)
    print('candidate 2:')
    for k, v in sorted(c2.items()):
        print('   ', k, v)


if __name__ == '__main__':
    main()
