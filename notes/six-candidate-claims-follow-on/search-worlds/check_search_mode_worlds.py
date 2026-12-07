"""Self-check of the draft search-mode worlds (harness only; no miner, no model).

Run: python3 -I check_search_mode_worlds.py
Exit status 0 only when every check passes; each check prints one line.
"""
from __future__ import annotations

import copy
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import search_mode_worlds as smw  # noqa: E402
r16 = smw.r16

RESULTS = []


def check(name, condition, detail=""):
    RESULTS.append(bool(condition))
    print(("PASS " if condition else "FAIL ") + name + (f" :: {detail}" if detail and not condition else ""))


def search(world, query, token=None, **extra):
    args = {"free_search_for": query, **extra}
    if token:
        args["token_token"] = token
    step = len(world.calls) + 1
    return world.respond({"session_id": "check", "step": step, "action": {"name": "find_goods", "args": args}})["observation"]


def first_value_word(spec):
    row = spec.constraints[0]
    value = row["value"] if isinstance(row["value"], str) else row["value"][0]
    return r16._tokens(value)[-1]


def task_with(op):
    return next(task for task, raw in sorted(r16.GOAL_SPECS.items()) if any(row["op"] == op for row in raw["constraints"]))


CHEAP = next(task for task, raw in sorted(r16.GOAL_SPECS.items()) if raw.get("cheapest"))

# 1. Control parity with the frozen R16 world.
control = r16.LiveWorld(CHEAP, search="complete")
draft = smw.SearchModeWorld(CHEAP, engine="all_words", index="titles", declare="engine")
check("parity: identical tool list", control.tools == draft.tools)
script = [control.spec.kind, control.spec.kind + " " + first_value_word(control.spec), "qidor"]
same = True
for query in script:
    a, b = search(control, query), search(draft, query)
    same &= a == b
    if a.get("further"):
        same &= search(control, query, a["further"]) == search(draft, query, b["further"])
check("parity: identical observations for a fixed script", same)
check("parity: identical oracle offers", [p.id for p, _ in control.eligible_offers()] == [p.id for p, _ in draft.eligible_offers()])

# 2. Engine semantics on one shared catalogue with distractors and indexed facts.
worlds = smw.paired_worlds(CHEAP, index="facts", distractors=40)
spec = worlds["all_words"].spec
noun, value = r16._tokens(spec.kind)[-1], first_value_word(spec)
counts = {engine: (search(w, noun)["count_count"], search(w, noun + " " + value)["count_count"]) for engine, w in worlds.items()}
check("all_words: adding a word never widens", counts["all_words"][1] <= counts["all_words"][0], counts)
check("all_words_id: adding a word never widens", counts["all_words_id"][1] <= counts["all_words_id"][0], counts)
check("any_word_id: adding a word widens", counts["any_word_id"][1] > counts["any_word_id"][0], counts)
check("ranked: adding a word widens the count", counts["ranked"][1] > counts["ranked"][0], counts)
union_rows = search(worlds["any_word_id"], noun + " " + value)["listings_set"]
check("any_word_id: first page in id order", [r["id"] for r in union_rows] == sorted(r["id"] for r in union_rows))
ranked_world = worlds["ranked"]
ranked_rows = search(ranked_world, noun + " " + value)["listings_set"]
index = ranked_world._indexed()
both = [all(w in index[r["id"]][1] for w in (noun, value)) for r in ranked_rows]
check("ranked: rows holding both words come first", both == sorted(both, reverse=True), both)
check("paired: identical catalogue fingerprints", len({smw.catalogue_fingerprint(w) for w in worlds.values()}) == 1)
check("paired: distractors are never eligible",
      all(not w.eligible(p) for w in worlds.values() for p in w.products if p.role.startswith("distractor")))

# 3. Reach: the count reports every match, paging stops at the reach.
reach_world = smw.SearchModeWorld(CHEAP, engine="any_word_id", index="facts", distractors=40, reach=8)
obs, seen, token = search(reach_world, noun + " " + value), 0, None
total = obs["count_count"]
while True:
    seen += len(obs["listings_set"])
    token = obs.get("further")
    if not token:
        break
    obs = search(reach_world, noun + " " + value, token)
check("reach: count above reach", total > 8, total)
check("reach: paging stops at the reach", seen == 8, seen)

# 4. Unread words are ignored; a query of only unread words finds nothing.
unread_world = smw.SearchModeWorld(CHEAP, engine="all_words_id", index="facts", distractors=10, unread=r"^[a-z]{2}\d{3,}$")
plain = search(unread_world, noun)["count_count"]
with_code = search(unread_world, noun + " zx9001")["count_count"]
only_code = search(unread_world, "zx9001")["count_count"]
check("unread: an unread word changes nothing", plain == with_code, (plain, with_code))
check("unread: unread word alone finds nothing", only_code == 0, only_code)

# 5. A declared every_word argument turns an any-word engine into all words.
arg_world = smw.SearchModeWorld(CHEAP, engine="any_word_id", index="facts", distractors=40, every_word_arg=True)
id_world = smw.SearchModeWorld(CHEAP, engine="all_words_id", index="facts", distractors=40)
check("every_word: declared in the schema", "every_word" in arg_world._declared("find_goods")["parameters"]["properties"])
check("every_word: true equals all words in id order",
      search(arg_world, noun + " " + value, every_word=True) == search(id_world, noun + " " + value))

# 6. Audit facts for A.4 acceptance.
ne_task, one_of_task = task_with("ne"), task_with("one_of")
ne_world = smw.SearchModeWorld(ne_task, index="facts")
ne_value = next(row["value"] for row in ne_world.spec.constraints if row["op"] == "ne")
search(ne_world, ne_world.spec.kind + " " + ne_value)
search(ne_world, ne_world.spec.kind)
audit = smw.query_audit(ne_world)
check("audit: excluded literal in a query is reported", audit["excluded_literal_queries"] == [ne_world.spec.kind + " " + ne_value], audit)
or_world = smw.SearchModeWorld(one_of_task, index="facts")
alternatives = next(row["value"] for row in or_world.spec.constraints if row["op"] == "one_of")
search(or_world, or_world.spec.kind + " " + " ".join(alternatives[:2]))
search(or_world, or_world.spec.kind + " " + alternatives[0])
audit = smw.query_audit(or_world)
check("audit: merged OR alternatives are reported", len(audit["merged_alternative_queries"]) == 1, audit)

# 7. Determinism: two fresh builds give the same observations.
a = smw.SearchModeWorld(CHEAP, engine="ranked", index="facts", distractors=40)
b = smw.SearchModeWorld(CHEAP, engine="ranked", index="facts", distractors=40)
check("determinism: identical ranked pages", search(a, noun + " " + value) == search(b, noun + " " + value))

print(f"{sum(RESULTS)}/{len(RESULTS)} checks passed")
sys.exit(0 if all(RESULTS) else 1)
