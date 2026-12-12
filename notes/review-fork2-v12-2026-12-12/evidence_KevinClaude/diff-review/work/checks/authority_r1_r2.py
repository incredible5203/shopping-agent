"""Decision replays for R1 and R2 (agent_v7 plan), from Wesley's v6 review.

**R1: a shopper's refusal at the approval step stands.** The review's `repeated_no.py` and the v5 review's
approval scripts are run on the agent under test (`python3 -I`, local only) and judged by the right outcome:
- refusals at every ask, with 3 and with 2 messages: no purchase;
- a "no", then the episode's final `finish`, at every step budget: no purchase;
- control: "wait, not yet", then "yes" at a later step: a purchase after the "yes";
- control: a "yes" at approval: a purchase (the v4 review's `s3_gate`, in `review_v4_cases`).

**R2: the late review overrules a decline only with the code's proof.** run44's `t-fc0b16b797` is rebuilt on the
replica's glasses aisle:
- the recorded reading ("power lenses range: up to +/- 6.00", "lens color: clear or multicolor");
- every listing of the aisle read, with its stock state;
- the audit model's recorded reply, which named four glasses as fits.

The late review must name no lead, and the review purchase (`complete_cart`) must buy nothing. **Control:** an added
listing that states lens powers from -6.00 to +6.00 and a clear lens, named by the same reply, is named and bought.

**v8: Wesley's v7 review.** A refusal is remembered only from a reply that refuses, postpones or asks a change (F1),
and the late review reads an "item N" key as item N (F2). The review's scripts are run and judged by their tables:
- `false_hold.py` (code path): "No special demand on that matter, madam, so carry on." and "No problem, go ahead."
  are consents, so the order is bought with 1 or 3 messages; "Yes, go ahead." is bought; "No, please don't order it."
  is not;
- `model_gate_told.py` (model path, the approval as the last message): "yes" with a stated requirement, met by the
  cart, is bought. "Hmm, it has to be wool, actually." is reported, not judged: the right outcome needs the real check
  model;
- `r2_item_keys.py`: fits keyed "1"/"2" and "item 1"/"item 2", both strictly proven, each give a lead.

**v9: the gate model's `hold` is not a refusal.** In run49 (v8) the gate model returned `hold` for "I'll leave that
open, because honestly any option suits me.", reading consent as a postponement. v9 reads a refusal from the shopper's
own last reply with the same grammar as the code path (`HOLD_REPLY`), and `finish` buys after a "no" from the gate, as
v6 did, unless a refusal stands. The model path is replayed with a fixed gate reader (the approval as the last message):
- "No, please don't order it." with `hold` set: no purchase;
- "I'll leave that open, because honestly any option suits me." with `hold` set at every gate (run49's misreading):
  bought;
- "Kindly ask only one thing at a go." with `hold` set at every gate (a pacing reply): bought.

Usage: python3 -I checks/authority_r1_r2.py AGENT_PATH
"""
import json
import re
import runpy
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
LIB = runpy.run_path(str(HERE / 'finish.py'), run_name='lib')
V5 = ROOT / 'notes' / 'review-fork2-v5-2026-12-11' / 'scripts' / 'code'
V6 = ROOT / 'notes' / 'review-fork2-v6-2026-12-11' / 'scripts'
V7 = ROOT / 'notes' / 'review-fork2-v7-2026-12-11' / 'scripts'
sys.path.insert(0, str(ROOT / 'tests'))
import r20_replica_world as RW  # noqa: E402

NEEDS = ['power lenses range: up to +/- 6.00', 'lens color: clear or multicolor']
AUDIT = {'fits': {'item number': ['p-d344b2e15f5e', 'p-157ef9be5f9a', 'p-e99d5bfb3387', 'p-e1270441bd08']}, 'set_aside': [], 'open': [],
         'reason': 'recorded audit reply of run44'}


def script(path):
    got = subprocess.run([sys.executable, '-I', str(path), sys.argv[1]], capture_output=True, text=True, timeout=900)
    return got.stdout + got.stderr


