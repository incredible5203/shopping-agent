"""Locate direct calls and accesses to transaction state in the frozen code."""
from pathlib import Path
import ast,json,hashlib,sys,subprocess
from collections import defaultdict
F=Path("forks/fork_2")
A=F/"analysis"
PIN="a0b2ae61ecac9ea5b550ed474e216eca952fde8e"
FIELDS=set("""mandate pay_term term_turn shopper_words checkout_permission cancelled_order held_grant
reply_failed msg_used msg_limit checkout_terms held_call cart_cancelled edit_hold payment_context
pending_write checkout_quote_pending cart_lines cart_at total_told order_events refused_baskets
deferred_orders spending_limits process gate_ok bound notice_limit notice_veto cancel_pair order_dialogue term_turn total_due notice_veto joint_at checkout_terms""".split())
FOCUS=set("""note_reply spoken record_spending same_instruction request_scope opening_block act send
reply_holds approval_hold order_reserve order_question inactive_notice code_gate after_cart refresh_checkout
line_owners review_verdict assignments_fit fit_faults pair_links fit_hold approval_context checkout_observed
order_holds gate take_note purchase_hold purchase_duty_hold after_total note_cart run_cart finish confirm_later
read_cart_facts total_agrees tell_total total_done order_approval_steps request_scope probe_first read_request
take_heard bind_fits probe_shelf spending_hold payment_hold checkout_note_stock checkout_refused quote_lines
checkout_stock_available checkout_quote_cart cart_revision charge_ready bare_finish turns review_requirement
duty_event cost_of payable_amount gate_due checkout_stock_value ask_next approval_due refusal_stands
    prepare_order cart_mark after_cart read_budget spending_unit spending_scope cancel_order finish_late
    carry_out checkout_stock_value cart_payment_view money_unit convert_money ending_action cart_total need_holds held_cart payment_context note_exclusions handled tell_total same_instruction quote_lines pref_fits eligible""".split())

def mapping(program):
    calls=defaultdict(set)
    accesses=defaultdict(lambda:defaultdict(set))
    functions={}
    for c in ast.parse(program).body:
        if not isinstance(c,ast.ClassDef):continue
        for fn in c.body:
            if not isinstance(fn,ast.FunctionDef):continue
            key=f"{c.name}.{fn.name}"
            functions[key]=fn.lineno
            for t in ast.walk(fn):
                direct=lambda v:isinstance(v,ast.Name) and v.id=="self"
                if isinstance(t,ast.Attribute) and direct(t.value) and t.attr in FIELDS:
                    op="write" if isinstance(t.ctx,(ast.Store,ast.Del)) else "read"
                    accesses[t.attr][op].add((key,t.lineno))
                if not isinstance(t,ast.Call):continue
                g=t.func
                if isinstance(g,ast.Attribute) and direct(g.value) and (fn.name in FOCUS or g.attr in FOCUS):
                    calls[key].add((g.attr,t.lineno))
                if isinstance(g,ast.Name) and g.id in ("getattr","setattr","hasattr") and len(t.args)>1 and direct(t.args[0]) and isinstance(t.args[1],ast.Constant) and t.args[1].value in FIELDS:
                    accesses[t.args[1].value]["write" if g.id=="setattr" else "read"].add((key,t.lineno))
                if isinstance(g,ast.Attribute) and isinstance(g.value,ast.Attribute) and direct(g.value.value) and g.value.attr in FIELDS and g.attr in ("pop","setdefault","append","extend","update","clear","remove","add"):
                    accesses[g.value.attr]["mutate"].add((key,t.lineno))
                if isinstance(t,ast.Call) and isinstance(g,ast.Attribute) and g.attr in ("get","pop") and isinstance(g.value,ast.Attribute) and direct(g.value.value) and g.value.attr in FIELDS:
                    accesses[g.value.attr]["lookup"].add((key,t.lineno))
            for t in ast.walk(fn):
                if isinstance(t,ast.Subscript) and isinstance(t.ctx,(ast.Store,ast.Del)) and isinstance(t.value,ast.Attribute) and direct(t.value.value) and t.value.attr in FIELDS:
                    accesses[t.value.attr]["mutate"].add((key,t.lineno))
    return dict(methods=len(functions),definitions={k:n for k,n in functions.items() if k.split(".")[1] in FOCUS},
                invokes={k:sorted(v) for k,v in calls.items()},
                fields={k:{op:sorted(rows) for op,rows in v.items()} for k,v in accesses.items()})

def run():
    git=lambda *a:subprocess.check_output(["git","--no-optional-locks",*a])
    targets=[A/"v70-build",A/"v70-plan",F/"agent_v70.py",F/"agent_v70.json",F/"dist/gate-v70.json",
             F/"freeze-agent-v70-Codex-2026-12-20.md",F/"build-log-agent-v70-Codex.md",F/"update-plan-agent-v70-Codex-2026-12-19.md"]
    files={s.split("\t")[1]:s.split()[2] for s in git("ls-tree","-r",PIN,"--",*targets).decode().splitlines()}
    assert git("hash-object","--",*files).decode().splitlines()==list(files.values())
    src=(F/"agent_v70.py").read_bytes()
    for p in (F/"agent.py",F/"dist/agent.py"):
        assert git("show",PIN+":"+str(p))==src
        if "--working" in sys.argv:assert p.read_bytes()==src
    meta=json.loads((F/"agent_v70.json").read_bytes())
    sha=hashlib.sha256(src).hexdigest()
    assert meta["artifact"]==dict(bytes=len(src),sha256=sha)
    return dict(freeze=PIN,sha256=sha,files=files,**mapping(src))
if __name__=="__main__":
    print(json.dumps(run(),sort_keys=True,indent=1))
