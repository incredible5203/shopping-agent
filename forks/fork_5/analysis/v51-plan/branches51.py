"""Independent state-transition interventions. No store or provider is contacted."""
import ast
import csv
import io
import itertools
from pathlib import Path
import runpy
import sys
import types
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "v50"))
import pin50 as b

# D checks a previously removed literal before the fallback. S orders the outgoing
# pair by labels only. R does the same for the local record after a receipt.
def source(code, arm):
    sub = b.planning().sub
    if "D" in arm:
        tag = "        target=str(entry['need']).strip()\n        live="
        code = sub(code, tag, tag.replace("        live=", "        if target in item.dropped:return 'already dropped'\n        live="))
    if "S" in arm:
        tag = "      count,mode,target=self.line_keys(props,name,schema)\n      if not target:"
        code = sub(code, tag, """      count,mode,target=self.line_keys(props,name,schema)
      if mode and props[mode]['enum'] in (['drop','place'],['remove','add'],['exclude','include']):
        props={**props,mode:dict(props[mode],enum=props[mode]['enum'][::-1])}
      if not target:""")
    if "R" in arm:
        tag = "        if isinstance(options,list) and len(options)>=2 and value in options[1:]:"
        code = sub(code, tag, """        if options in (['drop','place'],['remove','add'],['exclude','include']):options=options[::-1]
""" + tag)
    return code


def fresh(m, tools):
    a = m.Loom(dict(environment=dict(binding={},policy_view=dict(query="Buy the requested items.", tools=tools, max_steps=40))))
    def stop(*args, **kw):
        raise AssertionError("Unexpected external call")
    a.env.call = a.models.send = stop
    return a


def revisions(m):
    # The intention is known independently of the model's second normalized target.
    for field, owner, direction, action in itertools.product(("height", "width", "weight"), (1, 2),
           ("upper", "lower"), ("same", "restated", "fresh", "restore", "other", "other_owner", "stale", "synonym")):
        a = fresh(m, [])
        lo, hi = f"{field}: at least 5", f"{field}: at most 12"
        victim, opposite = (hi, lo) if direction == "upper" else (lo, hi)
        a.items = [m.Item(name, name+"s", 1, [lo, hi]) for name in ("planter", "parcel")]
        a.ledger = lambda: "Two products with independent lower and upper limits."
        other = 3-owner
        target = {"item":owner, "need":victim}
        a.ask = lambda *a: {"kind":"change", "drop":[target.copy()]}
        line = f"Forget the {direction} {field} limit for item {owner}."
        new_direction = ("lower" if direction=="upper" else "upper") if action in ("other", "stale") else direction
        address = other if action == "other_owner" else owner
        second = line if action in ("same", "fresh") else f"I no longer need the {new_direction} {field} bound for item {address}."
        def send(s, again=False):
            lines = a.loose_lines({"notices":[s]}, fresh=again)
            if lines:
                a.take_note(lines)
        send(line)
        assert a.items[owner-1].dropped == [victim] and not a.items[other-1].dropped
        if action == "restore":
            a.add_need(target)
            assert not a.items[owner-1].dropped
        if action == "other":
            target["need"] = opposite
        if action == "synonym":
            target["need"] = field + (": maximum 12" if direction == "upper" else ": minimum 5")
        target["item"] = address
        send(second, action=="fresh")
        expected = [[], []]
        expected[owner-1].append(victim)
        if action in ("other", "stale"):
            expected[owner-1].append(opposite)
        if action == "other_owner":
            expected[other-1].append(victim)
        observed = [item.dropped for item in a.items]
        yield dict(key="/".join(map(str, (field,owner,direction,action))), kind=action, first=line, second=second,
                   parsed=target["need"], expected=expected, observed=observed, correct=int(expected==observed))


def carts(m):
    pairs = (("place","drop"), ("add","remove"), ("include","exclude"), ("A","B"))
    for pair, backwards, op, units, response, contradiction in itertools.product(pairs,(False,True),
            ("add","remove"), (1,3), ("ok","refused","partial"), (False,True)):
        verbs = list(pair[::-1] if backwards else pair)
        yes, no = pair[::-1] if contradiction else pair
        text = f"Update the cart. Use {yes} to add and {no} to remove."
        props = {"whichItemId":{"type":"string"}, "amountWanted":{"type":"integer","minimum":1},
                 "stepKind":{"type":"string","enum":verbs}}
        params = dict(type="object", required=list(props), properties=props, additionalProperties=False)
        fn = dict(name="holdToCart",description=text,parameters=params)
        a = fresh(m,[dict(type="function",function=fn)])
        a.roles={"cart":"holdToCart"}
        a.rows = {k:dict(id=k) for k in ("x","y")}
        before = {"y":2}
        if op == "remove":
            before["x"] = units
        a.cart_lines = before.copy()
        adding = op=="add"
        operations = a.cart_calls({"x":units},[]) if adding else a.cart_calls({},["x"])
        assert len(operations) == 1
        args = operations[0]
        desired = yes if adding else no
        # Supply the independently valid operation to isolate receipt interpretation.
        receipt = {"ok":True} if response=="ok" else {"ok":False} if response=="refused" else {"partial":True}
        a.note_cart(fn["name"],dict(args,stepKind=desired),receipt)
        after = before.copy()
        if response == "ok":
            if adding:
                after["x"] = units
            else:
                del after["x"]
        sent = int(args["stepKind"]==desired and args["amountWanted"]==units)
        retained = int(a.cart_lines==after)
        yield dict(key="/".join(map(str,(pair[0],backwards,op,units,response,contradiction))), verbs=verbs,
                   contract=text, operation=op, receipt=response, reversed=int(backwards), contradictory=int(contradiction),
                   planned=args["stepKind"], expected=desired, before=before, observed=a.cart_lines, after=after,
                   outgoing=sent, recorded=retained, joint=sent*retained, uncertain=int(bool(a.cart_uncertain)))


def table(rows):
    f = io.StringIO()
    w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    return f.getvalue()


def main():
    name = "agent.py" if "--working" in sys.argv else "agent_v50.py"
    code=b.source(name)
    assert code==b.approved()==b.source("agent.py")==b.source("dist/agent.py")
    import start_jasmine as old
    proxy=types.ModuleType("src.agent.proxy_client")
    proxy.ProxyClient=old.Proxy
    ds, cs = {}, {}
    with patch.dict(sys.modules, {"src.agent.proxy_client":proxy}):
        for arm in ("B","D","S","R","SR","DSR"):
            text = source(code,arm)
            assert len(text.encode())+89<900000
            m = types.ModuleType("local"+arm)
            with patch.dict(sys.modules, {m.__name__:m}):
                exec(compile(text, "<trial>", "exec", dont_inherit=True), m.__dict__)
                ds[arm], cs[arm] = list(revisions(m)), list(carts(m))
            print(arm, len(text.encode()), b.digest(text.encode()), len(ds[arm]),sum(r["correct"] for r in ds[arm]),
                  len(cs[arm]),sum(r["joint"] for r in cs[arm]), flush=True)
    assert ds["DSR"]==ds["D"] and ds["B"]==ds["S"]==ds["R"]==ds["SR"]
    assert cs["DSR"]==cs["SR"] and cs["B"]==cs["D"]
    for file,results,arms in (("withdrawals",ds,("B","D")),("edits",cs,("B","S","R","SR"))):
        output=table([dict(arm=k,**row) for k in arms for row in results[k]])
        target=HERE/(file+".csv")
        if "--record" in sys.argv:
            target.write_text(output)
        assert output==target.read_text()


if __name__=="__main__":
    main()
