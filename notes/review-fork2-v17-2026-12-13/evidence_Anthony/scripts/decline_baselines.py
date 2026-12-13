"""Race baselines for v17's decline-path changes (DF, V1c), per agent: `train`, `sasu_v8` and the field.

Offline; reads the public race harvests through the race-53 judge's loader
(`forks/fork_2/analysis/tools/g1_race_measures.py`: `load`, `derive_finish`).

Per agent and race it counts:
- runs, and runs that ended declined (`termination_code == 'declined'`), split into passed and failed declines;
- `no_final_order` runs (E-1);
- the decline-fill signature: within the 3 steps before a refusal-role finishing call, the cart goes from empty to
  non-empty and back to empty (a fill the model then removes), with the refusal call after it;
- decline-correct tasks: tasks on which at least one field run passed by declining. On those tasks it counts the
  agent's runs that ended with a placed order (a purchase where declining was right), and how many of those failed.

Usage (repository root):  python3 -I -B decline_baselines.py RAW_DIR [RAW_DIR ...]
"""
import collections
import os
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'forks', 'fork_2', 'analysis', 'tools'))
import g1_race_measures as G  # noqa: E402

WINDOW = 3


def fill_signature(r):
    refusals = [e for e in r['ends'] if e[2] == 'refuse']
    for si, ci, _, _ in refusals:
        states = [s for s_i, c_i, s in r['carts'] if (s_i, c_i) < (si, ci) and s_i >= si - WINDOW]
        prior = [s for s_i, c_i, s in r['carts'] if s_i < si - WINDOW]
        start = prior[-1] if prior else frozenset()
        seq = [start] + states
        for i in range(len(seq) - 2):
            if not seq[i] and seq[i + 1] and any(not s for s in seq[i + 2:]):
                return True
    return False


def main():
    for raw in sys.argv[1:]:
        runs = G.load(raw)
        G.derive_finish(runs)
        race = os.path.basename(os.path.dirname(raw.rstrip('/')))
        decline_ok = {r['task'] for r in runs if r['term'] == 'declined' and r['passed']}
        agents = collections.defaultdict(list)
        for r in runs:
            agents[r['agent']].append(r)
        print(f'== {race}: {len(runs)} runs, {len(agents)} agents, decline-correct tasks {len(decline_ok)}')
        head = ('agent', 'runs', 'declined', 'decl_pass', 'decl_fail', 'no_final', 'fill_sig', 'fill_sig_nofinal',
                'dc_runs', 'dc_bought', 'dc_bought_fail')
        print('  ' + ' '.join(f'{h:>16}' for h in head))
        rows = {}
        for name, g in agents.items():
            dc = [r for r in g if r['task'] in decline_ok]
            sig = [r for r in g if fill_signature(r)]
            rows[name] = (len(g), sum(r['term'] == 'declined' for r in g),
                          sum(r['term'] == 'declined' and r['passed'] for r in g),
                          sum(r['term'] == 'declined' and not r['passed'] for r in g),
                          sum(r['term'] == 'no_final_order' for r in g), len(sig),
                          sum(r['term'] == 'no_final_order' for r in sig), len(dc),
                          sum(r['term'] == 'placed_order' for r in dc),
                          sum(r['term'] == 'placed_order' and not r['passed'] for r in dc))
        for name in ('train', 'sasu_v8'):
            if name in rows:
                print('  ' + f'{name:>16} ' + ' '.join(f'{v:>16}' for v in rows[name]))
        field = [v for k, v in rows.items() if k not in ('train',)]
        n = len(field)
        med = [sorted(col)[n // 2] for col in zip(*field)]
        mx = [max(col) for col in zip(*field)]
        print('  ' + f'{"field median":>16} ' + ' '.join(f'{v:>16}' for v in med))
        print('  ' + f'{"field max":>16} ' + ' '.join(f'{v:>16}' for v in mx))
        sig_train = [r for r in agents.get('train', []) if fill_signature(r)]
        for r in sig_train:
            print(f"    train fill signature: {r['task']} term={r['term']} passed={r['passed']} category={r['category']}")


if __name__ == '__main__':
    main()
