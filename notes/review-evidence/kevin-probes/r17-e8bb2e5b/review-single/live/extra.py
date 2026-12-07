import sys, os, json, collections, multiprocessing as mp
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import lib30 as X
L = X.L
SENT = {"grandtotal": "All prices and the grand total are in US cents.",
        "costs": "All money amounts, including grand_total_cost, are given in US cents.",
        "fieldnamed": "grand_total_cost is in US cents.",
        "lowercase": "Every price and grand_total_cost is an integer number of us cents."}
def job(a):
    slot, reg, task = a
    if reg == "whole_list":
        w = X.make_world(task, unit="team", terminal="direct"); r = X.run(slot, w, X.responder_for(w, "whole_list"))
    elif reg == "observation.trolley":
        w = L.LiveWorld(task, unit="observation", terminal="wesley"); w._unit_sentence = None
        r = X.run(slot, w, X.responder_for(w))
    else:
        w = X.make_world(task, unit="team", terminal="wesley"); X.set_unit_sentence(w, SENT[reg]); w._unit_sentence = SENT[reg]
        r = X.run(slot, w, X.responder_for(w))
    return slot, reg, task, r["verdict"], r["steps"], r["inference"], r["stage"]
if __name__ == "__main__":
    regs = ["whole_list", "observation.trolley"] + list(SENT)
    jobs = [(s, rg, t) for rg in regs for s in ("S0", "S1") for t in sorted(L.GOAL_SPECS)]
    with mp.get_context("fork").Pool(10) as pool:
        res = pool.map(job, jobs)
    json.dump(res, open(HERE + "/extra.json", "w"))
    for rg in regs:
        for s in ("S0", "S1"):
            R = [r for r in res if r[0] == s and r[1] == rg]
            c = collections.Counter(r[3] for r in R); st = collections.Counter(r[6] for r in R if r[3] != "correct")
            print(f"{rg:20} {s} {dict(c)} stops={dict(st)} mean_steps={sum(r[4] for r in R)/len(R):.1f} mean_inf={sum(r[5] for r in R)/len(R):.1f}")
