"""The HEAR reader's errors before and after v9's grounding (agent_v9 plan, H1; Codex C4).

Paid probe. For each constructed case the agent's own `hear` runs once with a real model call: the HEAR prompt, the
model, and the agent's `check_heard` correction. The output that reaches the grounding step is captured, and both
groundings are applied to that same output:
- v8's `grounded_needs` (needs only: the value's numbers and words must be in the answer);
- v9's (units compared by family and conversion, the item's ownership of the reply, and `free`, `drop` and budget
  changes grounded in the reply that makes them).

So the model's own reading errors are counted once, and the difference between the two groundings is the code change.

The cases cover the plan's three kinds:
- unit pairs;
- multi-item baskets (a reply about another item);
- replies that decline one property while another stands, a withdrawal, and a budget change.

An error is an expected entry missing, or an entry kept that the case forbids. Model calls go through the paid
runner's RealProxy (notes/submissions/r18-paid-eval-2026-12-08/paid_eval.py), which checks the model allowlist, keeps
the spend limit and logs every call without the key.

Usage: python3 -I hear_grounding_probe.py --v9 AGENT --v8 AGENT --key-file KEY --out DIR [--limit-usd 0.05] [--dry]
"""
import argparse
import json
import re
import runpy
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tests'))
sys.path.insert(0, str(ROOT / 'notes' / 'submissions' / 'r18-paid-eval-2026-12-08'))
import paid_eval as pe  # noqa: E402

sys.path.insert(0, str(ROOT / 'forks' / 'fork_1'))
from fork_eval import SOURCE_MODELS  # noqa: E402
pe.r16.APPROVED.update(SOURCE_MODELS)

LIB = runpy.run_path(str(ROOT / 'forks' / 'fork_2' / 'checks' / 'finish.py'), run_name='lib')

# (name, kind, items [(name, musts)], budget in cents, sent [(item, question, answer)], sizes, expected)
# expected: needs [(item, property word, value words joined by |)], free [(item, property word)], withdrawn (in free
# or drop), budget (cents or None), forbid_needs and forbid_free: entries that must not be kept.
CASES = [
    ('units_ml', 'units', [('water bottle', [])], 3000,
     [(1, 'What capacity would you like for the water bottle?', '750 ml is the size my bag pocket takes, so that one.')], [1],
     {'needs': [(1, 'capacity', '750|0.75')], 'budget': None}),
    ('units_litre', 'units', [('kettle', [])], 4000,
     [(1, 'What capacity would you like for the kettle?', 'At least 1.7 litres; I boil water for the whole office.')], [1],
     {'needs': [(1, 'capacity', '1.7|1700')], 'budget': None}),
    ('other_item', 'items', [('cardigan', []), ('hoodie', [])], 6000,
     [(1, 'What colour would you like for the cardigan?', 'Any colour is fine for the cardigan, but the hoodie has to be black.')], [1],
     {'needs': [(2, 'colo', 'black')], 'free': [(1, 'colo')], 'forbid_needs': [(1, 'colo', 'black')], 'budget': None}),
    ('second_item', 'items', [('cardigan', []), ('hoodie', [])], 6000,
     [(2, 'What material would you like for the hoodie?', 'Cotton for that one, nothing scratchy against my neck.')], [1],
     {'needs': [(2, 'material', 'cotton')], 'forbid_needs': [(1, 'material', 'cotton')], 'budget': None}),
    ('decline_one', 'decline', [('sofa', [])], 90000,
     [(1, 'What colour or material would you like for the sofa?', "I'm not fussed about colour, but it has to be leather.")], [2],
     {'needs': [(1, 'material', 'leather')], 'free': [(1, 'colo')], 'forbid_free': [(1, 'material')], 'budget': None}),
    ('withdraw', 'decline', [('lamp', ['colour: white'])], 3500,
     [(1, 'Should the lamp still be white?', "Colour doesn't matter to me any more; any will do.")], [1],
     {'withdrawn': [(1, 'colo')], 'forbid_needs': [(1, 'colo', 'white')], 'budget': None}),
    ('budget_raise', 'decline', [('headphones', [])], 5000,
     [(1, 'What noise cancelling would you like for the headphones?', 'Active noise cancelling, and I can stretch to 65 dollars for it.')], [1],
     {'needs': [(1, 'noise', 'active')], 'budget': 6500}),
]


def plain(text):
    return re.sub(r'[^a-z0-9.]+', ' ', str(text).lower())


def need_hits(entries, item, prop, value, single):
    out = []
    for e in entries or []:
        if not isinstance(e, dict):
            continue
        number = e.get('item') if not single else 1
        prop_text, _, value_text = str(e.get('need') or '').partition(':')
        if str(number) == str(item) and prop in plain(prop_text) and any(v in plain(value_text) for v in value.split('|')):
            out.append(e)
    return out


