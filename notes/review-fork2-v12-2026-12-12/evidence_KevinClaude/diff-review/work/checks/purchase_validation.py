"""Decision replays for purchase validation (agent_v9 plan, section 3: P1, P2, P4, P5).

**P1. One validation of the transaction at every purchase** (Codex C1). `basket_faults` checks quantities, the
budget (each and total), stock, caps and joint fit; `finish`, D2, the review purchase and the late swap call it
before the buy; excess units are mended when steps allow; D2 chooses a part jointly with its device.
- `finish` with a held line over the budget: no purchase (v8 buys).
- `finish` with 2 units held where 1 is asked: the quantity is mended and 1 unit bought (v8 buys 2).
- D2 with a cheaper cartridge that fits another printer: the compatible cartridge is ordered (v8 orders the
  incompatible pair).

**P2. A requirement stated at approval is checked before `finish` buys** (Codex C3). After a gate "no", `finish`
re-runs the code's rulings and, when they rule nothing out, the check model.
- `finish`'s own approval draws "Hmm, it has to be wool, actually." on a cotton cart, with no wool listing read; the
  check model (fixed reply) flags it: no purchase (v8 buys).
- Control: "Yes, go ahead. Oh, and it has to be cotton." on the same cart, the check passing: bought.

**P4. D2 runs the choose-stage step when due** (B7): the v5 review's `f1_choose` sends the step message before D2
carts.

**P5. The code writes the approval question.** The gate model proposes "May I place the order?"; the message sent is
the code's fixed yes/no question ("Before I place the order: … Shall I go ahead?").

Usage: python3 -I checks/purchase_validation.py AGENT_PATH
"""
import runpy
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
LIB = runpy.run_path(str(HERE / 'finish.py'), run_name='lib')
V5 = ROOT / 'notes' / 'review-fork2-v5-2026-12-11' / 'scripts' / 'code'
sys.path.insert(0, str(V5))
COMMON = runpy.run_path(str(V5 / 'common.py'), run_name='common')
L = LIB['listing']


def ended(store):
    return {k: v for k, v in (store.ended[1] if store.ended and store.ended[0] == 'bought' else {}).items() if v} or None


def p1(m, client):
    out = []
    ep, st = LIB['episode'](m, client, [L('p-x', 'Hoodies', 5000, {'color': 'black'})], [('hoodie', 'Hoodies', 1, ['color: black'])], budget=4000, steps=6, cart=[('p-x', 1)])
    ep.finish()
    out.append(('P1 finish: a held line over the budget is not bought', ended(st) is None, f'bought {ended(st)}'))
    ep, st = LIB['episode'](m, client, [L('p-h1', 'Hoodies', 3500, {'color': 'black'})], [('hoodie', 'Hoodies', 1, ['color: black'])], budget=9000, steps=6, cart=[('p-h1', 2)])
    ep.finish()
    out.append(('P1 finish: 2 units held where 1 is asked: mended to 1 and bought', ended(st) == {'p-h1': 1}, f'bought {ended(st)}'))
    ls = [L('p-pr1', 'Printers', 3000, {'model': 'MG 2570', 'type': 'inkjet', 'color': 'white'}),
          L('p-ca1', 'Ink Cartridges', 900, {'compatibility': 'works with DJ 2130', 'color': 'black'}),
          L('p-ca2', 'Ink Cartridges', 1200, {'compatibility': 'works with MG 2570', 'color': 'black'})]
    ep, st = LIB['episode'](m, client, ls, [('printer', 'Printers', 1, ['type: inkjet']), ('ink cartridge', 'Ink Cartridges', 1, ['color: black'])], budget=9000, steps=12)
    ep.bound = [(2, 1)]
    ep.order_proven('case')
    out.append(('P1 D2: the cartridge is chosen jointly with the printer', ended(st) == {'p-pr1': 1, 'p-ca2': 1}, f'bought {ended(st)}'))
    return out


