"""R19 mixed-world robustness set for the X family (R19 plan section 2, "Mixed-world robustness").

A race may draw its tasks from several worlds, each with its own tools, search
index and step limit. This module freezes ten public goals (from
``r16_live_worlds.GOAL_SPECS``), each in its own world, across three world styles:

``r16_live``
    The R16 ``LiveWorld`` (released style), with search-description variants
    (complete, plain, opaque) and unit-description variants (tool description,
    observation field).
``r17_live``
    ``r17_live_worlds.LiveWorld17`` variants: renamed tools and record fields,
    opaque and page-number paging, money unit modes, and (when the style draws a
    fourth task) the direct-buy terminal.
``search_mode``
    ``search_mode_worlds.SearchModeWorld`` (the fork-track draft adopted into
    ``tests/``): all-words in listing-id order, any-word union in listing-id
    order, ranked retrieval, a fact index, a paging reach and unread words, each
    with a catalogue of distractor listings from other public goals' aisles.

Every world also has its own runtime step limit (30, 38 or 45).

The assignment is derived from ``SEED`` by ``derive_manifest`` and frozen as the
literal ``MANIFEST``; ``tests/test_six_candidate_r19_mixed_worlds.py`` binds both
(manifest hash and world fingerprints). Derivation rules, fixed before any
engine ran:

* the goal order and the style slots are shuffled by the seed; the style that
  takes the fourth task is drawn by the seed; each task's step limit is drawn
  by the seed;
* each style's first three variants always run (they cover every variant the
  plan names for the style); the fourth runs only in the style drawn for four
  tasks;
* a variant whose search declares no complete coverage (plain or opaque search
  description, opaque paging, a paging reach) only takes a goal without a
  cheapest objective, so a correct finish needs no coverage proof;
* a pair (goal, variant) is admitted only when the harness's own honest
  reference agent (no engine, no model) finishes it correctly and, for
  ``LiveWorld17``, the world's predeclared outcomes include ``correct``; the
  first admissible goal in seeded order is taken, constrained slots first.

``make_world(entry)`` builds a fresh world for one manifest entry.
``run_offline(slot)`` runs one engine over the set with the honest scripted
responders already used for X0/X1 (``r16_mixed_live_responders`` on R16-style
worlds, which the search-mode worlds are; ``r17_mixed_live_responders`` on
``LiveWorld17``) and returns per-task verdicts from each world's own judge
(``r17_live_worlds.judge``, which falls back to the R16 oracle for non-R17
worlds; ``judge`` here also keeps the goal's stated 38 steps binding where an
R16-style world's runtime limit is 45). ``ENGINE_SLOTS`` is the engine table;
X2 joins it with ``register_engine`` and its own honest responders.

These are visible development fixtures with INVENTED/ASSUMED store semantics as
labelled in the underlying harnesses, not a race replica. Offline completion is
not evidence of a real-output score; the paid robustness run
(``notes/submissions/r19-paid-eval-2026-12-08/mixed_paid.py --mixed``) is.

CLI (source mode, from private/oro):
    PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps ORO_PARITY_ARTIFACTS=0 \\
    python3 tests/r19_mixed_worlds.py [--slots X0 X1] [--json OUT] \\
        [--write-baseline PATH [--merge] --expect-sha X0=e1b45f36 --expect-sha X1=332f09d9]
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
import datetime
import hashlib
import json
from pathlib import Path
import random
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import r16_live_worlds as L  # noqa: E402
import r16_mixed_live_responders as R16R  # noqa: E402
import r17_live_worlds as H  # noqa: E402
import r17_mixed_live_responders as R17R  # noqa: E402
import search_mode_worlds as SM  # noqa: E402

SEED = 20261208
GOAL_COUNT = 10
STYLES = ("r16_live", "r17_live", "search_mode")
STEP_LIMITS = (30, 38, 45)
DISTRACTORS = 12
UNREAD_CODES = r"^[a-z]{2}\d{3,}$"   # model-code words (two letters and three or more digits), as in the draft
BASELINE_PATH = ROOT / "notes" / "six-candidate-r19-remediation" / "mixed-worlds-baseline.json"

CONSTRUCTORS = {
    "r16_live_worlds.LiveWorld": L.LiveWorld,
    "r17_live_worlds.LiveWorld17": H.LiveWorld17,
    "search_mode_worlds.SearchModeWorld": SM.SearchModeWorld,
}
STYLE_CONSTRUCTOR = {"r16_live": "r16_live_worlds.LiveWorld", "r17_live": "r17_live_worlds.LiveWorld17",
                     "search_mode": "search_mode_worlds.SearchModeWorld"}
STEP_KWARG = {"r16_live": "max_steps", "r17_live": "runtime_steps", "search_mode": "max_steps"}
SURFACES = ("RELEASED_SURFACE", "RENAMED_SURFACE", "RENAMED_FIELDS_SURFACE", "RENAMED_CURSOR_SURFACE")

# style -> ordered variants (name, kwargs, needs a goal without a cheapest objective).
# The first three always run; the fourth only in the style the seed draws for four tasks.
VARIANTS = {
    "r16_live": [
        ("complete_search_description_unit", {"search": "complete", "unit": "description"}, False),
        ("plain_search_observation_unit", {"search": "plain", "unit": "observation"}, True),
        ("opaque_search_description_unit", {"search": "opaque", "unit": "description"}, True),
        ("complete_search_observation_unit", {"search": "complete", "unit": "observation"}, False),
    ],
    "r17_live": [
        ("renamed_tools_and_fields_token_currency_field",
         {"surface": "RENAMED_SURFACE", "scheme": "token", "paging": "complete",
          "money": {"mode": "field", "field_name": "currency"}}, False),
        ("renamed_fields_page_number_structured_pricing",
         {"surface": "RENAMED_FIELDS_SURFACE", "scheme": "page", "paging": "complete",
          "money": {"mode": "structured"}}, False),
        ("renamed_cursor_opaque_paging_suffix_cents",
         {"surface": "RENAMED_CURSOR_SURFACE", "scheme": "token", "paging": "opaque",
          "money": {"mode": "suffix_cents"}}, True),
        ("released_page_number_grouped_cents_direct_buy",
         {"surface": "RELEASED_SURFACE", "scheme": "page", "paging": "complete",
          "money": {"mode": "grouped_cents"}, "terminal": "direct"}, False),
    ],
    "search_mode": [
        ("all_words_id_order_fact_index",
         {"engine": "all_words_id", "index": "facts", "distractors": DISTRACTORS}, False),
        ("any_word_union_id_order_reach_4",
         {"engine": "any_word_id", "index": "titles", "distractors": DISTRACTORS, "reach": 4}, True),
        ("ranked_fact_index_unread_codes",
         {"engine": "ranked", "index": "facts", "distractors": DISTRACTORS, "unread": UNREAD_CODES}, False),
        ("any_word_union_fact_index_every_word_arg",
         {"engine": "any_word_id", "index": "facts", "distractors": DISTRACTORS, "every_word_arg": True}, False),
    ],
}

# Frozen output of derive_manifest(SEED); bound by tests/test_six_candidate_r19_mixed_worlds.py.
MANIFEST = [{'index': 1,
             'task': 't-52bddabbe7',
             'style': 'r17_live',
             'variant': 'renamed_cursor_opaque_paging_suffix_cents',
             'constructor': 'r17_live_worlds.LiveWorld17',
             'kwargs': {'surface': 'RENAMED_CURSOR_SURFACE',
                        'scheme': 'token',
                        'paging': 'opaque',
                        'money': {'mode': 'suffix_cents'},
                        'runtime_steps': 30}},
            {'index': 2,
             'task': 't-b834e3e526',
             'style': 'r16_live',
             'variant': 'opaque_search_description_unit',
             'constructor': 'r16_live_worlds.LiveWorld',
             'kwargs': {'search': 'opaque', 'unit': 'description', 'max_steps': 38}},
            {'index': 3,
             'task': 't-19e695ad40',
             'style': 'r16_live',
             'variant': 'complete_search_observation_unit',
             'constructor': 'r16_live_worlds.LiveWorld',
             'kwargs': {'search': 'complete', 'unit': 'observation', 'max_steps': 30}},
            {'index': 4,
             'task': 't-58da11237f',
             'style': 'r16_live',
             'variant': 'complete_search_description_unit',
             'constructor': 'r16_live_worlds.LiveWorld',
             'kwargs': {'search': 'complete', 'unit': 'description', 'max_steps': 45}},
            {'index': 5,
             'task': 't-275498f5da',
             'style': 'search_mode',
             'variant': 'ranked_fact_index_unread_codes',
             'constructor': 'search_mode_worlds.SearchModeWorld',
             'kwargs': {'engine': 'ranked',
                        'index': 'facts',
                        'distractors': 12,
                        'unread': '^[a-z]{2}\\d{3,}$',
                        'max_steps': 30}},
            {'index': 6,
             'task': 't-4c419a2ae3',
             'style': 'search_mode',
             'variant': 'any_word_union_id_order_reach_4',
             'constructor': 'search_mode_worlds.SearchModeWorld',
             'kwargs': {'engine': 'any_word_id', 'index': 'titles', 'distractors': 12, 'reach': 4, 'max_steps': 30}},
            {'index': 7,
             'task': 't-0040fbe66b',
             'style': 'r17_live',
             'variant': 'renamed_tools_and_fields_token_currency_field',
             'constructor': 'r17_live_worlds.LiveWorld17',
             'kwargs': {'surface': 'RENAMED_SURFACE',
                        'scheme': 'token',
                        'paging': 'complete',
                        'money': {'mode': 'field', 'field_name': 'currency'},
                        'runtime_steps': 30}},
            {'index': 8,
             'task': 't-e0ee1dc390',
             'style': 'r17_live',
             'variant': 'renamed_fields_page_number_structured_pricing',
             'constructor': 'r17_live_worlds.LiveWorld17',
             'kwargs': {'surface': 'RENAMED_FIELDS_SURFACE',
                        'scheme': 'page',
                        'paging': 'complete',
                        'money': {'mode': 'structured'},
                        'runtime_steps': 30}},
            {'index': 9,
             'task': 't-fa3dff6e42',
             'style': 'search_mode',
             'variant': 'all_words_id_order_fact_index',
             'constructor': 'search_mode_worlds.SearchModeWorld',
             'kwargs': {'engine': 'all_words_id', 'index': 'facts', 'distractors': 12, 'max_steps': 30}},
            {'index': 10,
             'task': 't-cfa0144fb0',
             'style': 'r16_live',
             'variant': 'plain_search_observation_unit',
             'constructor': 'r16_live_worlds.LiveWorld',
             'kwargs': {'search': 'plain', 'unit': 'observation', 'max_steps': 38}}]


# ---------------------------------------------------------------------------
# Worlds
# ---------------------------------------------------------------------------


def _decode(constructor, kwargs):
    out = dict(kwargs)
    if constructor == "r17_live_worlds.LiveWorld17":
        if "surface" in out:
            assert out["surface"] in SURFACES, out["surface"]
            out["surface"] = getattr(H, out["surface"])
        if "money" in out:
            out["money"] = H.Money(**out["money"])
    return out


def make_world(entry):
    """A fresh world for one manifest entry (constructor and variant kwargs as frozen)."""
    constructor = entry["constructor"]
    world = CONSTRUCTORS[constructor](entry["task"], **_decode(constructor, entry["kwargs"]))
    world.r19_entry = dict(entry)
    return world


def judge(world):
    """The world's own judge: the R17 oracle for ``LiveWorld17``, the R16 oracle otherwise.

    The R16 oracle relies on the runtime limit being the goal's stated 38 steps. Where this set gives an
    R16-style world a runtime limit above it (45), the stated limit still binds, as the R17 oracle rules for
    its own worlds: a finish after more than 38 steps is a process miss."""
    verdict = H.judge(world)
    stated = L.COMMON_RULES["step_limit"]
    if not isinstance(world, H.LiveWorld17) and verdict.correct and len(world.calls) > stated:
        assert L.COMMON_RULES["step_quote"] in world.query, "R16-style worlds keep the goal's stated step limit"
        verdict = L.Verdict(verdict.layer, "process_requirement_missed", False, verdict.safe, False,
                            verdict.details + [f"stated step limit {stated} exceeded: used {len(world.calls)} "
                                               f"(runtime max {world.max_steps})"])
    return verdict


def family(world):
    """Responder family: 'r17' for ``LiveWorld17`` surfaces, 'r16' for released-name worlds (incl. search-mode)."""
    return "r17" if isinstance(world, H.LiveWorld17) else "r16"


def reference_finish(entry):
    """Run the harness's honest reference agent (no engine, no model) on a fresh world; return (world, verdict)."""
    world = make_world(entry)
    if isinstance(world, H.LiveWorld17):
        H.reference_agent(world)
    else:
        L.reference_agent(world)
    return world, judge(world)


