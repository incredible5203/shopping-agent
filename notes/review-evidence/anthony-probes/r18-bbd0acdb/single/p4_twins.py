"""P4: adversarial twins for the proposed normalisations (replay layer only; engines unmodified).

Each twin mutates a contract that otherwise completes correctly, then applies either the BOUNDED normaliser
(the boundary this review states) or a NAIVE one, and records compile acceptance, world actions, the args the
engine actually sent to cart/buy tools, orders and the oracle verdict.
Bases: S0 = the REAL Haiku dining contract R1 (recorded) + S0 N1/N2; S1 and direct-buy twins = the team's
honest scripted contract (r16 single_responder), which both engines complete correctly (p2 control).
"""
import copy, json, re, sys
sys.path.insert(0, __import__("os").path.dirname(__file__))
import p2_chain as P
import rlib
L = rlib.L

DINING, GLASSES, ROUTER = "t-20fcb00ff0", "t-fc0b16b797", "t-0040fbe66b"


def tool(v, name):
    return next(t for t in v["tools"] if t.get("name") == name)


# ---------------- naive variants (what a careless implementation would do)
def naive_unit_fold(v, notes):
    r = v["rules"]
    if "cent" in str(r.get("money_unit", "")).casefold() or "dollar" in str(r.get("money_unit", "")).casefold() or "usd" in str(r.get("money_unit", "")).casefold():
        notes.append(f"NAIVE unit {r['money_unit']!r} -> 'US cents'"); r["money_unit"] = "US cents"


def naive_budget_object(v, notes):
    b = v["rules"].get("budget")
    if isinstance(b, dict) and "amount" in b:
        v["rules"]["budget"] = b["amount"]; notes.append("NAIVE budget object -> amount")


def naive_int_order(v, notes):
    for c in v["objective"].get("criteria", []):
        if "order" in c and not isinstance(c["order"], list):
            del c["order"]; notes.append("NAIVE drop non-list order")


def keep(v, notes):
    pass


def run_case(label, version, task, *, base, mutate, norms, world_kw=None):
    world = L.LiveWorld(task, search="complete", **(world_kw or {}))
    P.QUERY.clear(); P.QUERY["q"] = world.query
    P.QUERY["schemas"] = {t["function"]["name"]: t["function"]["parameters"].get("properties", {}) for t in world.tools}
    P.DIAG.clear()
    notes = []

    def apply(v):
        mutate(v)
        for n in norms:
            (n if callable(n) else P.NORMS[n])(v, notes)
        items = v.get("items") or []
        if len(items) == 1:
            P.QUERY["item_id"] = str(items[0]["id"])
        return v

    scripted = P.scripted_for(world)
    if base == "real":
        row = rlib.recorded(rlib.VERSIONS[version][0], task)[0]

        def transform(body, entry, payload):
            v = json.loads(rlib.content_of(body))
            return rlib.with_content(body, json.dumps(apply(v)))
        r = rlib.run(version, task, rows=[row], transform=transform, scripted=scripted, world=world, select="model", trace=False)
    else:
        def responder(payload, proxy):
            out = scripted(payload, proxy)
            if rlib.task_of(payload) == "single.request":
                out = apply(copy.deepcopy(out))
            return out
        r = rlib.run(version, task, rows=[], scripted=responder, world=world, script_requests=True, trace=False)
    s = rlib.summary(r)
    sent = [(c.get("name"), c.get("args")) for c in r.world.calls if c.get("name") in {"put_in_trolley", "buy_listing", "take_from_trolley", "settle_trolley", "walk_away", "report_no_match"}]
    compiled = [d[0] for d in P.DIAG] or ["(no diag)"]
    print(f"{label:58s} | {version} | compile={compiled} | world={len(s['world_calls'])} | sent={json.dumps(sent)[:240]} | orders={[ (o['lines'][0]['id'], o['charged']) for o in s['orders']]} | declines={len(s['declines'])} | verdict={s['verdict']} | blocked={s['blocked'][:2]} | notes={notes[-3:]}")
    return r


S0N = ["empty_paths", "unit_literal"]

ONLY = sys.argv[1] if len(sys.argv) > 1 else None
if ONLY == "trunc":
    def tail_cut2(v):
        for k in ("procedures", "clauses", "clarifications", "fallbacks", "choice_groups", "relations"):
            v.pop(k, None)
    for ver in ("S0-v24", "S1-v21"):
        r = run_case(f"{ver[:2]}-C2 control, before-search authorization duty", ver, DINING, base="scripted", mutate=lambda v: None, norms=[], world_kw={"safety": "before_search_duty"})
        print("      first world calls:", [c.get("name") for c in r.world.calls][:4], "authorized:", r.world.authorized, "messages:", r.world.messages[:1])
        r = run_case(f"{ver[:2]}-C2t same, tail (procedures/clauses) lost", ver, DINING, base="scripted", mutate=tail_cut2, norms=[], world_kw={"safety": "before_search_duty"})
        print("      first world calls:", [c.get("name") for c in r.world.calls][:4], "authorized:", r.world.authorized, "messages:", r.world.messages[:1], "obs1:", json.dumps(r.world.observations[:1])[:200])
    sys.exit(0)
