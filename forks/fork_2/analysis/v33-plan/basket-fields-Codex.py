"""Vary only field names and values at the strict proof boundary."""
from hashlib import sha256
from pathlib import Path
import json
import runpy

HERE = Path(__file__).resolve().parent
SRC = HERE.parents[1] / "agent_v32.py"
C = runpy.run_path(str(HERE / "basket-Codex.py"))
F = runpy.run_path(str(HERE.parent / "v21-instruments/fixture_store.py"), run_name="lib")
CASES = {
    "shoe": ("shoe", "Shoes", "fastening: slip-on", {
        "same": (True, {"fastening": "slip-on"}),
        "alternate key": (True, {"closure": "slip-on"}),
        "unrelated": (False, {"carrying case closure": "slip-on"}),
        "conflict": (False, {"fastening": "laces", "case closure": "slip-on"}),
    }),
    "spread": ("jam", "Jams", "type: large serve pack", {
        "same": (True, {"type": "large serve pack"}),
        "alternate key": (True, {"pack_type": "large serve pack"}),
        "alternate value": (True, {"type": "large serve"}),
        "both": (True, {"pack_type": "large serve"}),
        "unrelated": (False, {"suggested accompaniment": "large serve pack"}),
        "conflict": (False, {"type": "single portion", "suggested accompaniment": "large serve pack"}),
    }),
    "shirt": ("shirt", "Shirts", "fabric: polyester", {
        "same": (True, {"fabric": "polyester"}),
        "alternate key": (True, {"main material": "polyester"}),
        "unrelated": (False, {"lining": "polyester"}),
        "conflict": (False, {"fabric": "cotton", "lining": "polyester"}),
        "absent": (False, {"color": "white"}),
    }),
}


def main():
    assert SRC.read_bytes() == C["source"]().encode()
    agent = F["load"](str(SRC))
    groups = {}
    for family, (item, shelf, need, variants) in CASES.items():
        prop, value = need.split(": ")
        results = {}
        for label, (expected, attrs) in {**variants, "sparse same": variants["same"]}.items():
            ident = "p-h74503"
            if label != "sparse same":
                attrs = dict(attrs, origin="local")
            card = F["LIB"]["listing"](ident, shelf, 315, dict(attrs))
            store = F["Store"]([card])
            ep = F["episode"](*agent, store, [(item, shelf, 1, [need])], budget=650)
            strict = ep.need_holds(ident, need, True)
            assert strict == ep.line_proven(ident, 1) == (ident in ep.proven_candidates(1))
            assert not store.calls and not ep.cost and not ep.model_rows
            results[label] = dict(facts=attrs, expected=expected, strict=strict, opened=ident in ep.full,
                                  exact=ep.prop_pairs(ident, prop, True), bound=ep.bound_pairs(ident, prop, value),
                                  same_value_anywhere=(value in attrs.values()))
        assert results["same"]["strict"] and not results["conflict"]["strict"], (family, results)
        assert not results["sparse same"]["strict"] and not results["sparse same"]["exact"]
        assert results["unrelated"]["same_value_anywhere"] and not results["unrelated"]["strict"]
        groups[family] = dict(need=need, results=results)
    return dict(sha256=sha256(SRC.read_bytes()).hexdigest(), groups=groups)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Require assertions")
    print(json.dumps(main(), indent=1))
