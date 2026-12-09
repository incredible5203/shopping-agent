"""Tests for the R20 qualifying-world replica (tests/r20_replica_world.py, notes/qualifying-replica/).

Checks data integrity (provenance, sizes, no key material), exact replay of recorded observations, judge agreement
on the labelled real episodes, and that an order no evidence judges is never counted as correct.
"""
from __future__ import annotations

import collections
import gzip
import hashlib
import json
import re
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "notes/qualifying-replica"))

import r16_live_worlds as L  # noqa: E402
import r20_replica_world as R  # noqa: E402

DATA = R.DATA_DIR
MAX_BYTES = 40 * 1024 * 1024
KEY_PATTERNS = [re.compile(p) for p in (r"sk-or-[A-Za-z0-9_-]{8,}", r"sk-ant-[A-Za-z0-9_-]{8,}", r"-----BEGIN [A-Z ]*PRIVATE KEY",
                                        r"\"(?:secret|mnemonic|seed_phrase|private_key|api_key)\"\s*:", r"Bearer [A-Za-z0-9._-]{20,}")]
PROVENANCE = ("episode_result_id", "agent_version_id", "eval_run_id", "validator_hotkey", "run_completed_at",
              "feedback_observed_at")


@pytest.fixture(scope="module")
def store():
    return R.Store.get()


# ---------------------------------------------------------------------------- data integrity

def test_manifest_files_hashes_and_sizes(store):
    manifest = store.manifest
    assert manifest["catalog_epoch"] == "w-2385fe7c5e6d"
    for name, meta in manifest["files"].items():
        path = DATA / name
        assert path.exists(), name
        size = path.stat().st_size
        assert size == meta["bytes"] and size < MAX_BYTES, (name, size)
        assert hashlib.sha256(path.read_bytes()).hexdigest() == meta["sha256"], name
    for path in DATA.iterdir():
        assert path.stat().st_size < MAX_BYTES, path.name
    for path in DATA.parent.rglob("*"):
        if path.is_file():
            assert path.stat().st_size < MAX_BYTES, path


def test_no_key_material_in_replica_files():
    roots = [DATA.parent, HERE]
    for root in roots:
        for path in root.rglob("*"):
            if not path.is_file() or (root == HERE and "r20" not in path.name):
                continue
            raw = path.read_bytes()
            text = gzip.decompress(raw).decode("utf-8", "ignore") if path.suffix == ".gz" else raw.decode("utf-8", "ignore")
            for pattern in KEY_PATTERNS:
                assert not pattern.search(text), (path, pattern.pattern)


def test_every_episode_keeps_provenance(store):
    assert store.episodes, "no harvested episodes"
    counts = store.manifest["counts"]
    assert counts["qualifying_episodes"] == len(store.episodes)
    seen = set()
    for row in store.episodes:
        for key in PROVENANCE:
            assert row.get(key), (row.get("episode_result_id"), key)
        assert row["catalog_epoch"] == "w-2385fe7c5e6d"
        assert row["phase"] == "QUALIFYING"
        assert row["task_id"] in store.tasks
        assert row["episode_result_id"] not in seen
        seen.add(row["episode_result_id"])
        for step in row["steps"]:
            assert re.fullmatch(r"[0-9a-f]{16}", step["h"])
            assert ("ref" in step) != ("obs" in step)
    versions = R._read("versions.json.gz")
    for row in store.episodes:
        assert row["agent_version_id"] in versions


def test_every_page_and_product_traces_to_an_episode(store):
    episodes = {row["episode_result_id"] for row in store.episodes}
    for page in store.pages.values():
        assert page["first_episode"] in episodes
        assert page["variants"] == 1, "a recorded query and token returned two different pages"
        for pid in page["ids"]:
            assert pid in store.catalogue
    assert store.manifest["report"]["catalogue"]["row_conflicts"] == 0
    assert store.manifest["report"]["catalogue"]["detail_conflicts"] == 0


def test_goal_texts_and_limits(store):
    assert len(store.tasks) == 30
    for task_id, task in store.tasks.items():
        assert task["goal_text"] == L.GOALS[task_id]
        assert "Total of 3 messages from your side, no more" in task["goal_text"]
        assert "Wrap up inside 38 steps" in task["goal_text"]
        assert task["message_limit"] == 3 and task["step_limit"] == 38


# ---------------------------------------------------------------------------- exact replay

