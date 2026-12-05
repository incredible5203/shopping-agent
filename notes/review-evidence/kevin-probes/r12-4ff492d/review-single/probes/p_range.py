"""Range sources/answers beyond the single published sentence (same mutate as the team's range test)."""
import lib
from test_single_six_remediation import run
from test_independent_family_contracts import World, product
A = lib.agents()
SOURCES = [
    "My total budget is between 20 credits and 30 credits",   # published
    "Budget between 20 credits and 30 credits",
    "Between 20 credits and 30 credits",
    "Spend between 20 credits and 30 credits",
    "Priced between 20 credits and 30 credits",
    "My budget is somewhere between 20 credits and 30 credits",
    "My budget is between 20 and 30 credits",
]
ANSWERS = [
    "At least 20 credits and at most 30 credits.",   # published
    "At least 20 credits, at most 30 credits.",
    "Between 20 credits and 30 credits, both inclusive.",
    "From 20 credits up to 30 credits.",
    "No less than 20 credits and no more than 30 credits.",
    "At least 20 credits and up to 30 credits.",
]
def case(slot, source, answer, price):
    world = World(products=[product(price=price)], budget=30, approval=True)
    world.query = 'Buy one red widget. ' + source + '. Ask for approval before buying. Use at most four questions.'
    world.shopper = lambda m: answer if 'Budget meaning only.' in m else 'Yes.'
    amounts = (20, 30)
    def mutate(c):
        c.update(complete=False, coverage_complete=True, partial_reason='monetary_relation', money_debts=[{'quote': source, 'amount': n, 'unit': 'credits'} for n in amounts])
        c['rules']['budget'] = None
        c['clauses'] = [{'quote': 'Buy one red widget', 'kind': 'hard', 'targets': ['1', 'color']}, {'quote': source, 'kind': 'unresolved', 'targets': ['budget']}, {'quote': 'Ask for approval before buying', 'kind': 'procedure', 'targets': ['approval']}, {'quote': 'Use at most four questions', 'kind': 'procedure', 'targets': ['questions_limit']}]
    with lib.MP() as mp:
        _, events = run(A[slot], mp, world, mutate)
    asked = sum('Budget meaning only' in str(c['args']) for c in world.calls)
    return ('B' if world.purchases else 'q' if asked else '-')
for slot in ("S0", "S1"):
    print("=====", slot, "(price 25; B=buy, q=asked but no order, -=no env/question)")
    for i, a in enumerate(ANSWERS): print(f"  a{i} = {a!r}")
    for source in SOURCES:
        print("  " + " ".join(case(slot, source, a, 25) for a in ANSWERS) + "   " + source)
