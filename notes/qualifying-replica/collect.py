#!/usr/bin/env python3
"""Collect public suite-160 qualifying evidence for the R20 qualifying-world replica.

Only unauthenticated GETs to https://api.oroagents.com/v1/public/... are made, at most
2 requests per second (one request every 0.9 s). No credential, key, wallet or personal
information is sent. Raw responses are written gzip-compressed to the scratch folder given
by --raw (never into the repository). Nothing downloaded is executed.

Stages (each resumable; an existing file is never re-fetched):
  index     leaderboard pages, top, top/history, races/current, races/history, races/{id}
  versions  status, runs and problems?phase=QUALIFYING for the selected agent versions
  race      problems?race_id for the winner and agents spread over the ranking of races 48 and 47
  race-extend  add agents of one race at given ranks (--race-number 48 --ranks 2,3,... --top-scores 2)
  feedback  episode-results/{id}/feedback for every released qualifying and selected race episode

Usage:
  python3 -I collect.py --raw RAW index
  python3 -I collect.py --raw RAW select --max-versions 260
  python3 -I collect.py --raw RAW versions
  python3 -I collect.py --raw RAW race
  python3 -I collect.py --raw RAW feedback [--deadline-utc 2026-12-09T17:00] [--race-only]
"""
from __future__ import annotations

import argparse
import gzip
import json
import random
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

BASE = "https://api.oroagents.com/v1/public"
SUITE = 160
MIN_INTERVAL = 0.9
USER_AGENT = "replica-research/1"

# Our own versions and the fork, always collected first.
PINNED = {
    "06b19439-9274-763b-8000-f3946ec62b13": "X0 v33 (hot3, find_goods)",
    "06b193ab-a24d-7710-8000-63ad31080bf3": "VENUS fork R4.6 (emerald/hot1, cruz)",
    "06b15a8d-a3e6-7b9b-8000-30a38726712f": "S0 v19 (hot1, free)",
    "06b15a8f-5d86-7c97-8000-1191fc298807": "M0 v19 (hot2, win)",
    "06b15a90-6e9f-76a1-8000-a4a644aeddb0": "X0 v19 (hot3, mind)",
    "06b16db3-6e83-76b5-8000-28d7ab406c2b": "M0 R17 (hot2, win)",
    "06b14521-bc31-7f42-8000-069331c82c0b": "VENUS v10 (public winner source of the fork)",
    "06b04862-d027-72e3-8000-e940138627b3": "child v4 (public leader)",
}

_last = [0.0]


def now_utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def get(path: str):
    """One rate-limited GET; returns (status, parsed JSON or None, observed_at)."""
    for attempt in range(6):
        wait = MIN_INTERVAL - (time.monotonic() - _last[0])
        if wait > 0:
            time.sleep(wait)
        _last[0] = time.monotonic()
        observed = now_utc()
        try:
            req = Request(BASE + path, headers={"Accept-Encoding": "gzip", "User-Agent": USER_AGENT,
                                                "Accept": "application/json"})
            with urlopen(req, timeout=60) as resp:
                body = resp.read()
                if resp.headers.get("Content-Encoding") == "gzip":
                    body = gzip.decompress(body)
                return resp.status, json.loads(body), observed
        except HTTPError as err:
            if err.code == 429 or err.code >= 500:
                retry = err.headers.get("Retry-After") if err.headers else None
                delay = min(60.0, float(retry)) if retry and retry.isdigit() else 5.0 * (attempt + 1)
                print(f"  {err.code} on {path}; retry in {delay:.0f}s", flush=True)
                time.sleep(delay)
                continue
            return err.code, None, observed
        except (URLError, TimeoutError, ConnectionError, OSError) as err:
            print(f"  network error on {path}: {err}; retry", flush=True)
            time.sleep(5.0 * (attempt + 1))
    return -1, None, now_utc()


def save(raw: Path, rel: str, path: str, status: int, data, observed: str) -> None:
    target = raw / rel
    target.parent.mkdir(parents=True, exist_ok=True)
    envelope = {"request": "GET " + BASE + path, "http_status": status, "observed_at": observed, "body": data}
    with gzip.open(target, "wt", encoding="utf-8") as fh:
        json.dump(envelope, fh, ensure_ascii=False)


def load(raw: Path, rel: str):
    target = raw / rel
    if not target.exists():
        return None
    with gzip.open(target, "rt", encoding="utf-8") as fh:
        return json.load(fh)