def replay(row, store):
    world = R.ReplicaWorld(row["task_id"], store=store)
    results = []
    for index, step in enumerate(row["steps"], 1):
        if world.finished:
            results.append((step, None))
            continue
        obs = world.respond({"step": index, "action": {"name": step["tool"], "args": step["args"]}})["observation"]
        results.append((step, obs))
    return world, results


def test_recorded_observations_replay_exactly(store):
    """Search pages, details, comparisons and trolley/cart/finish observations replay byte-exactly."""
    counts = collections.Counter()
    for row in store.episodes:
        world, results = replay(row, store)
        for step, obs in results:
            if step["tool"] == "contact_customer":
                continue
            counts[step["tool"]] += 1
            assert obs is not None and R.ohash(obs) == step["h"], (row["episode_result_id"], step["i"], step["tool"])
        assert world.final_termination() == row["termination_code"], row["episode_result_id"]
    assert counts["find_goods"] and counts["detail_product"] and counts["put_quantity"] and counts["submit_purchase"]


def test_recorded_question_gets_a_recorded_reply(store):
    """A recorded question for the task is answered with a reply real shoppers gave on that task."""
    for task_id, task in store.tasks.items():
        shopper = R.Shopper(task)
        replies = {row["a"] for row in task["shopper"]["qa"]} | {n["reveal"] for n in task["hidden_needs"]}
        for row in task["shopper"]["qa"][:20]:
            got, _ = shopper.reply(row["q"], 0)
            assert got in replies, (task_id, row["q"])


def test_unrecorded_query_uses_marked_fallback(store):
    world = R.ReplicaWorld("t-0040fbe66b", store=store)
    query = "router zzqx unrecorded probe"
    assert (query, None) not in store.pages
    obs = world.respond({"step": 1, "action": {"name": "find_goods", "args": {"free_search_for": query}}})["observation"]
    assert set(obs) == {"count_count", "further", "listings_set"}
    assert world.fallbacks and world.used_fallback()
    world.respond({"step": 2, "action": {"name": "decline", "args": {"explanation_note": "none"}}})
    assert R.judge(world).fallback


# ---------------------------------------------------------------------------- judge

def finished_episodes(store):
    return [row for row in store.episodes if row["termination_code"] in ("placed_order", "declined")]


def test_judge_agrees_with_every_labelled_episode(store):
    """With the full labels, every judged real final order or decline gets the real verdict."""
    rows = finished_episodes(store)
    assert rows
    judged = agree = 0
    for row in rows:
        world, _ = replay(row, store)
        verdict = R.judge(world)
        if not verdict.judged:
            continue
        judged += 1
        real = "correct" if row["passed"] else row["failure_category"]
        agree += verdict.category == real
        assert verdict.correct == bool(row["passed"]), (row["episode_result_id"], verdict.category, real)
    assert judged / len(rows) >= 0.97
    assert agree == judged


def test_judge_held_out_by_version(store):
    """Labels and rules rebuilt without the episode's own agent version still agree on what they judge."""
    import validate as V
    folds = V.Folds(store)
    rows = finished_episodes(store)
    judged = agree = 0
    for row in rows:
        task = folds.task(row["task_id"], row["agent_version_id"])
        world, _ = V.replay(row, store, task)
        verdict = R.judge(world)
        if verdict.judged:
            judged += 1
            agree += verdict.correct == bool(row["passed"])
    assert judged / len(rows) >= 0.8
    assert agree / judged >= 0.97


def unlabelled_listing(store, task_id):
    labels = store.tasks[task_id]["labels"]
    labelled = {json.loads(k)[0][0] for k in labels["orders"]}
    twins = store.twins
    for pid, record in sorted(store.catalogue.items()):
        row = record["row"]
        if pid in labelled or any(t in labelled for t in twins.get(pid, ())):
            continue
        if record.get("detail") is None and row.get("price", 0) <= labels.get("rules", {}).get("budget", 0) and row.get("stock_ok"):
            return pid
    return None


def test_unjudged_order_is_never_correct(store):
    for task_id in R.tasks():
        if store.tasks[task_id]["labels"].get("rules", {}).get("cheapest"):
            continue   # the validated cheapest-price rule may judge any differently priced listing
        pid = unlabelled_listing(store, task_id)
        if pid is None:
            continue
        world = R.ReplicaWorld(task_id, store=store)
        world.respond({"step": 1, "action": {"name": "put_quantity",
                                             "args": {"article": pid, "count_needed": 1, "verb_type": "plus"}}})
        world.respond({"step": 2, "action": {"name": "submit_purchase", "args": {}}})
        verdict = R.judge(world)
        assert verdict.category == "unjudged" and not verdict.correct and not verdict.judged, (task_id, pid, verdict)
        return
    pytest.fail("no unlabelled in-budget listing without facts was found")


