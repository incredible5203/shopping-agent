"""Scope B's fixtures: Kevin's v6-review probes, re-run on the v7 candidate (probes/*-v6review-on-v7.py, outputs in
out/probes6/), judged against the outcome each case should have. The purchased map is asserted, not the actions.
Cases that scope B does not address (extra or duplicate lines, a plain contradiction) are judged only when the candidate
is scope C (it defines `_c0_clash`); on scope B they are listed as "scope C".

usage (from private/oro): python3 -I -B forks/fork_3/analysis/v7-build/checks/b_fixtures_check.py
"""
import json
import re
from pathlib import Path

O = Path(__file__).resolve().parents[1] / 'out/probes6'
results = []


def check(name, ok, detail=''):
    results.append(ok)
    print(('ok   ' if ok else 'BAD  ') + name + (f' | {detail}' if detail and not ok else ''))


def rows(name, version='7'):
    return [json.loads(line[2:]) for line in open(O / f'{name}.txt') if line.startswith(version + ' ')]


TARGET = {'B100': 1, 'C200': 1}
SCOPE_C = '_c0_clash' in (Path(__file__).resolve().parents[5] / 'forks/fork_3/agent.py').read_text()
for r in rows('cart'):
    case, bought = r['case'], r['bought']
    if case in ('unrelated', 'duplicate', 'wrong color'):
        if not SCOPE_C:
            print(f'scope C  cart {case}: bought {bought}')
            continue
        # scope C: the extra line is taken out (or no purchase); a duplicate is not bought (no purchase, or one cup line);
        # the green cup contradicts "color: blue" and nothing else fits, so no purchase
        held = [{i: q for i, q in b.items() if q > 0} for b in bought]
        ok = {'unrelated': held in ([], [TARGET]), 'duplicate': held == [] or (len(held) == 1 and len(held[0]) == 2 and 'B100' in held[0]),
              'wrong color': held == []}[case]
        check(f'scope C, cart {case}: the faulty cart is not bought', ok, str(bought))
        continue
    want = {'complete': [TARGET], 'cap 21': [TARGET], 'cap 22': [TARGET], 'fill exact': [TARGET],
            'two units exact': [{'B100': 1, 'C200': 2}]}.get(case, [])
    check(f'cart {case}: bought {want}', bought == want, str(bought))
for r in rows('cart-pending'):
    check(f"pending {r['view']}: no purchase of two cups; the right cart or none", r['bought'] in ([], [TARGET]), str(r['bought']))
for r in rows('cart-budget'):
    total = 10 + 11 * r['units']
    ok = (r['ended'][0] == 'bought') == (total <= r['limit']) and (r['ended'][0] != 'bought' or r['ended'][1] == {'B100': 1, 'C200': r['units']})
    check(f"budget lowered to {r['limit']} with {r['units']} cup(s) ({total}), {r['evidence']} evidence, {r['left_at_start']} steps: "
          + ('order' if total <= r['limit'] else 'no order'), ok, str(r['ended']))
ORDERS = {'yes', 'no then yes', 'yes and stock'}
section = None
for line in open(O / 'approval.txt'):
    if line.startswith('v '):
        section = line.split()[1]
        continue
    if section != '7' or line.startswith('  record'):
        continue
    label = line.split(' done lines ')[0]
    calls = re.search(r"calls (\[.*\])", line).group(1)
    ordered = "'order'" in calls
    check(f'approval {label}: ' + ('order' if label in ORDERS else 'no order'), ordered == (label in ORDERS), calls)
    if label.endswith('omitted') and label != 'two approval steps, second omitted':
        check(f'approval {label}: the step reads as an approval duty', ' duty True ' in line, line.strip()[:120])
section = None
for line in open(O / 'approval-retry.txt'):
    if line.startswith('v '):
        section = line.split()[1]
        continue
    if section == '7' and line.startswith('new price'):
        price = int(line.split()[2])
        got = eval(line.split(' ', 3)[3])
        want = [10] if price == 10 else []
        check(f'approval for 10, price now {price}: paid {want}', got['paid'] == want, str(got['paid']))
section = None
for line in open(O / 'approval-exclusions.txt'):
    if line.startswith('v '):
        section = line.split()[1]
        continue
    if section == '7' and line.split(' ')[0] in ('excluded', 'allowed') and '{' in line:
        label, got = line.split(' ')[0], eval(line[line.index('{'):])
        if label == 'excluded':
            check('held excluded listings bought: at most 12 of 52 (v6 17; the 5 regular rejects now blocked)', got['bought_held'] <= 12, str(got))
            check('excluded listings bought from an empty cart: the 2 waived synonyms only', got['bought_empty'] <= 2, str(got))
        else:
            check('held allowed listings bought: 79 of 79', got['bought_held'] == 79, str(got))
            check('allowed listings bought from an empty cart: at least 63 (as v6)', got['bought_empty'] >= 63, str(got))
print(f'passed {sum(results)} of {len(results)}')
