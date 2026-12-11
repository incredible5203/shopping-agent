"""The v5 review's reproductions, each judged by its right outcome (fixes after Wesley's v5 review).

Wesley's v5 review (notes/review-fork2-v5-2026-12-11) reproduced eight code findings, B1-B8, with the scripts under
its `scripts/code/`. This check runs each script on the agent under test (`python3 -I`, local only, no paid call) and
judges its output by the outcome a correct agent reaches.

- B1, B2 (V1): a requirement binds only to a key whose name is evidence of its property. "halal: yes" never binds
  to `organic`; "lid", "lens color", "lining" and "trim" never bind to the whole item's key; D1 keeps the correct
  halal jam; V2 does not overrule the correct ruling.
- B3 (F5): an answer that names the property while declining it grounds no value; number words above twelve are
  read.
- B4 (F4): a re-reading's item budgets are paired by item name.
- B5 (F1): after "wait, not yet", the code asks again before a later checkout instead of buying on the stale reply.
- B6 (F1): a stock-out on addition, as a market event or as `success: false`, never leads to a checkout with the
  out-of-stock line, and D1 does not swap to it.
- B8 (F3): a constant given in its own text is the constant; an `allOf` of number and integer is integer.

Reported, not judged (as in v4 and v3): B5's final `finish` buying after a "no" when no step is left to ask again,
B7's choose-stage step on the D2 path, and the review's "still lost" answers ("Yes." to a yes/no question, "half a
litre", "a pair", "grey" for "gray").

Usage: python3 -I checks/review_v5_cases.py AGENT_PATH
"""
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SCRIPTS = ROOT / 'notes' / 'review-fork2-v5-2026-12-11' / 'scripts' / 'code'
RUNS = HERE.parent / 'eval'


def run(name, *extra):
    got = subprocess.run([sys.executable, '-I', str(SCRIPTS / f'{name}.py'), sys.argv[1], *map(str, extra)], capture_output=True, text=True, timeout=900)
    return got.stdout + got.stderr


def main():
    out = []
    text = run('v1_bind')
    lines = [l for l in text.splitlines() if 'binding' in l]
    out.append(('B1 no requirement binds by value alone (jam yes/no, lid, lens color, lining, trim)', lines and all('binding []' in l for l in lines) and 'D2 order for halal: yes -> None' in text, f'{len(lines)} requirements'))
    text = run('v1_d1')
    out.append(('B1 D1 keeps the correct halal jam', "store cart now {'p-19e2a107e709': 1}" in text, text.strip().splitlines()[-1][:100] if text.strip() else ''))
    text = run('v1_lens2')
    out.append(('B1 the recorded "lens color" reading proves no listing on the decline-correct glasses task', 'basket None' in text, text.strip()[:120]))
    text = run('v12_overrule')
    lines = [l for l in text.splitlines() if 'overruled:' in l]
    out.append(('B2 V2 does not overrule the correct "halal: yes" ruling', lines and all('overruled: []' in l for l in lines), f'{len(lines)} rulings'))
    text = run('f5_cases')
    invented = [l for l in text.splitlines() if ' invented ' in l]
    out.append(('B3 every invented need from a declining answer is dropped', invented and all(l.startswith('OK') for l in invented), f'{sum(l.startswith("OK") for l in invented)} of {len(invented)}'))
    wanted = ('Forty-three inches at least.', 'Twenty-four cans.', 'Fifteen litres.', 'Single, please.', 'Strawberry jam, please.', 'Slip-ons, nothing with laces.')
    kept = [l for l in text.splitlines() if any(w in l for w in wanted)]
    out.append(('B3 number words above twelve and the stated values are kept', len(kept) == len(wanted) and all(l.startswith('OK') for l in kept), f'{sum(l.startswith("OK") for l in kept)} of {len(wanted)}'))
    for l in text.splitlines():
        if l.startswith('BAD true'):
            print('reported (still lost, as in v4):', l[9:110])
    text = run('f4_order', RUNS / 'run30-f2A-longbasket4')
    out.append(('B4 a re-reading in another item order keeps each item its own limit', "(\"men's sneakers\", 2800), ('cola', 126)" in text, next((l.strip() for l in text.splitlines() if 'adopted item limits' in l), '')[:120]))
    text = run('f4_reread', RUNS / 'run30-f2A-longbasket4', RUNS / 'run32-f2AE-longbasket4')
    lines = [l for l in text.splitlines() if 'correct re-reading' in l]
    out.append(('B4 control: the correct re-reading is taken, the one losing 2800 is not', lines and all('adopted: True | total dropped, 2800 lost, adopted: False' in l for l in lines), f'{len(lines)} readings'))
    text = run('f1_gate_no')
    final = next((l for l in text.splitlines() if l.startswith('final:')), '')
    import re
    asks = int((re.search(r'asks (\d+)', final) or re.search('x', 'x 0') or [0, 0])[1]) if re.search(r'asks (\d+)', final) else 0
    bought = 'bought' in final
    out.append(('B5 after "wait, not yet" the shopper is asked again before a checkout', (not bought) or asks >= 2, final[:140]))
    text = run('f1_stock')
    lines = text.splitlines()
    event = next((l for l in lines if l.startswith('event')), '')
    refused = next((l for l in lines if l.startswith('refuse_msg')), '')
    out.append(('B6 a stock-out event on addition: no checkout with the out-of-stock line', 'bought_with_stockout' not in event, event[:140]))
    out.append(('B6 a `success: false` reply: the basket is rebuilt, no partial order', "'bought', {'p-h': 1, 'p-a': 1}" in refused or "ended None" in refused, refused[:140]))
    text = run('f1_stock2')
    swap = next((l for l in text.splitlines() if l.startswith('D1 pick_swap')), '')
    out.append(('B6 D1 does not swap to a listing that sold out on addition', swap.strip() == 'D1 pick_swap ->', swap[:120]))
    text = run('f3_cases')
    out.append(('B8 a constant true given as "true" is the constant', "flat const bool given as string, no type -> {'confirm': True} []" in text, ''))
    out.append(('B8 allOf of number and integer is integer', "allOf integer vs number -> {'q': 1.5} ['args.q should be integer']" in text, ''))
    for name in ('f1_no_then_buy', 'f1_choose'):
        print(f'reported ({name}, as in v4):', ' / '.join(l.strip()[:90] for l in run(name).splitlines()[:2]))
    good = 0
    for name, ok, seen in out:
        good += bool(ok)
        print('ok ' if ok else 'BAD', name, '|', seen)
    print('passed', good, 'of', len(out))


if __name__ == '__main__':
    main()