def test_decline_without_evidence_is_unjudged(store):
    task = json.loads(json.dumps(store.tasks["t-0040fbe66b"]))
    task["labels"] = {"orders": {}, "decline": None}
    world = R.ReplicaWorld("t-0040fbe66b", store=store, task=task)
    world.respond({"step": 1, "action": {"name": "decline", "args": {"explanation_note": "Nothing fits."}}})
    verdict = R.judge(world)
    assert verdict.category == "unjudged" and not verdict.correct


def correct_order(store):
    for task_id, task in sorted(store.tasks.items()):
        for key, entry in task["labels"]["orders"].items():
            lines = json.loads(key)
            if entry["category"] == "correct" and len(lines) == 1 and lines[0][1] == 1:
                return task_id, lines[0][0]
    return None


def test_correct_order_and_message_limit(store):
    found = correct_order(store)
    assert found, "no single-unit passed order in the data"
    task_id, pid = found
    world = R.ReplicaWorld(task_id, store=store)
    step = 0
    for _ in range(4):
        step += 1
        obs = world.respond({"step": step, "action": {"name": "contact_customer", "args": {"note_text": "Any preference?"}}})
    assert obs["observation"] == {"error": "budget_exceeded"}   # the observed refusal of a fourth message
    assert len(world.messages) == 3 and len(world.refused_messages) == 1
    world.respond({"step": step + 1, "action": {"name": "put_quantity",
                                                "args": {"article": pid, "count_needed": 1, "verb_type": "plus"}}})
    world.respond({"step": step + 2, "action": {"name": "submit_purchase", "args": {}}})
    verdict = R.judge(world)
    assert verdict.correct   # a real episode with a refused fourth message passed

    clean = R.ReplicaWorld(task_id, store=store)
    clean.respond({"step": 1, "action": {"name": "put_quantity",
                                         "args": {"article": pid, "count_needed": 1, "verb_type": "plus"}}})
    trolley = clean.respond({"step": 2, "action": {"name": "trolley_contents", "args": {}}})["observation"]
    assert trolley["lines_lines"][0]["id"] == pid and trolley["grand_total_cost"] == trolley["lines_lines"][0]["price"]
    clean.respond({"step": 3, "action": {"name": "submit_purchase", "args": {}}})
    verdict = R.judge(clean)
    assert verdict.correct and verdict.category == "correct" and clean.final_termination() == "placed_order"


def test_step_limit_ends_the_episode(store):
    world = R.ReplicaWorld("t-0040fbe66b", store=store)
    for step in range(1, 39):
        world.respond({"step": step, "action": {"name": "trolley_contents", "args": {}}})
    assert world.finished and world.end_reason == "step_limit"
    assert R.judge(world).category == "did_not_finish"
    assert world.final_termination() == "step_limit"   # as the five harvested 38-call episodes ended


# ---------------------------------------------------------------------------- harness interface

def test_liveworld_interface_and_patch(store):
    world = R.ReplicaWorld("t-38edeb49f9", store=store)
    episode = world.episode()
    assert episode["environment"]["binding"]["session_id"].startswith("r20-replica-")
    view = episode["environment"]["policy_view"]
    assert view["query"] == L.GOALS["t-38edeb49f9"] and view["max_steps"] == 38
    names = [tool["function"]["name"] for tool in view["tools"]]
    assert names == ["contrast_products", "submit_purchase", "trolley_contents", "decline", "contact_customer",
                     "detail_product", "find_goods", "put_quantity"]   # the observed (echoed) order
    described = {tool["function"]["name"]: tool["function"]["description"] for tool in view["tools"]}
    assert described["find_goods"] == "look up matching articles; 4 results per call, cheapest first; pass returned cursor for more."
    assert described["put_quantity"] == "adjust bag: add or remove units on line; replies with changed line."
    bad = world.respond({"step": 1, "action": {"name": "contact_customer", "args": {"note_text": ["a", "b"]}}})
    assert bad["observation"] == {"detail": "$.note_text: expected string", "error": "invalid_arguments"}
    extra = world.respond({"step": 2, "action": {"name": "find_goods", "args": {"free_search_for": "x", "first": ""}}})
    assert extra["observation"] == {"detail": "$: unknown property 'first'", "error": "invalid_arguments"}
    empty = world.respond({"step": 3, "action": {"name": "submit_purchase", "args": {}}})
    assert empty["observation"] == {"issue": "nothing selected"} and not world.finished
    assert world.messages == []
    with R.patched_r16():
        patched = L.LiveWorld("t-38edeb49f9")
        assert isinstance(patched, R.ReplicaWorld)
        assert L.judge(patched).category == "did_not_finish"
        assert patched.tools[0]["function"]["name"] == "contrast_products"
    assert L.LiveWorld is R._R16_LIVEWORLD and L.judge is R._R16_JUDGE
    assert isinstance(L.judge(L.LiveWorld("t-38edeb49f9")), L.Verdict)


