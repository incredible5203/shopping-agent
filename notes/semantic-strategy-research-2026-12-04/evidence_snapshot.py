"""Read-only source/JSON evidence for the logic and decoy research note.

Run from any directory with Python's standard library. No archived agent is
imported or executed; all miners and winner sources are only hashed as bytes.
The output is descriptive evidence, not inferred hidden-task ground truth.
"""

import hashlib
import json
import re
from pathlib import Path


HERE = Path(__file__).resolve().parent
PRIVATE = HERE.parents[1]
PUBLIC = PRIVATE.parent.parent / "public" / "oro"


def fingerprint(path):
    raw = path.read_bytes()
    return {"path": str(path.relative_to(PRIVATE)) if path.is_relative_to(PRIVATE) else "../../public/oro/" + str(path.relative_to(PUBLIC)),
            "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
            "lines": len(raw.splitlines())}


def walk(node, path=()):
    yield path, node
    if isinstance(node, dict):
        for key, value in node.items():
            yield from walk(value, path + (key,))
    elif isinstance(node, list):
        for index, value in enumerate(node):
            yield from walk(value, path + (index,))


def episode_record(path):
    data = json.loads(path.read_text())
    episode = data["episode"]
    searches = []
    for index, call in enumerate(episode.get("call_trace", [])):
        actions = [c["action"] for c in call.get("request", {}).get("calls", []) if "action" in c]
        if not any(a.get("name") == "search" for a in actions):
            continue
        titles = []
        for _, row in walk(call.get("response", {})):
            if isinstance(row, dict) and isinstance(row.get("title"), str):
                titles.append(row["title"])
        searches.append({"call_trace_index": index, "actions": actions,
                         "titles": list(dict.fromkeys(titles))})
    return {"file": fingerprint(path), "query_path": ["episode", "bootstrap", "policy_view", "query"],
            "query": episode["bootstrap"]["policy_view"]["query"],
            "searches": searches,
            "tool_descriptions": [{"name": t.get("function", t)["name"],
                                   "description": t.get("function", t).get("description")}
                                  for t in episode["bootstrap"]["policy_view"]["tools"]],
            "note": "Historical released episode; not proof of the current production task generator or per-kind decoy rate."}


def main():
    taxonomy_path = PRIVATE / "winners/research/public-request-taxonomy.json"
    taxonomy = json.loads(taxonomy_path.read_text())
    selected_ids = {"t-32cbbe307e", "t-b834e3e526", "t-fc0b16b797", "t-0040fbe66b", "t-58da11237f", "t-3254025544"}
    tasks = taxonomy["tasks"]
    selected = [{"task_id": row["task_id"], "goal_text": row["goal_text"]}
                for row in tasks if row["task_id"] in selected_ids]
    paths = [PUBLIC / "src/search_engine/worlds.py", PUBLIC / "tests/test_worlds.py",
             PUBLIC / "subnet/tests/world_pack_fixture.py", PUBLIC / "docs/miner-guide.md",
             PRIVATE / "implementations/single_precision/agent.py",
             PRIVATE / "implementations/multi_optimizer/agent.py", taxonomy_path,
             PRIVATE / "winners/notes/ken-lineage-ko.md",
             PRIVATE / "winners/notes/2026-12-03-REIGN.md",
             PRIVATE / "winners/notes/child-hidden-needs-ko.md"]
    refusal_path = PRIVATE / "winners/agents/06b105ae-7172-74b7-8000-55560959112a/feedback/28149fcc-e67b-427d-8ba2-6786fcf36959.json"
    refusal = json.loads(refusal_path.read_text())
    refusal_rows = [{"path": list(path), "value": node}
                    for path, node in walk(refusal) if isinstance(node, dict) and "refusal" in node]
    out = {"scope": "Local snapshot, 2026-12-04. Static reads and JSON parsing only; no network, inference, winner execution, or hidden-label inference.",
           "inputs": [fingerprint(p) for p in paths],
           "qualifying_requests": {"file": fingerprint(taxonomy_path), "task_count": len(tasks),
                                   "existing_taxonomy_counts": taxonomy["counts"],
                                   "literal_word_presence_only": {word: sum(bool(re.search(r"\b" + word + r"\b", row["goal_text"], re.I)) for row in tasks) for word in ("and", "or")},
                                   "selected_requests": selected,
                                   "caution": "Word counts and old single/multi labels are not logical-form labels, decoy labels, hidden-requirement counts, or race-family prevalence."},
           "public_episode_examples": [episode_record(p) for p in sorted((PUBLIC / "trajectory-viewer/tests/fixtures/oro-episodes").glob("*.json"))],
           "released_nonerror_refusal": {"file": fingerprint(refusal_path), "query": refusal.get("query"),
                                         "observations": refusal_rows,
                                         "caution": "This projection lacks a complete current authority/finish contract. Do not equate nested text or success_flag with shopper authority or terminal correctness."}}
    target = HERE / "evidence_snapshot.json"
    target.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n")
    print(f"Wrote {target.name}: {len(tasks)} qualifying requests, {len(out['public_episode_examples'])} public episodes, {len(refusal_rows)} refusal observations.")


if __name__ == "__main__":
    main()
