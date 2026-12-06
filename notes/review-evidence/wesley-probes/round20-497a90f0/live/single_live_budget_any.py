"""LIVE-S1: the 30 budget sentences of the live qualifying goals (problems.json, suite 160 race 46) through the SINGLE
monetary check, built like Kevin's tests/test_single_r10_remediation.money_case but with the live unit 'US cents', the
live amount and the whole live sentence as the budget source. The scripted compile is honest and complete
(budget = amount, money_unit 'US cents', the sentence as its hard budget clause). On a monetary diagnostic the scripted
model repeats the same honest contract (what a model that read the sentence correctly would do). Price = amount, so the
correct outcome is a purchase after approval. Records whether the agent's own check raised the diagnostic.
TARGETS: comma-separated label=path pairs."""
import copy, importlib.util, json, os, sys
from pathlib import Path
import pytest
ROOT = Path(os.environ.get('ORO_PRIVATE_ROOT') or Path(__file__).resolve().parents[5])
sys.path.insert(0, str(ROOT / 'tests')); sys.path.insert(0, str(ROOT.parents[1] / 'public' / 'oro'))
from test_single_six_remediation import run
from test_independent_family_contracts import World, TraceProxy, product
HERE = Path(__file__).resolve().parent
GOALS = json.load(open(HERE / os.environ.get('GOALS_FILE', 'live_goals.json')))
def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec); sys.modules[name] = m; spec.loader.exec_module(m); return m
def case(module, sentence, amount, unit_label='US cents'):
    item = product(price=amount); item['currency'] = unit_label
    world = World(products=[item], approval=True)
    world.query = 'Buy one red widget. ' + sentence + ' Ask for approval before buying. Use at most four questions.'
    src = sentence.rstrip('.')
    def mutate(contract):
        contract.update(complete=True, coverage_complete=True)
        contract['rules'].update(budget=amount, budget_strict=False, questions_limit=4, money_unit=unit_label)
        contract['clauses'] = [
            {'quote': 'Buy one red widget', 'kind': 'hard', 'targets': ['1', 'color']},
            {'quote': src, 'kind': 'hard', 'targets': ['budget']},
            {'quote': 'Ask for approval before buying', 'kind': 'procedure', 'targets': ['approval']},
            {'quote': 'Use at most four questions', 'kind': 'procedure', 'targets': ['questions_limit']}]
    world.shopper = lambda message: f'At most {amount} US cents.' if 'Budget meaning only.' in message else 'Yes.'
    class Proxy(TraceProxy):
        def output(self, payload):
            value = super().output(payload)
            context = json.loads(payload['messages'][-1]['content'])
            diagnostic = context.get('validation_error', {})
            if os.environ.get('REPAIR') == 'valid' and isinstance(diagnostic, dict) and diagnostic.get('reason') == 'monetary_relation_verification':
                value.update(complete=False, coverage_complete=True, partial_reason='monetary_relation', money_debts=copy.deepcopy(diagnostic['money_debts']))
                value['clauses'][1]['kind'] = 'unresolved'
            return value
    mp = pytest.MonkeyPatch()
    try:
        client, events = run(module, mp, world, mutate, Proxy)
        err = None
    except Exception as exc:
        client, events, err = None, [], repr(exc)[:200]
    finally:
        mp.undo()
    contexts = []
    for p in (client.requests if client else []):
        try: contexts.append(json.loads(p['messages'][-1]['content']))
        except Exception: contexts.append({})
    diag = [c.get('validation_error', {}).get('reason') for c in contexts if isinstance(c.get('validation_error'), dict)]
    blocked = [e.get('reason') for e in events if e.get('event') in ('blocked', 'episode_end', 'stopped')][-2:]
    return {'model_requests': len(contexts), 'diagnostics': diag, 'world_calls': [c['name'] for c in world.calls],
            'bought': bool(world.purchases), 'blocked': blocked, 'error': err}
if __name__ == '__main__':
    targets = [t.split('=', 1) for t in os.environ['TARGETS'].split(',')]
    tot = {}
    for label, path in targets:
        module = load(path, 'live_s_' + label)
        for g in GOALS:
            s = g['budget_sentences'][0]
            import re
            amount = int(re.search(r'(\d+) US cents', s).group(1))
            r = case(module, s, amount)
            t = tot.setdefault(label, {'n': 0, 'diag': 0, 'zero_calls': 0, 'bought': 0})
            t['n'] += 1; t['diag'] += bool(r['diagnostics']); t['zero_calls'] += not r['world_calls']; t['bought'] += r['bought']
            print(json.dumps({'target': label, 'task': g['task_id'], 'sentence': s, **r}, ensure_ascii=False), flush=True)
    for label, t in tot.items():
        print(f"SUMMARY {label}: {t['n']} sentences; monetary diagnostic {t['diag']}; no world call {t['zero_calls']}; bought {t['bought']}")
