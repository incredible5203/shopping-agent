"""Independent checks for Anthony's assessment of Codex's fork_3 v3 analysis.

Reads saved evaluation records, local trace folders and source bytes only. No agent, store,
grader or model runs here. Run from private/oro:

    python3 -I -B notes/fork-diagnostics-2026-12-15/scripts/assessment-anthony-fork3-checks.py
"""
import gzip
import hashlib
import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
LOCAL = ROOT.parents[1] / "local-runs"
F3 = ROOT / "forks/fork_3"
V3 = LOCAL / "kevin-2026-12-15/f3v3"
XING = ROOT / "winners/research/xing-lineage-2026-12-14/sources/06b1adc2-b034-7c57-8000-8e1f4caa8b0e/agent.py"
with gzip.open(ROOT / "notes/qualifying-replica/data/tasks.json.gz", "rt") as stream:
    TASKS = json.load(stream)
SKU = re.compile(r"p-[0-9a-f]{12}")


def rows(path):
    with open(path) as stream:
        return [json.loads(line) for line in stream]


def content(call):
    return str(((call.get("response") or {}).get("choices") or [{}])[0].get("message", {}).get("content"))


def section(title):
    print(f"\n== {title} ==")


section("1. Source identity")
source = (F3 / "agent.py").read_bytes()
print("fork_3 agent.py bytes", len(source), "sha256", hashlib.sha256(source).hexdigest())

section("2. Single tasks: judged pairs, v3 against v0 (cells A-D)")
wins = losses = 0
unjudged = Counter()
for cell in "ABCD":
    new = {r["task"]: r["verdict"]["category"] for r in rows(F3 / f"eval/j34-f3v3-s0/{cell}/episodes.jsonl")}
    old = {r["task"]: r["verdict"]["category"] for r in rows(F3 / f"eval/j34-f3v0-s0/{cell}/episodes.jsonl")}
    for task, a in new.items():
        b = old[task]
        unjudged["v3"] += a == "unjudged"
        unjudged["v0"] += b == "unjudged"
        if "unjudged" in (a, b):
            continue
        wins += a == "correct" and b != "correct"
        losses += b == "correct" and a != "correct"
print(f"v3 wins {wins}, v3 losses {losses}; unjudged {dict(unjudged)}")

section("3. K4 decline t-b47de9595e+...: the key steps")
task = "t-b47de9595e+t-b834e3e526+t-cfa0144fb0+t-dea5de2a48"
events = json.loads((V3 / f"K4-f3v3-s0/events/X0-{task}.json").read_text())
for step in (56, 74, 82, 86, 92, 93):
    e = events[step - 1]
    obs = json.dumps(e["environment_result"]["observation"])
    note = sorted(set(SKU.findall(obs))) if e["tool_call"]["name"] == "stash_to_cart" else re.findall(r"material[a-z_]*=[^;|]*", obs)
    print(step, e["tool_call"]["name"], e["tool_call"]["arguments"][:70], note)
print("steps used", len(events), "of 128")
calls = [c for c in rows(V3 / "K4-f3v3-s0/calls.jsonl") if c["episode"] == "X0:" + task]
brief = json.loads(content(calls[0]))
print("brief musts, item 3:", brief["items"][2]["musts"], "| global budget:", brief["budget"])
print("model call 22:", calls[21]["model"], content(calls[21])[:160])
labels = TASKS["t-cfa0144fb0"]["labels"]["orders"]
for listing in ("p-97eb98e713a9", "p-0ac9addd7253"):
    label = next(v for k, v in labels.items() if json.loads(k) == [[listing, 1]])
    print("historical single order", listing, label["category"], label["counts"])

