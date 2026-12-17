"""Differential checks for the three checkout refactors, using only the local store."""
import ast
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import runpy
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
OLD = HERE.parent / "v28-authority"
X = runpy.run_path(str(HERE / "compact-authority-Codex.py"))
O, L, K = [runpy.run_path(str(OLD / (name+"-Codex.py")))
           for name in ("original-study", "dialogue-study", "amount-ownership")]
A = K["A"]
D, F = A["D"], A["F"]
METHODS = {"Request.read_budget", "Request.request_scope", "Interview.note_reply"}
CANDIDATE = "526a2aa98ba1a866218520b10282525b060a5f4490cec3884511fd0a7cc56b25"


def digest(value):
    return sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def structure(source):
    tree = ast.parse(source)
    texts = {n.value for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, str)}
    prompts = [ast.dump(n) for n in ast.walk(tree) if isinstance(n, ast.JoinedStr)]
    bodies = {}
    for cls in tree.body:
        if isinstance(cls, ast.ClassDef):
            for method in cls.body:
                if isinstance(method, ast.FunctionDef):
                    key = cls.name+"."+method.name
                    if key in METHODS:
                        assert key not in bodies
                        bodies[key] = ast.dump(method)
                        method.body = []
    assert set(bodies) == METHODS
    return (ast.dump(tree), texts, prompts), bodies


def setup(agent, request="Buy one cardigan."):
    return D["setup"](agent, request, [], [], limit=2, steps=24)[0]


def budget(agent):
    starters = ["Buy one cardigan.", "Please order a cardigan!", "Buy two cardigans.", "Find one cardigan."]
    budgets = ["", "My total budget is 4000 US cents.", "My total budget is 4000 cents."]
    condition = "Do not check out if the total exceeds 1000 US cents."
    endings = ["", condition, "Do not pay if it costs over 1001 cents.",
               condition+" Do not pay if the cost exceeds 22 US cents!",
               condition+" Never pay.", "Do not pay if it costs over 1000000000 US cents."]
    for parts in product(starters, budgets, endings):
        ep = setup(agent, " ".join(parts))
        yield ep.mandate, ep.pay_term, ep.budget, ep.initial_spending_unit, repr(ep.spending_limits)


def scope(agent):
    ep = setup(agent)
    clauses = ["Buy one cardigan.", "Never pay.", "Cancel my request.", "Do not add anything to my basket.",
               "I have changed my mind.", "Do not check out if the cost exceeds 1000 US cents.",
               "Only proceed upon hearing back from me.", "The printed caption reads 'Never pay'.", "Unknown."]
    for parts in product(clauses, repeat=4):
        ep.request = " ".join(parts)
        yield ep.request_scope()


def dialogue(agent):
    price = " YES, if the total is UNDER 1000 US cents.!  "
    answers = [price, {"reply":price}, {"value":price}, {"reply":price,"extra":True},
               {"reply":price,"delivered":False}, None, "  ", "...!", "Yes.", "No.",
               "You may pay if it costs at most 1800 cents.", "Yes, if the total is under 1234567890 US cents.",
               "Only after tomorrow.", "Please print 'Never pay'."]
    for limit, previous, question, answer in product(
            ["", None, "wait", "hold", "stop"], [False, True],
            ["May I place your order?", "Any further instructions?", "What should I print?",
             "May I place your order? What should I print?"], answers):
        ep = setup(agent)
        ep.mandate = limit
        ep.pay_term = (550, False)
        if previous:
            ep.shopper_words.append("Blue.")
        sent = []
        ep.note_reply({"observation":answer}, sent, 1, question)
        yield (ep.mandate, ep.pay_term, ep.reply_failed, ep.shopper_words, sent, ep.msg_used,
               repr(ep.spending_limits), ep.cancelled_order, ep.refused_baskets)


def endpoints(agent):
    def threshold(agent, spec, multi, route):
        row = K["P"]["run"](agent, spec, multi, route)
        if spec[0] in ("edit ban", "fresh unconditional") and row["edits"]:
            row["ok"] = False
        return row

    output = dict(initial=O["E"]["exercise"](agent,O["fresh"]()), prefilled=O["prefilled"](agent),
                  quotes=dict(enumerate(A["units"](agent))))
    for group, rows, action in [
            ("threshold", enumerate(K["P"]["cases"]()), threshold),
            ("interaction", enumerate(K["J"]["additional"]()), threshold),
            ("prices", A["specs"](), A["execute"]), ("revisions", K["new"](), A["execute"]),
            ("replies", L["fresh"]().items(), L["traced"]),
            ("immediate", L["immediate"]().items(), L["traced"])]:
        output[group] = {f"{i}/{multi}/{route}":action(agent,spec,multi,route)
                         for i,spec in rows for multi,route in product((False,True),("direct","finish"))}
    return output


def successful(row):
    if isinstance(row, tuple):
        return row[0]["correct"]
    return row["ok"] if "ok" in row else not row["errors"]


def main(reference, compact):
    source, candidate = [p.read_bytes() for p in (reference, compact)]
    assert len(source) == 903212 and sha256(source).hexdigest() == X["PIN"]
    assert sha256(candidate).hexdigest() == CANDIDATE
    source, candidate = source.decode(), candidate.decode()
    assert candidate == X["change"](source) == X["budget"](X["scope"](X["dialogue"](source)))
    original, before = structure(source)
    reduced, after = structure(candidate)
    assert original == reduced
    assert all(before[k] != after[k] for k in METHODS)
    left, right = [F["load"](str(p)) for p in (reference,compact)]
    probes = {}
    with TemporaryDirectory() as work:
        for probe, old, bad in [
                (budget,"entries.pop(0)","entries.pop()"),
                (scope,r"re.fullmatch(r'do not check out if the (cost|total) exceeds [0-9]{1,9} us cents',s) or ",""),
                (dialogue,"if q and (not self.shopper_words or limit is None):","if q:")]:
            name = probe.__name__
            faulty = Path(work)/(name+".py")
            faulty.write_text(X["replace_once"](candidate,old,bad))
            expected = list(probe(left))
            actual = list(probe(right))
            assert expected == actual and digest(expected) == digest(actual), name
            control = list(probe(F["load"](str(faulty))))
            assert len(control) == len(expected)
            mismatches = sum(x!=y for x,y in zip(expected,control))
            assert mismatches, name
            probes[name] = dict(rows=len(expected), negative_changes=mismatches, sha256=digest(actual),
                                saved=len(source.encode())-len(X[name](source).encode()))
    expected, actual = endpoints(left), endpoints(right)
    assert expected == actual and digest(expected) == digest(actual)
    assert sum(r["saved"] for r in probes.values()) == len(source.encode())-len(candidate.encode())
    reports = {name:dict(rows=len(rows), passed=sum(bool(successful(row)) for row in rows.values()),
                         sha256=digest(rows)) for name,rows in actual.items()}
    return dict(expanded=X["PIN"], compact=CANDIDATE, methods=sorted(METHODS), signatures_and_rest_equal=True,
                distinct_strings=len(original[1]), formatted_strings=len(original[2]), reverse_order_equal=True,
                probes=probes, comparisons=reports, differences=0)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Assertions required")
    print(json.dumps(main(Path(sys.argv[1]), Path(sys.argv[2])), indent=2))
