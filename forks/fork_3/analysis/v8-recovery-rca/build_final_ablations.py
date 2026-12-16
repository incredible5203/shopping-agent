"""Build the final source and isolated offline diagnostic controls.

Usage: python3 -B build_final_ablations.py REPAIR.py FINAL.py NEW_DIRECTORY
The two controls each change one condition. Keep these out of production.
"""
from pathlib import Path
import argparse
import hashlib
import json

REPAIR = '65c01170c590a3d70f2c04b8f8af3c7b9e4cb08eeee2930ab81e2cb586e937c2'
FINAL = 'edefc6c9688178a6ad67734a81ac95dffa49c9938f6fa0de8ba10c244b7df938'


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def build(repair, final):
    assert digest(repair) == REPAIR and digest(final) == FINAL
    before = b"        if not name or name != self.roles.get('refuse'):\n            return fixed\n"
    assert final.count(before) == 1
    assert final.index(b'    def ending_args(') < final.index(before) < final.index(b'    def ending(')

    def variant(condition):
        after = before.replace(b':\n', b' or ' + condition + b':\n')
        raw = final.replace(before, after)
        assert raw.count(after) == 1 and raw.replace(after, before) == final
        assert raw.splitlines()[11598] == after.splitlines()[0]
        assert sum(a != b for a,b in zip(raw.splitlines(),final.splitlines())) == 1
        return raw

    return {
        'repair': (repair, 'Original v8 repair.'),
        'final': (final, 'Unchanged recovery candidate.'),
        'selection_only': (variant(b'mode_only'), 'Return the fixed arguments for classification. Preserve one-match, nonempty and typed matching checks. The unchanged constructor calls the classifier.'),
        'construction_only': (variant(b'not mode_only'), 'Return the fixed arguments for construction. Preserve the original schema-based classifier.'),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('repair','final','output'):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    variants = build(args.repair.read_bytes(), args.final.read_bytes())
    records = {}
    for tag, (raw, scope) in variants.items():
        assert len(raw) < 900000
        compile(raw, tag + '.py', 'exec')
        records[tag] = dict(sha256=digest(raw), size_bytes=len(raw), scope=scope)
    assert len({v['sha256'] for v in records.values()}) == len(variants)
    args.output.mkdir(mode=0o700)
    for tag, (raw, _) in variants.items():
        path = args.output / (tag + '.py')
        path.write_bytes(raw)
        assert path.read_bytes() == raw
    (args.output / 'variants.json').write_text(json.dumps(records,indent=2) + '\n')
    print(f'Built and checked {len(records)} diagnostics.')


if __name__ == '__main__':
    main()
