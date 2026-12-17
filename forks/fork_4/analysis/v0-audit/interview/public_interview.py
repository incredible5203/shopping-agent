"""Measure explicit form of multi-property interviews in the released Hero feedback."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "v0"))
from races import HERO, PUBLIC, read


def rows():
    for number, root in PUBLIC.items():
        roster = json.loads((root / "race-selection.json").read_bytes())["agents"]
        rid, = [r["race_id"] for r in roster if r["agent_version_id"] == HERO and int(r["race_number"]) == number]
        results = read(root / "race" / rid / HERO / "problems.json.gz", [])
        seen = set()
        for run in results["generated_results"]:
            assert run["identity"]["agent_version_id"] == HERO and run["identity"]["detail_released"]
            for result in run["items"]["items"]:
                eid = result["episode_result_id"]
                assert eid not in seen
                seen.add(eid)
                feedback = read(root / "feedback" / eid[:2] / (eid + ".json.gz"), [])
                assert feedback["phase"] == "RACE" and feedback["task_id"] == result["item_id"]
                assert feedback["episode_result_id"] == eid and feedback["passed"] == (result["verdict_status"] == "passed")
                messages = []
                for i in feedback["interaction"]:
                    if i["shopper_message"] is None:
                        continue
                    assert len(i["calls"]) == 1
                    call = i["calls"][0]
                    vals = list(call["args"].values())
                    assert len(vals) == 1 and isinstance(vals[0], str), vals
                    messages.append((vals[0], i["shopper_message"]))
                verdict = "pass" if feedback["passed"] else "procedure" if feedback["failure_category"] == "process_requirement_missed" else "other_failure"
                yield number, feedback["task_id"], eid, verdict, messages
        assert len(seen) == 180


PAIR = re.compile(r"^What ([^,?]+?) or ([^,?]+?) would you like for the (.+?)\?$")
QUESTION = re.compile(r"^What (.+?) would you like for the (.+?)\?$")


def measure():
    file = Path(__file__).with_name("reply-labels.json")
    labels = json.loads(file.read_text())
    codes = {h: code for code, values in labels.items() for h in values}
    seen = set()
    totals = Counter()
    groups = {}
    siblings = {}
    races = {}
    for number, task, eid, verdict, messages in rows():
        totals[verdict] += 1
        pair = PAIR.fullmatch(messages[-2][0]) if len(messages) >= 2 else None
        if not pair:
            continue
        answer = messages[-2][1]
        h = sha256(answer.encode()).hexdigest()
        seen.add(h)
        code = codes[h]
        assert " or " not in pair[2]
        previous = set(pair.groups()[:2])
        last = QUESTION.fullmatch(messages[-1][0])
        if last:
            final = re.split(", | or ", last[1])
            width = len(final)
            same = last[2].split(", for example ")[0] == pair[3]
            overlap = bool(previous.intersection(final))
            response = "different_product_wording" if not same else "retained_label" if overlap else "same_wording_new_labels"
        else:
            width = 0
            response = "different_form"
        group = groups.setdefault(code, {})
        flags = ["all", response]
        if code == "unclear":
            race = races.setdefault(number, {})
            race.setdefault("all", Counter())[verdict] += 1
            if width >= 4 and response == "different_product_wording":
                race.setdefault("four_or_more_changed_wording", Counter())[verdict] += 1
                flags.append("four_or_more_changed_wording")
        if width >= 4:
            flags.append("four_or_more")
        if width == 8:
            flags.append("eight")
        if response == "same_wording_new_labels" and width >= 4:
            flags.append("same_wording_new_labels_four_or_more")
        if response == "same_wording_new_labels" and width == 8:
            flags.append("same_wording_new_labels_eight")
        if response == "retained_label" and width == 1:
            flags.append("retained_single")
        for flag in flags:
            group.setdefault(flag, Counter())[verdict] += 1
        key = (number, task, messages[-2][0], answer)
        siblings.setdefault(key, []).append((verdict, response, width))
    assert seen == set(codes) and len(codes) == sum(map(len, labels.values())) == 219
    assert sum(totals.values()) == 720 and totals["procedure"] == 300
    matched = {}
    for (_, _, q, answer), cells in siblings.items():
        if len(cells) != 2:
            continue
        tag = codes[sha256(answer.encode()).hexdigest()]
        g = matched.setdefault(tag, Counter())
        g["same_task_question_reply"] += 1
        if {c[0] for c in cells} == {"pass", "procedure"}:
            g["one_pass_one_procedure"] += 1
            if len({c[1:] for c in cells}) == 1:
                g["one_pass_one_procedure_same_followup_type_width"] += 1
    return dict(total=totals, unclear_by_race=races, eligible=sum(sum(g["all"].values()) for g in groups.values()), groups=groups,
                same_task_penultimate_question_and_answer=matched)


if __name__ == "__main__":
    assert __debug__
    if sys.argv[1:] == ["--review"]:
        distinct = {m[-2][1] for _, _, _, _, m in rows() if len(m) >= 2 and PAIR.fullmatch(m[-2][0])}
        for answer in sorted(distinct):
            print(sha256(answer.encode()).hexdigest(), answer)
    else:
        print(json.dumps(measure(), indent=2, sort_keys=True))
