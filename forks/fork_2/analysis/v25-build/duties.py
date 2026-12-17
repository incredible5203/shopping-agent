"""Offline v25 process and order checks. Run from private/oro with a source and optionally --records PAID."""
import argparse
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import sys

FORK = Path("forks/fork_2").resolve()
FIX = runpy.run_path(str(FORK / "checks/v23_choice.py"), run_name="fixture")
F = FIX["F"]
ASK = "Ask me what you need and I'll answer plainly."
PERMIT = "Ask the shopper for any details needed to choose"
APPROVE = FIX["YES"]
BLUE, BROWN = FIX["BLUE"], FIX["BROWN"]
SHELF = "Tell me what the shelf offers in all available colors."


def setup(agent, request, duties, answers, *, approval=False, limit=3, products=("cardigan",), steps=22):
    rows = F["LIB"]["CARDS"] + [F["LIB"]["listing"]("p-h0000" + str(i), "Hoodies", 900 + i,
                                                {"color": c, "material": "cotton"})
                               for i, c in enumerate(("red", "green"), 1) if "hoodie" in products]
    store = F["Store"](rows, replies=list(answers))
    ep = F["episode"](*agent, store, [], steps=steps)
    process = [dict(when="choose", step=s, messages=1) for s in duties]
    if approval:
        request += " " + APPROVE
        process.append(dict(when="order", step=APPROVE, messages=1))
    items = [dict(name=n, shelf={"cardigan": "Cardigans", "hoodie": "Hoodies"}[n], quantity=1, musts=[])
             for n in products]
    brief = dict(ep.brief, process=process, items=items, messages=limit, budget=4000,
                 budget_scope="total", budget_unit="US cents")
    ep.request = request
    ep.chat = [dict(role="system", content="guide"), dict(role="user", content=request)]
    ep.ask_brief = lambda: deepcopy(brief)
    ep.read_request()
    assert [i.name for i in ep.items] == list(products)
    return ep, store


def archives(agent, root):
    os.environ["REPLICA_SHOPPER_SEED"] = "0"
    base = runpy.run_path(str(FORK / "analysis/v24-paid/diagnose-Codex.py"))
    judge = base["judge"]
    mod, client = agent
    for cell, prefix in [("AE", 4), ("smoke-single", 26), ("smoke-basket", 14), ("K6", 24), ("KE6", 24)]:
        single = cell in ("AE", "smoke-single")
        task = "t-fa3dff6e42" if single else "t-56b3551396+"
        record, disk, rows = next(e for e in base["load"](root / (cell + "-v24-s0")) if e[0]["task"].startswith(task))
        tasks = record["task"].split("+")
        variants = tuple(disk["variants"])
        world = (judge.RW.ReplicaWorld(tasks[0], search="observed", variants=variants) if single
                 else judge.ReplicaBasket(tasks, variants=variants))
        brief = next(json.loads(r["response"]["choices"][0]["message"]["content"]) for r in rows
                     if '"process"' in str(r["response"]["choices"][0]["message"]["content"]))
        assert any(world.query in m["content"] for r in rows[:3] for m in r["request"]["messages"])
        for index, call in enumerate(disk["calls"][:prefix], 1):
            world.respond({"step": index, "action": call})
        assert world.canonical_calls == disk["canonical_calls"][:prefix]
        assert world.canonical_observations == disk["canonical_observations"][:prefix]
        F["install"](client, world)
        ep = mod.Loom(world.episode())
        ep.no_credit, ep.request = True, world.query
        ep.chat = [dict(role="system", content="guide"), dict(role="user", content=ep.request)]
        ep.ask_brief = lambda: deepcopy(brief)
        ep.read_request()
        ep.price_key, ep.stock_key = ("list_price", "in_stock") if cell in ("K6", "KE6") else ("price", "stock_ok")
        for call, obs in zip(world.calls, world.observations, strict=True):
            ep.absorb(ep.unspelled(call["name"], obs))
        ep.env.step = prefix
        before = len(ep.choice_due())
        interview = None
        if single:
            candidates = ep.proven_candidates(1)
            assert candidates
            # The fixture proxy returns a local 503 for inference. No saved continuation is supplied.
            free = ep.msgs_free()
            started = bool(ep.interview())
            sent = len(world.messages)
            interview = dict(started=started, free_before=free, delivered=sent,
                             limit=ep.msg_limit, offline_model_attempts=len(ep.model_rows))
            allowed = ep.run_cart({candidates[0]: 1}, [], 1)
            new = [c["name"] for c in world.canonical_calls[prefix:]]
            ok = (not before and ep.asked and started and 0 < sent <= free <= ep.msg_limit
                  and sent == ep.msg_used == new.count("contact_customer")
                  and allowed and new.count("put_quantity") == 1 and new[-1] == "put_quantity")
        else:
            allowed = ep.offer_choices() and ep.offer_choices()
            ok = (before == 1 and allowed and not ep.choice_due() and len(world.messages) == 1 and
                  world.routed == [tasks[3]] and "pack type" in world.messages[0] and
                  world.messages[0].count("?") == 1 and ep.msgs_free() == 2 and
                  (not disk["messages"] or world.messages == disk["messages"][:1]))
        assert not ep.cost and all(row["status"] == 503 for row in ep.model_rows)
        assert ep.calls <= ep.limits.all_calls and ep.step <= ep.max_steps and ep.msg_used <= ep.msg_limit
        yield dict(case="recorded " + cell, passed=bool(ok), prefix=prefix, due=before,
                   brief=brief["process"], messages=world.messages, interview=interview,
                   calls=[c["name"] for c in world.canonical_calls[prefix:]], allowed=allowed)


