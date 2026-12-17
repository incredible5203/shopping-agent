"""Offline case-by-case comparison of optional, revised and overlapping requests.
From private/oro, run beside scope_independent.py with candidate --control control.
No simulated language model or modification to the agent.
"""
from pathlib import Path
import runpy

suite = runpy.run_path(str(Path(__file__).with_name("scope_independent.py")))
cases = suite["cases"]
cases.clear()
add = suite["add"]

for name, text in [
    ("optional", "Order two green towels from different listings if you want. Buying both from one listing is fine."),
    ("preference", "I prefer two green towels from different listings, but I also accept one listing."),
    ("condition", "Order two green towels from different listings only if a single listing cannot supply both. Otherwise use one listing."),
    ("retracted", "Buy two green towels from different listings. Actually, please buy both from one listing instead."),
    ("negated", "Do not split this order. I was going to buy two green towels from different listings, but now I want two from one listing."),
    ("quoted", "I changed my mind about buying two green towels from separate listings. Buy both from a single listing."),
    ("single active", "Instead of ordering two green towels from separate listings, buy both from one listing."),
    ("explicit negation", "Get two green towels from one listing, not from different listings."),
    ("negated right", "Buy two green towels from a single listing. Do not mix listings."),
]:
    add("keep", name, text, (2,), (2,), True)
    if name not in ("optional", "preference"):
        add("veto", name, text, (2,), (1, 1), False)

for name, text in [
    ("corrected mix", "Buy two green towels. A mix of listings is fine. Correction, both must come from the same listing."),
    ("withdrawn option", "Buy two green towels, with a mix allowed only if both are unavailable from one listing. They must come from one listing if possible."),
    ("attributed requirement", "My sister wants two green towels from different listings. For me, buy two green towels from one listing only."),
    ("conditional distinct", "Buy two green towels from different listings only if I approve a split. I have not approved a split. Use one listing."),
    ("loaned scope", "Buy two green towels. A mix of listings is fine for the rugs only. Both towels must come from a single listing."),
]:
    add("veto", name, text, (2,), (1, 1), False)
    add("keep", name, text, (2,), (2,), True)

for name, qty, request, units, valid in [
    ("exact two", (3,), "Buy three green towels from two distinct listings. Get two from one listing and one from the other.", (1, 1, 1), False),
    ("exact two valid", (3,), "Buy three green towels from two distinct listings. Get two from one listing and one from the other.", (2, 1), True),
    ("two split", (1, 1, 1), "Buy three green towels from two different listings. Get two from one listing and one from the other.", (2, 1), True),
    ("all colors distinct", (1, -1), "Buy two different towels, one green and one white.", (1, -1), True),
    ("two from one twice", (2, 2), "Buy two green towels from the same listing and two more green towels from another listing.", (2, 2), True),
    ("same plus one", (2, 1), "Buy two green towels from the same listing and one more green towel from another listing.", (2, 1), True),
    ("neighbor", (2, "R"), "Buy two green towels from one listing plus one green rug from a different listing.", (2, "R"), True),
    ("same and another", (1, 1), "Buy two green towels from the same listing or different listings. I am fine with either.", (1, 1), True),
]:
    add("count", name, request, qty, units, valid)

if __name__ == "__main__":
    import argparse
    import json
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--control", type=Path, required=True)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    base, ref = suite["run"](args.control)
    result, current = suite["run"](args.source)
    result["control"] = base["sha256"]
    result["reference_totals"] = base["totals"]
    result["lost"] = [k for k in current if ref[k]["correct"] and not current[k]["correct"]]
    result["new_wrong"] = [k for k in current if current[k]["outcome"]=="wrong" and ref[k]["outcome"]!="wrong"]
    result["gained"] = [k for k in current if current[k]["correct"] and not ref[k]["correct"]]
    result["changes"] = {k: [ref[k], current[k]] for k in current if current[k] != ref[k]}
    print(json.dumps(result, indent=2))
    if args.check:
        assert not result["lost"] and not result["new_wrong"]
