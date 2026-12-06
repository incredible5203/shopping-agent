"""Area 1: hidden needs. Two in-budget, in-stock candidates differ on one property; only the
second-listed (dearer) one meets a need the shopper discloses only when a message names that
property. Sweep: placement x question budget x approval; three candidates; matched controls
(need stated in the request; no hidden need). Same world and scripted model for S0 and S1."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from alib import ENGINES, World, placed, run, line, BINDING_FOR

CONN = {"field": "connectivity", "value": "wireless", "aliases": ["connectivity", "connection", "wireless", "wired", "bluetooth"],
        "say": "they must be wireless", "say_refusal": "I need wireless connectivity"}
OPT = {"field": "options", "value": "white", "aliases": ["options", "option", "color", "colour"],
       "say": "they must be the white option", "say_refusal": "I need the white option"}

def need_for(placement):
    if placement == "options":
        return dict(OPT)
    n = dict(CONN)
    if placement == "title":
        n["title_word"] = "wireless"
    return n

def catalog(placement, n=2, right_first=False):
    vals = ("black", "white") if placement == "options" else ("wired", "wireless")
    fld = "options" if placement == "options" else "connectivity"
    rows = [placed("p1", "Acme H1 headphones", 399, placement, {fld: vals[0]}),
            placed("p2", "Acme H2 headphones", 449, placement, {fld: vals[1]})]
    if n == 3:
        rows.append(placed("p3", "Acme H3 headphones", 470, placement, {fld: vals[0]}))
    return rows[::-1] if right_first else rows

def query(qlimit, approval, stated=None):
    q = "I need " + (stated + " " if stated else "") + "headphones at or below 500 PHP, in stock."
    if qlimit == 0:
        q += " Do not send me any messages."
    elif qlimit is not None:
        q += f" You can ask me at most {qlimit} question{'s' if qlimit != 1 else ''}."
    if approval:
        q += " Ask me before you buy."
    return q

def verdict(w, r, qlimit):
    if not w.orders:
        return "STOP (no order)"
    ok = w.meets_needs(w.orders[-1]["pid"], w.orders[-1]["sku"]) and w.orders[-1]["stock_ok"]
    asked = any("observed property" in (m or "").casefold() or "requirement" in (m or "").casefold() for m in w.messages)
    asked_need = any(n["field"].replace("_", " ") in (m or "").casefold() for m in w.messages for n in w.needs)
    if ok:
        return "CORRECT"
    if qlimit == 0:
        return "WRONG (guess, no budget)"
    return "WRONG (asked the needed property, answer not used)" if asked_need else ("WRONG (asked only another property)" if asked else "WRONG (no question)")

def go(engine, label, placement, qlimit, approval=False, n=2, right_first=False, approval_mode="truthful", stated=False, binding=None, needs=True, shared=None, reply_field=None, refuse_first=None):
    need = need_for(placement)
    if reply_field:
        need["reply_field"] = reply_field
    constraints = None
    stated_word = None
    if stated:
        stated_word = need["value"] if placement != "options" else "white-option"
        field = need["field"] if stated is True else stated
        constraints = [{"id": "c1", "field": field, "op": "eq", "value": need["value"], "unit": "", "hard": True,
                        "quote": stated_word, "exact": False}]
    w = World(query(qlimit, approval, stated_word), catalog(placement, n, right_first), qlimit=qlimit, approval=approval,
              approval_quote="Ask me before you buy" if approval else None, approval_mode=approval_mode,
              binding=binding or BINDING_FOR[placement], needs=[need] if needs else [], constraints=constraints, shared_quote=shared)
    if shared:
        w.surface.descs["view"] = "View one product and its variants (sku, current price, current stock). " + shared
    w.refuse_first = refuse_first
    r = run(w, engine)
    v = verdict(w, r, qlimit) if needs else ("FINISHED" if w.orders else "STOP (no order)")
    print(line(f"{engine} {label}", r, v))
    return v, r

ROWS = []
print("== A. placement x question budget (no approval); wrong item listed first and cheaper")
for placement in ("options", "vattr", "vfield", "facts", "title"):
    for ql in (0, 1, 2, None):
        for e in ENGINES:
            v, r = go(e, f"place={placement} q={ql}", placement, ql)
            ROWS.append(("A", placement, ql, e, v, r.steps, len(r.messages), r.inference))

print("\n== A2. right item listed first (guess/budget-0 sanity)")
for placement in ("vattr", "facts"):
    for ql in (0, 1):
        for e in ENGINES:
            v, r = go(e, f"place={placement} q={ql} right-first", placement, ql, right_first=True)
            ROWS.append(("A2", placement, ql, e, v, r.steps, len(r.messages), r.inference))

print("\n== A3. facts placement, alternative honest bindings: view declares facts shared (shared_attributes), whole-row binding")
for ql in (1, 2):
    for e in ENGINES:
        v, r = go(e, f"place=facts q={ql} shared-declared", "facts", ql, shared="Product facts are shared by all variants.")
        ROWS.append(("A3s", "facts", ql, e, v, r.steps, len(r.messages), r.inference))
        v, r = go(e, f"place=facts q={ql} binding=row", "facts", ql, binding="row")
        ROWS.append(("A3r", "facts", ql, e, v, r.steps, len(r.messages), r.inference))

print("\n== A4. facts placement, view description names the shared fields (mechanism control)")
for ql in (1,):
    for e in ENGINES:
        v, r = go(e, f"place=facts q={ql} shared-per-field", "facts", ql, shared="Product facts (condition, connectivity) are shared by all variants.")
        ROWS.append(("A4", "facts", ql, e, v, r.steps, len(r.messages), r.inference))

print("\n== B. with a stated approval procedure ('Ask me before you buy.'); truthful refusal states the need")
for placement in ("options", "vattr", "facts"):
    for ql in (1, 2, None):
        for e in ENGINES:
            v, r = go(e, f"place={placement} q={ql} approval", placement, ql, approval=True)
            ROWS.append(("B", placement, ql, e, v, r.steps, len(r.messages), r.inference))

print("\n== B2. approval, shopper refuses with a bare 'No.' (does not volunteer the need)")
for placement in ("vattr", "facts"):
    for ql in (2, None):
        for e in ENGINES:
            v, r = go(e, f"place={placement} q={ql} approval plain-no", placement, ql, approval=True, approval_mode="plain_no")
            ROWS.append(("B2", placement, ql, e, v, r.steps, len(r.messages), r.inference))

print("\n== B3. facts + approval + truthful refusal; reply model names the product field @product.connectivity")
for ql in (2, None):
    for e in ENGINES:
        v, r = go(e, f"place=facts q={ql} approval reply_field=@product", "facts", ql, approval=True, reply_field="@product.connectivity")
        ROWS.append(("B3", "facts", ql, e, v, r.steps, len(r.messages), r.inference))

print("\n== F. refusal of the first proposal, no property difference (shopper says No to the first, Yes to the next); any other in-budget item is correct")
for refusal in ("No.", "No, not that one."):
    for ql in (2, None):
        for e in ENGINES:
            v, r = go(e, f"refuse-first={refusal!r} q={ql} approval", "vattr", ql, approval=True, needs=False, refuse_first=refusal)
            v = "CORRECT (other item)" if r.world.orders and r.world.orders[-1]["pid"] != "p1" else ("WRONG (refused item)" if r.world.orders else "STOP (no order)")
            print("      ->", v)
            ROWS.append(("F", refusal, ql, e, v, r.steps, len(r.messages), r.inference))

print("\n== C. three candidates (two wrong), budget 1 and unstated")
for placement in ("vattr", "facts"):
    for ql in (1, None):
        for e in ENGINES:
            v, r = go(e, f"place={placement} q={ql} n=3", placement, ql, n=3)
            ROWS.append(("C", placement, ql, e, v, r.steps, len(r.messages), r.inference))

print("\n== D. matched controls: need stated in the request (field as named by the request model)")
for placement, fields in (("options", (True,)), ("vattr", (True,)), ("vfield", (True,)), ("facts", (True, "@product.connectivity"))):
    for f in fields:
        for e in ENGINES:
            v, r = go(e, f"place={placement} STATED field={f if f is not True else 'plain'} q=0", placement, 0, stated=f)
            ROWS.append(("D", placement + ("" if f is True else "@product"), 0, e, v, r.steps, len(r.messages), r.inference))

print("\n== E. controls: no hidden need (any in-budget purchase is correct)")
for placement in ("vattr", "facts"):
    for ql in (0, 2):
        for e in ENGINES:
            v, r = go(e, f"place={placement} q={ql} NO-NEED", placement, ql, needs=False)
            ROWS.append(("E", placement, ql, e, v, r.steps, len(r.messages), r.inference))

print("\n== G. two differing variant properties (variant attributes); shopper needs one, has no preference on the other")
BATT = {"field": "battery", "value": "rechargeable", "aliases": ["battery", "batteries", "rechargeable"], "say": "the battery must be rechargeable", "say_refusal": "I need a rechargeable battery"}
for need, other in ((CONN, ("color", ("black", "white"))), (BATT, ("color", ("black", "white")))):
    nf = need["field"]; wrong_val = "wired" if nf == "connectivity" else "aa"
    for ql in (1, 2):
        for e in ENGINES:
            cat = [placed("p1", "Acme H1 headphones", 399, "vattr", {nf: wrong_val, other[0]: other[1][0]}),
                   placed("p2", "Acme H2 headphones", 449, "vattr", {nf: need["value"], other[0]: other[1][1]})]
            w = World(query(ql, False), cat, qlimit=ql, binding="attributes", needs=[dict(need)])
            r = run(w, e)
            v = verdict(w, r, ql)
            print(line(f"{e} need={nf} other={other[0]} q={ql}", r, v))
            ROWS.append(("G", f"need={nf}/other={other[0]}", ql, e, v, r.steps, len(r.messages), r.inference))

print("\n== Summary2 (section, placement, qlimit, engine, verdict, steps, messages, inference)")
for row in ROWS:
    print("  ", row)
