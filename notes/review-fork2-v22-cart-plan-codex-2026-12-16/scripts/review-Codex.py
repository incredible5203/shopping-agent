"""Probe changes to an ordinary positive review and an unresolved recommendation.
Run from private/oro with python3 -I -B. The local I9 store owns every order.
"""
import hashlib
from pathlib import Path
import runpy
import subprocess
import tempfile

checks = runpy.run_path("forks/fork_2/checks/v22_review_correction.py")
fixture = checks["FIXTURE"]
listing = fixture["LIB"]["listing"]
held, other = checks["COAT"], checks["OTHER"]


def test(module, client, mode, updated):
    wool = {"material": "wool", "color": "blue"}
    first = dict(listing(held, "Cardigans", 100, wool), title="Blue wool cardigan")
    second = dict(listing(other, "Cardigans", 120 if mode == "ok" else 75, wool),
                  title="Natural wool cardigan with pockets")
    if mode == "unknown":
        second.pop("in_stock")
    claim = {"ok": False, "problems": [f"{other} is a cheaper fitting cardigan than {held}."],
             "about": [""], "better": [other]}
    episode, store, prompts = checks["make_episode"](
        module, client, [first, second], [("cardigan", "Cardigans", 1, ["material: wool"])],
        [(held, 1)], {"ok": True} if mode == "ok" else claim)
    episode.items[0].pick = episode.brief["pick"] = "cheapest"
    episode.request = "Buy the cheapest wool cardigan."
    episode.check_cart()
    before = episode.check_key([held])
    if mode != "fresh":
        if updated:
            store.listings[other].update(in_stock=True, price=75)
        reply = episode.act(episode.roles["open"], {"item_id": other})
        episode.observe(episode.roles["open"], reply["observation"])
        assert episode.price_of(other) == store.listings[other]["price"]
        if updated:
            episode.judged_check = lambda *args: prompts.append(args[-1]) or claim
        episode.check_cart()
    after = episode.check_key([held])
    lines, owners = {held: 1}, {held: 1}
    better = episode.review_alternatives(lines, owners, [other])
    result = episode.review_objective(lines, owners, [other], better, True)
    bought = checks["checkout"](episode, store, "act")
    print(mode, "updated", updated, "same key", before == after, "checks", len(prompts),
          "visible", other in prompts[0], "objective", result["state"], "bought", bought,
          "store", store.calls)
    assert result["state"] == ("confirmed" if updated or mode == "fresh" else "unresolved")
    # Reproduce the historical result. A newly proven cheaper offer should
    # trigger reassessment before a purchase, just as in the fresh control.
    assert bought == (mode != "fresh") and len(prompts) == 1
    if bought:
        assert store.ended == ("bought", {held: 1})


with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp) / "agent.py"
    source = subprocess.check_output(["git", "show", "97b8f55bf:forks/fork_2/agent.py"])
    assert hashlib.sha256(source).hexdigest() == "59cc4d26b7713c2cfb1d27efab7fd61841fd1e759c872e85740979f051ee2b5e"
    path.write_bytes(source)
    for mode, updated in [("ok", False), ("ok", True), ("unknown", False), ("unknown", True), ("fresh", False)]:
        test(*fixture["load"](str(path)), mode, updated)
