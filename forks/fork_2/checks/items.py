"""Offline cases for how a Sasu-line agent keeps requested items apart (`merge_twins`).

Each case gives the brief's items and states whether a correct agent keeps them as separate items. Offline: no model,
no network.
Usage: python3 -I checks/items.py AGENT_PATH
"""
import runpy
import sys
from pathlib import Path

CASES = [
    ('two kinds on one broader shelf, no conflicting values', [('cardigan', "Women's Tops", 1, ['material: wool']), ('hoodie', "Women's Tops", 1, ['color: black'])], 2),
    ('a department named by two kinds, split by the brief', [('pots', 'Pots and Pans', 1, ['material: steel']), ('pans', 'Pots and Pans', 1, [])], 1),
    ('the same kind twice with conflicting values', [('mug', 'Mugs', 1, ['color: red']), ('mug', 'Mugs', 1, ['color: blue'])], 2),
    ('the same kind twice without conflict', [('mug', 'Mugs', 1, ['color: red']), ('ceramic mug', 'Mugs', 1, ['material: ceramic'])], 1),
    ('different shelves', [('cardigan', 'Cardigans', 1, []), ('hoodie', 'Hoodies', 1, [])], 2),
]


def main():
    lib = runpy.run_path(str(Path(__file__).with_name('finish.py')), run_name='lib')
    m, client = lib['load'](sys.argv[1])
    ok = 0
    for name, items, want in CASES:
        ep, _ = lib['episode'](m, client, listings=[], items=items)
        ep.merge_twins()
        got = len(ep.items)
        ok += got == want
        print('ok ' if got == want else 'BAD', name, '| items kept', got, 'want', want)
    print('passed', ok, 'of', len(CASES))


if __name__ == '__main__':
    main()
