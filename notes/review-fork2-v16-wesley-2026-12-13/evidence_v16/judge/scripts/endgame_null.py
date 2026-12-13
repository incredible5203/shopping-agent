"""E-1..E-3 per agent (races 50-52): the frozen definitions (g1_race_measures.endgame) and variants, for the field null
and for train's flagged runs.
- E-3 frozen: A -> B -> A among three consecutive cart states in the 8 steps before the first finishing call (frozen reader).
- E-3r: a listing leaves the cart and comes back in that window, counting the state at the window's start; the reader also
  reads writes that empty the cart (endgame_cases.cart_of_fixed).
- SR (swap and revert): E-3r where the listing left by a swap (another listing entered in the same write or the write
  just before, at consecutive steps): the pick_swap form (add/drop, or one whole-cart replacement), which a model can also make.
- EMP: the last cart write before the first finishing call empties the cart (shape 2's precursor).
Usage: python3 -I -B endgame_null.py RAW [RAW ...]"""
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, '/tmp/claude-1001/s/316611170844/scratchpad/v16wf/judge/mirror_new/forks/fork_2/analysis/tools')
sys.path.insert(0, '/tmp/claude-1001/s/316611170844/scratchpad/v16wf/judge/scripts')
import collections, glob, gzip, json, statistics
import g1_race_measures as G
import endgame_cases as EC


def runs_of(raw):
    sel = json.load(open(f'{raw}/race-selection.json'))['agents']
    out = []
    for agent in sel:
        p = f"{raw}/race/{agent['race_id']}/{agent['agent_version_id']}/problems.json.gz"
        doc = json.load(gzip.open(p))
        for group in (doc.get('body') or {}).get('generated_results') or []:
            for item in (group.get('items') or {}).get('items') or []:
                eid = item.get('episode_result_id')
                fs = glob.glob(f'{raw}/feedback/{eid[:2]}/{eid}.json.gz') if eid else []
                if not fs:
                    continue
                b = json.load(gzip.open(fs[0]))['body']
                cz, ends = EC.sequence(b, G.cart_of)
                cf, _ = EC.sequence(b, EC.cart_of_fixed)
                out.append(dict(agent=agent['agent_name'], task=b['task_id'], v=(item.get('validator_hotkey') or '')[:6],
                                world=(b.get('family') or '')[:8], term=b['termination_code'], cat=b.get('failure_category'),
                                passed=bool(b.get('passed')), steps=b['step_count'], cz=cz, cf=cf, ends=ends))
    return out


def sr(carts, first):
    W = G.WINDOW
    before = [x for x in carts if x[0] < first[0] - W]
    seq = ([before[-1]] if before else [(-1, 0, frozenset())]) + [x for x in carts if (x[0], x[1]) < first[:2] and x[0] >= first[0] - W]
    ids = lambda s: {i for i, q in s}
    for j in range(1, len(seq)):
        left = ids(seq[j - 1][2]) - ids(seq[j][2])
        if not left:
            continue
        entered = ids(seq[j][2]) - ids(seq[j - 1][2])
        if not entered and j >= 2 and seq[j][0] - seq[j - 1][0] == 1:
            entered = ids(seq[j - 1][2]) - ids(seq[j - 2][2])
        if not entered:
            continue
        if any(left & ids(s) for _, _, s in seq[j + 1:]):
            return True
    return False


def flags(r, limit):
    first = r['ends'][0] if r['ends'] else None
    e1 = r['term'] == 'no_final_order'
    e2 = bool(first and first[3] and limit - (first[0] + 1) <= 0)
    if not first:
        return e1, e2, False, False, False, False
    e3 = EC.e3_frozen(r['cz'], first)
    e3r = EC.e3_revert(r['cf'], first)
    s = sr(r['cf'], first)
    prior = [x for x in r['cf'] if (x[0], x[1]) < first[:2]]
    emp = bool(prior) and not prior[-1][2] and len(prior) >= 2
    return e1, e2, e3, e3r, s, emp


NAMES = ('E-1', 'E-2', 'E-3', 'E-3r', 'SR', 'EMP')


def main():
  for raw in sys.argv[1:]:
      runs = runs_of(raw)
      limit = collections.Counter()
      for r in runs:
          limit[r['task']] = max(limit[r['task']], r['steps'])
      per = collections.defaultdict(lambda: [0] * 7)
      flagged = []
      for r in runs:
          f = flags(r, limit[r['task']])
          p = per[r['agent']]
          p[6] += 1
          for i, x in enumerate(f):
              p[i] += x
          if r['agent'] in ('train', 'sasu_v8') and any(f):
              flagged.append((r['agent'], r['task'], r['v'], r['world'], r['term'], r['cat'], ' '.join(n for n, x in zip(NAMES, f) if x)))
      print(f'==== {raw.split("/")[-2]}: {len(runs)} runs')
      print('   agent                 runs  ' + '  '.join(f'{n:>4}' for n in NAMES))
      for a, p in sorted(per.items(), key=lambda x: (x[0] not in ('train', 'sasu_v8'), x[0])):
          print(f'   {a[:20]:20} {p[6]:5}  ' + '  '.join(f'{x:>4}' for x in p[:6]))
      field = [p for a, p in per.items() if a not in ('train',)]
      for i, n in enumerate(NAMES):
          vals = sorted(p[i] for p in field)
          print(f'   field (all but train, n={len(field)}) {n}: per-agent counts {vals}; pooled {sum(vals)}/{sum(p[6] for p in field)}')
      for x in sorted(flagged):
          print('   flagged', x)


if __name__ == '__main__':
    main()