def fetch(raw: Path, rel: str, path: str):
    have = load(raw, rel)
    if have is not None and have.get("http_status") == 200:
        return have
    status, data, observed = get(path)
    save(raw, rel, path, status, data, observed)
    return load(raw, rel)


def stage_index(raw: Path) -> None:
    first = fetch(raw, "index/leaderboard-0000.json.gz", f"/leaderboard?suite_id={SUITE}&limit=500&offset=0")
    total = first["body"]["total"]
    for offset in range(500, total, 500):
        fetch(raw, f"index/leaderboard-{offset:04d}.json.gz", f"/leaderboard?suite_id={SUITE}&limit=500&offset={offset}")
    fetch(raw, "index/top.json.gz", "/top")
    fetch(raw, "index/top-history.json.gz", f"/top/history?suite_id={SUITE}")
    fetch(raw, "index/races-current.json.gz", "/races/current")
    offset = 0
    races = []
    while True:
        page = fetch(raw, f"index/races-history-{offset:04d}.json.gz", f"/races/history?suite_id={SUITE}&limit=100&offset={offset}")
        body = page.get("body") or {}
        items = body.get("races") if isinstance(body, dict) else body
        items = items or (body.get("items") if isinstance(body, dict) else None) or []
        races.extend(items)
        if len(items) < 100:
            break
        offset += 100
    current = (load(raw, "index/races-current.json.gz") or {}).get("body") or {}
    ids = {r.get("race_id") for r in races if isinstance(r, dict) and r.get("race_id")}
    if isinstance(current, dict) and (current.get("race") or {}).get("race_id"):
        ids.add(current["race"]["race_id"])
    for rid in sorted(ids):
        fetch(raw, f"index/races/{rid}.json.gz", f"/races/{rid}")
    print("index done: leaderboard", total, "races", len(ids), flush=True)


def leaderboard(raw: Path):
    rows = []
    for path in sorted((raw / "index").glob("leaderboard-*.json.gz")):
        rows.extend(load(raw, "index/" + path.name)["body"]["entries"])
    return rows


def race_versions(raw: Path):
    """Agent versions named by races (qualifiers), top and top/history, newest race first."""
    found = {}
    races = []
    for path in sorted((raw / "index/races").glob("*.json.gz")):
        body = load(raw, "index/races/" + path.name)["body"] or {}
        races.append(body)
    current = (load(raw, "index/races-current.json.gz") or {}).get("body") or {}
    if isinstance(current, dict) and current.get("qualifiers"):
        races.append(current)
    races.sort(key=lambda b: (b.get("race") or {}).get("race_number") or 0, reverse=True)
    for body in races:
        number = (body.get("race") or {}).get("race_number")
        for item in body.get("qualifiers") or []:
            if isinstance(item, dict) and item.get("agent_version_id"):
                found.setdefault(item["agent_version_id"], f"race {number} qualifier")
    for name in ("top.json.gz", "top-history.json.gz"):
        body = (load(raw, "index/" + name) or {}).get("body")
        stack = [body]
        while stack:
            item = stack.pop()
            if isinstance(item, dict):
                if item.get("agent_version_id"):
                    found.setdefault(item["agent_version_id"], name.split(".")[0])
                stack.extend(item.values())
            elif isinstance(item, list):
                stack.extend(item)
    return found


def stage_select(raw: Path, max_versions: int, seed: int = 20261209) -> None:
    """Pinned versions, then up to 40 current-race qualifiers and the top history, then a
    score-stratified sample of the leaderboard. The order is round-robin over score bins so a
    partial feedback collection stays balanced."""
    rows = leaderboard(raw)
    by_id = {r["agent_version_id"]: r for r in rows}
    rng = random.Random(seed)
    chosen = dict(("" + vid, "pinned: " + why) for vid, why in PINNED.items())
    named = race_versions(raw)
    current = [v for v, why in named.items() if why.startswith("race 49") and v in by_id]
    rng.shuffle(current)
    for vid in current[:40]:
        chosen.setdefault(vid, named[vid])
    for vid, why in named.items():
        if why.startswith("top") and vid in by_id:
            chosen.setdefault(vid, why)
    bins = {}
    for r in rows:
        if r["agent_version_id"] in chosen or r.get("final_score") is None:
            continue
        bins.setdefault(min(9, int(float(r["final_score"]) * 10)), []).append(r)
    queues = {}
    for b, pool in bins.items():
        pool = sorted(pool, key=lambda r: r.get("eligible_at") or "", reverse=True)
        head, tail = pool[:60], pool[60:]
        rng.shuffle(head)
        rng.shuffle(tail)
        queues[b] = head + tail
    budget = max(0, max_versions - len(chosen))
    order = []
    while len(order) < budget and any(queues.values()):
        for b in sorted(queues, reverse=True):
            if queues[b] and len(order) < budget:
                order.append((queues[b].pop(0)["agent_version_id"], f"leaderboard bin {b / 10:.1f}"))
    # Interleave: pinned first, then alternate named and stratified picks.
    pinned = [(v, w) for v, w in chosen.items() if w.startswith("pinned")]
    others = [(v, w) for v, w in chosen.items() if not w.startswith("pinned")]
    mixed = []
    while others or order:
        if others:
            mixed.append(others.pop(0))
        if order:
            mixed.append(order.pop(0))
    final = pinned + mixed
    out = [{"agent_version_id": vid, "reason": why,
            "final_score": (by_id.get(vid) or {}).get("final_score"),
            "agent_name": (by_id.get(vid) or {}).get("agent_name"),
            "miner_hotkey": (by_id.get(vid) or {}).get("miner_hotkey")} for vid, why in final]
    (raw / "selection.json").write_text(json.dumps({"selected_at": now_utc(), "leaderboard_total": len(rows),
                                                     "versions": out}, indent=1))
    print("selected", len(out), "versions", flush=True)


