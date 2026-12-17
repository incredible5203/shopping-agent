"""Index direct field references and inbound calls in the immutable v5 source."""
import ast
from collections import defaultdict
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import layout

FIELDS = """cart_lines stale_order note_sold note_named sold_lines unavailable consent denied_key
cancelled cancel_at received proven gate_stage duty_lines msg_used no_credit pending_us cost
last_message told_key process forbidden _once""".split()
METHODS = """act read_request split_ends is_buy is_refuse quiet plain_decline can_refuse decline_now
finish bare_finish whole_cart hr_turn_finish end_episode swap_checkout order_key basket_effect
mark_gone find_sold send send_allowed evidence_line message_evidence withdrawn grants stopped
gate gate_due due check_duties verify_lines can_model funds_due check_bill""".split()
MUTATE = set("append insert add extend update clear pop popitem remove discard setdefault difference_update".split())


def is_self(n):
    return isinstance(n,ast.Name) and n.id=='self'


def index(src):
    tree=ast.parse(src)
    parent={v:n for n in ast.walk(tree) for v in ast.iter_child_nodes(n)}
    fields={k:defaultdict(lambda:defaultdict(set)) for k in FIELDS}
    calls={k:dict(definitions=[],callers=defaultdict(set)) for k in METHODS}

    def owner(n):
        while n in parent:
            n=parent[n]
            if isinstance(n,ast.FunctionDef):
                return names[n]
        return '<module>'

    names={}
    for n in ast.walk(tree):
        if not isinstance(n,ast.FunctionDef):
            continue
        p=parent[n]
        label=f'{p.name}.' if isinstance(p,ast.ClassDef) else ''
        names[n]=f'{label}{n.name}@{n.lineno}'
        if n.name in calls:
            calls[n.name]['definitions'].append(names[n])

    for n in ast.walk(tree):
        if isinstance(n,ast.Call):
            f=n.func
            if (isinstance(f,ast.Name) and f.id in ('getattr','hasattr','setattr','delattr')
                and len(n.args)>=2 and is_self(n.args[0]) and isinstance(n.args[1],ast.Constant)
                and n.args[1].value in fields):
                mode='read' if f.id in ('getattr','hasattr') else 'write'
                fields[n.args[1].value][mode][owner(n)].add(n.lineno)
            if isinstance(f,ast.Attribute) and f.attr in calls:
                sup=isinstance(f.value,ast.Call) and isinstance(f.value.func,ast.Name) and f.value.func.id=='super'
                if is_self(f.value) or sup:
                    prefix='super via ' if sup else ''
                    calls[f.attr]['callers'][prefix+owner(n)].add(n.lineno)
        if not isinstance(n,ast.Attribute) or not is_self(n.value) or n.attr not in fields:
            continue
        p=parent[n]
        ref=fields[n.attr]
        if isinstance(n.ctx,ast.Load) or isinstance(p,ast.AugAssign):
            ref['read'][owner(n)].add(n.lineno)
        if isinstance(n.ctx,(ast.Store,ast.Del)):
            ref['write'][owner(n)].add(n.lineno)
        if ((isinstance(p,ast.Subscript) and p.value is n and isinstance(p.ctx,(ast.Store,ast.Del))) or
            (isinstance(p,ast.Attribute) and p.attr in MUTATE and isinstance(parent[p],ast.Call)
             and parent[p].func is p)):
            ref['mutate'][owner(n)].add(n.lineno)

    return dict(sha256=layout.PIN,fields=fields,methods=calls)


def report():
    src=layout.control()
    assert src==(layout.FORK/'agent_v5.py').read_text()
    result=index(src)
    assert all(v and ('write' in v or 'mutate' in v) for v in result['fields'].values())
    assert all(v['definitions'] for v in result['methods'].values())
    return json.loads(json.dumps(result,default=sorted))


if __name__=='__main__':
    assert __debug__
    print(json.dumps(report(),indent=2,sort_keys=True))