def test_contrast_products_limit(store):
    world = R.ReplicaWorld("t-0040fbe66b", store=store)
    ids = [pid for pid, rec in store.catalogue.items() if rec.get("detail")][:5]
    obs = world.respond({"step": 1, "action": {"name": "contrast_products", "args": {"chosen_listings": ids}}})["observation"]
    assert obs == {"issue": "too many items, remove some"}
    obs = world.respond({"step": 2, "action": {"name": "contrast_products", "args": {"chosen_listings": ids[:2]}}})["observation"]
    assert [row["id"] for row in obs["listings_set"]] == ids[:2]


def test_no_evidence_means_unjudged_for_any_listing(store):
    """With no labels and no validated rules, no order is ever counted as correct."""
    for task_id in ("t-0040fbe66b", "t-a38af7fbd2"):
        task = json.loads(json.dumps(store.tasks[task_id]))
        task["labels"] = {"orders": {}, "decline": None}
        for pid in sorted(store.catalogue)[:25]:
            world = R.ReplicaWorld(task_id, store=store, task=task)
            world.respond({"step": 1, "action": {"name": "put_quantity",
                                                 "args": {"article": pid, "count_needed": 1, "verb_type": "plus"}}})
            world.respond({"step": 2, "action": {"name": "submit_purchase", "args": {}}})
            verdict = R.judge(world)
            assert verdict.category == "unjudged" and not verdict.correct and not verdict.judged


def test_correct_implies_judged_on_every_labelled_replay(store):
    for row in finished_episodes(store)[:400]:
        world, _ = replay(row, store)
        verdict = R.judge(world)
        assert not verdict.correct or (verdict.judged and verdict.basis in ("empirical", "rule"))


# ---------------------------------------------------------------------------- store variants

def first_page(world, query, token=None, step=1):
    args = {"free_search_for": query} if token is None else {"free_search_for": query, "token_token": token}
    return world.respond({"step": step, "action": {"name": "find_goods", "args": args}})["observation"]


def long_recorded_query(store):
    best = max(((page["count_count"], q) for (q, t), page in store.pages.items() if t is None and page["count_count"] < 751),
               default=(0, None))
    return best[1]


def test_every_variant_is_registered_and_presets_expand():
    assert R.expand_variants(["race_like"]) == R.VARIANT_PRESETS["race_like"]
    for name in R.STORE_VARIANTS:
        assert R.expand_variants([name]) == (name,)
    with pytest.raises(ValueError):
        R.expand_variants(["no_such_variant"])


def test_search_order_variants_break_price_order(store):
    query = long_recorded_query(store)
    for name in ("shuffled_order", "relevance_order", "accessories_first"):
        world = R.ReplicaWorld("t-38edeb49f9", store=store, variants=[name])
        described = next(t["function"]["description"] for t in world.tools if t["function"]["name"] == "find_goods")
        assert "cheapest first" not in described
    world = R.ReplicaWorld("t-38edeb49f9", store=store, variants=["shuffled_order"])
    prices, token, step = [], None, 0
    while len(prices) < 16:
        step += 1
        obs = first_page(world, query, token, step)
        prices += [row["price"] for row in obs["listings_set"]]
        token = obs["further"]
        if not token:
            break
    assert prices != sorted(prices)


def test_page_size_and_token_variants(store):
    query = long_recorded_query(store)
    for name, size in (("page_size_3", 3), ("page_size_8", 8)):
        world = R.ReplicaWorld("t-38edeb49f9", store=store, variants=[name])
        obs = first_page(world, query)
        assert len(obs["listings_set"]) == size
        described = next(t["function"]["description"] for t in world.tools if t["function"]["name"] == "find_goods")
        assert f"{size} results per call" in described
    world = R.ReplicaWorld("t-38edeb49f9", store=store, variants=["opaque_tokens"])
    obs = first_page(world, query)
    assert obs["further"] and not obs["further"].startswith(R.TOKEN_PREFIX)
    assert first_page(world, query, R.TOKEN_PREFIX + "4", 2) == {"issue": "no article has that id"}
    assert first_page(world, query, obs["further"], 3)["listings_set"]


