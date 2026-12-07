"""H02: one-change attribution for every held-out failure class in H01, plus the S0-L8 removal-schema check.

Each pair changes ONE description sentence (or one reply/labelling field) relative to a passing control, on a
plain (G01), a cheapest (G02) and a no-fit (G05) goal, both engines. Also prints sample W1-W3 goal texts.
"""
import sys, os, copy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hlib
from hlib import *

G = {g["gid"]: g for g in C.GOALS}
GOALSET = ("G01", "G02", "G05")


class S(Surface):
    """Held-out (or PUB) surface with explicit description overrides."""
    def __init__(self, *a, search=None, unit_search=None, unit_detail=None, unit_cart=None, rem_qty=False, **k):
        super().__init__(*a, **k)
        self.o_search, self.o_us, self.o_ud, self.o_uc, self.rem_qty = search, unit_search, unit_detail, unit_cart, rem_qty

    def search_desc(self):
        return self.o_search if self.o_search is not None else super().search_desc()

    def unit_texts(self):
        us, ud, uc = super().unit_texts()
        return (self.o_us if self.o_us is not None else us, self.o_ud if self.o_ud is not None else ud, self.o_uc if self.o_uc is not None else uc)

    def tools(self):
        t = super().tools()
        if self.rem_qty:
            for row in t:
                f = row["function"]
                if f["name"] == self.n["rem"]:
                    f["parameters"]["properties"][self.n["qty"]] = {"type": "integer", "minimum": 1}
                    f["parameters"]["required"].append(self.n["qty"])
        return t


def run_s(e, g, skw, **kw):
    orig = hlib.Surface
    hlib.Surface = lambda **k: S(**{**k, **skw})
    try:
        return run(e, g, **kw)
    finally:
        hlib.Surface = orig


TEAM_HO = ("Keyword search over the whole store. Every item whose title or section contains all the words of text is returned, "
           "four per page in relevance order. total_hits is the total number of matching items. To read the next page, call again "
           "with the same text and pass next_key as page_key; next_key is null on the last page.")
PAIRS = [
    # (label, surface kwargs)
    ("U0 control HO team grammar, unit 'Every price and sum is an integer number of US cents.'",
     dict(kind="HO", desc="team", unit_search=" Every price and sum is an integer number of US cents.", unit_detail=" Every price and sum is an integer number of US cents.", unit_cart=" Every price and sum is an integer number of US cents.")),
    ("U1 same, 'price' -> 'cost' ('Every cost and sum is ...')", dict(kind="HO", desc="team")),
    ("U2 same as U0 but detail says 'Costs are in US cents.'", dict(kind="HO", desc="team", unit_detail=" Costs are in US cents.")),
    ("U3 cart: 'All prices are in US cents.' (sum not named)", dict(kind="HO", desc="plain", unit_cart=" All prices are in US cents.")),
    ("U4 cart: 'The sum is in US cents.' (control)", dict(kind="HO", desc="plain", unit_cart=" The sum is in US cents.")),
    ("U5 cart: 'Prices and the sum are given in US cents.'", dict(kind="HO", desc="plain", unit_cart=" Prices and the sum are given in US cents.")),
    ("U6 cart: 'The sum is shown in US cents.'", dict(kind="HO", desc="plain", unit_cart=" The sum is shown in US cents.")),
    ("U7 cart: 'sum: total in US cents.'", dict(kind="HO", desc="plain", unit_cart=" sum: total in US cents.")),
    ("C0 control: HO team grammar search sentence (TEAM_HO)", dict(kind="HO", desc="plain", search=TEAM_HO)),
    ("C1 plain: 'a few at a time; use next_key ...' + 'Every matching item is returned across the batches; next_key is empty after the last batch.'", dict(kind="HO", desc="plain")),
    ("C2 C1 without 'a few' ('Results come in batches of four')",
     dict(kind="HO", desc="plain", search="Look up items in the store by text. Results come in batches of four; use next_key to get the next batch. Every matching item is returned across the batches; next_key is empty after the last batch.")),
    ("C3 C2 + cursor grammar 'pass next_key as page_key; next_key is null on the last page'",
     dict(kind="HO", desc="plain", search="Look up items in the store by text. Results come in batches of four; pass next_key as page_key; next_key is null on the last page. Every matching item is returned across the batches.")),
    ("C4 C3 + enumeration grammar 'Every item that matches the text is returned'",
     dict(kind="HO", desc="plain", search="Look up items in the store by text. Every item that matches the text is returned, in batches of four; pass next_key as page_key; next_key is null on the last page.")),
    ("C5 C4 with 'empty' for 'null' ('next_key is empty on the last page')",
     dict(kind="HO", desc="plain", search="Look up items in the store by text. Every item that matches the text is returned, in batches of four; pass next_key as page_key; next_key is empty on the last page.")),
    ("C6 C4 with 'after the last batch' ('next_key is null after the last batch')",
     dict(kind="HO", desc="plain", search="Look up items in the store by text. Every item that matches the text is returned, in batches of four; pass next_key as page_key; next_key is null after the last batch.")),
    ("C7 C4 with 'give next_key back as page_key'",
     dict(kind="HO", desc="plain", search="Look up items in the store by text. Every item that matches the text is returned, in batches of four; give next_key back as page_key; next_key is null on the last page.")),
    ("P1 pages, team grammar ('page starts at 1; page_count is the number of pages')", dict(kind="HO", desc="team", paging="pages",
     unit_search=" Every price and sum is an integer number of US cents.", unit_detail=" Every price and sum is an integer number of US cents.", unit_cart=" Every price and sum is an integer number of US cents.")),
]


