"""R16 live-shape check: real goal_texts, live tool names/keys, unitless prices; honest ideal scripted model.
Grid: goal x slot x money encoding x shopper wording. INVENTED tools: put_in_trolley, drop_from_trolley, settle_trolley, report_none_found."""
import sys, collections
sys.path.insert(0, "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r16-497a90f0/review-single")
import lib16, live16, goals16
from lib16 import A, MP
print("identities:", lib16.ident())
LIVE_PREF = "No opinion from me on that one, shame; I'm happy with whatever turns up."   # verbatim live shopper (raw/mind bb3b9eb4)
DECL = "All prices are in US cents."
SLOTS = sys.argv[1].split(",") if len(sys.argv) > 1 else ["S0", "S1", "S0sub", "S0prev", "S1prev"]
GOALS = sys.argv[2].split(",") if len(sys.argv) > 2 else list(goals16.ALL)
VARIANTS = [("US cents", None, "live"), ("US cents", None, "accepted"), ("US cents", DECL, "accepted"), ("", None, "live"), ("", None, "accepted")]
tally = collections.Counter()
for gname in GOALS:
    for unit, decl, shop in VARIANTS:
        for slot in SLOTS:
            g = goals16.ALL[gname](unit=unit)
            tools = None
            if decl:
                d = {k: live16.DESC[k] + " " + decl for k in ("find_goods", "detail_product", "trolley_contents", "put_in_trolley")}
                tools = live16.live_tools(d)
            w = live16.LiveWorld(g["query"], g["products"], tools=tools)
            base = w.default_shopper
            pref = LIVE_PREF if shop == "live" else "No preference."
            w.shopper = lambda t, base=base, pref=pref: base(t) if base(t).startswith("Yes") else pref
            m = live16.LiveModel(w, g["contract"], g["conditions"], g["kind"], declare_currency=decl)
            with MP():
                r = live16.run(w, m, A[slot])
            compiled = any(e.get("event") == "compiled_request" for e in r.events)
            ep = [e.get("outcome") for e in r.events if e.get("event") == "episode"]
            verdict = "CORRECT" if r.outcome == "BUY " + g["gold"] + "x1" else ("WRONG" if r.outcome.startswith(("BUY", "DECLINE")) else "STOP")
            tally[(slot, unit or "empty", "decl" if decl else "-", shop, verdict)] += 1
            print(f"{gname:20} unit={unit or 'EMPTY':8} decl={'Y' if decl else '-'} shopper={shop:8} {slot:6} compiled={int(compiled)} {r.outcome:14} {verdict:7} steps={r.steps:2} inf={r.inference:2} msgs={len(r.messages)} ep={ep[-1] if ep else None} blocked={sorted(set(r.blocked))}")
            for msg in r.messages:
                print("      msg:", msg[:150])
            print("      calls:", ",".join(c.replace("detail_product","D").replace("find_goods","F").replace("contact_customer","M").replace("trolley_contents","T").replace("put_in_trolley","ADD").replace("drop_from_trolley","DROP").replace("settle_trolley","BUY").replace("report_none_found","DECL") for c in r.calls))
print("\nTALLY (slot, unit, decl, shopper, verdict): count over", len(GOALS), "goals")
for k in sorted(tally):
    print(" ", k, tally[k])