def transactions(agent):
    plain = "Ask me which color I prefer before choosing."
    display = "Show the color options and ask me which color I prefer before choosing."
    notice = "Tell me about the color options."
    unrelated = "Today is sunny."
    blue = "Blue please."
    yes = "Yes, proceed."
    mixed = ASK + " But wait for my choice of color."
    rows = [
        # Original customer text, summarized duty, shopper replies, contact limit, order approval, expected order.
        ("permission plus last approval", ASK, PERMIT, [yes], 1, True, BROWN),
        ("optional no contacts", ASK, PERMIT, [], 0, False, BROWN),
        ("optional cannot waive approval", ASK, PERMIT, [], 0, True, None),
        ("optional approval refused", ASK, PERMIT, ["No, cancel."], 1, True, None),
        ("mixed approval only", mixed, PERMIT, [yes], 1, True, None),
        ("explicit combined", plain, plain, [blue, yes], 2, True, BLUE),
        ("two duties one contact", plain, plain, [blue], 1, True, None),
        ("approval cannot pay for choice", plain, plain, [yes, yes], 2, True, None),
        ("choice cannot pay for approval", plain, plain, [blue, "No, cancel."], 2, True, None),
        ("delivery failed", notice, notice, [F["DELIVERY_FAIL"]], 1, False, None),
        ("delegation", plain, plain, ["You decide."], 1, False, BROWN),
        ("conditional", plain, plain, ["Blue, but only if cotton."], 2, False, None),
        ("deferred", plain, plain, ["Let me think about blue."], 3, False, None),
        ("disclosure only", notice, notice, [unrelated], 1, False, BROWN),
        ("disclosure then approval", notice, notice, [unrelated, yes], 2, True, BROWN),
        ("explicit selection lost in brief", "Show the color options and let me make the choice.", notice,
         [unrelated], 1, False, None),
        ("separate binding clause", notice + " I will choose the color myself.", notice,
         [unrelated], 2, False, None),
        ("selection with unrelated reply", "Tell me the color options and wait for my decision.",
         "Tell me the color options and wait for my decision.", [unrelated], 1, False, None),
        ("explicit selection with answer", "Tell me the color options and wait for my decision.",
         "Tell me the color options and wait for my decision.", [blue], 1, False, BLUE),
    ]
    for name, text, summary, answers, contacts, order, expected in rows:
        ep, store = setup(agent, "Buy one cardigan. " + text, [summary], answers, approval=order, limit=contacts)
        initial = ep.tail()
        ep.finish()
        state, lines = store.ended or ("unfinished", {})
        if expected:
            ok = state == "bought" and lines == {expected: 1} and ep.buys == 1
            if order:
                ok &= bool(store.messages) and "Shall I go ahead?" in store.messages[-1]
            if text != ASK:
                ok &= bool(store.messages) and all(c in store.messages[0] for c in ("brown", "blue"))
        else:
            ok = state == "declined" and not ep.buys
            if not order or name in ("mixed approval only", "two duties one contact", "approval cannot pay for choice"):
                ok &= not store.writes
        yield dict(case=name, passed=bool(ok and len(store.messages) <= contacts), expected=expected,
                   state=state, initial_tail=initial, messages=store.messages, lines=lines)
    for name, duty, shown, answer, expected, count in [
        ("prior answer, no display required", plain, False, blue, BLUE, 1),
        ("prior answer, display required", display, False, blue, BROWN, 2),
        ("prior partial display", display, "blue", blue, BROWN, 2),
        ("prior complete display", display, "brown, blue", blue, BLUE, 1),
        ("ordinal after current options", display, "brown, blue", "Second please.", BLUE, 1),
    ]:
        ep, store = setup(agent, "Buy one cardigan. " + duty, [duty], [answer, "Brown please."], limit=2)
        prompt = (f"I see color listed as {shown}. " if shown else "") + "What color would you like for the cardigan?"
        assert ep.send([(1, "color", prompt)], floor=1)
        ep.finish()
        ok = store.ended == ("bought", {expected: 1}) and len(store.messages) == count
        if duty == display:
            ok &= all(c in store.messages[-1] for c in ("brown", "blue"))
        yield dict(case=name, passed=ok, messages=store.messages, expected=expected, outcome=store.ended)


