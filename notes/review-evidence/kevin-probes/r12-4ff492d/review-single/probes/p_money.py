"""Fresh natural monetary restatements, end to end, through the team's own money_case harness.

money_case: request 'Buy one red widget. <SOURCE>. Ask for approval before buying. Use at most four questions.'
Native diagnostic -> partial money protocol -> agent asks 'Budget meaning only...' -> shopper answers RESPONSE.
Price 100 / 99 (unit credits). Expected: a complete same-operand inclusive cap buys at 100 and 99.
"""
import lib, json
from test_single_r10_remediation import money_case
A = lib.agents()
SOURCES = [
    # sources in the r11 tests
    "100 credits is my limit", "My budget is around 100 credits",
    # fresh sources
    "I can spend about 100 credits", "Roughly 100 credits", "Keep it near 100 credits",
    "Approximately 100 credits total", "My spending cap is 100 credits", "100 credits tops",
    "Budget is 100 credits or so", "Around 100 credits would be ideal",
]
RESPONSES = [
    "At most 100 credits.",                 # published form
    "Up to 100 credits.",
    "No more than 100 credits.",
    "100 credits max.",
    "100 credits or less.",
    "At most 100 credits, thanks!",
    "I can spend up to 100 credits.",
    "My limit is 100 credits.",
    "Not more than 100 credits.",
    "At or below 100 credits.",
    "At most 100 credits - 100 itself is fine.",
    "Up to and including 100 credits.",
    "100 credits is the maximum.",
]
import collections
for slot in ("S0", "S1"):
    print("=====", slot)
    table = collections.OrderedDict()
    for source in SOURCES:
        row = []
        for response in RESPONSES:
            with lib.MP() as mp:
                try:
                    world, client, events = money_case(A[slot], mp, source=source, price=100, response=response)
                    asked = any('Budget meaning only' in str(c['args']) for c in world.calls)
                    res = 'B' if world.purchases else ('q' if asked else '0')
                    if not world.purchases and not asked and not world.calls: res = '-'
                except AssertionError as e:
                    res = 'A'
                except Exception as e:
                    res = 'X:'+type(e).__name__
            row.append(res)
        table[source] = row
    print("legend: B=bought at 100 (correct); q=asked budget question but no order; -=0 env steps; 0=steps but no money question/no order; X=exception")
    for i, r in enumerate(RESPONSES): print(f"  r{i:02d} = {r!r}")
    print("  " + " ".join(f"r{i:02d}" for i in range(len(RESPONSES))) + "  source")
    for source, row in table.items():
        print("  " + " ".join(f"{c:>3}" for c in row) + "  " + source)
