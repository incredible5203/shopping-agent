"""Offline cases for the silence rule when listings spell one property differently (package 5).

Root cause (paid run24, basket 5; replayed exactly with analysis/tools/basket_replay.py): the brief wrote the shirt's
requirement as "fabric: polyester". In the race-48-form basket world some listings carry a "fabric" key, so the shelf
"states" fabric, while the shirt bought states "60% polyester fiber ..." under "material". The silence rule (a listing
silent on a property its shelf states is unmet) ruled the shirt out for not using the key "fabric", and the forced
finish ended the whole basket. fork_1 met the same cause ("style: formal" for occasion, "type: large serve pack").

General change: before the silence rule rules a listing out, it checks whether the listing states the requested value
under another of its own attribute keys (the attribute block and short fields; not the title or description). If it
does, the listing is not silent. Contradictions and the rule for listings that state nothing are unchanged, and the
change never makes a listing proven. (A listing's own other value counts as a contradiction where the shelf states the
requested value, as before; the shelf here does, through p-t00013.)

Usage: python3 -I checks/twin_keys.py AGENT_PATH
"""
import json
import runpy
import sys
from pathlib import Path

LIB = runpy.run_path(str(Path(__file__).with_name('finish.py')), run_name='lib')
L = LIB['listing']
SHELF = [L('p-t00010', 'Shirts', 300, {'fabric': 'cotton', 'color': 'white'}),
         L('p-t00011', 'Shirts', 320, {'fabric': 'linen', 'color': 'blue'}),
         L('p-t00012', 'Shirts', 330, {'fabric': 'cotton', 'color': 'black'}),
         L('p-t00013', 'Shirts', 340, {'fabric': 'polyester', 'color': 'grey'})]


def cases():
    return [
        ('the requested value stated under a twin key ("material: 60% polyester"): not ruled out', L('p-t00001', 'Shirts', 95, {'material': '60% polyester fiber 40% other materials', 'color': 'navy'}), False),
        ('another value under the twin key ("material: cotton"): still ruled out as silent on fabric', L('p-t00002', 'Shirts', 95, {'material': 'cotton', 'color': 'navy'}), True),
        ('the property under its own key with another value ("fabric: cotton"): ruled out', L('p-t00003', 'Shirts', 95, {'fabric': 'cotton', 'color': 'navy'}), True),
        ('the property under its own key with the value ("fabric: polyester"): not ruled out', L('p-t00004', 'Shirts', 95, {'fabric': 'polyester', 'color': 'navy'}), False),
    ]


def main():
    m, client = LIB['load'](sys.argv[1])
    results = []
    for name, listing, want in cases():
        ep, _ = LIB['episode'](m, client, listings=SHELF + [listing], items=[('shirt', 'Shirts', 1, ['fabric: polyester'])], budget=5000)
        why = ep.ruled_out(listing['item_id'], 1, True)
        results.append({'case': name, 'ok': bool(why) == want, 'ruled_out': why})
    for r in results:
        print(('ok ' if r['ok'] else 'BAD'), r['case'], '|', json.dumps(r['ruled_out']))
    print('passed', sum(r['ok'] for r in results), 'of', len(results))


if __name__ == '__main__':
    main()
