import sys, json, pickle
sys.path.insert(0, "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r18-bbd0acdb/review-multi/tools")
import e2e as E, fixes as F
P = {"M0": "/work/_tensor/oro/private/oro/miners/02_multi_optimizer/agent.py", "M1": "/work/_tensor/oro/private/oro/miners/02_multi_optimizer/agent_v1.py"}
T = {"router": "t-0040fbe66b", "dining": "t-20fcb00ff0", "glasses": "t-fc0b16b797"}
K = {"router": "Routers", "dining": "dining room set", "glasses": "prescription glasses"}
kind = lambda g: ("kind", lambda c: F.f_kind(c, K[g]))
final = {}
def ladder(slot, g, n, model, seq):
    c = F.load(f"{slot}_{T[g]}_{n}_{model}")
    for name, fn in seq:
        c = fn(c)
    r = E.e2e(slot, P[slot], T[g], [c])
    print(f"{slot} {g:8} {model:12} [{'+'.join(n for n,_ in seq)}]", E.short(r)[:700], flush=True)
    final[f"{slot}:{g}:{model}"] = c
    return c
ladder("M0", "router", 1, "claude-haiku", [("notes", F.f_notes), kind("router"), ("money_dup", F.f_money_dup), ("unit", F.f_unit)])
ladder("M0", "dining", 1, "claude-haiku", [("notes", F.f_notes), kind("dining"), ("basket_pred", F.f_basket_pred), ("drop_duties", F.f_drop_duties), ("ph", F.f_ph), ("terminal", F.add_terminal)])
ladder("M0", "glasses", 1, "claude-haiku", [("notes", F.f_notes), kind("glasses"), ("plusminus", F.f_plusminus), ("unit", F.f_unit), ("ph", F.f_ph)])
ladder("M0", "router", 2, "gpt-6-luna", [("role+cart_add", F.f_role), ("ph", F.f_ph), ("drop_duties", F.f_drop_duties)])
ladder("M0", "dining", 2, "gpt-6-luna", [("money_dup", F.f_money_dup), ("ph", F.f_ph), ("terminal", F.add_terminal), ("drop_duties", F.f_drop_duties)])
ladder("M0", "dining", 2, "gpt-6-luna", [("money_dup", F.f_money_dup), ("ph", F.f_ph), ("terminal", F.add_terminal), ("drop_duties", F.f_drop_duties), ("drop_decline_scope", lambda c: F.f_drop(c, "decline_scope"))])
ladder("M0", "glasses", 2, "gpt-6-luna", [("plusminus", F.f_plusminus), ("ph", F.f_ph), ("drop_decline_scope", lambda c: F.f_drop(c, "decline_scope"))])
ladder("M1", "router", 1, "claude-haiku", [("qty", F.f_qty), kind("router"), ("no_cartmode", F.f_no_cartmode), ("cov_false", lambda c: F.f_set(c, ["coverage_complete"], False))])
ladder("M1", "glasses", 1, "claude-haiku", [("notes", F.f_notes), kind("glasses"), ("plusminus", F.f_plusminus), ("unit", F.f_unit), ("terminal", F.add_terminal)])
ladder("M1", "router", 2, "gpt-6-luna", [("ph", F.f_ph), ("drop_duties", F.f_drop_duties), ("cov_false", lambda c: F.f_set(c, ["coverage_complete"], False))])
ladder("M1", "dining", 2, "gpt-6-luna", [("money_dup", F.f_money_dup), ("cart_null", F.f_cart_null), ("ph", F.f_ph)])
ladder("M1", "dining", 2, "gpt-6-luna", [("money_dup", F.f_money_dup), ("cart_null", F.f_cart_null), ("ph", F.f_ph), ("drop_duties", F.f_drop_duties)])
ladder("M1", "glasses", 2, "gpt-6-luna", [("drop_exact_text", lambda c: [d.pop("exact_text", None) for d in c["duties"]] and c), ("ph", F.f_ph), ("drop_duties", F.f_drop_duties), ("plusminus", F.f_plusminus), ("cov_false", lambda c: F.f_set(c, ["coverage_complete"], False))])
pickle.dump(final, open("/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r18-bbd0acdb/review-multi/normalized.pkl", "wb"))