def scope(agent):
    # Both categories have two valid listings, so the existing one-per-item group fallback cannot silently pass.
    summary = "Tell the shopper what the shelf offers in all available colors."
    hoodie = "I need a hoodie. " + SHELF
    pair = ("cardigan", "hoodie")
    cases = [
        ("second subject", "Buy one cardigan. Also, " + hoodie, summary, pair, "hoodie"),
        ("second subject without Also", "Buy one cardigan. " + hoodie, summary, pair, "hoodie"),
        ("reordered items", "Buy one cardigan. Also, " + hoodie, summary, pair[::-1], "hoodie"),
        ("first subject", hoodie + " Also, buy one cardigan.", summary, pair, "hoodie"),
        ("subject in duty", "Buy one hoodie and a cardigan. Tell me what the hoodie shelf offers in all available colors.",
         summary, pair, "hoodie"),
        ("named subject control", "Buy a hoodie and a cardigan. Tell me what the hoodie shelf offers.",
         "Tell the shopper what the hoodie shelf offers.", pair, "hoodie"),
        ("collective", "Buy one cardigan. Also, I need a hoodie. Tell me what the shelf offers for both products.",
         summary, pair, None),
        ("ambiguous", "Buy a hoodie and a cardigan. " + SHELF, summary, pair, None),
        ("no subject", "Buy one cardigan. Also, I need a hoodie. Also, " + SHELF, summary, pair, None),
    ]
    for name, text, step, products, expected in cases:
        ep, store = setup(agent, text, [step], ["Green please."], products=products)
        allowed = ep.offer_choices()
        if expected:
            ok = (allowed and not ep.choice_due() and ep.offer_choices() and len(store.messages) == 1 and
                  all(k in store.messages[0] for k in ("green", "red", expected)) and
                  "color: green" in ep.items[products.index(expected)].told and
                  not ep.items[products.index("cardigan")].told)
        else:
            ok = not allowed and bool(ep.choice_due()) and not store.messages and not ep.buys and not store.writes
        yield dict(case=name, passed=bool(ok), expected=expected, allowed=allowed, messages=store.messages)


