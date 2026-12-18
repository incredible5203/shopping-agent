"""Static dependency map and released action observations. No winner runs."""
import ast
import csv
import gzip
import json
import sys
import subprocess
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path

HERE=Path(__file__).resolve().parent
FORK=HERE.parents[1]
sys.path[:0]=[str(HERE.parent/"v1"),str(HERE.parent/"v1-plan")]
import history

DIGEST="e17087d9f872773a113ff46ec925a962b1a40cc89c88e861b2bf11406c2f3fe0"
SOURCE=(FORK/"agent_v1.py").read_text()
assert sha256(SOURCE.encode()).hexdigest()==DIGEST

def pin(working=True):
    rec=json.loads((FORK/"agent_v1.json").read_bytes())
    for name in ("agent.py","dist/agent.py","agent_v1.py"):
        commit="d4fe0aea4c7cf96b0ab2435e356ed29cf867b94e" if name=="agent_v1.py" else rec["build_commit"]
        data=subprocess.check_output(["git","show",f"{commit}:forks/fork_5/{name}"],cwd=FORK)
        assert data==SOURCE.encode()
        if working or name=="agent_v1.py":
            assert data==(FORK/name).read_bytes()
    assert rec["artifact"]["sha256"]==DIGEST and rec["gates"]["ok"]

def dependencies():
    tree=ast.parse(SOURCE)
    focus=set("""read_tools split_ends read_request read_limits read_process keep_messages tail msgs_free
        call keep_gap keep_group drop foresee as_if foresee_pages views_ahead act dispatch_issue purchase_refused
        run answer_turn turns turn_open work carry_out end_episode answer_open_calls run_calls reshape_call
        end_step ending_args quiet is_buy is_refuse ends_with can_refuse ending_gate order_args order_basket
        place_order late_fit decline_now bare_finish finish last_resort cart_holding whole_cart
        gate gate_step gate_key gate_due gate_message gate_act say_once report_steps told_total tell_total
        approval_step affirmative contact_words quote_matches prove_order keep_receipt order_signature
        pause_order gate_change send observe note_cart cart_ids read_basket order_view basket_issue
        listed_price read_budget held_units buyable check_key pair_links check_cart money_cap
        request_quote start_request think account settle_request failed_call record start_forbid model_room
        judges start_counts spend_ok ask_brief turn_open read_items interview ready_to_ask next_question
        go_single spare_message take_heard change_walk proven_basket set_cart absorb learn_units
        message_args spoken note_seen answer_known reply_notes first_moves gate_prompt
        call_reply due_after_call due_finish change_seen cart_writes cart_learned last_line_fix cart_mark
        read_on redecline_buy stand_by_basket carry_plan rebuy ask_models ask approval_due open_groups
        _coerced _fits_kind _cart_refused _failed finish_steps finish_keep note_usage read_forbidden
        keep_gap complete_cart ask_brief learn_roles settle reply_pushes fit_index offered decline_kept
        trim read_through view_change reread_lines decline_reads cart_calls finish_steps check_cart
        code_swap last_resort shopper_first judge_rows plan_holds""".split())
    funcs={cl.name+"."+fn.name:fn for cl in tree.body if isinstance(cl,ast.ClassDef)
           for fn in cl.body if isinstance(fn,ast.FunctionDef)}
    funcs.update({fn.name:fn for fn in tree.body if isinstance(fn,ast.FunctionDef)})
    names=defaultdict(set)
    for k in funcs:
        names[k.split('.')[-1]].add(k)
    output={}
    incoming=defaultdict(set)
    for name,fn in funcs.items():
        read,write,calls=set(),set(),set()
        for node in ast.walk(fn):
            if isinstance(node,ast.Attribute) and isinstance(node.value,ast.Name) and node.value.id in ('self','episode'):
                if node.attr not in names:
                    (write if isinstance(node.ctx,ast.Store) else read).add(node.attr)
            if not isinstance(node,ast.Call):
                continue
            if isinstance(node.func,ast.Name) and node.func.id in funcs:
                destinations={node.func.id}
            elif isinstance(node.func,ast.Attribute) and ast.unparse(node.func.value) in ("self","self.env","self.models","episode"):
                destinations=names.get(node.func.attr,set())
                for owner,cls in (("self.env","_EnvLane"),("self.models","_ModelLane")):
                    if ast.unparse(node.func.value)==owner:
                        destinations={n for n in destinations if n.startswith(cls+'.')}
            else:
                continue
            for dest in destinations:
                calls.add(dest)
                incoming[dest].add(name+"@"+str(node.lineno))
        if name.split('.')[-1] in focus|{"agent_main","_shape","_shape_inside"} or (name.endswith("._state") and write & {"purchase_pending","cart_at"}):
            output[name]=dict(lines=[fn.lineno,fn.end_lineno],calls=sorted(calls),read=sorted(read),assigned=sorted(write))
    for k,row in output.items():
        row['callers']=sorted(incoming[k])
    return output

