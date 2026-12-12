"""The v10 reviews' cases as one fork_2 check (agent_v11 plan, G6).

Runs Wesley's v10 code-review scripts (notes/review-fork2-v10-2026-12-11/scripts/code_review/) and Kevin's
`codex_v10_probes.py` on the agent given, unchanged, and holds each to the outcome the agent_v11 plan sets. The
scripts load `agent_vN.py` by number; here every agent path they load is replaced by the agent given.

Usage: python3 -I checks/review_v10_cases.py AGENT_PATH
"""
import contextlib
import io
import os
import runpy
import sys
from pathlib import Path

AGENT = os.path.abspath(sys.argv[1])
ROOT = Path(__file__).resolve().parents[3]
REVIEW = ROOT / 'notes' / 'review-fork2-v10-2026-12-11'
CODE = REVIEW / 'scripts' / 'code_review'
_run_path = runpy.run_path


def _patched(path, *args, **kwargs):
    found = _run_path(path, *args, **kwargs)
    load = found.get('load')
    if callable(load):
        found['load'] = lambda p, load=load: load(AGENT if '/forks/fork_2/agent_v' in str(p) else p)
    return found


def run(script, argv):
    out = io.StringIO()
    saved = list(sys.argv)
    sys.argv = [str(script)] + list(argv)
    runpy.run_path = _patched
    try:
        with contextlib.redirect_stdout(out):
            _run_path(str(script), run_name='__main__')
    except Exception as exc:
        out.write(f'\nERROR {type(exc).__name__}: {exc}')
    finally:
        runpy.run_path = _run_path
        sys.argv = saved
    return out.getvalue()


def code(name):
    return run(CODE / f'{name}.py', ['W'])


def line(out, start):
    return next((x for x in out.splitlines() if x.startswith(start)), '')


def main():
    probes = run(REVIEW / 'scripts-kevin' / 'codex_v10_probes.py', [AGENT])
    cases = [
        ('W1 stray_false: a line whose category shares no word with the item is bought', code('stray_false'), lambda o: o.count("ended={'p-s1': 1}") == 4),
        ('W1 stray_finish: finish and bare_finish buy it', code('stray_finish'), lambda o: o.count("ended={'p-s1': 1}") == 6),
        ('W2 additive_qty: a doubled line on an additive tool is mended and bought', code('additive_qty'), lambda o: "ended=('bought', {'p-1': 1})" in o),
        ('W3 offer_step: only the shelf offer is rewritten', code('offer_step'), lambda o: o.count("sent     ['Which pack type") == 1 and "sent     ['Which delivery slot would you like: morning or evening?']" in o),
        ('W3 two_choose_steps: the delivery question is sent', code('two_choose_steps'), lambda o: 'sent: Which delivery slot would you like: morning or evening?' in o),
        ('W4 pick_stopwords: no-preference replies keep the cheapest pick', code('pick_stopwords'), lambda o: "'kind': 'shopper_pick'" not in o and 'carted=' in o),
        ('W5 value_ground: only the two inferred readings are dropped', code('value_ground'),
         lambda o: o.count('DROPPED') == 2 and "DROPPED 'pack type: multipack'" in o and "DROPPED 'gender: boys'" in o),
        ('W5 gate_value_drop_loop: "100% wool" holds', code('gate_value_drop_loop'), lambda o: any(('100% wool' in x and 'ended=None' in x) for x in o.splitlines())),
        ('W6 silent_loop: ranges and alternatives are bought', code('silent_loop'), lambda o: 'ended=None' not in o and 'ended=' in o),
        ('W6 silent_veto: only the two contradictions are vetoed', code('silent_veto'), lambda o: o.count('VETO') == 2),
        ('W7 defer_hold: a consent with deferral words buys', code('defer_hold'), lambda o: 'ended=declined' not in o and 'ended=' in o),
        ('W8 reserve: approval + total + brand with 3 messages leaves 1 interview message', code('reserve'), lambda o: 'approval + total + brand     2:0(r2,h0)  3:1' in o),
        ('W9 approval_twice: one approval', code('approval_twice'), lambda o: 'second ask' not in o and 'msgs=' in o),
        ('W9 reask_last_round: the re-ask\'s refusal is read', code('reask_last_round'), lambda o: 'go=False' in o and 'refused=["No, don\'t order it."]' in o),
        ('proven_room: with 3 steps left the basket is bought', code('proven_room'), lambda o: 'steps left 3: order_proven=True' in o),
        ('Codex A1: no over-budget order at the last step; a valid one is bought', probes,
         lambda o: 'ended declined' in line(o, 'A1 last-step') and "{'p-h1': 1}" in line(o, 'A1 control')),
        ('Codex A2: bare_finish honours a recorded refusal', probes, lambda o: 'ended declined' in line(o, 'A2')),
        ('Codex B: a same-unit cap holds; an unstated unit keeps v8\'s rule', probes,
         lambda o: 'declined' in line(o, 'B a 1100 cart against a total budget of 100 (US cents)') and "{'p-x': 1}" in line(o, 'B a 1100 cart against a total budget of 100 (no unit')),
        ('Codex C1: a price change reopens the approval', probes, lambda o: 'asked 2' in line(o, 'C1')),
        ('Codex C2a: an unknown gate call does not skip the approval', probes, lambda o: 'asked 1' in line(o, 'C2a')),
        ('Codex C2b: a failed send is not a reply', probes, lambda o: 'replies heard 1' in line(o, 'C2b')),
        ('Codex C3: an acknowledgement does not release a deferral', probes, lambda o: 'ended declined' in line(o, 'C3')),
        ('Codex D: an exclusion is not a pick', probes, lambda o: "{'p-h1': 1}" in line(o, 'D ')),
        ('Codex F6: a negated value is not read as wanted', probes, lambda o: 'told []' in line(o, 'F6')),
        ('Codex F3: an address question is sent as written', probes, lambda o: "'Can you confirm the delivery address for this order?'" in line(o, 'F3')),
    ]
    passed = 0
    for name, out, test in cases:
        ok = bool(test(out)) and 'ERROR' not in out
        passed += ok
        print('ok ' if ok else 'BAD', name)
        if not ok:
            print('    ' + '\n    '.join(out.strip().splitlines()[-6:]))
    print('passed', passed, 'of', len(cases))


if __name__ == '__main__':
    main()