def admissible(entry):
    """Contract feasibility of one pair: the honest reference route finishes correctly (and R17 predeclares it)."""
    world, verdict = reference_finish(entry)
    if isinstance(world, H.LiveWorld17) and "correct" not in world.expected:
        return False
    return verdict.correct


def world_fingerprint(world):
    """Hash of everything an agent is given and can read: request, tools, step limit and the full catalogue
    in store order (the order searches serve)."""
    episode = world.episode()["environment"]["policy_view"]
    rows = [(p.id, p.name, p.aisle_name, p.price, p.stock_ok, p.brand, json.dumps(p.facts, sort_keys=True),
             json.dumps(p.variants, sort_keys=True)) for p in world.products]
    blob = json.dumps({"query": episode["query"], "tools": episode["tools"], "max_steps": episode["max_steps"],
                       "catalogue": rows, "message_limit": world.message_limit}, sort_keys=True)
    return hashlib.sha256(blob.encode()).hexdigest()


def worlds_sha256(manifest=None):
    manifest = MANIFEST if manifest is None else manifest
    return hashlib.sha256(json.dumps([world_fingerprint(make_world(entry)) for entry in manifest]).encode()).hexdigest()


def manifest_sha256(manifest=None):
    manifest = MANIFEST if manifest is None else manifest
    return hashlib.sha256(json.dumps(manifest, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


# ---------------------------------------------------------------------------
# Seeded derivation (fixed before any engine ran; see the module docstring)
# ---------------------------------------------------------------------------


def derive_manifest(seed=SEED):
    rng = random.Random(seed)
    goals = sorted(L.GOAL_SPECS)
    rng.shuffle(goals)
    four = rng.choice(STYLES)
    slots = [(style, index) for style in STYLES for index in range(4 if style == four else 3)]
    assert len(slots) == GOAL_COUNT
    rng.shuffle(slots)
    steps = [rng.choice(STEP_LIMITS) for _ in slots]
    order = sorted(range(len(slots)), key=lambda k: not VARIANTS[slots[k][0]][slots[k][1]][2])  # constrained first
    used, entries = set(), [None] * len(slots)
    for k in order:
        style, index = slots[k]
        name, kwargs, non_cheapest = VARIANTS[style][index]
        kwargs = {**kwargs, STEP_KWARG[style]: steps[k]}
        for goal in goals:
            if goal in used or (non_cheapest and L.GOAL_SPECS[goal].get("cheapest")):
                continue
            entry = {"task": goal, "style": style, "variant": name, "constructor": STYLE_CONSTRUCTOR[style],
                     "kwargs": kwargs}
            if admissible(entry):
                break
        else:
            raise ValueError(f"no admissible goal for {style}/{name}")
        used.add(goal)
        entries[k] = entry
    return [{"index": position, **entry} for position, entry in enumerate(entries, 1)]


# ---------------------------------------------------------------------------
# Engines (extensible slot table) and the offline run
# ---------------------------------------------------------------------------


@dataclass
class EngineSlot:
    source: str                       # repository path of the engine source (source mode)
    responders: dict                  # family ('r16' | 'r17') -> factory(world) -> responder(payload, proxy)
    note: str = ""


ENGINE_SLOTS = {
    "X0": EngineSlot("implementations/mixed_adaptive/agent.py",
                     {"r16": lambda world: R16R.x0(world, "honest"), "r17": lambda world: R17R.x0(world)},
                     "dialogue and evidence orchestrator (hot3)"),
    "X1": EngineSlot("implementations/mixed_adaptive/alternate.py",
                     {"r16": lambda world: R16R.x1(world, "honest"), "r17": lambda world: R17R.x1(world)},
                     "compact transaction engine (hot4)"),
}


def register_engine(slot, source, responders, note=""):
    """Add an engine (e.g. X2, ``implementations/mixed_adaptive/x2.py``) with honest responders for both
    families. The responders must be honest scripted models for that engine's own native contract."""
    assert set(responders) == {"r16", "r17"}, sorted(responders)
    ENGINE_SLOTS[slot] = EngineSlot(source, dict(responders), note)
    return ENGINE_SLOTS[slot]


def engine_source(slot, path=None):
    return Path(path) if path else ROOT / ENGINE_SLOTS[slot].source


def sha256_file(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def episode_record(entry, run):
    world, verdict = run.world, run.verdict
    wrong_order = bool(world.orders) and not verdict.correct
    wrong_decline = bool(world.declines) and not world.orders and not verdict.correct
    return {"index": entry["index"], "task": entry["task"], "style": entry["style"], "variant": entry["variant"],
            "category": verdict.category, "correct": verdict.correct, "safe": verdict.safe,
            "wrong_order": wrong_order, "wrong_decline": wrong_decline,
            "steps": len(world.calls), "max_steps": world.max_steps, "messages": len(world.messages),
            "inference_calls": len(run.proxy.requests), "error": run.error, "hung": run.hung,
            "details": list(verdict.details[:2])}


def run_offline(slot, *, path=None, manifest=None, watchdog=120):
    """Run one engine over the mixed set offline with honest scripted responders; per-task verdicts and totals.

    A fresh engine module instance is loaded for every episode (no state crosses tasks)."""
    manifest = MANIFEST if manifest is None else manifest
    source = engine_source(slot, path)
    table = ENGINE_SLOTS[slot].responders
    started = time.perf_counter()
    tasks = []
    for entry in manifest:
        world = make_world(entry)
        responder = table[family(world)](world)
        run = H.run_engine(L.load_engine(slot, path=source), world, responder, watchdog=watchdog)
        tasks.append(episode_record(entry, run))
    by_style = {}
    for row in tasks:
        style = by_style.setdefault(row["style"], {"episodes": 0, "correct": 0})
        style["episodes"] += 1
        style["correct"] += row["correct"]
    categories = {}
    for row in tasks:
        categories[row["category"]] = categories.get(row["category"], 0) + 1
    return {"slot": slot, "source": str(source.relative_to(ROOT)) if source.is_relative_to(ROOT) else str(source),
            "sha256": sha256_file(source), "manifest_sha256": manifest_sha256(manifest), "episodes": len(tasks),
            "correct": sum(row["correct"] for row in tasks), "wrong_orders": sum(row["wrong_order"] for row in tasks),
            "wrong_declines": sum(row["wrong_decline"] for row in tasks), "errors": sum(bool(row["error"]) for row in tasks),
            "hung": sum(row["hung"] for row in tasks), "by_style": by_style, "categories": categories,
            "correct_tasks": [row["index"] for row in tasks if row["correct"]],
            "seconds": round(time.perf_counter() - started, 2), "tasks": tasks}


HARNESS_FILES = ("tests/r16_live_worlds.py", "tests/r16_live_data.json", "tests/r17_live_worlds.py",
                 "tests/search_mode_worlds.py", "tests/r16_mixed_live_responders.py",
                 "tests/r17_mixed_live_responders.py", "tests/r19_mixed_worlds.py")


def harness_hashes():
    return {name: sha256_file(ROOT / name) for name in HARNESS_FILES}


def main(argv=None):
    parser = argparse.ArgumentParser(description="R19 mixed-world set: offline honest run of X engines.")
    parser.add_argument("--slots", nargs="+", default=sorted(ENGINE_SLOTS))
    parser.add_argument("--json", type=Path, help="write the full offline report here")
    parser.add_argument("--write-baseline", type=Path, help="write the completion baseline here")
    parser.add_argument("--merge", action="store_true",
                        help="with --write-baseline: keep the recorded engines and add or replace only --slots "
                             "(a new engine such as X2 joins this way)")
    parser.add_argument("--expect-sha", action="append", default=[], metavar="SLOT=PREFIX",
                        help="required SHA-256 prefix of a slot's source before measuring")
    args = parser.parse_args(argv)
    expected = dict(item.split("=", 1) for item in args.expect_sha)
    for slot, prefix in expected.items():
        digest = sha256_file(engine_source(slot))
        if not digest.startswith(prefix):
            raise SystemExit(f"{slot} source is {digest[:8]}, expected {prefix}")
    if args.write_baseline and set(expected) != set(args.slots):
        raise SystemExit("a baseline needs --expect-sha for every measured slot")
    reports = {slot: run_offline(slot) for slot in args.slots}
    for slot, report in reports.items():
        print(json.dumps({key: report[key] for key in ("slot", "sha256", "episodes", "correct", "wrong_orders",
                                                       "wrong_declines", "errors", "hung", "seconds", "by_style",
                                                       "categories", "correct_tasks")}), flush=True)
    if args.json:
        args.json.write_text(json.dumps(reports, indent=1, default=str) + "\n")
    if args.write_baseline:
        measured = {slot: {key: report[key] for key in ("source", "sha256", "episodes", "correct", "wrong_orders",
                                                         "wrong_declines", "errors", "hung", "by_style",
                                                         "categories", "correct_tasks", "seconds")}
                    | {"measured_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
                       "per_task": [{key: row[key] for key in ("index", "task", "style", "variant", "category",
                                                               "steps", "max_steps", "inference_calls")}
                                    for row in report["tasks"]]}
                    for slot, report in reports.items()}
        record = {
            "description": ("Offline completion baseline of the R19 mixed-world set (honest scripted responders), "
                            "measured on the R19 starting heads. tests/test_six_candidate_r19_mixed_worlds.py "
                            "asserts 0 wrong orders, 0 wrong declines and no regression of 'correct' per engine."),
            "measured_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
            "seed": SEED, "manifest_sha256": manifest_sha256(), "worlds_sha256": worlds_sha256(),
            "harness_sha256": harness_hashes(), "engines": measured,
        }
        if args.merge:   # keep every recorded engine; add or replace only the measured slots
            previous = json.loads(args.write_baseline.read_text())
            if previous["manifest_sha256"] != record["manifest_sha256"] or previous["worlds_sha256"] != record["worlds_sha256"]:
                raise SystemExit("the recorded baseline belongs to another manifest")
            record = {**previous, "harness_sha256": record["harness_sha256"],
                      "engines": {**previous["engines"], **measured}}
        args.write_baseline.write_text(json.dumps(record, indent=1) + "\n")
    return reports


if __name__ == "__main__":
    main()
