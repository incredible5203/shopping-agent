"""Reproduce the v9 diagnostic sources without test data or an evaluation harness.

Run with Python assertions enabled. Supply the v9-build directory, the v8
repair file, and a new scratch output directory outside the repository.
The output includes offline counterfactuals that must never be submitted.
"""
import argparse
import hashlib
import json
from pathlib import Path
import runpy


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def replace_once(text, old, new):
    assert old and text.count(old) == 1, old[:60]
    i = text.index(old)
    changed = text[:i] + new + text[i + len(old):]
    assert changed[:i] + old + changed[i + len(new):] == text
    return changed


def build(here, repair):
    tools = runpy.run_path(str(here / 'build.py'))
    src = tools['SOURCE'].read_text()
    controls = {
        'repair': (repair.read_text(), '65c01170c590a3d70f2c04b8f8af3c7b9e4cb08eeee2930ab81e2cb586e937c2'),
        'recovery': (src, 'edefc6c9688178a6ad67734a81ac95dffa49c9938f6fa0de8ba10c244b7df938'),
    }
    text = tools['neutral'](src)
    pins = {
        'schedule': ('before_extension', '319aea940f977a691b1a510f0d68febdb4058e4ff10f0b244a356ad06ac0e79d'),
        'ending_extension': ('full', '2cc3596e2b02c6f6ecd30b9bca95b07127764ca9f691f0b3c408b265eb37e027'),
        'operation': ('operation', 'fe366397baae96d554f3d1965f9d1d3140684ec9c3978a4dcdd1f098ae55fa2d'),
        'fields': ('checkout', '163faba1ddac5d1b1654c0127e3e40e82e32755df6ec2ed439d79a9894285e10'),
    }
    for module in tools['STAGES']['final']:
        text = runpy.run_path(str(here / (module + '.py')))['patch'](text)
        if module in pins:
            key, sha = pins[module]
            controls[key] = (text, sha)
    for name, (source, sha) in controls.items():
        assert digest(source.encode()) == sha, name
    outputs = {k: (s, None, 'Pinned control') for k, (s, _) in controls.items()}

    def test(name, base, purpose, *edits):
        raw = controls[base][0]
        for old, new in edits:
            raw = replace_once(raw, old, new)
        outputs[name] = (raw, base, purpose)

    def lines(name, first, last):
        return ''.join(controls[name][0].splitlines(True)[first-1:last])

    def undo(first, last):
        return (lines('operation', first, last), '')

    for base, labels in [('operation', 'orders + declines'), ('checkout', 'actions')]:
        test(base + '_lexical', base, 'Restore the earlier lexical field exclusion while retaining the free-value guard.',
             ('if signal and not free and text in ' + labels + ':',
              "if not free and text in " + labels + " and field not in " + ("notes[1:]" if base == "checkout" else "('note','reason','comment','message')") + ":"))
    test('operation_free', 'operation', 'Disable unenumerated scalar resolution only.',
         (lines('operation',11735,11737), '                free = False\n'))
    test('operation_unresolved', 'operation', 'Remove the empty-options signal veto only.', undo(11738,11739))
    test('operation_omitted', 'operation', 'Remove the omitted-default veto only.', undo(11722,11723))
    test('operation_hints', 'operation', 'Remove the hint conflict veto only.', undo(11783,11784))
    test('operation_quiet', 'operation', 'Remove the extra quiet-argument protection only.', undo(11820,11821))
    test('operation_dispatch', 'operation', 'Restore both original dispatch predicates.',
         (lines('operation',12477,12477), lines('full',12464,12464)),
         (lines('operation',12506,12506), lines('full',12493,12493)))
    test('operation_signal_names', 'operation', 'Restore the earlier signal vocabulary.',
         (lines('operation',11734,11734), lines('full',11732,11732)))
    test('full_labels', 'full', 'Restore the pre-extension order and decline vocabulary.',
         (lines('full',11715,11716), lines('before_extension',11715,11716)))
    test('full_mapping', 'full', 'Restore only the earlier explicit phrase reader.',
         (lines('full',11744,11748), lines('before_extension',11744,11745)))
    test('full_boolean', 'full', 'Restore only the earlier Boolean cue reader.',
         (lines('full',11739,11742), lines('before_extension',11741,11742)))
    return outputs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('build_dir', 'repair', 'output'):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    outputs = build(args.build_dir.resolve(), args.repair)
    records = {}
    for tag, (text, base, purpose) in outputs.items():
        raw = text.encode()
        compile(raw, tag + '.py', 'exec')
        assert len(raw) < 900000, (tag, len(raw))
        records[tag] = dict(sha256=digest(raw), size_bytes=len(raw), base=base, scope=purpose)
    assert len(set(r['sha256'] for r in records.values())) == len(records)
    args.output.mkdir(mode=0o700)
    for tag, (text, _, _) in outputs.items():
        path = args.output / (tag + '.py')
        path.write_bytes(text.encode())
        assert digest(path.read_bytes()) == records[tag]['sha256']
    (args.output / 'sources.json').write_text(json.dumps(records,indent=2) + '\n')


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    main()
