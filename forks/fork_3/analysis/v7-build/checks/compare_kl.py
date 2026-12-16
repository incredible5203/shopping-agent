"""Replay B's KL receipts under B, v6 and C without making any model calls.

A different request ends replay. A stopped playback has no counterfactual
verdict. Count requested units from all tasks, including declines and
several-line failures where the verdict drops units_asked.
"""
from pathlib import Path
import json
import runpy
import sys
import tempfile


def main():
    helper = Path(__file__).with_name('trace_baskets.py').resolve()
    sys.argv = [str(helper)]
    c = runpy.run_path(str(helper))
    sys.argv.append('--scope-b')
    b = runpy.run_path(str(helper))
    players = {'B': b['player'](7), 'v6': b['player'](6), 'C': c['player'](7)}
    original = players['B']
    for cell in ('KL2', 'KL3'):
        directory, episodes = b['data'](7, cell)
        calls = original['replay'].load_calls(directory / 'calls.jsonl')
        asked = bought = 0
        for task, e in episodes.items():
            w = json.loads((directory / 'worlds' / f'X0-{task}.json').read_text())
            world = original['ReplicaBasket'](task.split('+'), variants=w['variants'])
            units = sum(world.unit_counts)
            actual = sum(line['how_many'] for order in e['orders'] for line in order['lines'])
            asked += units
            bought += actual
            runs = {k: p['play']('cand', calls[task], w, task) for k, p in players.items()}
            native = runs['B']
            assert not native['stop'] and native['matched_store'] and len(native['sent']) == len(calls[task])
            assert native['parts'] == original['expected'](e)
            assert native['orders'] == e['orders'] and native['declines'] == e['declines']
            print(cell, task, 'units requested', units, 'bought', actual, 'B', native['parts'])
            for alt in ('v6', 'C'):
                other = runs[alt]
                if other['stop']:
                    print(' ', alt, 'stopped', other['stop'])
                    continue
                if all(native[k] == other[k] for k in ('calls', 'orders', 'declines', 'parts')):
                    print(' ', alt, 'same')
                else:
                    n = 0
                    for a, b_call in zip(native['calls'], other['calls']):
                        if a != b_call:
                            break
                        n += 1
                    print(' ', alt, 'common steps', n, 'then', other['calls'][n:n+1],
                          'C0 blocks', other['counts']['c0_blocks'], 'parts', other['parts'])
            if actual != units:
                print('  order', e['orders'])
                print('  requested units', world.unit_counts)
                print('  initial plan', calls[task][0]['response']['choices'][0]['message']['content'])
                print('  last response', calls[task][-1]['response']['choices'][0]['message']['content'])
        print(cell, 'total units requested', asked, 'bought', bought)


if __name__ == '__main__':
    if sys.flags.optimize:
        raise SystemExit('Run with assertions enabled.')
    with tempfile.TemporaryDirectory() as work:
        tempfile.tempdir = work
        main()