def stage_versions(raw: Path) -> None:
    sel = json.loads((raw / "selection.json").read_text())["versions"]
    for i, item in enumerate(sel):
        vid = item["agent_version_id"]
        fetch(raw, f"versions/{vid}/status.json.gz", f"/agent-versions/{vid}/status")
        fetch(raw, f"versions/{vid}/runs.json.gz", f"/agent-versions/{vid}/runs")
        fetch(raw, f"versions/{vid}/problems.json.gz", f"/agent-versions/{vid}/problems?phase=QUALIFYING")
        if i % 20 == 0:
            print("versions", i, "/", len(sel), flush=True)


def episodes_for(raw: Path, vid: str):
    doc = load(raw, f"versions/{vid}/problems.json.gz")
    body = (doc or {}).get("body") or {}
    for group in body.get("generated_results") or []:
        ident = group.get("identity") or {}
        if not ident.get("detail_released"):
            continue
        env = ident.get("environment") or {}
        if env.get("catalog_epoch") != "w-2385fe7c5e6d":
            continue
        for item in (group.get("items") or {}).get("items") or []:
            if item.get("episode_result_id"):
                yield item


RACE_NUMBERS = (48, 47)
RACE_AGENTS = 6


def stage_race_select(raw: Path) -> None:
    """For each recent complete race, the winner plus agents spread over the race ranking."""
    chosen = []
    for path in sorted((raw / "index/races").glob("*.json.gz")):
        body = load(raw, "index/races/" + path.name)["body"] or {}
        race = body.get("race") or {}
        if race.get("race_number") not in RACE_NUMBERS or race.get("status") != "RACE_COMPLETE":
            continue
        ranked = sorted([q for q in body.get("qualifiers") or [] if q.get("race_rank")], key=lambda q: q["race_rank"])
        live = [q for q in ranked if (q.get("race_score") or 0) > 0]
        picks = []
        for k in range(RACE_AGENTS):
            q = live[min(len(live) - 1, round(k * (len(live) - 1) / max(1, RACE_AGENTS - 1)))]
            if q not in picks:
                picks.append(q)
        for q in picks:
            chosen.append({"race_id": race["race_id"], "race_number": race["race_number"],
                           "agent_version_id": q["agent_version_id"], "agent_name": q.get("agent_name"),
                           "race_rank": q.get("race_rank"), "race_score": q.get("race_score"),
                           "qualifying_score": q.get("qualifying_score")})
    (raw / "race-selection.json").write_text(json.dumps({"selected_at": now_utc(), "agents": chosen}, indent=1))
    for row in chosen:
        rid, vid = row["race_id"], row["agent_version_id"]
        fetch(raw, f"race/{rid}/{vid}/problems.json.gz", f"/agent-versions/{vid}/problems?race_id={rid}")
    print("race agents", len(chosen), flush=True)


