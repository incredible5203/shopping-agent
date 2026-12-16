"""Measure final checkout evidence on unmodified v7 B with the existing offline player.

Run from private/oro with python3 -I -B. The recorder observes a copy at the end of
each buy_faults call. The native orders and request stream must still reproduce.
"""
from collections import Counter
import copy
import hashlib
import json
import os
from pathlib import Path
import runpy
import sys

FORK = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(FORK / "analysis/v7-duplicate-check"))
from duplicate_audit import ARTIFACT, BUILD, CELLS, WAVE, inspect, rb, read, rw


def snapshot(agent):
    # The diagnostic can adopt labels. Run it on a copy, after measuring original ownership.
    obj = copy.copy(agent)
    for key in ("items", "adopted", "owners_seen", "fit_cached", "v15_first_price"):
        if key in vars(agent):
            setattr(obj, key, copy.deepcopy(getattr(agent, key)))
    held = {i: obj.held_units(i) for i in obj.cart_ids() if (obj.held_units(i) or 0) > 0}
    cat = obj.category_key()
    labels = {i: str(obj.rows.get(i, {}).get(cat) or "") for i in held}
    owners = {i: tuple(n for n, item in enumerate(obj.items) if obj.owns(item, label))
              for i, label in labels.items()}
    unique = Counter(v[0] for v in owners.values() if len(v) == 1)
    raw = obj.brief.get("items") or []
    stats = dict(raw=len(raw), effective=len(obj.items), held=held,
                 labels=labels, owners={k: [n + 1 for n in v] for k, v in owners.items()},
                 item_names=[item.name for item in obj.items],
                 units=sum(item.qty for item in obj.items),
                 unlabeled=any(not label for label in labels.values()),
                 unassigned=any(not v for v in owners.values()),
                 multiple=any(len(v) > 1 for v in owners.values()),
                 collision=any(count > 1 for count in unique.values()),
                 adopted=any(s in obj.adopted for s in labels.values()))
    before = (dict(obj.adopted), [item.shelf for item in obj.items])
    warnings = obj.line_faults()
    stats.update(would_change_labels=before != (obj.adopted, [i.shelf for i in obj.items]),
                 duplicate_warning=any("keep one" in w for w in warnings),
                 extra_warning=any("not a kind the shopper asked for" in w for w in warnings))
    return stats


def main():
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    player = FORK / "analysis/v7-build/playback/playback_v7.py"
    source = FORK / "agent_v7.py"
    assert hashlib.sha256(source.read_bytes()).hexdigest() == ARTIFACT
    os.environ["PLAYBACK_CAND"] = str(source)
    sys.argv = [str(player), ARTIFACT]
    p = runpy.run_path(str(player))
    cls = p["agents"]["cand"].Cairn
    original = cls.buy_faults
    checks = []

    def observe(agent):
        faults = original(agent)
        try:
            checks.append((agent.step, list(faults), snapshot(agent)))
        except Exception as exc:
            raise SystemExit("Failed to inspect a checkout") from exc
        return faults

    cls.buy_faults = observe
    totals, findings = {}, []
    for cell, n in CELLS.items():
        folder = WAVE / f"{cell}-f3v7-s0"
        info = read(folder / "summary.json")
        assert info["build"] == BUILD and info["artifacts"]["X0"][1] == ARTIFACT
        staged = folder / "artifacts" / f"X0-{ARTIFACT[:8]}.py"
        assert hashlib.sha256(staged.read_bytes()).hexdigest() == ARTIFACT
        calls = p["replay"].load_calls(folder / "calls.jsonl")
        episodes = [json.loads(s) for s in (folder / "episodes.jsonl").read_text().splitlines()]
        tasks = ({"+".join(items) for items in rb.long_baskets(int(cell[-1]))}
                 if cell.startswith("K") else set(rw.L.GOAL_SPECS))
        assert {e["task"] for e in episodes} == tasks and len(episodes) == len(tasks) == n
        group = "KL" if cell.startswith("KL") else "K" if cell.startswith("K") else "singles"
        stats = totals.setdefault(group, Counter())
        for e in episodes:
            task = e["task"]
            w = read(folder / "worlds" / f"X0-{task}.json")
            evidence = inspect(cell, folder, e)
            checks.clear()
            result = p["play"]("cand", calls[task], w, task)
            assert result["stop"] is None, (cell, task, result["stop"])
            assert len(result["sent"]) == e["inference_calls"] == len(calls[task])
            assert result["matched_store"] and result["orders"] == e["orders"] and result["declines"] == e["declines"]
            assert result["parts"] == p["expected"](e)
            stats["matched"] += 1
            stats["calls"] += len(result["sent"])
            if result["parts"] and set(result["parts"]) == {"correct"}:
                stats["all_parts_correct"] += 1
            if not e["orders"]:
                stats["declines"] += 1
                continue
            assert len(e["orders"]) == 1 and checks
            order, (step, faults, view) = e["orders"][0], checks[-1]
            assert order["step"] == step + 1 and not faults
            lines = order["lines"]
            actual = {line["id"]: line["how_many"] for line in lines}
            assert len(actual) == len(lines)
            goals = evidence["goals"]
            requested = sum(g["wanted"] for g in goals)
            flags = [k for k, value in view.items() if value is True]
            flags += [name for name, flag in (
                ("raw_count_mismatch", view["raw"] != len(goals)),
                ("effective_count_mismatch", view["effective"] != len(goals)),
                ("plan_units_mismatch", view["units"] != requested),
                ("cart_mismatch", actual != view["held"]),
                ("ordered_excess", bool(evidence["counts"]["over_units"])),
                ("several_lines", bool(evidence["counts"]["several"])),
            ) if flag]
            stats["orders"] += 1
            stats.update(flags)
            if flags:
                findings.append(dict(cell=cell, task=task, flags=flags, result=result["parts"],
                                     items=view["item_names"], labels=view["labels"], owners=view["owners"],
                                     raw=view["raw"], effective=view["effective"], goals=len(goals),
                                     planned_units=view["units"], wanted=requested, bought=sum(actual.values())))
        print(cell, n, "matched", file=sys.stderr, flush=True)
    print(json.dumps(dict(artifact=ARTIFACT, totals=totals, observations=findings), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
