"""Independent enumeration of the attainable optimum and tool-level controls for every fixture."""
from collections import Counter
import itertools
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).parent.resolve()))
from shop import Shop, cases, evaluate


def check(c):
    shop = Shop(c)
    offers = c["products"]
    assert len(offers) == len(shop.by_id)
    assert len({l["category"] for l in c["lines"]}) == len(c["lines"])
    assert "t-" + c["task"][2:] not in str(shop.episode())
    def send(tool, **kw):
        env = dict(step=len(shop.history)+1, action=dict(name=tool, args=kw))
        result = shop.respond(env)
        assert not result["replayed"] and shop.respond(env)["replayed"]
        assert result["observation"] == shop.respond(env)["observation"]
        return result["observation"]
    def eligible(line, offer):
        if line["category"] != offer["aisle_name"] or offer["stock_ok"] is not True:
            return False
        if not line["criterion"]:
            return True
        field = line["criterion"]["field"]
        value = (offer if field == "brand" else offer["facts"]).get(field)
        return isinstance(value, str) and value.strip().casefold() == line["criterion"]["value"].strip().casefold()
    choices = []
    for line in c["lines"]:
        page = send("find_goods", free_search_for=line["category"])
        ids = set()
        while True:
            ids.update(p["id"] for p in page["listings_set"])
            if not page["further"]:
                break
            page = send("find_goods", free_search_for=line["category"], token_token=page["further"])
        valid = [p for p in offers if eligible(line, p)]
        assert valid and all(p["id"] in ids for p in valid), (c["task"], line)
        choices.append(valid)
    combos = sorted((sum(p["price"]*l["qty"] for p, l in zip(combo, c["lines"])),
                     tuple(p["id"] for p in combo)) for combo in itertools.product(*choices))
    cost, selected = combos[0]
    assert (cost > c["budget"]) == (c["mode"] == "decline")
    if cost > c["budget"]:
        send("decline")
        assert shop.verdict() == "correct_decline"
        assert evaluate(c, "order", {selected[0]:c["lines"][0]["qty"]}, True, True, False) == "over_budget"
        return
    assert evaluate(c, "decline", {}, False, False, False) == "false_decline"
    if c["hidden"] is not None:
        fact = c["lines"][c["hidden"]]["criterion"]
        answer = send("contact_customer", note_text="Which "+fact["field"]+" do you want?")
        assert fact["value"] in answer["value"]
    for pid, line in zip(selected, c["lines"]):
        assert send("detail_product", chosen_item_id=pid)["id"] == pid
        send("put_quantity", article=pid, verb_type="plus", count_needed=line["qty"])
    assert send("trolley_contents")["grand_total_cost"] == cost
    if c["approval"]:
        assert evaluate(c, "order", shop.cart, True, False, False) == "approval_missing"
        send("contact_customer", note_text="Do you approve this basket?")
        assert shop.consent
        send("put_quantity", article=selected[0], verb_type="discard", count_needed=1)
        assert not shop.consent
        send("put_quantity", article=selected[0], verb_type="plus", count_needed=1)
        send("contact_customer", note_text="May I check out now?")
    if c["hidden"] is not None:
        assert evaluate(c, "order", shop.cart, False, True, False) == "question_missing"
    assert evaluate(c, "order", shop.cart, True, True, True) == "message_limit"
    send("submit_purchase")
    assert shop.verdict() == "correct_order"
    wrong = Counter(shop.cart)
    wrong[selected[0]] += 1
    assert not evaluate(c, "order", wrong, True, True, False).startswith("correct_")


if __name__ == "__main__":
    data = cases()
    for c in data:
        check(c)
    assert Counter(c["mode"] for c in data).most_common()[-1][1] == 90
    print(len(data), "cases with independent optimal baskets, process and decline checks passed")