def stage_race_extend(raw: Path, race_number: int, ranks: list[int], top_scores: int, include=()) -> None:
    """Add agents of one race at the given race ranks (and the best raw race scores, and named versions such as our
    own qualifiers) to race-selection.json."""
    sel_path = raw / "race-selection.json"
    sel = json.loads(sel_path.read_text()) if sel_path.exists() else {"agents": []}
    have = {(a["race_id"], a["agent_version_id"]) for a in sel["agents"]}
    for path in sorted((raw / "index/races").glob("*.json.gz")):
        body = load(raw, "index/races/" + path.name)["body"] or {}
        race = body.get("race") or {}
        if race.get("race_number") != race_number:
            continue
        ranked = sorted([q for q in body.get("qualifiers") or [] if q.get("race_rank")], key=lambda q: q["race_rank"])
        wanted = [q for q in ranked if q["race_rank"] in set(ranks)]
        wanted += sorted(ranked, key=lambda q: -(q.get("race_score") or 0))[:top_scores]
        wanted += [q for q in body.get("qualifiers") or [] if q.get("agent_version_id") in set(include)]
        for q in wanted:
            key = (race["race_id"], q["agent_version_id"])
            if key in have:
                continue
            have.add(key)
            sel["agents"].append({"race_id": race["race_id"], "race_number": race_number,
                                  "agent_version_id": q["agent_version_id"], "agent_name": q.get("agent_name"),
                                  "race_rank": q.get("race_rank"), "race_score": q.get("race_score"),
                                  "qualifying_score": q.get("qualifying_score"), "added": "race-extend " + now_utc()})
            fetch(raw, f"race/{race['race_id']}/{q['agent_version_id']}/problems.json.gz",
                  f"/agent-versions/{q['agent_version_id']}/problems?race_id={race['race_id']}")
    sel_path.write_text(json.dumps(sel, indent=1))
    print("race agents now", len(sel["agents"]), flush=True)


def race_episodes(raw: Path):
    sel = raw / "race-selection.json"
    if not sel.exists():
        return []
    out = []
    for row in json.loads(sel.read_text())["agents"]:
        doc = load(raw, f"race/{row['race_id']}/{row['agent_version_id']}/problems.json.gz")
        body = (doc or {}).get("body") or {}
        for group in body.get("generated_results") or []:
            if not (group.get("identity") or {}).get("detail_released"):
                continue
            for item in (group.get("items") or {}).get("items") or []:
                if item.get("episode_result_id"):
                    out.append(item["episode_result_id"])
    return out


def stage_feedback(raw: Path, deadline: str | None, race_only: bool = False) -> None:
    """Pinned qualifying versions first, then the first 40 selected versions, then race episodes, then the rest.
    With race_only (decision D19: broad qualifying harvesting stopped), race episodes only."""
    sel = [] if race_only else json.loads((raw / "selection.json").read_text())["versions"]
    head, tail = [], []
    for index, item in enumerate(sel):
        bucket = head if item["reason"].startswith("pinned") or index < 48 else tail
        bucket.extend(ep["episode_result_id"] for ep in episodes_for(raw, item["agent_version_id"]))
    todo = head + race_episodes(raw) + tail
    print("feedback episodes", len(todo), flush=True)
    for i, eid in enumerate(todo):
        if deadline and now_utc() >= deadline:
            print("deadline reached at", i, flush=True)
            return
        fetch(raw, f"feedback/{eid[:2]}/{eid}.json.gz", f"/episode-results/{eid}/feedback")
        if i % 100 == 0:
            print("feedback", i, "/", len(todo), now_utc(), flush=True)
    print("feedback done", len(todo), flush=True)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", required=True)
    ap.add_argument("stage", choices=["index", "select", "versions", "race", "race-extend", "feedback"])
    ap.add_argument("--race-number", type=int)
    ap.add_argument("--ranks", default="")
    ap.add_argument("--top-scores", type=int, default=0)
    ap.add_argument("--race-only", action="store_true")
    ap.add_argument("--include-versions", default="", help="comma-separated agent version ids to add (race-extend)")
    ap.add_argument("--max-versions", type=int, default=260)
    ap.add_argument("--deadline-utc", default=None)
    args = ap.parse_args(argv)
    raw = Path(args.raw)
    raw.mkdir(parents=True, exist_ok=True)
    if args.stage == "index":
        stage_index(raw)
    elif args.stage == "select":
        stage_select(raw, args.max_versions)
    elif args.stage == "versions":
        stage_versions(raw)
    elif args.stage == "race":
        stage_race_select(raw)
    elif args.stage == "race-extend":
        stage_race_extend(raw, args.race_number, [int(x) for x in args.ranks.split(",") if x], args.top_scores,
                          [v for v in args.include_versions.split(",") if v])
    else:
        stage_feedback(raw, args.deadline_utc, args.race_only)
    return 0


if __name__ == "__main__":
    sys.exit(main())