section("4. Declined baskets in v1-v3: what the cart held at the end")
for version, root in (("v1", LOCAL / "kevin-2026-12-14/f3v1"), ("v2", LOCAL / "kevin-2026-12-14/f3v2"), ("v3", V3)):
    for cell in sorted(root.glob("K*-s0")):
        for r in rows(cell / "episodes.jsonl"):
            if r["orders"]:
                continue
            trace = json.loads((cell / "events" / f"X0-{r['task']}.json").read_text())
            writes = [e for e in trace if "cart" in e["tool_call"]["name"].lower()]
            held = sorted(set(SKU.findall(json.dumps(writes[-1]["environment_result"]["observation"])))) if writes else []
            removed = [json.loads(e["tool_call"]["arguments"]) for e in writes]
            removed = [list(a.values())[0] for a in removed if 0 in a.values()]
            episode_calls = [c for c in rows(cell / "calls.jsonl") if c["episode"] == "X0:" + r["task"]]
            leather = sum("pu leather" in content(c).lower() for c in episode_calls)
            print(version, cell.name, r["task"][:44], f"steps {len(trace)}", f"cart writes {len(writes)}",
                  f"lines held at the end {len(held)} of {len(r['task'].split('+'))}",
                  f"removed {removed}", f"model replies naming 'pu leather' {leather}")

section("5. K4-K5 of v3: final cart check, verdict and global budget of the brief")
for cell in ("K4-f3v3-s0", "K5-f3v3-s0"):
    calls = rows(V3 / cell / "calls.jsonl")
    for r in rows(V3 / cell / "episodes.jsonl"):
        mine = [c for c in calls if c["episode"] == "X0:" + r["task"]]
        checks = []
        for c in mine:
            try:
                got = json.loads(content(c))
            except ValueError:
                continue
            if isinstance(got, dict) and "ok" in got:
                checks.append(got["ok"])
        brief = json.loads(content(mine[0]))
        print(cell[:2], r["task"][:30], "ordered" if r["orders"] else "declined",
              "whole" if r["verdict"]["correct"] else "not whole", "last check ok", checks[-1] if checks else None,
              "global budget", brief.get("budget"))

section("6. The dining set t-20fcb00ff0: where 'table base' sits in each v3 plan, and what was asked")
print("hidden need:", [h["field"] + "=" + h["value"] for h in TASKS["t-20fcb00ff0"]["hidden_needs"]])
for cell in sorted(V3.glob("*-f3v3-s0")):
    calls = [c for c in rows(cell / "calls.jsonl") if "t-20fcb00ff0" in c["episode"]]
    if not calls:
        continue
    episode = calls[0]["episode"]
    for c in calls:
        text = content(c)
        if '"ask"' in text[:40]:
            labels_seen = [m for m in re.findall(r'"item": ?(\d+), ?"label": ?"([^"]+)"', text)]
            mine = [label for item, label in labels_seen]
            rank = mine.index("table base") + 1 if "table base" in mine else None
            print(cell.name[:2], "plan length", len(mine), "table base rank", rank)
    world = json.loads((cell / "worlds" / (episode.replace(":", "-") + ".json")).read_text())
    print("   asked about table base:", any("table base" in m.lower() for m in world["messages"]))

section("7. K4-K5 shopper replies of v3")
kinds = Counter()
for cell in ("K4-f3v3-s0", "K5-f3v3-s0"):
    for path in sorted((V3 / cell / "worlds").glob("*.json")):
        world = json.loads(path.read_text())
        for log, asked, said in zip(world["shopper_log"], world["messages"], world["replies"]):
            kinds[log["kind"]] += 1
            single_field_or = log["kind"] == "pacing" and asked.count(",") == 0 and " or " in asked
            concrete = log["kind"] != "pacing" and any(w in said.lower() for w in ("holding firm", "stays fixed", "only accept", "nothing else will do"))
            if log["kind"] == "pacing" or concrete:
                print(cell[:2], log["kind"], "| one field with 'or' in the item name" if single_field_or else "| concrete preference", "|", asked[:70], "|", said[:60])
print("reply kinds", dict(kinds))

section("8. Inherited from XING v2: the three code defects")
xing = XING.read_text()
fork = source.decode()
for label, needle in (("states_needs literal word match", "words <= split(str(v))"),
                      ("cart write accepted unless the response is missing", "if faults or self.act(cart, args) is None:"),
                      ("wrap-up discards the order gate's answer", "                        self.gate('order')\n")):
    print(f"{label}: fork_3 v3 {fork.count(needle)}, XING v2 {xing.count(needle)}")
