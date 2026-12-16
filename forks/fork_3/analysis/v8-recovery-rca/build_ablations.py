"""Build offline diagnostic variants only. No runner or data dependencies.

Usage: python3 -B build_ablations.py BASE.py NEUTRAL.py TRANSPORT.py NEW_DIRECTORY
The three source files must have the pinned hashes. All outputs are diagnostic
copies and are unsuitable for production or upload.
"""
import argparse
import hashlib
import json
from pathlib import Path


PINS = {
    'repair': '65c01170c590a3d70f2c04b8f8af3c7b9e4cb08eeee2930ab81e2cb586e937c2',
    'neutral': '33d38d3fd525c7f504c0c89f70f0bc826ca3e717ee53bb36c401b75f3a520c07',
    'transport': '05ada1c05f94f400b0c08d701b2731dfc6cf950b3c86787252892d74f4352588',
}


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def replace_once(raw, prior, replacement):
    prior, replacement = b'\n' + prior, b'\n' + replacement
    assert prior and raw.count(prior) == 1, (prior[:50],raw.count(prior))
    return raw.replace(prior, replacement)


def build(repair, neutral, transport):
    for name, source in [('repair', repair), ('neutral', neutral), ('transport', transport)]:
        assert digest(source) == PINS[name], name
    n, t = neutral.splitlines(keepends=True), transport.splitlines(keepends=True)
    guard = t[5702]
    interviewer = t[13439]
    assert guard.lstrip().startswith(b'if name not in ') and b'self.is_refuse' in guard
    assert interviewer.lstrip().startswith(b'if name not in ') and b"get('cart')" in interviewer
    yes = b'        if True:\n'
    old_class = b''.join(n[11427:11438])
    new_class = b''.join(t[11440:11477])
    assert old_class.startswith(b'    def is_buy(') and new_class.startswith(b'    def ending_args(')
    assert old_class.endswith(b'fixed.items()))\n') and new_class.endswith(b"== 'refuse'\n")
    arg_lines = [(11212,11199), (12100,12061), (12141,12102), (12189,12150)]

    def old_args(source, refusal_only=False):
        for j,k in arg_lines:
            assert b'self.ending_args(' in t[j-1] and b'self.brief.get(' in n[k-1]
            if not refusal_only or b"'refuse'" in t[j-1]:
                source = replace_once(source, t[j-1], n[k-1])
        return source

    # These three edits together remove shared-ending routing and construction.
    no_guard = replace_once(transport, guard, yes)
    no_ending = replace_once(old_args(no_guard), new_class, old_class)
    # Verify both directions exactly, including all unchanged source bytes.
    restored = replace_once(no_ending, old_class, new_class)
    for j,k in arg_lines:
        restored = replace_once(restored, n[k-1], t[j-1])
    assert replace_once(restored, yes, guard) == transport

    # Build the complement on neutral: same two dispatch guards and new ending
    # behavior, before the original delivery loops. No new delivery logic.
    old_delivery = replace_once(neutral, old_class, new_class)
    for j,k in arg_lines:
        old_delivery = replace_once(old_delivery, n[k-1], t[j-1])
    preamble = b"        payload = dict(self.binding)\n"
    assert old_delivery.count(preamble) == 2
    pieces = old_delivery.split(preamble)
    def admit(line):
        assert line.startswith(b'        if ') and line.endswith(b':\n')
        return b'        if not (' + line[11:-2] + b'):\n            return None\n'
    old_delivery = pieces[0] + admit(guard) + preamble + pieces[1] + admit(interviewer) + preamble + pieces[2]
    assert b'_store_call(' not in old_delivery
    # Remove just the decision to override the brief's arguments for a shared
    # endpoint. The original structural classifier and both guards stay active.
    fixed = replace_once(transport, b'        return modes(self.schemas.get(name, {}))\n',
                         b"        return dict(self.brief.get(role + '_args') or {})\n")
    return {
        'repair': (repair, 'Original v8 repair.'),
        'neutral': (neutral, 'Neutral changes only.'),
        'transport': (transport, 'Neutral plus all transport edits.'),
        'without_ending': (no_ending, 'Transport with prior argument construction, classifier and main dispatch admission.'),
        'without_interviewer_lock': (replace_once(transport, interviewer, yes), 'Transport with only interviewer admission restored.'),
        'without_delivery': (old_delivery, 'Neutral delivery loops with the new ending logic and the two dispatch guards.'),
        'without_main_guard': (no_guard, 'Transport with only the main dispatch guard disabled.'),
        'prior_construction': (old_args(transport), 'Restore four argument construction sites. Keep the new classifier and dispatch guards.'),
        'prior_checks': (replace_once(transport, new_class[new_class.index(b'    def is_buy('):], old_class), 'Restore only the prior is_buy and is_refuse checks. Keep the new construction sites and guards.'),
        'prior_mode_source': (fixed, 'Use the brief as the shared argument source in both construction and classification. Keep strict structural matching and guards.'),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('repair','neutral','transport','output'):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    variants = build(*(getattr(args, name).read_bytes() for name in PINS))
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
