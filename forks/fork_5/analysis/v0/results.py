"""Recompute the released-result tables. --extract needs the public feedback caches."""
from collections import Counter, defaultdict
import csv
import gzip
from hashlib import sha256
import io
import json
from pathlib import Path
import statistics
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
CACHE = ROOT.parents[1] / "local-runs"
VERSION = "06b1ecfd-1371-786f-8000-5b873eb45357"
HERO = "06b1d486-c5b2-70e7-8000-2336ebb6c310"
ARCHIVE = ROOT / "winners/research/magic-2026-12-18/sources" / VERSION
DATA = HERE / "episodes.csv"


def read(path):
    payload = json.loads(gzip.decompress(path.read_bytes()))
    assert payload.get("http_status", 200) == 200
    return payload.get("body", payload)


def items(doc, version):
    assert doc["agent_version_id"] == version
    for run in doc["generated_results"]:
        meta, batch = run["identity"], run["items"]
        assert meta["detail_released"] and batch["detail_released"]
        assert meta["agent_version_id"] == version and len(batch["items"]) == 90
        for item in batch["items"]:
            assert item["eval_run_id"] == meta["eval_run_id"]
            assert item["validator_hotkey"] == meta["validator_hotkey"]
            yield item


def extract():
    rows = []
    for entry in json.loads((ARCHIVE / "races.json").read_bytes()):
        n = entry["race"]["race_number"]
        if n == 57:
            assert not any(g["identity"]["detail_released"] for g in entry["runs"])
            continue
        base = CACHE / (f"magic-2026-12-18/race{n}" if n != 54 else "wesley-2026-12-15/race54/raw")
        rid = entry["race"]["race_id"]
        doc = read(base / "race" / rid / VERSION / "problems.json.gz")
        peers = {}
        if n <= 55:
            hero = json.loads((CACHE / f"hero-2026-12-17/problems{n}.json").read_bytes())
            for h in items(hero, HERO):
                peers[h["item_id"], h["validator_hotkey"]] = h["verdict_status"]
            assert len(peers) == 180
        for item in items(doc, VERSION):
            eid = item["episode_result_id"]
            r = read(base / "feedback" / eid[:2] / (eid + ".json.gz"))
            assert r["phase"] == "RACE" and r["episode_result_id"] == eid and r["query"] is None
            assert (r["task_id"], r["family"]) == (item["item_id"], item["family"])
            assert r["passed"] is (item["verdict_status"] == "passed")
            assert r["step_count"] == item["step_count"] == len(r["interaction"])
            names = [c["tool_name"] for t in r["interaction"] for c in t["calls"]]
            talk = [t["step_index"] for t in r["interaction"] if t["shopper_message"] is not None]
            rows.append(dict(race=n, family=r["family"], task=r["task_id"], run=item["eval_run_id"],
                             episode=eid, steps=r["step_count"], end=r["end_reason"],
                             terminal=r["termination_code"], result=r["failure_category"] or "passed",
                             replies=len(talk), first_reply=talk[0] if talk else "",
                             last_tool_calls=names.count(names[-1]) if names else 0,
                             hero=peers.get((r["task_id"], item["validator_hotkey"]), ""),
                             feedback_sha256=sha256(json.dumps(r, sort_keys=True).encode()).hexdigest()))
    buf = io.StringIO()
    writer = csv.DictWriter(buf, list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(sorted(rows, key=lambda x: (x["race"], x["family"], x["task"], x["run"])))
    return buf.getvalue()


def group(rows, field):
    parts = defaultdict(list)
    for row in rows:
        parts[row[field]].append(row)
    return parts


def label(r):
    if r["result"] == "request_not_met":
        return "declined_unmet" if r["terminal"] == "declined" else "ordered_unmet"
    return r["result"]


def counts(rows):
    return Counter(map(label, rows))


def summary(rows):
    pairs = defaultdict(list)
    for r in rows:
        pairs[r["race"], r["task"]].append(r)
    repeat = Counter()
    split_loss = Counter()
    paired_labels = Counter()
    for pair in pairs.values():
        a, b = pair
        assert a["family"] == b["family"] and a["run"] != b["run"]
        passes = sum(r["result"] == "passed" for r in pair)
        repeat[str(passes)] += 1
        paired_labels[" / ".join(sorted(map(label, pair)))] += 1
        if passes == 1:
            split_loss.update(label(r) for r in pair if label(r) != "passed")
    steps = sorted(int(r["steps"]) for r in rows)
    return dict(n=len(rows), results=counts(rows), passes_per_task=repeat, split_loss=split_loss,
                paired_labels=paired_labels,
                median_by_outcome={key: {field: statistics.median(int(r[field]) for r in rows if label(r) == key)
                                         for field in ("steps", "first_reply")} for key in counts(rows)},
                same_outcome=sum(label(a) == label(b) for a, b in pairs.values()),
                same_ending=sum(a["terminal"] == b["terminal"] for a, b in pairs.values()),
                by_terminal={t: counts(g) for t, g in group(rows, "terminal").items()},
                ended=Counter(r["end"] for r in rows), median_steps=statistics.median(steps),
                p90_steps=steps[(9 * len(rows) - 1) // 10], max_steps=max(steps),
                repeated_last_tool=counts(r for r in rows if int(r["last_tool_calls"]) > 1),
                shopper_replies={m: counts(g) for m, g in group(rows, "replies").items()},
                hero_matched=Counter(("both" if label(r) == "passed" else "hero_only")
                                     if r["hero"] == "passed" else
                                     ("magic_only" if label(r) == "passed" else "neither")
                                     for r in rows if r["hero"]))


def report():
    rows = list(csv.DictReader(DATA.read_text().splitlines()))
    assert len(rows) == len({r["episode"] for r in rows}) == 720
    rec = {str(d["race"]["race_number"]): d for d in json.loads((ARCHIVE / "races.json").read_bytes())}
    races = {}
    for n, subset in group(rows, "race").items():
        by_run = group(subset, "run")
        assert len(by_run) == 2 and len(subset) == 180
        totals = []
        for g in rec[n]["runs"]:
            run = by_run[g["identity"]["eval_run_id"]]
            assert len({r["task"] for r in run}) == len(run) == 90
            total = counts(run)["passed"]
            assert round(total / 90, 4) == g["identity"]["score"]
            totals.append(total)
        assert round(sum(totals) / 180, 4) == rec[n]["qualifier"]["race_score"]
        worlds = {}
        for world, members in group(subset, "family").items():
            assert len(members) == 60
            worlds[world] = dict(results=counts(members), replies=Counter(r["replies"] for r in members))
        races[n] = dict(**summary(subset), by_world=worlds, passes_by_run=totals)
    return dict(races=races, pooled=summary(rows), csv_sha256=sha256(DATA.read_bytes()).hexdigest())


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions.")
    if sys.argv[1:] == ["--extract"]:
        sys.stdout.write(extract())
    elif not sys.argv[1:]:
        print(json.dumps(report(), indent=2, sort_keys=True))
    else:
        raise SystemExit("Usage: results.py [--extract]")
