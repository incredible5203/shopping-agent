"""Link actual source locations to paired state and action evidence on a new store."""
from pathlib import Path
import runpy,sys,json
from functools import lru_cache
if hasattr(runpy,"_get_code_from_file"):
    runpy._get_code_from_file=lru_cache(None)(runpy._get_code_from_file)
HERE=Path(__file__).resolve().parent
W=HERE.parent/"v49-plan"
load=lambda n:runpy.run_path(str(n))
test=load(HERE.parent/"v50-plan/compare-Codex.py")
Z=load(W/"trace-Codex.py")
scope=Z["links"].__globals__
scope["FOCUS"].extend("""read_limits read_items read_request note_cart cart_args run_cart order_proven refusal_repair order_question send check_payment_scope purchase_hold check_first same_instruction spending_hold assignment_fit refresh_checkout order_reserve cart_payment_view check_heard split_ends end_repaired refusal_stands review_objective review_quantities ending_action checkout_refused read_process step_needs_reply checkout_quote_cart convert_money payable_amount purchase_duty_hold approval_hold order_steps duty_event approval_context order_question order_approval_steps keep_messages choice_due held_cart checkout_blocked turns call_reply carry_out decline_now decline_hold refuse_holds fill_at_decline order_proven last_state end_episode answer_turn""".split())
scope["FIELDS"].extend("price_hold basket_clause choice_due_at cart_cancelled edit_hold checkout_blocked order_events pending_write initial_spending_unit held_call checkout_terms checkout_pending checkout_quote_pending checkout_permission msg_limit process".split())

def mapping(pins):
    tool=load(HERE.parent/"v48-plan/links-Codex.py")
    index=tool["index"]
    index.__globals__.update(PATH=HERE.parents[1]/"agent_v50.py",PIN=pins["control50"])
    old=json.loads((HERE.parent/"v50-plan/links-Codex.json").read_bytes())
    tool["L"]["FOCUS"].update([*scope["FOCUS"],*old["calls"],*(k.split(".")[-1] for k in old["methods"])])
    tool["L"]["STATE"].update([*scope["FIELDS"],*old["fields"]])
    return index()

def traces(root,pins):
    first=test["B"]
    fresh=test["F"]
    cases={}
    for suite,items,names in [
      (first,"notebook",["quoted label","duplicated first reply","approval and limit","approval and exact","standalone no edits",
        "unrelated answer","cancelled","new order","delivery and delay","customer veto","customer renewal","seller cannot veto"]),
      (fresh,"mug",["mixed","mixed exact","mixed missing approval","mixed reverse","sign off inclusive",
        "new sign off","second stronger","actual revision","two exact","delivery failed","address","retry exact","retry too much","cancel unrelated","restart too much","restart exact",
        "unrelated duty","read only and approval","do not edit","renew after veto","bare","bare exact"])]:
        for name in names:cases[items+"/"+name]=(suite["CASES"][name],suite["ITEMS"])
    current=json.loads((HERE.parent/"v50-build/independent-Codex.json").read_bytes())
    for name,value in current["cases"].items():
        spec=(*value[:2],*(tuple(step) for step in value[2:]))
        cases["shawl/"+name]=(spec,list(map(tuple,current["items"])))
    rows={}
    for k in ("u50",pins["selected"]):
        file=root/(k+".py")
        assert test["H"](file)==pins["trials"][k]["sha256"]
        agent=Z["I"]["SHOP"]["load"](str(file))
        rows[k]={f"{i}/{b}/{route}":Z["inspect"](agent,case,b,route,items) for i,(case,items) in cases.items()
                 for b,route in ((0,"direct"),(1,"finish")) if not (b and case[1]=="stop")}
    return dict(cases=cases,rows=rows)

if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    root=Path(sys.argv[1])
    pins=test["read"](root/"sources.json")
    print(json.dumps(mapping(pins) if "--map" in sys.argv else traces(root/"arms",pins),sort_keys=True))