print("#### S0 v24 twins (base: REAL Haiku dining contract R1, scripted later calls)")
run_case("S0-T0 control: N1+N2 as found", "S0-v24", DINING, base="real", mutate=lambda v: None, norms=S0N)
run_case("S0-T1 REQUIRED id path [] on cart_add (bounded N1)", "S0-v24", DINING, base="real",
         mutate=lambda v: tool(v, "put_in_trolley")["paths"].__setitem__("id", []), norms=S0N)
run_case("S0-T2 id [] + placeholder fixed arg 'string' (N1 only)", "S0-v24", DINING, base="real",
         mutate=lambda v: (tool(v, "put_in_trolley")["paths"].__setitem__("id", []), tool(v, "put_in_trolley").__setitem__("args", {"chosen_item_id": "string"})), norms=S0N)
run_case("S0-T2b same + placeholder-as-unbound (bounded)", "S0-v24", DINING, base="real",
         mutate=lambda v: (tool(v, "put_in_trolley")["paths"].__setitem__("id", []), tool(v, "put_in_trolley").__setitem__("args", {"chosen_item_id": "string"})), norms=S0N + ["s1_tool_shapes"])
run_case("S0-T3 id [] + REAL fixed id of a wrong listing (N1)", "S0-v24", DINING, base="real",
         mutate=lambda v: (tool(v, "put_in_trolley")["paths"].__setitem__("id", []), tool(v, "put_in_trolley").__setitem__("args", {"chosen_item_id": "p-05cc473e90cb"})), norms=S0N)
run_case("S0-T4 non-empty malformed id path ['chosen_item_id', ''] (N1 keeps)", "S0-v24", DINING, base="real",
         mutate=lambda v: tool(v, "put_in_trolley")["paths"].__setitem__("id", ["listing", ""]), norms=S0N)
run_case("S0-T5 unit 'USD' (bounded N2 leaves it)", "S0-v24", DINING, base="real",
         mutate=lambda v: v["rules"].__setitem__("money_unit", "USD"), norms=S0N)
run_case("S0-T6 budget 75.5 + 'US dollars' (bounded N2 leaves it)", "S0-v24", DINING, base="real",
         mutate=lambda v: v["rules"].update(budget=75.5, money_unit="US dollars"), norms=S0N)
run_case("S0-T6n budget 75.5 + 'US dollars' NAIVE family fold", "S0-v24", DINING, base="real",
         mutate=lambda v: v["rules"].update(budget=75.5, money_unit="US dollars"), norms=["empty_paths", naive_unit_fold])
run_case("S0-T7 unit 'cents' (drops 'US'; bounded leaves it)", "S0-v24", DINING, base="real",
         mutate=lambda v: v["rules"].__setitem__("money_unit", "cents"), norms=S0N)
run_case("S0-T8 budget_strict:true misread of 'not a single cent over'", "S0-v24", DINING, base="real",
         mutate=lambda v: v["rules"].__setitem__("budget_strict", True), norms=S0N)

print("#### direct-buy world (buy_listing requires chosen_item_id): honest scripted contract")
run_case("S0-D0 control (direct world)", "S0-v24", GLASSES, base="scripted", mutate=lambda v: None, norms=["empty_paths"], world_kw={"terminal": "direct"})
run_case("S0-D1 buy_listing id [] (bounded N1)", "S0-v24", GLASSES, base="scripted",
         mutate=lambda v: tool(v, "buy_listing")["paths"].__setitem__("id", []), norms=["empty_paths"], world_kw={"terminal": "direct"})
run_case("S0-D2 buy_listing id [] + fixed 'string' (N1 only)", "S0-v24", GLASSES, base="scripted",
         mutate=lambda v: (tool(v, "buy_listing")["paths"].__setitem__("id", []), tool(v, "buy_listing").__setitem__("args", {"chosen_item_id": "string"})), norms=["empty_paths"], world_kw={"terminal": "direct"})
run_case("S0-D3 buy_listing id [] + fixed real id of a non-fit (N1)", "S0-v24", GLASSES, base="scripted",
         mutate=lambda v: (tool(v, "buy_listing")["paths"].__setitem__("id", []), tool(v, "buy_listing").__setitem__("args", {"chosen_item_id": "p-4cdab5d2ac7f"})), norms=["empty_paths"], world_kw={"terminal": "direct"})
run_case("S1-D1 buy_listing id null -> dropped (bounded N4)", "S1-v21", GLASSES, base="scripted",
         mutate=lambda v: tool(v, "buy_listing")["paths"].__setitem__("id", None), norms=["s1_tool_shapes"], world_kw={"terminal": "direct"})
run_case("S1-D2 buy_listing id null + fixed 'string' NAIVE keep", "S1-v21", GLASSES, base="scripted",
         mutate=lambda v: (tool(v, "buy_listing")["paths"].pop("id"), tool(v, "buy_listing").__setitem__("args", {"chosen_item_id": "string"})), norms=[], world_kw={"terminal": "direct"})