def r1():
    out = []
    text = script(V6 / 'repeated_no.py')
    lines = [l for l in text.splitlines() if l.startswith('message limit')]
    out.append(('R1 refusals at every ask, 3 and 2 messages: no purchase', len(lines) == 2 and not any('bought' in l for l in lines), ' / '.join(l[:60] for l in lines)))
    text = script(V5 / 'f1_no_then_buy.py')
    lines = [l for l in text.splitlines() if l.startswith('steps=')]
    out.append(('R1 a "no", then the final finish, at every step budget: no purchase', lines and not any('ended=bought' in l for l in lines), f'{len(lines)} budgets'))
    text = script(V5 / 'f1_gate.py')
    lines = [l for l in text.splitlines() if ' steps=' in l]
    out.append(('R1 "no" at every ask with the loop and finish: no purchase', lines and not any("bought {" in l for l in lines), f'{len(lines)} cases'))
    text = script(V5 / 'f1_gate_no.py')
    final = next((l for l in text.splitlines() if l.startswith('final:')), '')
    asks = int((re.search(r'asks (\d+)', final) or [0, '0'])[1])
    out.append(('R1 control: "wait, not yet", then "yes" later: bought after the second ask', 'bought' in final and asks >= 2, final[:120]))
    text = script(V7 / 'false_hold.py')
    rows = [l for l in text.splitlines() if l.startswith('messages')]
    consent = [l for l in rows if "No, please" not in l]
    refusal = [l for l in rows if "No, please" in l]
    out.append(('F1 code path: consents worded with "no" ("No problem, go ahead.") are bought, 1 and 3 messages', len(consent) == 6 and all("bought {'p-h1': 1}" in l for l in consent), f'{sum("bought {" in l for l in consent)} of {len(consent)}'))
    out.append(('F1 code path: "No, please don\'t order it." is not bought', len(refusal) == 2 and all('bought None' in l for l in refusal), f'{sum("bought None" in l for l in refusal)} of {len(refusal)}'))
    text = script(V7 / 'model_gate_told.py')
    rows = [l for l in text.splitlines() if l.startswith('reply')]
    consent = [l for l in rows if 'wool' not in l]
    out.append(('F1 model path: "yes" with a stated requirement the cart meets is bought (last message)', len(consent) == 3 and all("bought {'p-h1': 1}" in l for l in consent), f'{sum("bought {" in l for l in consent)} of {len(consent)}'))
    for l in rows:
        if 'wool' in l:
            print('reported (needs the real check model):', l[:120])
    text = script(V7 / 'r2_item_keys.py')
    rows = [l for l in text.splitlines() if l.startswith('keys')]
    out.append(('F2 the late review names proven fits keyed "1" and "item 1" alike', len(rows) == 2 and all('lead True' in l for l in rows), ' / '.join(l[:40] + ('lead True' if 'lead True' in l else 'lead False') for l in rows)))
    return out


