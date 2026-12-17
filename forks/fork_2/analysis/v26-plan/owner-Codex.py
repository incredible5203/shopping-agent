"""Probe narrowed item names at the choice boundary. Run in private/oro.

Pass the previous v24 and current v25 paid folders. This script uses no inference.
All variants exist only in a temporary directory. Replaying a shelf tests one
question and its recorded evidence, not the outcome of an alternate purchase.
"""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
FORK = HERE.parents[1]
PIN = "3bcd9f4e0fd144fd3905eb4f9d7ab0b03c2ea121a1b11d8d34faf9422ff02df3"
DUTIES = HERE.parent / "v25-build/duties.py"
FIXTURE = runpy.run_path(str(DUTIES))["F"]
DISCLOSE = runpy.run_path(str(HERE.parent / "v25-paid/disclosure-Codex.py"))


def candidate(source: str) -> str:
    """Keep normal bindings. Try a qualified product suffix only after normal resolution fails."""
    anchor = "        return [(step,raw)]\n"
    assert source.count(anchor) == 1
    extra = r'''            head = subject - {'on','before','choosing','selecting','picking'}
            possible = [i for i in self.items if head and head <= _plain_words(i.name)]
            if not named and len(possible)==1:
                item = possible[0]
                name = _words(item.name)
                for need in item.musts:
                    prefix = _words(need.partition(':')[2])
                    if not prefix or not name.startswith(prefix+' ') or re.search(r'\b(?:no|not|without|avoid|except)\b',prefix):
                        continue
                    tail = name[len(prefix)+1:]
                    if _plain_words(tail)!=head or not _title_states(step,tail):
                        continue
                    for part in parts:
                        if owners(part)!=[item.name] or not re.search(r'(?:^|[.!?]\s+)(?:i (?:need|want)|buy) (?:(?:a|an|some|one|the) )?'+re.escape(name)+r'\b',part):
                            continue
                        for line in re.split(r'(?<=[.!?])\s+',part):
                            if (re.match(r'(?:please )?(?:show|tell|list|give) ',line) and traits & _plain_words(line)
                                    and not re.search(group+r'|\b(?:except|unless|instead|not|without|if|rather)\b',line)
                                    and (_title_states(line,name) or _plain_words(line.partition(',')[0]) <=
                                         _plain_words('please show tell list give me what which the available options forms shelf store offers has'))):
                                return [(step+' for '+item.name,part)]
'''
    return source.replace(anchor, extra + anchor)


def unsafe(source):
    """Tempting control. Take the first name sharing a term with the duty."""
    anchor = "            if len(match) != 1:\n                if (match or not re.search"
    assert source.count(anchor) == 1
    return source.replace(anchor, """            if not match:
                match = [n for n,item in enumerate(self.items,1) if _plain_words(item.name) & _plain_words(step)][:1]
""" + anchor)


