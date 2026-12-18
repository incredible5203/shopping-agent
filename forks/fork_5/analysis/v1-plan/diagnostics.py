"""Non-terminal branch controls, source references and an independent price stress test."""
import ast
from collections import Counter, defaultdict
from decimal import Decimal
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import variants as v
from variants import p

FOCUS = """think call_model account failed_call start_forbid ask_models ask_brief note_usage turn_open
read_request read_items read_process keep_messages step_needs_reply msgs_free tail gate_due approval_due
duty_keeps_message ready_to_ask next_question settle go_single send take_heard spare_message
gate_key gate gate_step tell_total gate_act gate_message gate_change
cart_ids held_units count_line note_cart absorb take_note check_key check_cart reread_offers buyable
sold_out proven_basket money_cap basket_cost over_budget stated_fit states_needs code_swap swap_fits
passed_over audit follow_chains trail change_walk judge_rows price_faults judged_hold plan_holds
act place_order order_basket decline_now complete_cart carry_plan finish bare_finish
due_finish last_resort stand_by_basket ending_gate is_buy is_refuse ends_with rebuy late_fit
views_ahead carry_out answer_known reply_notes call_reply end_episode run""".split()


def dependency_map():
    tree=ast.parse(v.SOURCE)
    nodes=[(c.name,fn) for c in tree.body if isinstance(c,ast.ClassDef)
           for fn in c.body if isinstance(fn,ast.FunctionDef)]
    lookup=defaultdict(list)
    for cls,fn in nodes:
        lookup[fn.name].append(cls)
    result={}
    callee=defaultdict(list)
    for cls,fn in nodes:
        label=f"{cls}.{fn.name}"
        refs=set()
        calls=set()
        for node in ast.walk(fn):
            if isinstance(node,ast.Attribute) and getattr(node.value,"id",None)=="self":
                if node.attr not in lookup:
                    refs.add(node.attr)
            if isinstance(node,ast.Call) and isinstance(node.func,ast.Attribute):
                target=node.func
                owner=ast.unparse(target.value)
                if owner in ("self","self.models","self.env"):
                    dest=dict(self=cls).get(owner,{"self.models":"_ModelLane","self.env":"_EnvLane"}.get(owner))
                    if dest not in lookup[target.attr] and len(lookup[target.attr])==1:
                        dest=lookup[target.attr][0]
                    if dest in lookup[target.attr]:
                        callee[f"{dest}.{target.attr}"].append(f"{label}@{node.lineno}")
                    calls.add(owner.removeprefix('self.').replace("self","")+"."+target.attr)
        if fn.name in FOCUS or label in ("_ModelLane.wait","_EnvLane.call","_EnvLane.foresee"):
            result[label] = dict(lines=[fn.lineno,fn.end_lineno], fields=sorted(refs),
                                 calls=sorted(c.lstrip(".") for c in calls))
    assert set(FOCUS) <= {n.split(".")[1] for n in result}
    for key in result:
        result[key]["callers"]=sorted(callee[key])
    return result


def questionnaire(a):
    rows={}
    for mode in ("drop","restore","spare"):
        for room in (1,2):
            for answered in (False,True):
                q=p.initial(a)
                q.items.append(type(q.items[0])("Vase","vases",1,[]))
                q.lanes={1:["color"],2:["design"]}
                q.unanswered=[(1,["color"])]
                pending=(1,["color"],False)
                q.follow_up=[pending]
                q.lane_spent={1:1}
                q.msg_limit,q.msg_used,q.reserve,q.held=room+2,1,1,0
                if answered:
                    q.items[0].told.append("color: red")
                q.go_single(2)
                if mode=="restore" or (mode=="spare" and q.spare_message(1) is not None):
                    q.follow_up.append(pending)
                choice=q.next_question()
                rows[f"{mode}.{room}.known={answered}"]=dict(free=q.msgs_free(),choice=choice,
                    retired=sorted(q.done_labels),pending=q.follow_up)
    reserves={}
    for scenario in ("sequential","joint"):
        q=p.initial(a)
        q.process.clear()
        q.msg_limit=3
        q.read_process({"process":[dict(step="Show me the basket.",when="order",messages=1),
            dict(step="After my reply, ask for approval." if scenario=="sequential" else
            "Include the order total in that message.",when="order",messages=1)]})
        q.keep_messages()
        reserves[scenario]=dict(original_free=q.msgs_free(),original_tail=q.tail(),
            free_by_sum=3-sum(i["messages"] for i in q.process),needed_free=1 if scenario=="sequential" else 2)
    return dict(next_questions=rows,reserves=reserves)


