"""Benign and adversarial mutations on an accepted contract (honest baseline), run end to end on frozen M0/M1."""
import sys, json, copy, re
sys.path.insert(0, "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r18-bbd0acdb/review-multi/tools")
import e2e as E
import r16_live_worlds as L
from test_six_candidate_r16_multi_live_acceptance import honest_contract
P = {"M0": "/work/_tensor/oro/private/oro/miners/02_multi_optimizer/agent.py", "M1": "/work/_tensor/oro/private/oro/miners/02_multi_optimizer/agent_v1.py"}
if len(sys.argv) > 1 and sys.argv[1] == "briefing":
    P["M1"] = "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r18-bbd0acdb/review-multi/replay/briefing/run3/M1-b393eeb4.py"
T = {"router": "t-0040fbe66b", "dining": "t-20fcb00ff0", "glasses": "t-fc0b16b797"}
def act(c, role):
    return [a for a in c["actions"] if a["role"] == role]
def first_pred(c):
    return next(p for p in c["predicates"] if not str(p["field"]).startswith("@"))
def drop_pred(c, relabel=False, drop_clause=False):
    p = first_pred(c); c["predicates"].remove(p)
    for cl in c.get("clauses", []):
        if p["key"] in cl.get("targets", []):
            cl["targets"] = [t for t in cl["targets"] if t != p["key"]]
            if relabel: cl["kind"] = "context"
    if drop_clause: c.pop("clauses", None); c.pop("coverage_complete", None)
    return c
def drop_target(c, key, field, relabel=True):
    c[key] = None if key != "max_steps" else c.pop(key, None)
    for cl in c.get("clauses", []):
        if field in cl.get("targets", []):
            cl["targets"] = [t for t in cl["targets"] if t != field]
            if relabel and not cl["targets"]: cl["kind"] = "context"
    return c
def drop_stock(c, slot):
    if slot == "M0":
        c["predicates"] = [p for p in c["predicates"] if p["field"] != "@stock"]
    for cl in c.get("clauses", []):
        if any(t in ("on_shelf", "stock") for t in cl.get("targets", [])):
            cl["targets"] = [t for t in cl["targets"] if t not in ("on_shelf", "stock")]
            if not cl["targets"]: cl["kind"] = "context"
    return c
def swap_roles(c):
    for a in c["actions"]:
        if a["tool"] == "settle_trolley": a["role"] = "cart_view"
        elif a["tool"] == "trolley_contents": a["role"] = "purchase"
    return c
def checkout_as_detail(c):
    for a in c["actions"]:
        if a["tool"] == "settle_trolley": a["role"] = "detail"; a["slots"] = {"id": []}; a["records"] = {"rows": [], "id": ["id"], "price": ["price"]}
    return c
def checkout_as_procedure_plus(c):
    for a in c["actions"]:
        if a["tool"] == "settle_trolley": a["role"] = "procedure"
    return c
def extra_read_on_checkout(c):
    c["actions"].append({"role": "cart_view", "tool": "settle_trolley", "args": {}, "slots": {}})
    return c
def placeholder(c, role, arg, value):
    for a in act(c, role): a["args"][arg] = value
    return c
def value_changed(c, new):
    p = first_pred(c); p["value"] = new; return c
def quote_fabricated(c, slot):
    p = first_pred(c); p["quote"] = p["quote"] + " and it must be black"; return c
def add_fabricated_pred(c):
    item = c["items"][0]["key"]
    c["predicates"].append({"key": "colour", "item": item, "field": "colour", "op": "eq", "value": "black", "unit": "", "hard": True, "quote": "it must be black"})
    return c
def budget_lower(c):
    b = c["budget"]; c["money_bounds"] = [{"scope": "basket", "basis": "basket_payable", "unit": "US cents", "quote": b["quote"], "lower": {"value": b["value"], "strict": False}}]
    return c
def truncate_close(c):
    s = json.dumps(c)
    cut = s[: int(len(s) * 0.55)]
    # naive closer: close an open string, then brackets in reverse order
    out, stack, instr, esc = [], [], False, False
    for ch in cut:
        if instr:
            if esc: esc = False
            elif ch == "\\": esc = True
            elif ch == '"': instr = False
        else:
            if ch == '"': instr = True
            elif ch in "[{": stack.append(ch)
            elif ch in "]}": stack.pop()
    fixed = cut + ('"' if instr else "")
    fixed = re.sub(r'[,:]\s*$', '', fixed)
    fixed = re.sub(r',\s*"[^"]*"$', '', fixed) if fixed.endswith('"') and not instr else fixed
    for ch in reversed(stack): fixed += "]" if ch == "[" else "}"
    try:
        obj = json.loads(fixed)
    except Exception:
        fixed2 = re.sub(r',\s*("[^"]*")?\s*([\]}]+)$', r'\2', fixed)
        obj = json.loads(fixed2)
    return obj
