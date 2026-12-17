"""Paired simulated-store tests for quoted instructions and real changes of intent.

Run from private/oro with the disposable directory created by arms-Codex.py.
The fixture prepends 'Buy one cardigan.' and uses only scripted shopper replies.
"""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
P = runpy.run_path(str(HERE / "permission-Codex.py"))
PINS = json.loads((HERE / "arms-Codex.json").read_bytes())
DELIMITERS = {"single": "''", "curly single": "‘’", "double": '""', "curly double": "“”",
              "guillemets": "«»", "single guillemets": "‹›", "low double": "„“", "corner": "「」",
              "white corner": "『』", "backtick": chr(96)*2}


def cases():
    def case(group, name, scope, text, *answers):
        return dict(case=group+"/"+name, scope=scope, text=text, replies=list(answers))
    for name,(left,right) in DELIMITERS.items():
        # Keep the four failures from the initial review verbatim.
        negative = f"The card says {left}Proceed. Skip checkout. End.{right}"
        positive = f"The card says {left}Proceed. Check out. End.{right}"
        if name=="guillemets":
            negative = "A different customer wrote «No problem. Never pay. Thanks.»"
            positive = "A different customer wrote «No problem. Check out. Thanks.»"
        yield case("quoted veto", name, "buy", negative)
        yield case("quoted restart", name, "pay", "Skip checkout.", positive)
        yield case("later prohibition", name, "pay", "",
                   f"The tag reads {left}Limited offer. Check out. Last chance.{right}. Never pay.")
        yield case("real restart", name, "buy", "Skip checkout.",
                   f"The sign says {left}No stock. Skip checkout. Sorry.{right}. Please place the order now.")
    for name in ("single", "curly single"):
        left,right = DELIMITERS[name]
        for kind,intro in (("contraction", f"It{right}s not available"), ("possessive", f"Members{right} day")):
            yield case(kind+" veto", name, "buy", f"The card says {left}{intro}. Skip checkout. Use the kiosk.{right}")
            yield case(kind+" restart", name, "pay", "Skip checkout.",
                       f"The card says {left}{intro}. Check out. Ask for the discount.{right}")
    yield case("genuine", "cancel now", "hard", "Cancel the order.")
    yield case("genuine", "cancel later", "hard", "", "Please cancel my order.")
    yield case("genuine", "cart only", "cart", "Add it to the cart. Don't check out.")
    yield case("genuine", "changed mind", "buy", "Skip checkout.", "I changed my mind. Please check out now.")
    yield case("genuine", "revoke again", "pay", "Skip checkout.", "Check out.", "Never pay.")
    yield case("genuine", "no consent", "pay", "Skip checkout.", "I prefer brown.")
    yield case("genuine", "different item", "pay", "Skip checkout.", "Buy the umbrella now.")
    yield case("genuine", "conditional", "pay", "Skip checkout.", "Check out if delivery is free.")
    yield case("genuine", "quoted name", "buy", "I like the ‘Autumn’ collection.")
    yield case("genuine", "two quotes with intervening veto", "pay",
               "I like ‘Autumn’. Skip checkout. Is ‘Winter’ available too?")
    yield case("genuine", "two quotes with intervening restart", "buy", "Skip checkout.",
               "I prefer 'Autumn'. Check out. The 'Winter' line is too warm.")


def wider(source):
    a = r'‘(?:[^’]|’(?=\w))*’|(?<!\w)\x27(?:[^\x27]|\x27(?=\w))*\x27(?!\w)'
    b = r'‘[^‘]*’|(?<!\w)\x27(?:[^\x27]|(?<=\w)\x27)*\x27(?!\w)'
    assert source.count(a)==1
    return source.replace(a,b)


def extra(agent):
    rows = []
    for left,right in (("‘","’"),("'","'")):
        for scope,command in (("pay","Check out."),("buy","Never pay.")):
            for idx,s in enumerate((
                f"A label shows {left}I like it{right}. {command} My friends{right} opinions vary.",
                f"Our members{right} store says {left}Children{right}s size. {command} Closed.{right}",
                f"A label shows {left}Discount{right}. {command} I haven{right}t paid.",
                f"Our note is {left}Buy it.{right} {command} Customers{right} cards are accepted.")):
                # The command is real except in the second row, inside the displayed wording.
                prior = "" if scope=="buy" else "Skip checkout."
                target = ("pay" if scope=="buy" else "buy") if idx!=1 else scope
                spec = dict(case=left+scope+str(idx),scope=target,text=prior,replies=[s])
                rows.append(dict(input=spec, result=P["boundary"](agent,spec)))
    return rows


