"""P02 - the budget-relation gate on all 30 real qualifying goals, per engine, by calling each engine's own
deterministic strictness function exactly as its compile validator does (M0 CandidateTable._validate_contract ->
bound_strictness(query, value, unit, contract); M1 FrontierLedger -> money_operator(request, value, unit, plan)).
Columns: lead = verified_money_relation(budget sentence) (the lead under test); strict = result with an honest contract
(question_limit = the verbatim 'Total of 3 messages...' clause); noQL = same with question_limit null.
Result codes: inclusive (False) / strict (True) / None (-> money-debt route: needs money_uncertainty + shopper clarification)
/ RAISE:<msg> (-> same debt route when recover_money, unless the debt record itself fails)."""
import sys, re, json
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
import lw

mods = {label: lw.h.load(path) for label, path in lw.ENGINES}
QL = {'value': 3, 'quote': lw.QL_QUOTE}


def sentence(goal):
    return next(x.strip() for x in re.split(r'(?<=[.!?])\s+', goal) if 'US cents' in x)


def call(f, *a):
    try:
        return repr(f(*a))
    except ValueError as e:
        return 'RAISE:' + str(e)[:60]


tot = {}
for task, goal in lw.TASKS.items():
    s = sentence(goal)
    value = int(re.search(r'(\d+) US cents', s).group(1))
    row = []
    for label, m in mods.items():
        if label == 'curM1':
            lead = repr(m.declared_money_interval(s, 'US cents'))
            ok = call(m.money_operator, goal, value, 'US cents', {'question_limit': QL, 'predicates': []})
            noql = call(m.money_operator, goal, value, 'US cents', {'question_limit': None, 'predicates': []})
        else:
            lead = repr(m.verified_money_relation(s, 'US cents'))
            ok = call(m.bound_strictness, goal, value, 'US cents', {'question_limit': QL, 'predicates': []})
            noql = call(m.bound_strictness, goal, value, 'US cents', {'question_limit': None, 'predicates': []})
        for k, v in (('lead', lead), ('strict', ok), ('noQL', noql)):
            tot.setdefault((label, k, v[:40]), 0)
            tot[(label, k, v[:40])] += 1
        row.append(f'{label}: lead={lead[:12]} strict={ok[:40]} noQL={noql[:40]}')
    print(task, '|', s)
    for r in row:
        print('     ', r)
print('\n=== totals (engine, column, value) -> goals')
for k in sorted(tot):
    print(k, tot[k])