def interactions(agent):
    notice = "Tell me about the color options."
    prefix = "Buy one cardigan. "
    # A lossy generic question in the brief must not erase a separate raw instruction.
    for requirement in (
        "Don't order without my approval.",
        "Please confirm with me before ordering.",
        "Don't buy anything without my consent.",
        "Show me alternatives before buying.",
        "I need to approve the basket first.",
        "I need to see the alternatives first.",
        "Let me make the decision.",
        "Order only after I agree.",
        "Before purchase, show me your recommendation.",
        "Please ask about the color before buying.",
    ):
        ep, store = setup(agent, prefix + ASK + " " + requirement, [PERMIT], [], limit=0)
        ep.finish()
        ok = store.ended == ("declined", {}) and not store.messages and not ep.buys
        yield dict(case="omitted duty " + requirement, passed=bool(ok), outcome=store.ended)
    mixed = prefix + ASK + " Show me the color options and let me decide."
    for name, summary, answers, allowed in [
        ("choice and approval", notice, ["Blue please.", "Yes, proceed."], True),
        ("approval cannot fill omitted selection", PERMIT, ["Yes, proceed."], False),
        ("purchase canceled after selection", notice, ["Blue please.", "Cancel the order."], False),
        ("explicit silence before approval", notice, [F["DELIVERY_FAIL"], "Yes, proceed."], False),
    ]:
        ep, store = setup(agent, mixed, [summary], answers, approval=True, limit=2)
        ep.finish()
        if allowed:
            ok = (store.ended == ("bought", {BLUE: 1}) and len(store.messages) == 2 and
                  "color" in store.messages[0] and "Shall I go ahead?" in store.messages[1])
        else:
            ok = store.ended == ("declined", {}) and not ep.buys
        yield dict(case=name, passed=bool(ok), messages=store.messages, outcome=store.ended)
    for name, suffix, binding in [
        ("approval after disclosure", "Then wait for my permission before checkout.", False),
        ("collection time", "I can pick it up on Saturday.", False),
        ("contracted decision", "I'll choose the color myself.", True),
        ("selection against terse summary", "You must allow me to choose the color.", True),
    ]:
        ep, store = setup(agent, prefix + notice + " " + suffix, [notice],
                          ["Today is sunny.", "Yes, proceed."], limit=2, approval=True)
        ep.finish()
        if binding:
            ok = store.ended == ("declined", {}) and not store.writes and not ep.buys
        else:
            ok = (store.ended == ("bought", {BROWN: 1}) and len(store.messages) == 2 and
                  "Shall I go ahead?" in store.messages[1])
        yield dict(case=name, passed=bool(ok), messages=store.messages, outcome=store.ended)

    duty = "Show the color options and ask me which color I prefer before choosing."
    for name, prior, reply, limit in [
        ("changed order of options", "blue, brown", "Second please.", 2),
        ("changed options, no further message", "blue, brown", "Second please.", 1),
    ]:
        ep, store = setup(agent, prefix + duty, [duty], [reply, "Blue please."], limit=limit)
        assert ep.send([(1, "color", f"I see color listed as {prior}. What color would you like for the cardigan?")],
                       floor=1)
        ep.finish()
        if limit == 2:
            ok = (len(store.messages) == 2 and "brown, blue" in store.messages[1] and
                  store.ended == ("bought", {BLUE: 1}))
        else:
            ok = store.ended == ("declined", {}) and not store.writes and not ep.buys
        yield dict(case=name, passed=ok, messages=store.messages, outcome=store.ended)

    pair = ("cardigan", "hoodie")
    left = prefix + notice + " Also, buy one hoodie. "
    for count in (1, 2):
        ep, store = setup(agent, left + notice, [notice] * count, ["Blue please.", "Green please."],
                          products=pair, limit=2)
        allowed = ep.offer_choices() and ep.offer_choices()
        ok = (allowed and not ep.choice_due() and len(store.messages) == 2 and
              "color: blue" in ep.items[0].told and "color: green" in ep.items[1].told)
        yield dict(case=f"identical wording for two items, {count} brief entries", passed=bool(ok),
                   messages=store.messages, allowed=allowed)
    named = [f"Tell me about the {item} color options." for item in pair]
    raw = prefix + named[0] + " Also, buy one hoodie. " + named[1]
    for name, suffix, answers, allowed_expected in [
        ("named color notices", "", ["Blue please.", "Green please."], True),
        ("only second answer required", " I will choose the hoodie color myself.",
         ["Today is sunny.", "Green please."], True),
        ("second answer missing", " I will choose the hoodie color myself.",
         ["Today is sunny.", "Today is sunny."], False),
    ]:
        ep, store = setup(agent, raw + suffix, named, answers, products=pair, limit=2)
        allowed = ep.offer_choices()
        ok = (allowed == allowed_expected and len(store.messages) == 2 and
              all(item in msg for item, msg in zip(pair, store.messages, strict=True)))
        if allowed_expected:
            ok &= (not ep.choice_due() and "color: green" in ep.items[1].told and
                   (bool(suffix) or "color: blue" in ep.items[0].told))
        else:
            ok &= bool(ep.choice_due()) and not store.writes and not ep.buys
        yield dict(case=name, passed=bool(ok), messages=store.messages, allowed=allowed)
    for name, text, step in [
        ("collective all", "Tell me the color options for all of them.", notice),
        ("collective basket", "Tell me the color options for the entire basket.", notice),
        ("conflicting explicit owner", "Tell me the hoodie color options.", "Tell me the cardigan color options."),
    ]:
        ep, store = setup(agent, prefix + "Also, buy one hoodie. " + text, [step],
                          ["Blue please.", "Green please."], products=pair, limit=2)
        allowed = ep.offer_choices()
        unresolved = not allowed and bool(ep.choice_due()) and not ep.buys and not store.writes
        named = {product for product in pair if any(product in msg for msg in store.messages)}
        expected = {"hoodie"} if name == "conflicting explicit owner" else set(pair)
        ok = unresolved or (allowed and named == expected)
        yield dict(case=name, passed=bool(ok), messages=store.messages, allowed=allowed)

    fields = [notice, "Show me the available material options."]
    ep, store = setup(agent, left + fields[1], fields, ["Blue please.", "Cotton please."], products=pair, limit=2)
    allowed = ep.offer_choices()
    ok = (allowed and len(store.messages) == 2 and "color" in store.messages[0] and "cardigan" in store.messages[0]
          and "material" in store.messages[1] and "hoodie" in store.messages[1] and not ep.choice_due())
    yield dict(case="different attributes on two products", passed=bool(ok), messages=store.messages, allowed=allowed)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--records", type=Path)
    parser.add_argument("--require", action="store_true", help="Fail if any requested behavior is missing.")
    args = parser.parse_args()
    agent = F["load"](str(args.source.resolve()))
    rows = [*transactions(agent), *scope(agent), *interactions(agent)]
    if args.records:
        rows.extend(archives(agent, args.records))
    failed = [r["case"] for r in rows if not r["passed"]]
    print(json.dumps(dict(source=sha256(args.source.read_bytes()).hexdigest(), passed=len(rows)-len(failed),
                          cases=len(rows), failed=failed, results=rows), indent=2))
    if args.require and failed:
        sys.exit(1)
