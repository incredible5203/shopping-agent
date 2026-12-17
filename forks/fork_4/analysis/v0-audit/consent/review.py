"""Reconcile manual consent review with the four released Hero race archives."""
from collections import Counter
import gzip
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "v0"))
from races import HERO, PUBLIC, read

# Line numbers in the manually reviewed sorted unique vocabularies, checked for drift.
ANSWERS = "43eac62ef2c13e910b49d28c2ac723bc58d8815acf5f9310d2310b21533ae7c2"
NOTICES = "dcf997acc4694327c8e32d51514ecd9e21a62cf58abe3c6f23a70b082bb328b4"
TOPICS = dict(
    stock=[1, 6, 10, 12, 13, 18, 33, 40, 41, 43, 44],
    price=[7, 17, 23, 24, 27, 32, 34, 47],
    budget=[2, 3, 4, 5, 8, 9, 20, 21, 22, 25, 26, 28, 30, 31, 35, 36, 39, 42],
    condition_relaxed=[11, 14, 15, 16, 19, 29, 37, 38, 45, 46, 48],
)
APPROVAL = re.compile(r"\b(?:(?:shall|may) I (?:go ahead and )?place the order|do you approve the order)\b", re.I)
PRICE = re.compile(r"\b[0-9]+ (?:US )?cents\b", re.I)
PREFERENCE = re.compile(r"What (.+?) would you like for the (.+?)\?", re.I)


def vocabulary(values, digest):
    unique = sorted(set(values))
    assert sha256(("\n".join(unique) + "\n").encode()).hexdigest() == digest
    return {text: i for i, text in enumerate(unique, 1)}


def orders():
    for n, root in PUBLIC.items():
        ref, = (r for r in json.loads((root / "race-selection.json").read_bytes())["agents"]
                if r["agent_version_id"] == HERO and int(r["race_number"]) == n)
        index = read(root / "race" / ref["race_id"] / HERO / "problems.json.gz", [])
        for group in index["generated_results"]:
            assert group["identity"]["agent_version_id"] == HERO and group["identity"]["detail_released"]
            for item in group["items"]["items"]:
                eid = item["episode_result_id"]
                r = read(root / "feedback" / eid[:2] / (eid + ".json.gz"), [])
                assert r["phase"] == "RACE" and r["episode_result_id"] == eid and r["task_id"] == item["item_id"]
                if r["termination_code"] != "placed_order":
                    continue
                assert r["query"] is None
                calls, messages = [], []
                for step in r["interaction"]:
                    calls.extend(step["calls"])
                    if step["shopper_message"] is not None:
                        call, = step["calls"]
                        q, = [v for v in call["args"].values() if isinstance(v, str)]
                        messages.append([len(calls) - 1, q, step["shopper_message"]])
                # Check all attempts of the eventual order tool, including relabeled final responses.
                attempts = [(i, f["observation"]) for i, f in enumerate(calls)
                            if f["tool_name"] == calls[-1]["tool_name"]]
                notices = [(i, v) for i, obs in attempts for v in obs.values() if isinstance(v, list)]
                if notices:
                    k, first = notices[0]
                    assert first == calls[k]["observation"]["refusal"] and k < len(calls) - 1
                    if len(notices) > 1:
                        assert len(notices) == 2 and notices[1] == (len(calls) - 1, first)
                result = "passed" if r["passed"] else r["failure_category"]
                yield dict(eid=eid, race=n, result=result, messages=messages,
                           order_positions=[i for i, _ in attempts], notices=notices)


def review(rows):
    assert len(rows) == len({r["eid"] for r in rows}) == 549
    messages = [(r, i, q, a) for r in rows for i, q, a in r["messages"]]
    answers = vocabulary([a for r, i, q, a in messages], ANSWERS)
    notes = [r for r in rows if r["notices"]]
    items = [s for r in notes for s in r["notices"][0][1]]
    labels = vocabulary(items, NOTICES)
    topics = {i: k for k, ids in TOPICS.items() for i in ids}
    assert sorted(i for ids in TOPICS.values() for i in ids) == list(range(1, len(labels) + 1))
    kinds = Counter()
    direct = []
    carry = Counter()
    for r, i, q, a in messages:
        price = PRICE.search(q) is not None
        if APPROVAL.search(q):
            kinds["approval_with_price" if price else "approval_without_numeric_price"] += 1
            reply = {127: "choice_delegated", 226: "repeat_request", 198: "simplify_request",
                     44: "acknowledgment"}[answers[a]]
            assert r["messages"][-1][0] == i and i < r["order_positions"][0]
            direct.append(dict(race=r["race"], eid=r["eid"], result=r["result"],
                               question_call=i + 1, order_calls=[v+1 for v in r["order_positions"]],
                               reply=reply, amount_stated=price, later_notice=bool(r["notices"])))
        elif price:
            kinds["price_acceptability" if "Is that fine?" in q else "price_statement"] += 1
            if answers[a] in (30, 229):
                carry[r["result"]] += 1
        elif PREFERENCE.fullmatch(q):
            kinds["property_question"] += 1
        elif "shall I send you the full price figure" in q:
            kinds["offer_to_send_price"] += 1
        else:
            kinds["other"] += 1
    assert len(direct) == len({x["eid"] for x in direct}) == 5
    assert len(answers) == 422 and len(messages) == 1381 and len(notes) == 65
    caution = [r for r in notes if any(labels[s] == 34 for s in r["notices"][0][1])]
    assert len(caution) == 1
    return dict(
        ordered_episodes=len(rows), shopper_messages=len(messages), unique_replies=len(answers),
        unique_agent_messages=len({q for r, i, q, a in messages}), message_types=kinds,
        approval_requests=direct, carry_on_after_amount=carry,
        notices=dict(episodes=len(notes), first_notice_fragments=len(items), unique_fragments=len(labels),
                     repeated_final_lists=sum(len(r["notices"]) == 2 for r in notes),
                     first_fragment_topics=Counter(topics[labels[s]] for s in items),
                     affected_episodes_by_topic=Counter(k for r in notes for k in
                        {topics[labels[s]] for s in r["notices"][0][1]}),
                     caution=[dict(eid=r["eid"], order_calls=[v+1 for v in r["order_positions"]],
                                   result=r["result"]) for r in caution]))


def reconcile(rows, archive):
    with gzip.open(archive, "rt") as fp:
        indexed = {r["eid"]: r for r in map(json.loads, fp) if r["hero"] and r["term"] == "placed_order"}
    assert len(indexed) == len(rows)
    for r in rows:
        other = indexed[r["eid"]]
        assert other["messages"] == r["messages"] and other["result"] == r["result"]
        assert [(i, data["refusal"]) for i, tool, data in other["notice"]] == r["notices"][:1]


if __name__ == "__main__":
    assert __debug__
    data = list(orders())
    if len(sys.argv) > 1:
        reconcile(data, sys.argv[1])
    print(json.dumps(review(data), indent=2, sort_keys=True))