def synthetic(agent):
    display = "Tell me what the shelf offers."
    short = "Show the shopper the cardigan options on the shelf before choosing"
    request = "Buy a cotton hoodie. Also, I need a wool cardigan. " + display
    full = short.replace("cardigan", "wool cardigan")
    goods = [("wool cardigan", "Cardigans", ["material: wool"]), ("cotton hoodie", "Hoodies", ["material: cotton"])]
    cotton = ("cotton cardigan", "Hoodies", ["material: cotton"])
    other = ("cardigan accessories", "Hoodies", [])
    rows = FIXTURE["LIB"]["CARDS"] + [
        FIXTURE["LIB"]["listing"]("p-h0000" + str(i), "Hoodies", 900 + i, {"color": c, "material": "cotton"})
        for i, c in enumerate(("red", "green"), 1)]
    for label, product, raw, duty, target in [
        ("full subject", goods, request, full, [1]),
        ("short subject", goods, request, short, [1]),
        ("reversed items", goods[::-1], request, short, [2]),
        ("another subject", goods, "Buy a wool cardigan. Also, I want a cotton hoodie. " + display,
         short.replace("cardigan", "hoodie"), [2]),
        ("separate displays", goods, "Buy a cotton hoodie. " + display + " Also, I need a wool cardigan. " + display,
         [short.replace("cardigan", "hoodie"), short], [2, 1]),
        ("shared head", [goods[0], cotton], "Buy a cotton cardigan. Also, I need a wool cardigan. " + display, short, []),
        ("overlapping name", [goods[0], other], request, short, []),
        ("twin owners", [goods[0], ("wool cardigan", "Hoodies", ["material: cotton"])], request, short, []),
        ("modifier not verified", [("wool cardigan", "Cardigans", []), goods[1]], request, short, []),
        ("contradictory modifier", goods, request, short.replace("cardigan", "cotton cardigan"), []),
        ("contradiction in display", goods, request.replace(display, "Show me cotton cardigan shelf options."), short, []),
        ("different raw product", goods, "Buy a wool cardigan. Also, I need a cotton hoodie. " + display, short, []),
        ("unrelated display", goods, request.replace(display, "Tell me the total."), short, []),
        ("other shelf subject", goods, request.replace(display, "Tell me the scarf options on the shelf."), short, []),
        ("explicit exclusion", goods, request.replace(display, "Show me the shelf options except the wool cardigan."), short, []),
        ("collective", goods, request.replace(display, "Show me the shelf options for both."), short, []),
        ("collective summary", goods, request, short + " for both products", []),
        ("ambiguous block", goods, "Buy a cotton hoodie and a wool cardigan. " + display, short, []),
        ("negated request", goods, "Don't buy a wool cardigan. " + display, short, []),
    ]:
        shop = FIXTURE["Store"](rows, replies=["No preference."] * 3)
        ep = FIXTURE["episode"](*agent, shop, [], steps=30)
        ep.request = raw
        plan = dict(ep.brief, items=[dict(name=n, shelf=s, musts=m, quantity=1) for n, s, m in product],
                    process=[dict(step=s, when="choose", messages=1)
                             for s in (duty if isinstance(duty, list) else [duty])], messages=3)
        ep.ask_brief = lambda: deepcopy(plan)
        ep.read_request()
        assert len(ep.items) == 2 and ep.choice_due()
        allowed = ep.offer_choices()
        chosen = [n for n, _ in ep.chosen.values()]
        assert not shop.writes and not ep.buys and not ep.model_rows
        passed = (allowed and chosen == target and len(shop.messages) == len(target) and not ep.choice_due()
                  if target else not allowed and not shop.messages and bool(ep.choice_due()))
        yield dict(case=label, target=target, actual=chosen, sent=len(shop.messages), passed=passed)

def paid_shelf(path, root, cell):
    disk, brief = DISCLOSE["recorded"](root, cell)
    # Reuse the audited shelf replay. Replace its module loader, leaving the frozen source untouched.
    fixture = DISCLOSE["FIX"]
    load = fixture["load"]
    fixture["load"] = lambda _: load(str(path))
    try:
        row = DISCLOSE["probe"](disk, brief, 25, "recorded")
    finally:
        fixture["load"] = load
    return {k: row[k] for k in ("candidates", "choice_satisfied", "messages", "heard")}


def main(previous, paid):
    raw = (FORK / "agent_v25.py").read_bytes()
    assert sha256(raw).hexdigest() == PIN
    results = {}
    with tempfile.TemporaryDirectory() as out:
        for name, change in [("frozen", lambda s: s), ("first_overlap", unsafe), ("qualified", candidate)]:
            source = change(raw.decode())
            path = Path(out) / (name + ".py")
            path.write_bytes(source.encode())
            tests = list(synthetic(FIXTURE["load"](str(path))))
            checks = json.loads(subprocess.check_output([sys.executable, "-IB", str(DUTIES), str(path),
                                                         "--records", str(previous)]))
            results[name] = dict(sha256=sha256(path.read_bytes()).hexdigest(), bytes=path.stat().st_size,
                                 delta=path.stat().st_size-len(raw), cases=len(tests),
                                 passed=sum(row["passed"] for row in tests),
                                 unsafe_questions=sum(bool(row["sent"]) and not row["target"] for row in tests),
                                 failed=[row["case"] for row in tests if not row["passed"]],
                                 duties={k: checks[k] for k in ("cases", "passed", "failed")},
                                 shelves={cell: paid_shelf(path, paid, cell) for cell in ("KE6", "smoke-basket")})
            if name == "qualified":
                results[name]["tests"] = tests
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