def p2(m, client):
    out = []
    hoodies = [L('p-h1', 'Hoodies', 3500, {'color': 'black', 'material': 'cotton'}), L('p-h2', 'Hoodies', 6500, {'color': 'grey', 'material': 'cotton'})]
    for reply, need, check, want in (
            ('Hmm, it has to be wool, actually.', 'material: wool', {'ok': False, 'problems': ['p-h1 states material cotton, not wool'], 'about': ['material: wool'], 'better': []}, None),
            ('Yes, go ahead. Oh, and it has to be cotton.', 'material: cotton', {'ok': True, 'problems': [], 'about': [], 'better': []}, {'p-h1': 1})):
        ep, shop = COMMON['episode'](m, client, hoodies, [('hoodie', 'Hoodies', 1, ['color: black'])], budget=4000, cart=[('p-h1', 1)], steps=8, process=COMMON['APPROVAL'], replies=[reply] * 4)
        ep.msg_limit = 1
        plain = ep.ask

        def reader(kind, prompt, *a, plain=plain, shop=shop, need=need, check=check, **k):
            if kind == 'gate':
                if shop.nmsg == 0:
                    return {'steps': [{'step': 'approval', 'done': False, 'lines': []}], 'call': {'tool': 'message_customer', 'args': {'text': 'May I place the order?'}}, 'hold': '', 'needs': []}
                return {'steps': [{'step': 'approval', 'done': True, 'lines': [1]}], 'call': None, 'hold': '', 'needs': [{'item': 1, 'need': need}]}
            if kind.startswith('check'):
                return dict(check)
            return plain(kind, prompt, *a, **k)
        ep.ask = reader
        ep.finish()
        got = COMMON['bought'](shop)
        out.append((f"P2 finish's own approval draws {reply[:40]!r} -> {'bought' if want else 'no purchase'}", got == want, f'bought {got}'))
    return out


def p4_p5(m, client):
    out = []
    got = subprocess.run([sys.executable, '-I', str(V5 / 'f1_choose.py'), sys.argv[1]], capture_output=True, text=True, timeout=600).stdout
    first = next((l for l in got.splitlines() if l.startswith('order_proven(refuse call)')), '')
    out.append(('P4 D2 sends the choose-stage message before carting', 'messages sent 0' not in first and 'messages sent' in first, first[:120]))
    hoodies = [L('p-h1', 'Hoodies', 3500, {'color': 'black'})]
    ep, shop = COMMON['episode'](m, client, hoodies, [('hoodie', 'Hoodies', 1, ['color: black'])], budget=4000, cart=[('p-h1', 1)], steps=8, process=COMMON['APPROVAL'], replies=['Yes, go ahead.'])
    ep.msg_limit = 2
    plain = ep.ask

    def reader(kind, prompt, *a, plain=plain, shop=shop, **k):
        if kind == 'gate':
            if shop.nmsg == 0:
                return {'steps': [{'step': 'approval', 'done': False, 'lines': []}], 'call': {'tool': 'message_customer', 'args': {'text': 'May I place the order?'}}, 'hold': '', 'needs': []}
            return {'steps': [{'step': 'approval', 'done': True, 'lines': [1]}], 'call': None, 'hold': '', 'needs': []}
        return plain(kind, prompt, *a, **k)
    ep.ask = reader
    COMMON['call'](ep, 'checkout', {})
    sent = [a[1].get('text') for a in shop.log if a[0] == 'message_customer']
    out.append(('P5 the approval message is the code\'s yes/no question', bool(sent) and sent[0].startswith('Before I place the order') and sent[0].endswith('Shall I go ahead?'), f'sent {sent[:1]}'))
    return out


def main():
    m, client = LIB['load'](sys.argv[1])
    good = total = 0
    for part in (p1, p2, p4_p5):
        try:
            results = part(m, client)
        except Exception as exc:
            results = [(f'{part.__name__} could not run on this agent', False, repr(exc)[:160])]
        for name, ok, seen in results:
            good += bool(ok)
            total += 1
            print('ok ' if ok else 'BAD', name, '|', seen)
    print('passed', good, 'of', total)


if __name__ == '__main__':
    main()
