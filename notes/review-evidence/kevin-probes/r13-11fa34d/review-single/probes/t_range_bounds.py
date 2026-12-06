"""R13: endpoint correctness for range sources with the new range-answer forms (prices 19/20/30/31)."""
import lib13
from lib13 import A, MP
from test_single_six_remediation import run
from test_independent_family_contracts import World, product
def case(slot, source, answer, price):
    world = World(products=[product(price=price)], budget=30, approval=True)
    world.query = 'Buy one red widget. ' + source + '. Ask for approval before buying. Use at most four questions.'
    world.shopper = lambda m: answer if 'Budget meaning only.' in m else 'Yes.'
    def mutate(c):
        c.update(complete=False, coverage_complete=True, partial_reason='monetary_relation', money_debts=[{'quote': source, 'amount': n, 'unit': 'credits'} for n in (20, 30)])
        c['rules']['budget'] = None
        c['clauses'] = [{'quote': 'Buy one red widget', 'kind': 'hard', 'targets': ['1', 'color']}, {'quote': source, 'kind': 'unresolved', 'targets': ['budget']}, {'quote': 'Ask for approval before buying', 'kind': 'procedure', 'targets': ['approval']}, {'quote': 'Use at most four questions', 'kind': 'procedure', 'targets': ['questions_limit']}]
    with MP() as mp:
        run(A[slot], mp, world, mutate)
    return 'B' if world.purchases else '-'
SOURCES = ["Priced between 20 credits and 30 credits", "Between 20 credits and 30 credits"]
ANSWERS = ["Between 20 credits and 30 credits, both inclusive.", "From 20 credits up to 30 credits.", "At least 20 credits, at most 30 credits.",
           "Above 20 credits and below 30 credits.", "Between 20 credits and 35 credits.", "At least 20 credits, up to 30 credits.", "No less than 20 credits, under 30 credits."]
for slot in ("S0", "S1"):
    print("=====", slot, "cells: prices 19 20 30 31")
    for s in SOURCES:
        for a in ANSWERS:
            print(f"  {''.join(case(slot, s, a, p) for p in (19, 20, 30, 31))}  {s[:28]:28} <- {a}")