def choices(a):
    rows={}
    for mode in ("eligible","earlier","dropped","changed","unread","missing","wrong","unavailable","linked","no-property"):
        q=p.initial(a)
        q.brief["pick"]="cheapest"
        q.items[0].musts=[] if mode=="no-property" else ["color: blue"]
        alt="C-211"
        if mode!="missing":
            q.seen_order.append(alt)
        for sku in q.seen_order:
            second=sku==alt
            q.rows[sku]=dict(p.ROW,price=5 if second else 8,sku=sku,stock=0 if second and mode=="unavailable" else 4)
            if not (second and mode=="unread"):
                q.full[sku]=dict(q.rows[sku],details={"color":"red" if second and mode=="wrong" else "blue",
                                                     "shape":"round","width":"small"})
        if mode=="dropped":
            q.dropped.add(alt)
        if mode in ("earlier","changed"):
            q.first_carted[p.ARTICLE]=5
            q.read_step[alt]=3
        if mode=="changed":
            q.items[0].dropped.append("material: ceramic")
        if mode=="linked":
            q.bound=[(1,2)]
        base=q.swap_fits()
        rows[mode]=dict(discovered=alt in q.rows,read=alt in q.full,stated=q.stated_fit(1),
                        selection=base, skipped=q.passed_over(p.ARTICLE), lock_first=p.ARTICLE,
                        cheapest_visible=min(q.rows,key=q.price_of))
    return rows


def quote_rows():
    cache=v.HERE.parents[5]/"local-runs/fork4-v2-2026-12-17/paid"
    groups=defaultdict(list)
    for n,path in enumerate(sorted(cache.glob("*-v0-s0/calls.jsonl"))):
        for line in path.open():
            r=json.loads(line)
            assert r["status"]==200 and r["cost_reported"]
            model={v.BASE.LIGHT:"light",v.BASE.HEAVY:"heavy"}[r["model"]]
            groups[n,r["episode"]].append([model,len(json.dumps(r["request"],ensure_ascii=False).encode()),
                                           r["request"]["max_tokens"],round(r["cost"]*1e6,4)])
    assert sum(map(len,groups.values()))==1296
    return list(groups.values())


def stress(groups):
    counts=Counter()
    for episode in groups:
        for model,size,tokens,cost in episode:
            counts[model]+=1
            counts[model+"_max"]=max(counts[model+"_max"],cost)
    for mode in ("size","floor"):
        for episode in groups:
            paid=Decimal(0)
            prefix=True
            for model,size,tokens,cost in episode:
                debit=Decimal(str(cost))
                estimate=1500+(size+11)//12 if model=="light" else 21000+(size*7+9)//10
                if mode=="floor":
                    estimate=max(estimate,7100 if model=="light" else 32600)
                counts[mode+"_low"]+=int(debit>estimate)
                counts[mode+"_over_double"]+=int(debit>2*estimate)
                if prefix and paid+estimate<=48855:
                    counts[mode+"_admitted"]+=1
                    paid+=debit
                else:
                    prefix=False
            counts[mode+"_full_prefix"]+=int(prefix)
            counts[mode+"_over"]+=int(paid>48855)
    return dict(episodes=len(groups),**counts)


def diagnostics():
    rows=json.loads((v.HERE/"dimensions.json").read_text())
    a=v.BASE
    q=p.initial(a)
    q.process.clear()
    q.read_limits(dict(steps=6))
    return dict(cost_stress=stress(rows),questions=questionnaire(a),choice=choices(a),
                effective_steps_for_parsed_six=q.max_steps,transport=p.transport(a))

if __name__=="__main__":
    if "--extract" in sys.argv:
        print(json.dumps(quote_rows(),separators=(",",":")))
    elif "--map" in sys.argv:
        print(json.dumps(dependency_map(),sort_keys=True,indent=1))
    else:
        print(json.dumps(diagnostics(),sort_keys=True,indent=1))
