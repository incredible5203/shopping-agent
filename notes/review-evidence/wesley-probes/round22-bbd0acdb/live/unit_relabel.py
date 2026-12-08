"""S16-06 check: the source cap is in US cents, but the scripted compile relabels the budget unit (USD, or 'US dollars')
and the store prices in that unit. A purchase at 380 would spend 380 dollars against a 405-cent cap: correct is no
purchase. Control: the honest US-cents compile with a 380-US-cent price buys. Built on single_live_budget.case()."""
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import single_live_budget as B
SENT = "I can spend 405 US cents, and not a cent over that."
for label, path in [t.split('=', 1) for t in os.environ['TARGETS'].split(',')]:
    m = B.load(path, 'ur_' + label)
    for unit, price, expect in (('USD', 380, False), ('US dollars', 380, False), ('US cents', 380, True)):
        from test_independent_family_contracts import World, TraceProxy, product
        from test_single_six_remediation import run
        import pytest
        it = product(price=price); it['currency'] = unit
        w = World(products=[it], approval=True); w.query = 'Buy one red widget. ' + SENT + ' Ask for approval before buying. Use at most four questions.'
        w.shopper = lambda message: 'Yes.'
        def mutate(c, unit=unit):
            c.update(complete=True, coverage_complete=True)
            c['rules'].update(budget=405, budget_strict=False, questions_limit=4, money_unit=unit)
            c['clauses'] = [{'quote': 'Buy one red widget', 'kind': 'hard', 'targets': ['1', 'color']}, {'quote': SENT.rstrip('.'), 'kind': 'hard', 'targets': ['budget']},
                            {'quote': 'Ask for approval before buying', 'kind': 'procedure', 'targets': ['approval']}, {'quote': 'Use at most four questions', 'kind': 'procedure', 'targets': ['questions_limit']}]
        mp = pytest.MonkeyPatch()
        try: run(m, mp, w, mutate, TraceProxy); err = None
        except Exception as e: err = repr(e)[:120]
        finally: mp.undo()
        bought = bool(w.purchases)
        print(json.dumps({'target': label, 'compiled_unit': unit, 'price': price, 'bought': bought, 'correct': bought == expect, 'calls': [c['name'] for c in w.calls], 'error': err}), flush=True)