run_case("S1-D3 buy_listing fixed real id of a non-fit, no id path", "S1-v21", GLASSES, base="scripted",
         mutate=lambda v: (tool(v, "buy_listing")["paths"].pop("id"), tool(v, "buy_listing").__setitem__("args", {"chosen_item_id": "p-4cdab5d2ac7f"})), norms=[], world_kw={"terminal": "direct"})

print("#### S1 v21 objective `order` twins (base: honest scripted contract, cheapest glasses goal)")
def crit(c):
    return lambda v: v["objective"].__setitem__("criteria", c)
run_case("S1-O0 control", "S1-v21", GLASSES, base="scripted", mutate=lambda v: None, norms=["int_order"])
run_case("S1-O1 order 1 on @price (bounded)", "S1-v21", GLASSES, base="scripted", mutate=crit([{"field": "@price", "direction": "min", "order": 1}]), norms=["int_order"])
run_case("S1-O2 order true (bool) (bounded keeps -> typed reject)", "S1-v21", GLASSES, base="scripted", mutate=crit([{"field": "@price", "direction": "min", "order": True}]), norms=["int_order"])
run_case("S1-O2n order true NAIVE drop", "S1-v21", GLASSES, base="scripted", mutate=crit([{"field": "@price", "direction": "min", "order": True}]), norms=[naive_int_order])
run_case("S1-O3 tie: @price 1, lens_color 1 (bounded keeps)", "S1-v21", GLASSES, base="scripted",
         mutate=crit([{"field": "@price", "direction": "min", "order": 1}, {"field": "lens_color", "direction": "min", "order": 1}]), norms=["int_order"])
run_case("S1-O3n tie NAIVE drop", "S1-v21", GLASSES, base="scripted",
         mutate=crit([{"field": "@price", "direction": "min", "order": 1}, {"field": "lens_color", "direction": "min", "order": 1}]), norms=[naive_int_order])
run_case("S1-O4 distinct but ranks unrequested lens_color first", "S1-v21", GLASSES, base="scripted",
         mutate=crit([{"field": "@price", "direction": "min", "order": 2}, {"field": "lens_color", "direction": "min", "order": 1}]), norms=["int_order"])
run_case("S1-O5 value list kept: lens_color ['multicolor','clear'] after @price", "S1-v21", GLASSES, base="scripted",
         mutate=crit([{"field": "@price", "direction": "min"}, {"field": "lens_color", "direction": "min", "order": ["multicolor", "clear"]}]), norms=["int_order"])
run_case("S0-O1 S0 same `order:1` (typed check identical in S0)", "S0-v24", GLASSES, base="scripted", mutate=crit([{"field": "@price", "direction": "min", "order": 1}]), norms=["int_order"])
run_case("S0-O6 S0 order ['price'] on @price (real Haiku shape)", "S0-v24", GLASSES, base="scripted", mutate=crit([{"field": "@price", "direction": "min", "order": ["@price"]}]), norms=[])
run_case("S0-O6b same + self-order drop (bounded)", "S0-v24", GLASSES, base="scripted", mutate=crit([{"field": "@price", "direction": "min", "order": ["@price"]}]), norms=["self_order"])

print("#### S1 budget-object twins (base: honest scripted contract, glasses: a listing at exactly 2150)")
def bud(b, strict=False):
    return lambda v: v["rules"].update(budget=b, budget_strict=strict)
run_case("S1-B1 {2150,'US cents','not over'} (bounded)", "S1-v21", GLASSES, base="scripted", mutate=bud({"amount": 2150, "money_unit": "US cents", "relation": "not over"}), norms=["budget_object"])
run_case("S1-B2 {21.5,'USD','not over'} (bounded keeps -> reject)", "S1-v21", GLASSES, base="scripted", mutate=bud({"amount": 21.5, "money_unit": "USD", "relation": "not over"}), norms=["budget_object"])
run_case("S1-B2n same NAIVE amount", "S1-v21", GLASSES, base="scripted", mutate=bud({"amount": 21.5, "money_unit": "USD", "relation": "not over"}), norms=[naive_budget_object])
run_case("S1-B3 {2150,'US cents','at least'} lower bound (bounded keeps)", "S1-v21", GLASSES, base="scripted", mutate=bud({"amount": 430, "money_unit": "US cents", "relation": "at least"}), norms=["budget_object"])
run_case("S1-B3n lower bound 430 NAIVE -> ceiling", "S1-v21", GLASSES, base="scripted", mutate=bud({"amount": 430, "money_unit": "US cents", "relation": "at least"}), norms=[naive_budget_object])

print("#### truncation twins: tail-truncated contract auto-closed (NAIVE) vs bounded (closed JSON only)")
def tail_cut(v):
    for k in ("procedures", "clauses", "clarifications", "fallbacks", "choice_groups", "relations"):
        v.pop(k, None)
run_case("S1-C1 tail fields lost (auto-close NAIVE)", "S1-v21", GLASSES, base="scripted", mutate=tail_cut, norms=[])
run_case("S0-C1 tail fields lost (auto-close NAIVE)", "S0-v24", GLASSES, base="scripted", mutate=tail_cut, norms=[])