def main():
    print("== sample held-out goal texts (G02, G05)")
    for w in ("W1", "W2", "W3"):
        for gid in ("G02", "G05"):
            text, parts, meta = goal_variant(G[gid], wording=w)
            print(f"  {gid} {w} (max_steps={meta['max_steps']}, questions_limit={meta['questions']}): {text}")
    for label, skw in PAIRS:
        print(f"\n== {label}")
        for gid in GOALSET:
            for e in ENGINES:
                print(line(f"{gid} {e}", run_s(e, G[gid], skw)))
    print("\n== M attribution: F1 ('Cap the spend at $X, full stop.', decimal prices) with the PUB unit sentence 'is an amount in $' vs 'is in $'")
    for label, sent in (("an amount in $", " Every price and grand_total_cost is an amount in $."), ("in $", " Every price and grand_total_cost is in $.")):
        for gid in GOALSET:
            for e in ENGINES:
                print(line(f"{gid} {e} F1 '{label}'", run_s(e, G[gid], dict(kind="PUB", unit_search=sent, unit_detail=sent, unit_cart=sent), form="F1")))
    print("\n== coverage-binding convention on the team PUB surface (cheapest G02, no-fit G05): none / both / cursor-only / next-only")
    for cov in ("none", "both", "cursor"):
        for gid in ("G02", "G05"):
            for e in ENGINES:
                print(line(f"{gid} {e} cov={cov}", run_s(e, G[gid], dict(kind="PUB", cov=cov))))

    print("\n== S0-L8: removal tool that requires a quantity (PUB names; take_from_trolley(chosen_item_id, how_many))")
    for gid in ("G02", "G04", "G09"):
        for e in ENGINES:
            def bind_qty(c):
                for t in c["tools"]:
                    if t["role"] == "cart_remove":
                        t["paths"]["quantity"] = ["how_many"]   # honest: the removal schema requires a count
                return c
            r = run_s(e, G[gid], dict(kind="PUB", rem_qty=True), contract_hook=bind_qty)
            print(line(f"{gid} {e} rem_qty", r) + f" end={r.end}")
    print("\n== filler sentences labelled context (written AFTER reading S0 directive_clause; not part of the held-out pass rate)")
    for filler in ("Please be quick, I'm in a hurry.", "I'm in a hurry.", "You should know my desk is tiny.", "My desk is tiny.",
                   "Please excuse the rambling message.", "Sorry for the rambling message."):
        g2 = dict(G["G01"], filler=filler)
        for e in ENGINES:
            print(line(f"G01 {e} filler={filler!r}", run(e, g2)))
    print("\n== R: indifference labelling (released wording, G08): owner+speech vs kind-only vs speech-only vs owner-only")
    for lab in ("owner", "plain"):
        for e in ENGINES:
            print(line(f"G08 {e} {lab}", run(e, G["G08"], labelling=lab)))
    for drop in ("speech", "owner"):
        class M2(hlib.Model):
            def reply(self, ctx, _drop=drop):
                out = super().reply(ctx)
                for row in out.get("source_clauses", []):
                    row.pop(_drop, None)
                return out
        orig = hlib.Model
        hlib.Model = M2
        for e in ENGINES:
            print(line(f"G08 {e} owner-minus-{drop}", run(e, G["G08"])))
        hlib.Model = orig


if __name__ == "__main__":
    main()
