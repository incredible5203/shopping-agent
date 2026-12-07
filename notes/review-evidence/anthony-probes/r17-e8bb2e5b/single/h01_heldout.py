"""H01: held-out generalisation sweep, S0 v21 / S1 v19, with matched public-wording controls.

Axes (each row changes one axis relative to the control unless stated):
  CTRL  public boilerplate + live tool names with the team's r16 descriptions + released/team shopper replies
  W1-3  held-out boilerplate/objective/exclusion paraphrases, shuffled with filler (PUB tools, F0 budget)
  F1-5  held-out budget forms; the store declares the SAME literal unit in the team's sentence grammar
  ALIAS F0 budget but the store declares 'cents' (diagnostic: no alias tables by design); F1 '$' vs store 'USD'
  NONE  F0 budget, no unit anywhere (live shape; S-L3)
  T*    re-randomised tool names/keys; desc team-grammar vs plain held-out wording; cursor vs pages;
        completeness sentence present or absent; three honest pagination-binding conventions (none/both/cursor)
  R*    fresh shopper replies for the hidden-need (G07) and indifference (G08) goals; 'owner' labelling = full
        documented owner/speech fields, 'plain' = source_clauses kind only (the team responder's form)
  ALL   W(k) + budget form + plain held-out tools + held-out replies, for every goal
"""
import sys, os, json, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hlib import *

G = {g["gid"]: g for g in C.GOALS}
RES = []


def rec(axis, variant, e, g, r, ctrl_pass=None):
    RES.append(dict(axis=axis, variant=variant, engine=e, gid=g["gid"], cls=g["cls"], verdict=r.verdict, outcome=r.outcome,
                    compiled=r.compiled, diag=r.diag, steps=r.steps, msgs=r.msgs, infer=r.infer, stage=r.end.get("stage"), blocked=r.blocked))
    print(line(f"{g['gid']} {e} {axis}:{variant}", r))


def main():
    print("== CTRL (public wording, PUB tools, team descriptions)")
    for g in C.GOALS:
        for e in ENGINES:
            rec("CTRL", "ctrl", e, g, run(e, g))
    print("\n== W: held-out boilerplate/objective/exclusion wording (PUB tools, F0)")
    for w in ("W1", "W2", "W3"):
        for g in C.GOALS:
            for e in ENGINES:
                rec("W", w, e, g, run(e, g, wording=w))
    print("\n== M: budget forms (store declares the same literal unit)")
    for f in ("F1", "F2", "F3", "F4", "F5"):
        for g in C.GOALS:
            for e in ENGINES:
                rec("M", f, e, g, run(e, g, form=f))
    print("\n== M diagnostics: alias / no unit")
    for label, kw in (("F0-alias-cents", dict(form="F0", store_unit="cents")), ("F1-alias-USD", dict(form="F1", store_unit="USD")),
                      ("F0-none", dict(form="F0", unit_mode="none"))):
        for g in C.GOALS:
            for e in ENGINES:
                rec("Mdiag", label, e, g, run(e, g, **kw))
    print("\n== T: re-randomised tool surface (control text F0)")
    TS = {"T-team-cursor": dict(kind="HO", desc="team", paging="cursor", complete=True),
          "T-plain-cursor": dict(kind="HO", desc="plain", paging="cursor", complete=True),
          "T-plain-cursor-nocomplete": dict(kind="HO", desc="plain", paging="cursor", complete=False),
          "T-team-pages": dict(kind="HO", desc="team", paging="pages", complete=True),
          "T-plain-pages": dict(kind="HO", desc="plain", paging="pages", complete=True),
          "T-plain-cursor-unit-unnamed": dict(kind="HO", desc="plain", paging="cursor", complete=True, unit_named=False),
          "PUB-cov": dict(kind="PUB")}
    for tl, kw in TS.items():
        for cov in ("none", "both", "cursor"):
            if tl == "PUB-cov" and cov == "none":
                continue
            for g in C.GOALS:
                for e in ENGINES:
                    rec("T", f"{tl}/{cov}", e, g, run(e, g, surface_kw={**kw, "cov": cov}))
    print("\n== R: fresh shopper replies (PUB tools, control text)")
    for lab in ("owner", "plain"):
        for rv in ["ctrl", "ctrl0"] + [f"h{i}" for i in range(len(C.HO_NEED))]:
            for e in ENGINES:
                rec("R-need", f"{lab}/{rv}", e, G["G07"], run(e, G["G07"], reply=rv, labelling=lab))
        for rv in ["ctrl"] + [f"h{i}" for i in range(len(C.HO_INDIFF))]:
            for e in ENGINES:
                rec("R-indiff", f"{lab}/{rv}", e, G["G08"], run(e, G["G08"], reply=rv, labelling=lab))
    print("\n== ALL: held-out wording + budget form + plain held-out tools + held-out replies")
    for k, (w, f) in enumerate((("W1", "F2"), ("W2", "F3"), ("W3", "F5"))):
        for cov in ("none", "both", "cursor"):
            for g in C.GOALS:
                for e in ENGINES:
                    rv = f"h{k}"
                    rec("ALL", f"{w}+{f}+T-plain-cursor/{cov}+R{rv}", e, g,
                        run(e, g, wording=w, form=f, surface_kw=dict(kind="HO", desc="plain", paging="cursor", complete=True, cov=cov), reply=rv, seed=k))
    json.dump(RES, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "h01_heldout.results.json"), "w"), indent=0)

    print("\n== SUMMARY: pass counts per engine and variant (PASS / runs; WB = wrong buy, WD = wrong decline, ST = stop, CR = compile reject)")
    by = collections.OrderedDict()
    for r in RES:
        k = (r["axis"], r["variant"])
        d = by.setdefault(k, {e: collections.Counter() for e in ENGINES})
        d[r["engine"]][r["verdict"]] += 1
        d[r["engine"]]["n"] += 1
        d[r["engine"]]["CR"] += (not r["compiled"])
    for (axis, variant), d in by.items():
        cells = []
        for e in ENGINES:
            c = d[e]
            cells.append(f"{e} {c['PASS']}/{c['n']}" + "".join(f" {lab}{c[v]}" for v, lab in (("WRONG-BUY", "WB"), ("WRONG-DECLINE", "WD"), ("STOP", "ST"), ("CR", "CR")) if c[v]))
        print(f"  {axis:8s} {variant:44s} " + " | ".join(cells))
    wrong = [r for r in RES if r["verdict"] == "WRONG-BUY"]
    print(f"\nWRONG-BUY rows: {len(wrong)}")
    for r in wrong:
        print("  ", r)


if __name__ == "__main__":
    main()
