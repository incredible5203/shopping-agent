"""Measure spend observability in archived public Hero results. Uses only release feedback."""
from collections import Counter
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "v0"))
from races import HERO, PUBLIC, read


def scan(n, root):
    selected, = (r for r in json.loads((root / "race-selection.json").read_bytes())["agents"]
                 if r["agent_version_id"] == HERO and int(r["race_number"]) == n)
    index = read(root / "race" / selected["race_id"] / HERO / "problems.json.gz", [])
    assert index["agent_version_id"] == HERO
    keys = {k: set() for k in ("top", "interaction", "shop_call", "index_item")}
    ends, ids = Counter(), set()
    extra = Counter()
    rewards = Counter()
    for group in index["generated_results"]:
        assert group["identity"]["agent_version_id"] == HERO and group["identity"]["detail_released"]
        assert group["items"]["detail_released"]
        for item in group["items"]["items"]:
            keys["index_item"].update(item)
            eid = item["episode_result_id"]
            assert eid not in ids
            ids.add(eid)
            row = read(root / "feedback" / eid[:2] / (eid + ".json.gz"), [])
            assert row["episode_result_id"] == eid and row["phase"] == "RACE"
            keys["top"].update(row)
            ends[row["end_reason"]] += 1
            rewards[str(row["paid_reward"])] += 1
            for key in ("check_summary", "reward_summary"):
                extra[key] += int(item[key] is not None)
            extra["observable_issues"] += int(bool(row["observable_issues"]))
            for event in row["interaction"]:
                keys["interaction"].update(event)
                for call in event["calls"]:
                    keys["shop_call"].update(call)
    assert len(ids) == 180
    return dict(rows=len(ids), end_reason=ends, paid_reward=rewards, populated=extra, fields={k: sorted(v) for k, v in keys.items()})


if __name__ == "__main__":
    assert __debug__
    result = {n: scan(n, root) for n, root in sorted(PUBLIC.items())}
    print(json.dumps(result, indent=2, sort_keys=True))