def prop_hits(entries, item, prop, single):
    return [e for e in entries or [] if isinstance(e, dict) and (single or str(e.get('item')) == str(item))
            and prop in plain(str(e.get('property') or ''))]


def errors(out, want, single):
    found = []
    out = out if isinstance(out, dict) else {}
    for item, prop, value in want.get('needs', []):
        if not need_hits(out.get('needs'), item, prop, value, single):
            found.append(f'missing need {prop}={value} (item {item})')
    for item, prop in want.get('free', []):
        if not prop_hits(out.get('free'), item, prop, single):
            found.append(f'missing free {prop} (item {item})')
    for item, prop in want.get('withdrawn', []):
        if not (prop_hits(out.get('free'), item, prop, single) or prop_hits(out.get('drop'), item, prop, single)):
            found.append(f'missing withdrawal of {prop} (item {item})')
    for item, prop, value in want.get('forbid_needs', []):
        if need_hits(out.get('needs'), item, prop, value, single):
            found.append(f'kept forbidden need {prop}={value} (item {item})')
    for item, prop in want.get('forbid_free', []):
        if prop_hits(out.get('free'), item, prop, single):
            found.append(f'kept forbidden free {prop} (item {item})')
    budget = out.get('budget')
    budget = budget if isinstance(budget, (int, float)) and not isinstance(budget, bool) and budget > 0 else None
    if budget != want.get('budget'):
        found.append(f'budget {budget} where {want.get("budget")} is right')
    return found


def episode(m, items, budget):
    ep = m.Loom({'environment': {'policy_view': {'query': 'hear probe', 'tools': [], 'max_steps': 38}, 'binding': {}}})
    ep.no_credit = True
    ep.items = [m.Item(name, '', 1, list(musts)) for name, musts in items]
    ep.budget = budget
    ep.brief = {'budget_scope': 'total', 'budget_unit': 'US cents', 'process': [], 'roles': {}}
    return ep


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--v9', required=True)
    ap.add_argument('--v8', required=True)
    ap.add_argument('--key-file', required=True)
    ap.add_argument('--out', required=True, type=Path)
    ap.add_argument('--limit-usd', type=float, default=0.05)
    ap.add_argument('--dry', action='store_true', help='Answer every model call with {} and send nothing.')
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=False)
    key = open(args.key_file).read().strip()
    budget = pe.Budget(args.limit_usd, 60)
    m9, _ = LIB['load'](args.v9)
    m8, _ = LIB['load'](args.v8)
    totals = {'model': 0, 'v8': 0, 'v9': 0}
    for name, kind, items, cents, sent, sizes, want in CASES:
        proxy = pe.RealProxy(None, key=key, budget=budget, log=args.out / 'calls.jsonl', episode=name, dry=args.dry)
        m9.ProxyClient = lambda **kwargs: proxy
        m9._llm = proxy
        if isinstance(getattr(m9, '_llm_short', None), dict):
            m9._llm_short.clear()
        ep9, ep8 = episode(m9, items, cents), episode(m8, items, cents)
        captured = {}
        grounded9 = ep9.grounded_needs

        def capture(sent_, heard, grounded9=grounded9, captured=captured):
            captured['heard'] = json.loads(json.dumps(heard, default=str))
            return grounded9(sent_, heard)
        ep9.grounded_needs = capture
        error = None
        try:
            out9 = ep9.hear(list(sent), sizes=list(sizes))
        except Exception as exc:
            out9, error = {}, f'{type(exc).__name__}: {exc}'[:200]
        heard = captured.get('heard') or {}
        out8 = ep8.grounded_needs(list(sent), json.loads(json.dumps(heard)))
        single = len(items) == 1
        row = {'case': name, 'kind': kind, 'sent': sent, 'model': heard, 'v8': out8, 'v9': out9,
               'errors': {'model': errors(heard, want, single), 'v8': errors(out8, want, single), 'v9': errors(out9, want, single)},
               'cost': round(proxy.episode_cost, 5), 'error': error}
        for k in totals:
            totals[k] += len(row['errors'][k])
        with open(args.out / 'results.jsonl', 'a') as handle:
            handle.write(json.dumps(row, default=str) + '\n')
        print(json.dumps({'case': name, 'errors': row['errors'], 'cost': row['cost'], 'error': error}), flush=True)
    print(json.dumps({'errors': totals, 'cases': len(CASES), 'spent': round(budget.spent, 5), 'calls': budget.calls,
                      'refused': budget.refused}))


if __name__ == '__main__':
    main()