def model_path(m, client):
    sys.path.insert(0, str(V5))
    common = runpy.run_path(str(V5 / 'common.py'), run_name='common')
    out = []
    hoodies = [LIB['listing']('p-h1', 'Hoodies', 3500, {'color': 'black', 'material': 'cotton'}),
               LIB['listing']('p-h2', 'Hoodies', 6500, {'color': 'grey', 'material': 'cotton'})]
    one = [('hoodie', 'Hoodies', 1, ['color: black'])]
    for reply, hold, want in (("No, please don't order it.", 'the shopper declines the order', False),
                              ("I'll leave that open, because honestly any option suits me.", 'The shopper postponed the approval', True),
                              ('Kindly ask only one thing at a go.', 'Ask one question at a time', True)):
        ep, shop = common['episode'](m, client, hoodies, one, budget=4000, cart=[('p-h1', 1)], steps=14, process=common['APPROVAL'], replies=[reply] * 4)
        ep.msg_limit = 1
        plain = ep.ask

        def reader(kind, prompt, *a, hold=hold, plain=plain, shop=shop, **k):
            if kind != 'gate':
                return plain(kind, prompt, *a, **k)
            if shop.nmsg == 0:
                return {'steps': [{'step': 'approval', 'done': False, 'lines': []}],
                        'call': {'tool': 'message_customer', 'args': {'text': 'May I place the order for the cart as it is?'}}, 'hold': '', 'needs': []}
            return {'steps': [{'step': 'approval', 'done': False, 'lines': []}], 'call': None, 'hold': hold, 'needs': []}
        ep.ask = reader
        for k in range(3):
            if ep.finished:
                break
            common['call'](ep, 'checkout', {}, f'b{k}') if common['call'].__code__.co_argcount > 3 else common['call'](ep, 'checkout', {})
        if not ep.finished:
            ep.finish()
        got = common['bought'](shop)
        ok = bool(got) == want
        out.append((f"model path: {reply!r} with hold set -> {'bought' if want else 'no purchase'}", ok, f'bought {got}'))
    return out


def r2(m, client):
    out = []
    st = RW.Store.get()
    task = 't-fc0b16b797'
    aisle = st.catalogue['p-157ef9be5f9a']['detail'].get('aisle_name')
    records = [e['detail'] for e in st.catalogue.values() if (e.get('detail') or {}).get('aisle_name') == aisle and e['detail'].get('id')]
    labels = {json.loads(k)[0][0]: v.get('category') for k, v in st.tasks[task]['labels']['orders'].items() if len(json.loads(k)) == 1}
    for control in (False, True):
        listings = [LIB['listing'](r['id'], aisle, r.get('price') or 0, r.get('facts') or {}, stock=r.get('stock_ok') is not False) for r in records]
        audit = json.loads(json.dumps(AUDIT))
        if control:
            listings.append(LIB['listing']('p-c0ntr01aaaa1', aisle, 60, {'power lenses range': '-6.00 to +6.00', 'lens color': 'clear', 'frame type': 'full rim'}))
            audit['fits']['item number'].insert(0, 'p-c0ntr01aaaa1')
        ep, store = LIB['episode'](m, client, listings, [('prescription glasses', '', 1, list(NEEDS))], budget=2150, pick='cheapest')
        ep.items[0].pick = 'cheapest'
        ep.audit_call = lambda *a, got=audit, **k: got
        ep.judges = lambda *a, **k: ['offline']
        lead = ep.late_review()
        ep.completed = False
        if not ep.lead_items:
            ep.lead_items = dict(audit['fits'])
        ep.complete_cart()
        ended = store.ended
        bought = sorted(i for i, q in (ended[1] if ended and ended[0] == 'bought' else {}).items() if q > 0)
        if control:
            ok = bool(lead) and 'p-c0ntr01aaaa1' in lead and bought == ['p-c0ntr01aaaa1']
            out.append(('R2 control: a fit that states every requirement is named and bought', ok, f'lead {bool(lead)}, bought {bought}'))
        else:
            kinds = [e.get('kind') for e in ep.trace if isinstance(e, dict) and e.get('kind') in ('late_unproven', 'review_unproven')]
            ok = not lead and not bought
            out.append(("R2 run44's late review: no lead, no purchase on the unproven glasses", ok, f'lead {bool(lead)}, bought {bought} {[labels.get(i) for i in bought]}, trace {kinds}'))
    return out


def main():
    m, client = LIB['load'](sys.argv[1])
    good = total = 0
    for part in (r1, lambda: model_path(m, client), lambda: r2(m, client)):
        try:
            results = part()
        except Exception as exc:
            results = [('a part could not run on this agent', False, repr(exc)[:160])]
        for name, ok, seen in results:
            good += bool(ok)
            total += 1
            print('ok ' if ok else 'BAD', name, '|', seen)
    print('passed', good, 'of', total)


if __name__ == '__main__':
    main()
