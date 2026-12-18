"""Verify the stored historical raw field and extract all tied leaders."""
from decimal import Decimal
import json
import lzma
from pathlib import Path

HERE = Path(__file__).resolve().parent


def leaders():
    with lzma.open(HERE / "history.json.xz") as f:
        data = json.load(f)
    with lzma.open(HERE.parent / "race52-57-main-Codex/source/rosters.json.xz") as f:
        sources = json.load(f)["races"]
    result = {}
    counts = [164, 145, 151, 149, 143, 146]
    for i, (doc, capture) in enumerate(zip(data, sources, strict=True)):
        r = capture["race"]
        n = doc["race"]
        assert n == i + 52 == r["race_number"] and r["suite_id"] == 160
        entries = doc["entries"]
        assert len(entries) == counts[i] and set(entries).issuperset(capture["listed_version_ids"])
        assert doc["source"] == capture["url"]
        winner = entries[r["winner_agent_version_id"]]
        assert winner["name"] == r["winner_agent_name"] == doc["winner"]
        assert winner["raw"] == r["winner_score"] == doc["winner_score"]
        top = max(x["raw"] for x in entries.values())
        leaders = {}
        for vid, row in entries.items():
            assert 0 <= row["raw"] <= 1
            if row["raw"] == top:
                proof = row["verified"]
                leaders[row["name"]] = proof["url"]
            elif "derived_mean" in row:
                proof = row["derived_mean"]
                assert n == 55 and vid not in capture["listed_version_ids"]
            else:
                continue
            assert proof["url"].endswith(f'/agent-versions/{vid}/problems?race_id={r["race_id"]}')
            pair = proof["runs"]
            assert len(pair) == len({x["eval_run_id"] for x in pair}) == 2
            assert all(abs(x["score"] - x["passes"]/90) <= .00005 for x in pair)
            mean = sum(Decimal(str(x["score"])) for x in pair)/2
            assert abs(mean - Decimal(str(row["raw"]))) <= Decimal("0.00005")
        result[n] = dict(raw_leaders=leaders, raw_percent=round(top*100, 2), entries=len(entries),
                         official_winner=winner["name"], winner_raw_percent=round(winner["raw"]*100, 2),
                         race_url=doc["source"])
    assert len(result) == 6 and sum(len(r["raw_leaders"]) for r in result.values()) == 9
    return result


if __name__ == "__main__":
    for n, result in leaders().items():
        print(n, result["entries"], ", ".join(result["raw_leaders"]), result["raw_percent"],
              result["official_winner"], result["winner_raw_percent"])