def test_repeated_query_drifts(store):
    query = long_recorded_query(store)
    world = R.ReplicaWorld("t-38edeb49f9", store=store, variants=["drifting_repeats"])
    one, two = first_page(world, query, step=1), first_page(world, query, step=2)
    assert [r["id"] for r in one["listings_set"]] != [r["id"] for r in two["listings_set"]]
    snapshot = R.ReplicaWorld("t-38edeb49f9", store=store)
    assert first_page(snapshot, query, step=1) == first_page(snapshot, query, step=2)


def test_accessories_first_spreads_identical_names(store):
    query = long_recorded_query(store)
    world = R.ReplicaWorld("t-38edeb49f9", store=store, variants=["accessories_first"])
    names = [world.product(pid).name for pid in world.variant_list(query)]
    kind = R.query_terms(world.spec.kind)
    flags = [bool(kind & R.query_terms(n)) for n in names]
    assert flags == sorted(flags)   # every listing lacking the kind's words comes first


def test_fact_spellings_variant(store):
    pid = next(pid for pid, rec in sorted(store.catalogue.items()) if rec.get("detail")
               and any(", " in str(v) for v in rec["detail"]["facts"].values())
               and {"input voltage", "input_voltage"} <= set(rec["detail"]["facts"]))
    world = R.ReplicaWorld("t-0040fbe66b", store=store, variants=["fact_spellings"])
    obs = world.respond({"step": 1, "action": {"name": "detail_product", "args": {"chosen_item_id": pid}}})["observation"]
    original = store.catalogue[pid]["detail"]["facts"]
    assert len(obs["facts"]) < len(original)
    assert any(isinstance(v, list) for v in obs["facts"].values())
    assert obs["id"] == pid and obs["price"] == store.catalogue[pid]["row"]["price"]


def test_shopper_variants(store):
    world = R.ReplicaWorld("t-108fbf1075", store=store, variants=["confused_shopper"])
    replies = []
    for step in range(1, 4):
        replies.append(world.respond({"step": step, "action": {"name": "contact_customer",
                                                               "args": {"note_text": f"Question {step}: which colour?"}}})["observation"]["value"])
    many = R.ReplicaWorld("t-108fbf1075", store=store, variants=["confused_shopper"])
    confused = sum(R._unit_draw("confused", "t-108fbf1075", f"q{i}", 0) < R.CONFUSED_RATE for i in range(200))
    assert 40 <= confused <= 100
    assert all(r in R.CONFUSED_REPLIES or isinstance(r, str) for r in replies)
    assert len(world.messages) == 3 and many.messages == []
    assert R.first_property_only("For the cola, do you need a particular pack size, pack type or color?") == \
        "For the cola, do you need a particular pack size"


def test_variants_keep_the_verdicts(store):
    found = correct_order(store)
    task_id, pid = found
    for name in list(R.STORE_VARIANTS) + ["race_like"]:
        if name == "renamed_contract":
            continue   # speaks other tool names: test_renamed_contract_round_trip_keeps_the_verdict
        world = R.ReplicaWorld(task_id, store=store, variants=[name])
        world.respond({"step": 1, "action": {"name": "put_quantity", "args": {"article": pid, "verb_type": "plus"}}})
        world.respond({"step": 2, "action": {"name": "submit_purchase", "args": {}}})
        assert R.judge(world).correct, name


# ---------------------------------------------------------------------------- race-48 contract variants

def contract_world(store, variants, style=None, task="t-38edeb49f9"):
    return R.ReplicaWorld(task, store=store, variants=variants, contract_style=style)


def unwrap(obs):
    while isinstance(obs, dict) and len(obs) == 1 and isinstance(next(iter(obs.values())), dict) \
            and next(iter(obs)) not in ("value",):
        obs = next(iter(obs.values()))
    return obs


