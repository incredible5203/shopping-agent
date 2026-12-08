import sys, json
sys.path.insert(0, "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r18-bbd0acdb/review-multi/tools")
import e2e as E, fixes as F
P = {"M0": "/work/_tensor/oro/private/oro/miners/02_multi_optimizer/agent.py", "M1": "/work/_tensor/oro/private/oro/miners/02_multi_optimizer/agent_v1.py"}
T = {"router": "t-0040fbe66b", "dining": "t-20fcb00ff0", "glasses": "t-fc0b16b797"}
KIND = {"router": "Routers", "dining": "dining room set", "glasses": "prescription glasses"}
cases = []
for slot in ("M0", "M1"):
    for g, t in T.items():
        for model in ("claude-haiku", "gpt-6-luna"):
            base = F.load(f"{slot}_{t}_{1 if model=='claude-haiku' else 2}_{model}")
            steps = [("raw", base)]
            c = base
            for name, fn in [("notes", F.f_notes), ("qty", F.f_qty), ("kind", lambda x: F.f_kind(x, KIND[g])), ("placeholders", F.f_ph), ("terminal", F.add_terminal)]:
                c = fn(c); steps.append(("+" + name, c))
            for name, c in steps:
                r = E.e2e(slot, P[slot], t, [c])
                print(f"{slot} {g:8} {model:12} {name:14}", E.short(r)[:420], flush=True)
