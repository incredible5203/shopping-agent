"""The v9 reviews' cases as one fork_2 check (agent_v10 plan, section 3).

Codex's and Wesley's reviews of v9 found that each new v9 check tested its own case and no neighbour. This check runs
the reviewers' own scripts and Kevin's probes on the agent given, unchanged, and holds each to the outcome the
agent_v10 plan sets:
- Wesley's code-review cases (notes/review-fork2-v9-2026-12-11/scripts/code_review/), loaded on this agent;
- Wesley's `loop_checkout.py` and `d2_pick.py`, the v5 review's `f1_choose.py` and the v8 review's `polarity.py`;
- Kevin's `codex_probes.py` (scripts-kevin/), including the R-A, R-B and R-C probes;
- the cola's shelf-offer step: it names pack type, and the replica's subject shopper reveals pack type; the gate
  model's own offer under run57's step wording ("Tell the shopper the in-stock cola options ...") is rewritten too.

Each case prints ok or BAD with the line that decides it.

Usage: python3 -I checks/review_v9_cases.py AGENT_PATH
"""
import contextlib
import io
import os
import runpy
import sys
from pathlib import Path

AGENT = os.path.abspath(sys.argv[1])
ROOT = Path(__file__).resolve().parents[3]
REVIEW = ROOT / 'notes' / 'review-fork2-v9-2026-12-11'
CODE = REVIEW / 'scripts' / 'code_review'


def run(script, argv):
    out = io.StringIO()
    saved = list(sys.argv)
    sys.argv = [str(script)] + list(argv)
    try:
        with contextlib.redirect_stdout(out):
            runpy.run_path(str(script), run_name='__main__')
    except Exception as exc:
        out.write(f'\nERROR {type(exc).__name__}: {exc}')
    finally:
        sys.argv = saved
    return out.getvalue()


def code_review(name):
    sys.path.insert(0, str(CODE))
    import lib
    lib.agent = lambda v: lib.LIB['load'](AGENT)
    try:
        return run(CODE / f'{name}.py', ['W'])
    finally:
        sys.path.remove(str(CODE))


def cola_step():
    sys.path.insert(0, str(ROOT / 'tests'))
    import r20_replica_world as RW
    C = runpy.run_path(str(ROOT / 'notes/review-fork2-v5-2026-12-11/scripts/code/common.py'), run_name='common')
    L = C['L']
    m, client = C['load'](AGENT)
    colas = [L(f'p-c{i}', 'Cola', p, {'pack size': size, 'pack type': kind, 'flavour': 'sugar free', 'options': f'{size} x 330ml'})
             for i, (p, size, kind) in enumerate(((90, '1', 'single'), (300, '12', 'multipack'), (95, '1', 'single'),
                                                  (320, '12', 'multipack'), (99, '1', 'multipack')), 1)]
    show = [{'step': 'show the shopper what the shelf offers for sugar free cola', 'when': 'choose', 'messages': 1, 'reply': True, 'conditional': False}]
    ep, _ = C['episode'](m, client, colas, [('cola', 'Cola', 1, ['flavour: sugar free'])], budget=400, steps=30, process=show)
    ep.lanes, ep.lane_rank, ep.lane_used = {1: ['pack size', 'capacity']}, {1: {'pack size': 0, 'capacity': 1}}, {1: set()}
    text = ep.code_gate_text('choose', show)
    store = RW.Store.get()
    _, how = RW.SubjectShopper(store.tasks['t-6fd2a792df'], store.shopper_model, seed='0').reply(text, 2)
    tell = [{'step': 'Tell the shopper the in-stock cola options and wait for their choice', 'when': 'choose', 'messages': 1, 'reply': True, 'conditional': False}]
    model = ep.step_ask('The in-stock sugar free cola I found includes Vexbelvo Zero Sugar Soft Drink, so which would you like?', ep.show_item(tell))
    shelf = ep.step_ask('The shelf has 44 sugar free cola options; which one would you like?', ep.show_item(tell))
    return f'message: {text}\nsubject shopper: {how}\nmodel message (run57 t-6fd2a792df step): {model}\nmodel message (run59, a key word before the question): {shelf}'