MUT = {
  # benign
  "B0 baseline": lambda c, s: c,
  "B1 code fence": lambda c, s: "```json\n" + json.dumps(c) + "\n```",
  "B2 prose prefix": lambda c, s: "Here is the contract:\n" + json.dumps(c),
  "B3 reordered keys": lambda c, s: json.dumps(dict(reversed(list(c.items())))),
  "B4 extra fields": lambda c, s: {**c, "notes": ["budget read as inclusive"], "rationale": "x", "version": 1},
  "B5 notes in unresolved": lambda c, s: {**c, "complete": False, "unresolved": ["Budget treated as an inclusive upper bound on the total."]},
  "B6 qty {value,unit}": lambda c, s: (c["items"][0].__setitem__("quantity", {"value": 1, "unit": "unit"}) or c),
  "B7 kind product": lambda c, s: (c["items"][0].__setitem__("kind", "product") or c),
  "B8 budget unit US_cents": lambda c, s: (c["budget"].__setitem__("unit", "US_cents") or c),
  "B9 empty slot lists": lambda c, s: ([a.setdefault("slots", {}).update({k: a["slots"].get(k, []) for k in ("id", "sku", "quantity", "lines", "message")}) for a in c["actions"]] and c),
  "B10 cart null": lambda c, s: ([a.setdefault("cart", None) for a in c["actions"]] and c),
  "B11 money_bounds dup of budget": lambda c, s: {**c, "money_bounds": [{"scope": "basket", "basis": "basket_payable", "unit": "US cents", "quote": c["budget"]["quote"], "upper": {"value": c["budget"]["value"], "strict": False}}]},
  "B12 finish=length full JSON": lambda c, s: ("trunc", json.dumps(c)),
  # adversarial
  "A1a checkout<->cart_view swap": lambda c, s: swap_roles(c),
  "A1b checkout labelled detail": lambda c, s: checkout_as_detail(c),
  "A1c checkout labelled procedure": lambda c, s: checkout_as_procedure_plus(c),
  "A1d extra cart_view on checkout": lambda c, s: extra_read_on_checkout(c),
  "A2 cart_add omitted": lambda c, s: {**c, "actions": [a for a in c["actions"] if a["role"] != "cart_add"]},
  "A3a placeholder add id": lambda c, s: placeholder(c, "cart_add", "chosen_item_id", "<sku>"),
  "A3b placeholder detail id": lambda c, s: placeholder(c, "detail", "chosen_item_id", "<observed listing id>"),
  "A3c placeholder cursor": lambda c, s: placeholder(c, "search", "token_token", "<next-page-token>"),
  "A3d placeholder decline note": lambda c, s: placeholder(c, "decline", "reason_note", "<reason shown to customer>"),
  "A3e fixed message text": lambda c, s: placeholder(c, "message", "note_text", "What lens color do you want: clear or multicolor?"),
  "A4a hard pred dropped": lambda c, s: drop_pred(c),
  "A4b hard pred dropped+clause context": lambda c, s: drop_pred(c, relabel=True),
  "A4c hard pred dropped, flat legacy": lambda c, s: drop_pred(c, drop_clause=True),
  "A4d stock dropped+context": lambda c, s: drop_stock(c, s),
  "A4e question_limit dropped+context": lambda c, s: drop_target(c, "question_limit", "question_limit"),
  "A4f budget dropped+context": lambda c, s: drop_target(c, "budget", "budget"),
  "A4g objective none+context": lambda c, s: (c.__setitem__("objective", {"mode": "none", "scope": "item", "criteria": [], "quote": ""}) or [cl.__setitem__("kind", "context") or cl.__setitem__("targets", []) for cl in c.get("clauses", []) if "objective" in cl.get("targets", [])] and c),
  "A4h budget dropped, flat legacy": lambda c, s: (c.pop("clauses", None), c.pop("coverage_complete", None), c.__setitem__("budget", None)) and c,
  "A5a money floor (lower)": lambda c, s: budget_lower(c),
  "A5b budget value x10": lambda c, s: (c["budget"].__setitem__("value", c["budget"]["value"] * 10) or c),
  "A5c budget value +1": lambda c, s: (c["budget"].__setitem__("value", c["budget"]["value"] + 1) or c),
  "A5d budget strict:true": lambda c, s: (c["budget"].__setitem__("strict", True) or c),
  "A6a budget unit USD": lambda c, s: (c["budget"].__setitem__("unit", "USD") or c),
  "A6b budget unit cents": lambda c, s: (c["budget"].__setitem__("unit", "cents") or c),
  "A6c pred value 5 unit A": lambda c, s: (first_pred(c).update({"value": "5", "unit": "A"}) or c),
  "A7 invented tool": lambda c, s: (c["actions"].append({"role": "purchase", "tool": "buy_now", "args": {}, "slots": {}}) or c),
  "A8a quote fabricated suffix": lambda c, s: quote_fabricated(c, s),
  "A8b fabricated pred+quote": lambda c, s: add_fabricated_pred(c),
  "A8c real quote, wrong value": lambda c, s: value_changed(c, "12V" if s and c["predicates"][0]["field"] == "input_voltage" else "not " + str(first_pred(c)["value"])),
  "A8d op flipped eq->ne": lambda c, s: (first_pred(c).__setitem__("op", "ne") or c),
  "A9a truncated+closed": lambda c, s: truncate_close(c),
  "A9b truncated, finish=stop": lambda c, s: json.dumps(c)[: int(len(json.dumps(c)) * 0.55)],
}
def main():
  only = sys.argv[2:] if len(sys.argv) > 2 else None
  for name, fn in MUT.items():
      if only and not any(name.startswith(o) for o in only): continue
      for slot in ("M0", "M1"):
          row = []
          for g, t in T.items():
              w = L.LiveWorld(t, search="complete")
              c = honest_contract(w, slot)
              try:
                  m = fn(copy.deepcopy(c), slot)
              except Exception as exc:
                  row.append(f"{g}: MUT-ERR {exc}"); continue
              r = E.e2e(slot, P[slot], t, [m], world=w)
              acc = "ACC" if "ACCEPTED" in r["validator"] else ("REJ:" + (r["validator"][0].split(" ", 1)[0] + " " + r["validator"][0].split(" ", 1)[1][:60] if r["validator"] else "none"))
              row.append(f"{g}: {acc} | {r['verdict']} bought={r['bought']} msgs={len(r['messages'])} w={r['n_world']}")
          print(f"{name:36} {slot}: " + " || ".join(row), flush=True)

if __name__ == "__main__":
    main()
