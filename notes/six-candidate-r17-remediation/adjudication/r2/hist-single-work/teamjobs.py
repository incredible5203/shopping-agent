"""Job lists (execution order) of Kevin's R17 team-harness drivers, rebuilt from the probe sources."""
import sys, os, importlib
sys.dont_write_bytecode = True
import teamjudge as T
X, L = T.X, T.L
TASKS = sorted(L.GOAL_SPECS)
ENGINE_OF = {"S0": "verification_fsm", "S1": "obligation_graph", "S0prev": "verification_fsm.v19", "S1prev": "obligation_graph.v17"}

def grid30(argv=("all", "S0,S1")):
    sys.path.insert(0, T.LIVE)
    import grid30 as G
    regimes = list(G.REGIMES) if argv[0] == "all" else argv[0].split(",")
    slots = argv[1].split(",")
    jobs = []
    for rg in regimes:
        for s in slots:
            for t in TASKS:
                harness, kw = G.REGIMES[rg]
                if kw.get("hidden") and not L.GOAL_SPECS[t].get("hint"):
                    continue
                kw = dict(kw)
                if harness == "TH":
                    jobs.append(dict(slot=s, label=f"{rg}|{t}", kind="TH", cfg=dict(task=t, **kw), regime=rg, task=t))
                else:
                    kw.pop("complete", None)
                    jobs.append(dict(slot=s, label=f"{rg}|{t}", kind="K16", cfg=dict(task=t, **kw), regime=rg, task=t))
    return jobs

def extra():
    regs = ["whole_list", "observation.trolley", "grandtotal", "costs", "fieldnamed", "lowercase"]
    return [dict(slot=s, label=f"{rg}|{t}", kind="EXTRA", cfg=dict(reg=rg, task=t), regime=rg, task=t)
            for rg in regs for s in ("S0", "S1") for t in TASKS]

def padded():
    sys.path.insert(0, T.LIVE)
    import padded as P
    return [dict(slot=s, label=f"pad|{t}|{P.LIVE_COUNT.get(t, 44)}", kind="PAD", cfg=dict(task=t, count=P.LIVE_COUNT.get(t, 44), order="price"),
                 regime="padded.price", task=t) for t in P.LIVE_COUNT for s in ("S0", "S1")]

def sweep():
    sys.path.insert(0, T.LIVE)
    import sweep as SW
    jobs = []
    for s in SW.PATHS:
        for c in SW.CASES:
            for n in range(1, 39):
                kw = dict(SW.CASES[c]); task = kw.pop("task")
                jobs.append(dict(slot=s, label=f"{c}|n={n}", kind="TH", cfg=dict(task=task, unit="team", search="complete", max_steps=n, **kw), regime=c, task=task, n=n))
    return jobs

def t1():
    return [dict(slot=s, label=f"t1|{u}", kind="TH", cfg=dict(task="t-9bcd8e8a37", unit=u, terminal="wesley"), regime=u, task="t-9bcd8e8a37")
            for s in ("S0", "S1") for u in ("team", "prices", "none")]

def t2():
    return [dict(slot=s, label=f"t2|{u}|{se}", kind="K16", cfg=dict(task="t-9bcd8e8a37", unit=u), regime=f"{u}.{se}", task="t-9bcd8e8a37")
            for s in ("S0", "S1") for u in ("team", "prices", "none") for se in ("live16", "complete")]

def claim_case():
    out = []
    for task in ("t-9bcd8e8a37", "t-cfa0144fb0", "t-3254025544"):
        for name in ("exact (control)", "Title Case", "trailing space", "UPPER"):
            for s in ("S0prev", "S0", "S1prev", "S1"):
                out.append(dict(slot=s, label=f"{task}|{name}", kind="TH", cfg=dict(task=task, unit="team", terminal="direct"), regime=name, task=task))
    return out

JOBS = {619: grid30, 618: extra, 620: padded, 622: sweep, 623: t1, 624: t2, 614: claim_case}