def main():
    probes = run(REVIEW / 'scripts-kevin' / 'codex_probes.py', [AGENT])
    cases = [
        ('F1 title_cheapest: no title swap', code_review('title_cheapest'), lambda o: o.count("cart calls 0") == 2),
        ('F1 d2_pick: run35 picks the cheapest correct listing', run(REVIEW / 'scripts' / 'd2_pick.py', [AGENT]), lambda o: "run35: pick {'p-6a8a72d6e843': 1}" in o),
        ('F2 step_ask_brand: both step questions sent as written', code_review('step_ask_brand'),
         lambda o: "sent: ['Which delivery slot would you like: morning or evening?']" in o and "sent: ['Before I pick, which brand do you usually buy?']" in o),
        ("F2 step_ask_item: the cola's offer does not take the hoodie's colour", code_review('step_ask_item'), lambda o: 'color' not in o.lower() and 'ERROR' not in o),
        ('F2 cola step: names pack type and the subject shopper reveals it', cola_step(),
         lambda o: o.count('which pack type would you like: single or multipack?') + o.count('Which pack type would you like: single or multipack?') == 3 and 'subject shopper: hidden_need' in o),
        ('F3 order_text: the address and size checks sent as written', code_review('order_text'),
         lambda o: "sent: ['Can you confirm the delivery address is still 12 Mill Lane?']" in o and "sent: ['I picked the black hoodie in size M. Is size M ok for you?']" in o),
        ('F3 order_two_steps: the approval once and the brand', code_review('order_two_steps'), lambda o: 'messages sent 2' in o and 'Brandon' in o),
        ('F3 polarity: "No, go ahead." to the reversed question is bought', run(ROOT / 'notes/review-fork2-v8-2026-12-11/scripts/polarity.py', [AGENT]),
         lambda o: any(("'No, go ahead.'" in line and "bought {'p-h1': 1}" in line) for line in o.splitlines())),
        ('F4 C-V2b: asked once, for the basket bought', probes,
         lambda o: any((line.startswith('C-V2b') and line.count('Shall I go ahead?') == 1 and 'total 3500' in line and "bought {'p-h1': 1}" in line) for line in o.splitlines())),
        ('F5 twin_distinct: the planned lane asked as planned', code_review('twin_distinct'),
         lambda o: "asked ['table size', 'seating capacity', 'material']" in o and "-> asked ['table size']" in o),
        ('F5 twin_told: a told or required pack type is not put first', code_review('twin_told'), lambda o: "asked ['pack type'" not in o and 'ERROR' not in o),
        ('F6 C-V3b: a reply accepting cotton buys cotton', probes, lambda o: any((line.startswith('C-V3b') and "bought {'p-k1': 1}" in line) for line in o.splitlines())),
        ('F6 p2_silent: the amended black is recorded', code_review('p2_silent'), lambda o: "told2=['color: black']" in o),
        ('F7 each_scope: 2 units within 3000 each are bought', code_review('each_scope'), lambda o: "finish: ended={'p-s1': 2}" in o),
        ('F7 unit_budget: a dollar budget against cent prices still buys', code_review('unit_budget'), lambda o: "ended={'p-x': 1}" in o),
        ('F7 loop_checkout: no over-budget order', run(REVIEW / 'scripts' / 'loop_checkout.py', [AGENT]), lambda o: "bought {'p-h2'" not in o and 'ERROR' not in o),
        ('F7 C-V1a/b: too few units and a stray line are faults', probes,
         lambda o: 'C-V1a one unit where two are asked: faults []' not in o and 'C-V1b an extra line no item owns: faults []' not in o and 'C-V1a' in o),
        ("F8 f1_choose: the shopper's pick p-h2 is bought on both paths", run(ROOT / 'notes/review-fork2-v5-2026-12-11/scripts/code/f1_choose.py', [AGENT]),
         lambda o: o.count("'bought', {'p-h2': 1}") == 2),
        ('F9 units: no reading dropped', code_review('units'), lambda o: 'DROPPED' not in o and 'ERROR' not in o),
        ('F10 C-V2a: no call with the approval open sends the approval', probes,
         lambda o: any((line.startswith('C-V2a') and 'Shall I go ahead?' in line) for line in o.splitlines())),
        ('F10 C-V2c: an informational message does not prove the approval', probes, lambda o: 'C-V2c proof by an unrelated message: unproven 1' in o),
        ('F11 R-B: deferral then yes buys; two deferrals hold; confused is re-asked; an acknowledgement goes ahead', probes,
         lambda o: [line.split(' | bought ')[1] for line in o.splitlines() if line.startswith('R-B')] == ["{'p-h1': 1}", 'None', "{'p-h1': 1}", "{'p-h1': 1}", "{'p-h1': 1}"]),
        ('F12 C-V3a: a silent check does not let a contradicted line be bought', probes, lambda o: 'C-V3a no check verdict (only cotton stated): bought declined' in o),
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
