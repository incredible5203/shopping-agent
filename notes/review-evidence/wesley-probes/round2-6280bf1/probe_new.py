"""Plain-world probes of the 6280bf1 bundles: named kinds, no certificates, free-text replies."""
import copy
import importlib.util
import json
import sys

import os as _os
from pathlib import Path as _Path
_HERE = _Path(__file__).resolve().parent
_REPO = next(p for p in _HERE.parents if (p / "prepare_miners.py").is_file())
# ORO_PRIVATE_ROOT may point at an extracted historical commit (see README.md).
PRIVATE = _Path(_os.environ.get("ORO_PRIVATE_ROOT") or _REPO)
PUBLIC = _Path(_os.environ.get("ORO_PUBLIC_ROOT") or _REPO.parents[1] / "public" / "oro")
sys.path[:0] = [str(PRIVATE / 'tests'), str(PRIVATE), str(PUBLIC)]
from test_mining_runtime import TOOLS, plan as base_plan, requirement, record, approval  # noqa: E402

DIRS = {'single_precision': '01_single_precision', 'multi_optimizer': '02_multi_optimizer', 'mixed_adaptive': '03_mixed_adaptive'}


def load(family):
    path = f'{PRIVATE}/miners/{DIRS[family]}/agent.py'
    spec = importlib.util.spec_from_file_location('probe_' + family, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


QUERY = "Buy one red widget, spend at most 100 credits. Use at most three questions."
INTENT = [{"item": "1", "kind": "widget", "generic": False, "qualifiers": {}, "source_id": "query", "quote": "red widget"}]


def plan(**changes):
    p = base_plan(**changes)
    p['item_intents'] = changes.get('item_intents', INTENT)
    p.setdefault('procedures', [])
    return p


def observe(state, value, name="ReadItem", args=None, step=1, role=None):
    args = {"id": "a"} if args is None else args
    state.observe(value, name, args, step, role or state.role(name, args), state.catalog)


def buy(state, ident="a"):
    return state.guard("Finish", {"mode": "buy", "id": ident, "quantity": 1}, steps_left=12)


def named_state(B, family, tools=None, query=QUERY, **changes):
    s = B.LivePlan(query, copy.deepcopy(tools or TOOLS), family)
    s.apply(plan(procedure_actions=[], **changes), 0)
    observe(s, record(title="Red widget"), step=1)
    s.apply({"requirements_complete": True}, 1)
    return s


def membership_question(s, step):
    s.apply({"requirements_complete": True, "evidence_questions": [{"kind": "membership", "id": "a", "sku": "", "item": "1", "tool_name": "AskShopper", "args": {"message": "x"}, "message_path": ["message"]}]}, step)
    return next((w for w in s.work if w.get('kind') == 'question' and w['tool_name'] == 'AskShopper'), None)


out = {}
for family in DIRS:
    B = load(family)
    r = out.setdefault(family, {})
    # V1 named-kind purchase needs membership; reply formats.
    s = named_state(B, family)
    r['V1_buy_named_kind_no_membership'] = buy(s)
    for reply in ["yes", "Yes.", "Yes, that's the one I want.", "YES", {"value": "Yes"}, {"reply": "yes"}, {"message": "Yes, it is."}]:
        s = named_state(B, family)
        task = membership_question(s, 1)
        if task is None:
            r[f'V1_reply {json.dumps(reply)}'] = 'no membership question generated'
            continue
        ok = s.guard(task['tool_name'], task['args'], steps_left=12)
        observe(s, reply, name="AskShopper", args=task['args'], step=2, role={"role": "message"})
        s.apply({"requirements_complete": True}, 2)
        r[f'V1_reply {json.dumps(reply)}'] = {'question_allowed': ok[0], 'membership': s.decision_evidence().member(s, ('a', ''), '1'), 'buy': buy(s)}
    s = named_state(B, family)
    task = membership_question(s, 1)
    r['V1_question_text_chars'] = len(task['args']['message']) if task else None
    r['V1_question_text'] = task['args']['message'] if task else None
    # V2 message schema with maxLength 200: question silently not generated.
    tools = copy.deepcopy(TOOLS)
    next(t for t in tools if t['function']['name'] == 'AskShopper')['function']['parameters']['properties']['message']['maxLength'] = 200
    s = named_state(B, family, tools=tools)
    r['V2_membership_question_with_maxLength_200'] = membership_question(s, 1) is not None
    # V2b questions_limit 1 with a required approval: membership question refused.
    s = B.LivePlan("Buy one red widget, spend at most 100 credits. Ask for approval before buying. Use at most one question.", copy.deepcopy(TOOLS), family)
    s.apply(plan(questions_limit=1, procedures=[approval(applies_to='buy')]), 0)
    observe(s, record(title="Red widget"), step=1)
    s.apply({"requirements_complete": True}, 1)
    task = membership_question(s, 1)
    r['V2b_membership_question_with_1_question_and_approval'] = s.guard(task['tool_name'], task['args'], steps_left=12) if task else 'not generated'
    # V3 decline / V4 cheapest after inspecting a complete (total/has_more) result set, plain tools.
    for mode in ('decline', 'cheapest'):
        q = "Buy the cheapest red widget, spend at most 100 credits." if mode == 'cheapest' else QUERY
        s = B.LivePlan(q, copy.deepcopy(TOOLS), family)
        crit = [{"field": "@price", "direction": "min"}] if mode == 'cheapest' else []
        p = plan(criteria=crit, candidate_items={"a": "1", "b": "1"}, procedure_actions=[])
        if mode == 'cheapest':
            p['objective'] = {"kind": "unit_price", "scope": "item", "source_id": "query", "quote": "cheapest"}
        s.apply(p, 0)
        observe(s, {"items": [{"id": "a", "title": "Red widget"}, {"id": "b", "title": "Red widget"}], "total": 2, "has_more": False}, name="FindItems", args={"query": "red widget"}, step=1)
        color = 'blue' if mode == 'decline' else 'red'
        observe(s, record(id="a", title="Widget", attributes={"color": color}, price=90), args={"id": "a"}, step=2)
        observe(s, record(id="b", title="Widget", attributes={"color": color}, price=95), args={"id": "b"}, step=3)
        proof = {"item": "1", "source_id": "1", "quote": "total", "total_path": ["total"], "has_more_path": ["has_more"], "seen_ids": ["a", "b"]}
        key = 'decline_evidence' if mode == 'decline' else 'coverage_evidence'
        s.apply({"requirements_complete": True, "coverage_complete": True, key: proof}, 3)
        if mode == 'cheapest':
            for step, ident in ((4, 'a'), (5, 'b')):  # even with both memberships confirmed
                s.apply({"requirements_complete": True, "evidence_questions": [{"kind": "membership", "id": ident, "sku": "", "item": "1", "tool_name": "AskShopper", "args": {"message": "x"}, "message_path": ["message"]}]}, step - 1)
                task = [w for w in s.work if w.get('kind') == 'question'][-1]
                observe(s, "yes", name="AskShopper", args=task['args'], step=step, role={"role": "message"})
                s.apply({"requirements_complete": True}, step)
            r['V4_cheapest_complete_inspection_both_members'] = buy(s)
        else:
            r['V3_decline_complete_inspection_all_fail'] = s.guard("Finish", {"mode": "decline"}, steps_left=12)
    # V5 shopper raises/lowers budget in free text.
    for new_budget, text in ((80, "Actually my budget is now 80 credits."),):
        s = named_state(B, family)
        observe(s, text, name="AskShopper", args={"message": "Anything else I should know?"}, step=2, role={"role": "message"})
        s.apply({"requirements_complete": True, "budget": new_budget, "rule_updates": [{"field": "budget", "source_id": "2", "quote": "80 credits"}]}, 2)
        a = {'diagnostics': list(s.constraint_diagnostics), 'pending': sorted(s.pending_rule_revisions), 'budget_in_force': s.plan.get('budget')}
        s.apply({"requirements_complete": True, "budget": 100}, 3)
        b = {'diagnostics': list(s.constraint_diagnostics), 'pending': sorted(s.pending_rule_revisions)}
        s.apply({"requirements_complete": True}, 4)
        r['V5_budget_change_free_text'] = {'after_update': a, 'after_revert': b, 'after_omit_buy': buy(s)}
    # V6 requirement revision answered in free text to a scoped property question.
    for reply in ("blue", "Blue, please.", "I'd like it in blue instead."):
        s = named_state(B, family)
        s.apply({"requirements_complete": True, "clarification_candidates": [{"id": "q-color", "item": "1", "field": "color", "tool_name": "AskShopper", "args": {"message": "x"}, "message_path": ["message"]}]}, 1)
        task = next((w for w in s.work if w.get('kind') == 'question'), None)
        if task is None:
            r[f'V6 {reply}'] = 'no question'
            continue
        observe(s, reply, name="AskShopper", args=task['args'], step=2, role={"role": "message"})
        s.apply({"requirements_complete": True, "requirements": [requirement(value="blue", source_id="2", quote=reply if reply == "blue" else "blue")]}, 2)
        r[f'V6 revision reply {json.dumps(reply)}'] = {'value': s.requirements['requested-color']['value'], 'diagnostics': list(s.constraint_diagnostics)}
    # V7 natural-language overlap: requested eq black, only "Jet Black" items.
    s = B.LivePlan("Buy one black widget, spend at most 100 credits.", copy.deepcopy(TOOLS), family)
    s.apply(plan(requirements=[requirement(value="black", quote="black")], item_intents=[{"item": "1", "kind": "widget", "generic": False, "qualifiers": {}, "source_id": "query", "quote": "black widget"}], procedure_actions=[]), 0)
    observe(s, record(title="Widget", attributes={"color": "Jet Black"}), step=1)
    s.apply({"requirements_complete": True}, 1)
    r['V7_eq_black_vs_Jet_Black_assessment'] = str(s.item_assessments('1', 1).get(('a', '')))
for family, r in out.items():
    print('=====', family)
    for k, v in r.items():
        print(f'{k}: {v}')
