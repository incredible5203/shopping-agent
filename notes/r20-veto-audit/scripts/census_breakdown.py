"""X0's own guard refusals on the finish path in the R19 census (120 exact-bytes replays of X0 v22-v26 paid runs:
real model output, R16 LiveWorld, world judge), per check: refused proposals whose order would score 1 or 0, by
proposer, the trap role of the would-score-0 ones, and how many refused would-score-1 proposals were followed by a
correct finish in the same episode (recovery). Read-only on the R19 scratch census."""
import json
import re
import sys
from collections import Counter, defaultdict

sys.path.insert(0, '/tmp/claude-1001/s/730787918976/scratchpad/overrestrict')
from analyze_x0 import cart_timeline, target_lines, would_score  # noqa: E402

CENSUS = '/tmp/claude-1001/s/730787918976/scratchpad/overrestrict/census-X0.json'
OUT = sys.argv[1] if len(sys.argv) > 1 else '/tmp/claude-1001/s/730787918976/scratchpad/veto-audit/census-breakdown.json'

CHECK_OF = [
    ('reply_condition_latch', r'earlier shopper condition remains unresolved'),
    ('completeness_latch', r'clause coverage or intent remains unresolved|requirement/procedure plan is unresolved|kind is not represented|opening claim'),
    ('r8_pending', r'discovered candidates still have unresolved membership'),
    ('r8_coverage', r'optimum needs scoped observed inventory coverage'),
    ('r8_ranking', r'potentially improving competitor|objective scope'),
    ('cart_binding', r'cart additions need'),
    ('quantity_basket', r'required quantity|already carted|quantity-less'),
    ('message_reserve', r'message costs are reserved|questions reserved'),
    ('money_bound', r'payable violates|known payable costs|compiled budget is not'),
    ('cart_empty', r'cart is empty'),
    ('cart_verify', r'an unverified or currently unaffordable item'),
]


def check_of(entry):
    reason = entry['reason'] or ''
    for name, pattern in CHECK_OF:
        if re.search(pattern, reason):
            if name == 'cart_verify' and entry.get('cart_detail'):
                d = entry['cart_detail'][0]
                base = d.get('base') or ['?', [], []]
                if base[0] == 'fail':
                    return 'cart_verify:attribute_or_money_fail'
                if d.get('member') == 'nonmember':
                    return 'cart_verify:nonmember'
                unknown = ' '.join(map(str, base[2] if len(base) > 2 else []))
                if d.get('member') == 'unresolved' and set(base[2]) <= {'requested product membership is unresolved'}:
                    return 'cart_verify:membership_unresolved_only'
                if 'requirement plan is unresolved' in unknown:
                    return 'cart_verify:plan_unresolved'
                if 'price/unit' in unknown:
                    return 'cart_verify:price_unit_unknown'
                if 'stock' in unknown:
                    return 'cart_verify:stock_unknown'
                return 'cart_verify:attribute_unknown'
            return name
    return 'other:' + reason[:60]


def main():
    recs = json.load(open(CENSUS))
    table = defaultdict(Counter)
    for rec in recs:
        if rec.get('outcome') == 'harness_error':
            continue
        carts = cart_timeline(rec['world_calls'])
        for entry in rec['log']:
            if entry['t'] != 'guard' or entry['ok'] or entry.get('role') not in ('cart_add', 'buy', 'decline'):
                continue
            name = check_of(entry)
            lines = target_lines(entry, carts)
            who = 'model' if entry['caller'] == 'actor' else 'code'
            if entry['role'] == 'decline':
                table[name]['decline_refused'] += 1
                continue
            ok = would_score(lines, rec)
            table[name][who + ('_would_score_1' if ok else '_would_score_0')] += 1
            if ok:
                table[name]['would_score_1_episode_scored'] += rec['outcome'] == 'correct'
            else:
                roles = sorted({rec['roles'].get(line[0], '?').split(':')[0] + ('x%d' % line[1] if line[1] != 1 else '') for line in (lines or [])})
                table[name]['trap:' + ('+'.join(roles) if len(lines or []) == 1 else 'basket(' + '+'.join(roles) + ')')] += 1
    out = {name: dict(counter) for name, counter in sorted(table.items())}
    json.dump(out, open(OUT, 'w'), indent=1)
    for name, counter in out.items():
        ones = counter.get('model_would_score_1', 0) + counter.get('code_would_score_1', 0)
        zeros = counter.get('model_would_score_0', 0) + counter.get('code_would_score_0', 0)
        print(f"{name:42} 1/0 = {ones:4}/{zeros:4}  {counter}")


if __name__ == '__main__':
    main()