def released():
    records=[]
    endpoints=defaultdict(set)
    for r in csv.DictReader(history.INDEX.open()):
        race,eid=r["race"],r["episode"]
        base=history.CACHE/(f"magic-2026-12-18/race{race}" if race!="54" else "wesley-2026-12-15/race54/raw")
        raw=json.loads(gzip.decompress((base/"feedback"/eid[:2]/(eid+".json.gz")).read_bytes()))
        d=raw.get('body',raw)
        assert sha256(json.dumps(d,sort_keys=True).encode()).hexdigest()==r["feedback_sha256"]
        calls=[c for t in d['interaction'] for c in t['calls']]
        end=calls[-1]
        family=r["family"]
        endpoints[family,end['tool_name']].add(r["terminal"])
        repeated=[i for i,c in enumerate(calls[:-1]) if c["tool_name"]==end['tool_name'] and c["args"]==end['args']]
        writes=[i for i,c in enumerate(calls) if c['tool_name'] in history.EDIT]
        records.append(dict(episode=eid,family=family,task=r['task'],result=r['result'],terminal=r['terminal'],
            tool=end['tool_name'],args=end['args'],query_visible=bool(d.get('query')),earlier=len(repeated),
            rejected=sum(bool((calls[i]['observation'] or {}).get('refusal')) for i in repeated if isinstance(calls[i]['observation'],dict)),
            edits_after=sum(i>repeated[-1] for i in writes) if repeated else None,
            calls_after_last_rejection=len(calls)-repeated[-1]-1 if repeated else None,
            steps_after_last_edit=len(calls)-1-writes[-1] if writes else None))
    counts=defaultdict(Counter)
    modes=defaultdict(set)
    for row in records:
        shared=len(endpoints[row['family'],row['tool']])==2
        row["shared"]=shared
        if shared:
            modes[row["family"],row["terminal"]].add(json.dumps(row["args"],sort_keys=True))
        del row['args'],row['tool']
        for k in ("all","pass" if row["result"]=="passed" else "loss",row["terminal"]):
            c=counts[k]
            c["episodes"]+=1
            c["shared"]+=shared
            c["query_visible"]+=row["query_visible"]
            c["prior_matching_calls"]+=row["earlier"]
            c["refusal_field"]+=row["rejected"]
            c["episodes_with_prior_match"]+=bool(row["earlier"])
            c["edited_after_last_match"]+=bool(row["edits_after"])
            c["immediate_repeat"]+=row["calls_after_last_rejection"]==1
            c["ends_within_two_after_edit"]+=row['steps_after_last_edit'] in (1,2)
    assert len(records)==720
    families={f for f,k in modes}
    return dict(counts=counts,shared_families=len(families),
                separate_modes=sum(modes[f,'placed_order'].isdisjoint(modes[f,'declined']) for f in families),records=records)

if __name__=="__main__":
    pin()
    data=released()
    deps=dependencies()
    for path,body in [('released',data),('dependencies',deps)]:
        (HERE/(path+'.json')).write_text(json.dumps(body,sort_keys=True,indent=1)+'\n')
    print(len(deps),data['counts'],data["shared_families"],data["separate_modes"])
