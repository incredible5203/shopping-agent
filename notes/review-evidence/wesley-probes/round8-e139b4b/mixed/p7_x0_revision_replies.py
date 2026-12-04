"""R7 X0 F3/denial status: replies to the runtime revision-confirmation question, X0 v4 vs reviewed v3.
Method level (the same LivePlan observe/apply/guard calls the controller makes). Uses the repo's own test fixtures
(tests/test_mining_runtime.py) read-only."""
import copy, sys
from common7 import X0, PRIVATE, old_path, load
sys.path.insert(0, str(PRIVATE / 'tests'))
from test_mining_runtime import TOOLS, plan, record, requirement


def harness(B):
    def fresh():
        v = B.LivePlan('Buy one red item, spend at most 100 credits. Ask for approval before buying.', copy.deepcopy(TOOLS), 'mixed_adaptive')
        v.apply(plan(record_bindings={'price_path': ['price'], 'stock_path': ['in_stock'], 'currency_path': ['currency']}), 0)
        return v
    def obs(v, data, name='ReadItem', args=None, step=1):
        args = {'id': 'a'} if args is None else args
        v.observe(data, name, args, step, v.role(name, args), v.catalog)
    def confirm_question(v):
        return next((t for t in v.work if t.get('args', {}).get('message', '').startswith(('You said', 'Confirm change'))), None)
    return fresh, obs, confirm_question


BUDGET_REPLIES = ['Yes.', 'Yes, 80.', 'Yes, 80 credits.', "No, don't change it.", 'No, keep it at 100.', 'Keep it at 100.', 'Keep it at 100 credits.',
                  'No, keep it.', 'No, keep it as it is.', 'No, keep the current budget.', 'No, leave it at 100.', 'No, stay at 100.', 'Nope, keep it at 100.', 'No.']
COLOUR_REPLIES = ['Yes.', 'Yes, blue.', 'Yes, blue please.', 'No, keep red.', 'Keep red.', 'No, red.', 'No, keep it red.', "No, don't change it."]


def budget_case(B, reply):
    fresh, obs, cq = harness(B)
    v = fresh(); obs(v, record(currency='credits'))
    text = 'My budget is 80 credits now.'
    obs(v, text, 'AskShopper', {'message': 'Anything else?'}, 2)
    v.apply({'requirements_complete': True, 'budget': 80, 'rule_updates': [{'field': 'budget', 'source_id': '2', 'quote': text}]}, 2)
    q = cq(v)
    if q is None:
        return 'no confirmation queued (budget=%s)' % v.plan['budget']
    obs(v, reply, 'AskShopper', q['args'], 3)
    v.apply({'requirements_complete': True}, 3)
    return 'budget=%s pending=%s conds=%s' % (v.plan['budget'], list(v.pending_rule_revisions), list(getattr(v, 'pending_reply_conditions', {}) or []))


def colour_case(B, reply):
    fresh, obs, cq = harness(B)
    v = fresh(); obs(v, record(currency='credits', attributes={'color': 'blue'}))
    text = 'Blue, please.'
    obs(v, text, 'AskShopper', {'message': 'Anything else?'}, 2)
    v.apply({'requirements_complete': True, 'requirements': [requirement(value='blue', source_id='2', quote=text)]}, 2)
    q = cq(v)
    if q is None:
        return 'no confirmation queued (value=%s)' % v.requirements['requested-color']['value']
    obs(v, reply, 'AskShopper', q['args'], 3)
    v.apply({'requirements_complete': True}, 3)
    return 'value=%s pending=%s conds=%s' % (v.requirements['requested-color']['value'], list(v.pending_revisions), list(getattr(v, 'pending_reply_conditions', {}) or []))


if __name__ == '__main__':
    old, new = load(old_path('x0')), load(X0)
    print('--- budget 100 -> 80 confirmation ("My budget is 80 credits now."); v3 | v4')
    for reply in BUDGET_REPLIES:
        print('%-32r v3: %-48s | v4: %s' % (reply, budget_case(old, reply), budget_case(new, reply)))
    print('--- colour red -> blue confirmation ("Blue, please." to a generic message); v3 | v4')
    for reply in COLOUR_REPLIES:
        print('%-32r v3: %-48s | v4: %s' % (reply, colour_case(old, reply), colour_case(new, reply)))