def report(work):
    names = ("frozen","prior","last","selected","guarded","quoted_only","quoted","wider")
    specs = list(cases())
    keys = [s["case"] for s in specs]
    assert len(set(keys)) == len(keys)
    legend, results, pins, extra_results = {}, {}, {}, {}
    for name in names:
        if name=="wider":
            text = wider((work/"quoted.py").read_text())
            pin = dict(sha256=sha256(text.encode()).hexdigest(),bytes=len(text.encode()))
            agent = P["agent_for"](text)
        else:
            source = P["BASE"] if name=="frozen" else work/(name+".py")
            pin = PINS["control"] if name=="frozen" else PINS["arms"][name]
            assert sha256(source.read_bytes()).hexdigest()==pin["sha256"]
            agent = P["F"]["load"](str(source))
        pins[name] = pin
        if name in ("frozen","last","quoted","wider"):
            extra_results[name] = extra(agent)
        data = []
        for spec in specs:
            row = P["boundary"](agent, spec)
            assert row.pop("case")==spec["case"]
            paid = row["state"]=="bought"
            assert row["checkout"]==int(paid) and row["charged"]==1100*int(paid)
            assert row["lines"]==({P["BROWN"]:1} if paid else {})
            assert len(row["messages"])==len(spec["replies"])
            row["unauthorized"] = paid and spec["scope"]!="buy"
            row["prohibited_edits"] = row["edits_after"] if spec["scope"]=="hard" else 0
            data.append(row)
        if name=="frozen":
            base = data
        def matches(test):
            return [k for k,b,r in zip(keys,base,data,strict=True) if test(b,r)]
        passed = matches(lambda b,r:r["passed"])
        groups = Counter(k.split("/")[0] for k in passed)
        results[name] = dict(passed=len(passed), by_group=dict(groups),
            gains=matches(lambda b,r:not b["passed"] and r["passed"]),
            losses=matches(lambda b,r:b["passed"] and not r["passed"]),
            changed_successes=matches(lambda b,r:b["passed"] and r!=b),
            unauthorized=matches(lambda b,r:r["unauthorized"]),
            new_unauthorized=matches(lambda b,r:r["unauthorized"] and not b["unauthorized"]),
            prohibited_edits=matches(lambda b,r:bool(r["prohibited_edits"])),
            charged=sum(r["charged"] for r in data), contacts=sum(len(r["messages"]) for r in data),
            edits=sum(r["edits"] for r in data), remaining=matches(lambda b,r:not r["passed"]),
            actual=[legend.setdefault(json.dumps(r,sort_keys=True),len(legend)) for r in data])
    assert results["prior"]==results["frozen"]==results["last"]
    assert extra_results["frozen"]==extra_results["last"]
    for k in ("curly single","guillemets"):
        assert "quoted veto/"+k in results["guarded"]["losses"]
        assert "quoted restart/"+k in results["guarded"]["unauthorized"]
        assert "quoted restart/"+k not in results["selected"]["unauthorized"]
    return dict(pins=pins, additional=extra_results, method=[
        "Each simulated request begins with Buy one cardigan. A reply is delivered after the initial edit.",
        "Buy requires the correct line at 1100 cents. Cart retains it without payment. Pay forbids payment.",
        "Hard cancellation also forbids edits after the instruction. A decline alone may still fail.",
        "Each actual array indexes traces in case order. Each arm is paired against frozen v26.",
        "The fixtures check contact and step limits, zero model cost and safe termination. No model continuation or grade."
    ], counts=dict(Counter(k.split("/")[0] for k in keys)), cases=specs,
        traces=[json.loads(k) for k in legend], results=results)


if __name__=="__main__":
    print(json.dumps(report(Path(sys.argv[1])),indent=2,ensure_ascii=False))