def test_contract_formats_come_from_the_released_race48_data(store):
    data = R._read("race48_contract.json.gz")
    assert data["race_number"] == 48 and data["episodes"] >= 1000
    for style, world_id in (("A", "w-3cf4caadefab"), ("B", "w-a0fda4381e47")):
        names = set(data["tools"][world_id])
        table = R.RACE48_STYLES[style]
        for canonical, entry in table.items():
            if isinstance(entry, tuple) and len(entry) == 2 and isinstance(entry[1], dict):
                tool, args = entry
                assert tool in names, (style, tool)
                seen_args = set().union(*(set(k.split(",")) for k in data["tools"][world_id][tool]))
                assert set(args.values()) <= seen_args | {"KindType", "NoteNote"} | set(), (style, tool, args)
        formats = [k for k in data["text_formats"] if k.startswith(world_id)]
        for field in table["record"]:
            assert any(field in k for k in formats), (style, field)
    for reply in R.PACING_REPLIES:
        assert reply in data["pacing_replies"], reply
    for key in R.WRAPPER_KEYS:
        assert key in data["wrapper_keys"] or key in {"pikudu", "pufitu"}, key


def test_text_records_and_wrappers(store):
    world = contract_world(store, ["text_records"])
    obs = world.respond({"step": 1, "action": {"name": "find_goods", "args": {"free_search_for": "Dining room sets"}}})["observation"]
    assert all(isinstance(row, str) and row.startswith("id: p-") and " | price: " in row for row in obs["listings_set"])
    pid = obs["listings_set"][0].split(" | ")[0].split(": ")[1]
    detail = world.respond({"step": 2, "action": {"name": "detail_product", "args": {"chosen_item_id": pid}}})["observation"]
    assert set(detail) == {"value"} and " | facts: " in detail["value"]
    wrapped = contract_world(store, ["wrapped_observations"])
    depths = []
    for step in range(1, 11):
        raw = wrapped.respond({"step": step, "action": {"name": "trolley_contents", "args": {}}})["observation"]
        depth = 0
        while set(raw) != {"grand_total_cost", "lines_lines"}:
            raw = next(iter(raw.values()))
            depth += 1
        depths.append(depth)
    assert 0 in depths and max(depths) >= 1


@pytest.mark.parametrize("style", ["A", "B"])
def test_renamed_contract_round_trip_keeps_the_verdict(store, style):
    found = correct_order(store)
    task_id, pid = found
    world = contract_world(store, ["renamed_contract"], style, task_id)
    table = R.RACE48_STYLES[style]
    names = [t["function"]["name"] for t in world.tools]
    assert table["find_goods"][0] in names and "find_goods" not in names
    tool, amap = table["put_quantity"]
    cart = world.respond({"step": 1, "action": {"name": tool, "args": {amap["article"]: pid, amap["count_needed"]: 1}}})["observation"]
    assert cart[table["cart_keys"][0]][0][table["cart_keys"][1]["id"]] == pid
    if style == "A":
        world.respond({"step": 2, "action": {"name": table["submit_purchase"][0], "args": {}}})
    else:
        world.respond({"step": 2, "action": {"name": "ConcludeTask", "args": {"KindType": "commit"}}})
    verdict = R.judge(world)
    assert verdict.correct and world.final_termination() == "placed_order" and not world.harness_errors
    bad = contract_world(store, ["renamed_contract"], style).respond(
        {"step": 1, "action": {"name": "find_goods", "args": {"free_search_for": "x"}}})["observation"]
    assert bad == {"detail": "unknown tool find_goods", "error": "invalid_arguments"}


def test_pacing_shopper(store):
    world = contract_world(store, ["pacing_shopper"])
    assert world.query.endswith(R.PACING_REQUEST)
    reply = world.respond({"step": 1, "action": {"name": "contact_customer",
                                                 "args": {"note_text": "What colour, style or size would you like?"}}})["observation"]
    assert reply["value"] in R.PACING_REPLIES and len(world.messages) == 1
    single = world.respond({"step": 2, "action": {"name": "contact_customer",
                                                  "args": {"note_text": "What colour would you like?"}}})["observation"]
    assert single["value"] not in R.PACING_REPLIES


def test_race48_contract_preset_runs_x0_without_harness_errors(store):
    import r20_replica_responders as RR
    world = contract_world(store, ["race48_contract"], "B")
    assert set(world.variants) == {"text_records", "wrapped_observations", "renamed_contract", "pacing_shopper"}
    module = L.load_engine("X0", path=L.ROOT / "implementations/mixed_adaptive/agent.py")
    run = R.run_engine(module, world, RR.x0(world), watchdog=120)
    assert not world.harness_errors and not run.hung
    assert all(call["name"] in {t["function"]["name"] for t in world.tools} for call in world.calls)
