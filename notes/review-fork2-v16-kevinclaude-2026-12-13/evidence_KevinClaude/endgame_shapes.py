"""Find the second endgame shape in races 50-52, for train and sasu_v8, in whole-cart worlds:
  S2-empty-then-decline: a cart write holding lines, then a cart write emptying the cart, then a decline, with no
  cart write holding lines after it.
Also counts no_final_order runs. (D1's swap-and-revert shape is listed by endgame_runs.py.)
Run: python3 -I -B endgame_shapes.py <harvest root>
"""
import gzip, json, os, sys, collections

ROOT = sys.argv[1]
RACES = {
    'race50': ('race50-2026-12-11', 'raw', 'raw'),
    'race51': ('race51-2026-12-12', 'raw', 'raw'),
    'race52': ('race52-2026-12-13', 'raw2', 'raw2'),
}
AGENTS = {'06b18422-cab0-7988-8000-c61201e76116': 'sasu_v8',
          '06b1a93e-1129-7e5d-8000-8f587de472cd': 'train_v1',
          '06b1c18e-4993-77b8-8000-9f3b3fb20d6a': 'train_v2',
          '06b1d546-b2a6-7e6d-8000-5092ead76fef': 'train_v3'}


def cart_lines(args):
    """Return the list of picks if this looks like a whole-cart write, else None."""
    if not isinstance(args, dict) or len(args) != 1:
        return None
    (v,) = args.values()
    if isinstance(v, list) and all(isinstance(x, dict) for x in v):
        return v
    return None


def is_decline(args):
    return isinstance(args, dict) and any(isinstance(v, str) and v.strip().lower() in ('no_order', 'decline', 'none', 'no order') for v in args.values())


def is_commit(args):
    return isinstance(args, dict) and any(isinstance(v, str) and v.strip().lower() in ('commit', 'checkout', 'purchase', 'buy', 'place_order') for v in args.values())


out = collections.defaultdict(collections.Counter)
examples = collections.defaultdict(list)
for race, (folder, rb, fb) in RACES.items():
    rdir = os.path.join(ROOT, folder, rb, 'race')
    for rid in os.listdir(rdir):
        for aid, name in AGENTS.items():
            p = os.path.join(rdir, rid, aid, 'problems.json.gz')
            if not os.path.exists(p):
                continue
            body = json.load(gzip.open(p))['body']
            for g in body['generated_results']:
                for r in g['items']['items']:
                    eid = r.get('episode_result_id')
                    fp = os.path.join(ROOT, folder, fb, 'feedback', eid[:2], eid + '.json.gz') if eid else None
                    if not fp or not os.path.exists(fp):
                        out[(race, name)]['no_feedback'] += 1
                        continue
                    f = json.load(gzip.open(fp))['body']
                    out[(race, name)]['episodes'] += 1
                    term = f.get('termination_code')
                    acts = []
                    for s in f.get('interaction') or []:
                        for c in s.get('calls') or []:
                            acts.append((s.get('step_index'), c.get('tool_name'), c.get('args'), c.get('observation')))
                    # find last empty cart write that follows a non-empty one, followed later by a decline
                    shape = None
                    for i in range(1, len(acts)):
                        cur = cart_lines(acts[i][2]); prev = cart_lines(acts[i - 1][2])
                        if cur == [] and prev:
                            rest = acts[i + 1:]
                            if any(is_decline(a[2]) for a in rest) and all(cart_lines(a[2]) in (None, []) for a in rest):
                                shape = 'S2-empty-then-decline'
                    if shape:
                        out[(race, name)][shape] += 1
                        out[(race, name)][shape + '|' + str(term)] += 1
                        out[(race, name)][shape + '|passed=' + str(f.get('passed'))] += 1
                        examples[(race, name)].append((r['item_id'], r.get('validator_hotkey', '')[:5], term, len(acts)))
                    if term == 'no_final_order':
                        out[(race, name)]['no_final_order'] += 1
for k in sorted(out):
    print(k, dict(out[k]))
for k in sorted(examples):
    print(k, examples[k])
