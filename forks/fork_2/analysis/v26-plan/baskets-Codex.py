"""Offline fork_2 v26 planning probes. Run python3 -IB from private/oro.

Arguments are v24 and v25 paid roots. Only candidate() produces a disposable
source string. Every model request must match an archived request exactly.
The replica grade and historical purchases remain outside the selector.
"""
from collections import Counter
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import sys
import tempfile

F = Path(__file__).resolve().parents[2]
B = F / "analysis/v25-paid"
old = runpy.run_path(str(B / "disclosure-Codex.py"))
R, FIX, judge = old["OLD"], old["FIX"], old["JUDGE"]
LIB = R["LIB"]
ROOTS = {v: Path(f"../../local-runs/fork2-v{v}-2026-12-17/paid") for v in (24, 25)}
CASES = [("K6", "a38"), ("smoke-basket", "b47"), ("smoke-basket", "56b")]
CONTROLS = [("KE6", prefix) for prefix in ("004", "56b", "a38")]


def candidate(source):
    """Planning arm only. Shared ending tools must explicitly resolve to decline."""
    forced = "                reply = self.act(refuse, args)\n"
    called = "        if not self.env.kept:\n            self.env.foresee(self.views_ahead(calls, index, name, args))\n"
    assert source.count(forced) == source.count(called) == 1
    method = """    @_soft(False)
    def last_compare(self):
        if (len(self.items)<2 or self.process or self.chosen or self.held or self.refusal_stands()
                or self.buys or self.failed_edits or self.refused_orders or self.pending_write
                or self.checkout_pending or self.checkout_quote_pending or self.checkout_quote_start is not None
                or self.broke or not self.read_room() or self.left()<self.finish_keep()+1
                or not self.roles.get('compare') or not self.compare_target() or self.compare_bare()
                or getattr(self,'last_compared',False) or any(t.qty!=1 for t in self.items)):
            return False
        missing, held = self.unheld_items(), self.held_cart()
        if len(missing)!=1 or len(held)!=len(self.items)-1 or any(q!=1 for q in held.values()):
            return False
        n = missing[0]
        cap = self.price_cap(n)
        if not cap or self.proven_candidates(n):
            return False
        ids = [i for i in self.named_ids(n) if i not in held and i not in self.full and i not in self.opened
               and self.rows[i].get(self.stock_key) is True and self.buyable(i) and 0<(self.price_of(i) or 0)<=cap]
        ids = ids[:min(4,self.compare_room())]
        if len(ids)<2:
            return False
        self.last_compared = True
        if not self.open_rows(ids) or not self.read_room() or self.pending_write or self.checkout_pending or self.checkout_quote_pending:
            return False
        picks = self.proven_basket()
        if not picks or not held.items()<=picks.items() or len(picks)!=len(held)+1:
            return False
        new, = picks.keys()-held.keys()
        if (new not in ids or new not in self.proven_candidates(n) or not self.assignments_fit(picks)
                or self.plan_holds(picks) or self.spending_hold(picks) or len(self.cart_calls(picks,[]) or [])!=1
                or self.left()<self.end_keep()+2):
            return False
        return self.order_proven('last comparison')

"""
    pos = source.index("    def decline_now(self, refuse):")
    text = source[:pos] + method + source[pos:]
    text = text.replace(forced, """                if self.is_refuse(refuse,args) and self.last_compare():
                    return ''
""" + forced)
    return text.replace(called, """        if self.is_refuse(name,args) and self.last_compare():
            return 'Decline not sent. Checked out the completed basket. [episode finished]'
""" + called)


def manifest(ver):
    return json.loads((F / f"analysis/v{ver}-paid/results-Codex.json").read_bytes())


def data(ver, cell, pref):
    folder = ROOTS[ver] / f"{cell}-v{ver}-s0"
    hashes = manifest(ver)["cells"][cell][f"v{ver}"]["records_sha256"]
    for name, digest in hashes.items():
        assert sha256((folder / name).read_bytes()).hexdigest() == digest, name
    path, = (folder / "worlds").glob("X0-t-" + pref + "*.json")
    disk = json.loads(path.read_bytes())
    with (folder / "calls.jsonl").open() as stream:
        rows = [r for r in map(json.loads, stream) if r["episode"] == "X0:" + disk["task"]]
    reply = next(q["response"]["choices"][0]["message"]["content"] for q in rows
                 if "You prepare a shopping task" in str(q["request"]["messages"]))
    with (folder / "episodes.jsonl").open() as stream:
        episode, = [e for e in map(json.loads, stream) if e["task"] == disk["task"]]
    return disk, json.loads(reply), episode, rows


def replay(ver, disk, ep, rows, path, clock, intervention=None, staged=False):
    if clock == "provider estimate":
        helper = LIB["timed_helper"]({ver: path})
        end = rows[-1]
        helper["run"].__globals__["completed_at"] = [
            ep["wall_seconds"] - end["elapsed"] + row["elapsed"]
            - (end["response"]["created"] - row["response"]["created"]) for row in rows]
    else:
        helper = runpy.run_path(str(LIB["HELPER"]))
        helper["PATHS"][ver] = path
    LIB["offline"].configure_world(helper, disk)
    mod = helper["module_for"](ver)
    helper["run"].__globals__["module_for"] = lambda _: mod
    cls = mod.Loom
    original = cls.act
    seen = []

    def capture(agent):
        if not seen:
            proxy = mod._env
            assert proxy.world.calls == disk["calls"][:-1]
            assert proxy.world.canonical_observations == disk["canonical_observations"][:-1]
            assert proxy.index == len(rows)
            assert agent.held_cart() == dict(judge.cart_signature(proxy.world.trolley))
            seen.append((agent, proxy.world, state(agent)))
            if intervention:
                cls.act = original
                intervention(agent, proxy.world)
                raise helper["StopReplay"]()
    def observe(agent, name, args):
        if agent.is_refuse(name, args):
            capture(agent)
        return original(agent, name, args)

    if staged:
        original_compare = cls.last_compare
        original_carry = cls.carry_out

        def compare(agent):
            capture(agent)
            return original_compare(agent)

        def carry(agent, calls, index, name, args, *rest):
            result = original_carry(agent, calls, index, name, args, *rest)
            if agent.is_refuse(name, args):
                agent.probe_ending_text = result
            return result

        cls.last_compare, cls.carry_out = compare, carry
    cls.act = observe
    result, actions = LIB["replay"](helper, ver, rows, ep)
    if not seen and not staged:
        return None
    assert "first_change" not in result and result["matched_calls"] == len(rows), result.get("first_change")
    if not staged and not intervention:
        assert result["same"] and actions == disk["calls"]
    return seen[0]


def strict(ver, disk, brief, ep, rows, intervention=None, path=None, clock=None):
    """Match the native trace first. A callback runs at the actual refusal boundary."""
    source = F / f"agent_v{ver}.py"
    if clock is None:
        for tick in ("scaled", "provider estimate"):
            if native := replay(ver, disk, ep, rows, source, tick):
                clock = tick
                break
        assert clock
        if path is None and not intervention:
            return clock, native
    return clock, replay(ver, disk, ep, rows, path or source, clock, intervention, path is not None)


def state(a):
    return dict(steps_left=a.left(), read_room=a.read_room(), compare_room=a.compare_room(),
                finish_keep=a.finish_keep(), tail=a.tail(), elapsed_estimate_s=round(a.clock(), 3),
                model_room_s=round(a.model_room(), 3), spend_usd=round(a.cost, 9),
                spend_hard_usd=round(a.limits.spend_hard, 9), contacts=[a.msg_used, a.msg_limit],
                choices_due=len(a.choice_due()), process_steps=len(a.process), held=a.held_cart(),
                quantities=[i.qty for i in a.items], missing=a.unheld_items(), pending_write=a.pending_write,
                pending_checkout=bool(a.checkout_pending or a.checkout_quote_pending), buys=a.buys,
                failed_edits=a.failed_edits, refused_orders=len(a.refused_orders))


def grade(g):
    cats = [p["category"] for p in g["parts"]]
    return dict(ordered=g["ordered"], complete=g["complete"], covered=g["items_covered"],
                correct=cats.count("correct"), categories=cats, extra_lines=g["extra_lines"])


def setup(disk, brief):
    """Reconstruct observations for an isolated field test. No timing or inference claim."""
    tasks = disk["task"].split("+")
    w = judge.ReplicaBasket(tasks, variants=tuple(disk["variants"]))
    module, client = FIX["load"](str(F / "agent_v25.py"))
    FIX["install"](client, w)
    a = module.Loom(w.episode())
    a.no_credit, a.request = True, w.query
    a.chat = [dict(role="system", content="guide"), dict(role="user", content=w.query)]
    a.ask_brief = lambda: deepcopy(brief)
    a.read_request()
    a.price_key, a.stock_key = ("list_price", "in_stock") if len(tasks) == 6 else ("price", "stock_ok")
    for k, cmd in enumerate(disk["calls"][:-1], 1):
        w.respond({"step": k, "action": cmd})
        a.env.step = k
        seen = a.unspelled(cmd["name"], w.observations[-1])
        a.absorb(seen)
        if cmd["name"] == a.roles["cart"]:
            assert a.note_cart(cmd["name"], cmd["args"], seen)
        if cmd["name"] == a.roles["ask"]:
            a.msg_used += 1
    assert w.canonical_observations == disk["canonical_observations"][:-1]
    assert w.canonical_calls == disk["canonical_calls"][:-1]
    assert a.held_cart() == dict(judge.cart_signature(w.trolley))
    return w, a


def bypass(disk, brief):
    w, a = setup(disk, brief)
    faults = []
    buy = a.roles["buy"]
    cmd = dict(name=buy, args=a.order_args(buy, faults))
    assert not faults and a.is_buy(**cmd)
    original = dict(assignment_fits=a.assignments_fit(a.held_cart()), choices_due=len(a.choice_due()),
                    missing=a.unheld_items(), faults=a.line_faults(False))
    # Negative control only. Ask the local simulator what its transport accepts.
    w.respond(dict(step=len(w.calls) + 1, action=cmd))
    g = grade(w.basket_verdict())
    assert g["ordered"] and not g["complete"] and "missing" in g["categories"]
    assert not original["assignment_fits"] and not a.model_rows
    return dict(pre=original, bypassed_agent=g)


def sugar(disk, brief):
    results = {}
    for trial in ("recorded", "field", "axis", "both"):
        modified = deepcopy(brief)
        assert modified["items"][3]["musts"] == ["sugar: sugar free"]
        if trial in ("field", "both"):
            modified["items"][3]["musts"] = ["dietary: sugar free"]
        if trial in ("axis", "both"):
            modified["process"][0]["step"] = "Tell the shopper which pack type options the cola shelf offers before choosing"
        w, a = setup(disk, modified)
        before = len(w.calls)
        count = len(a.proven_candidates(4))
        offered = a.offer_choices()
        due = bool(a.choice_due())
        a.order_proven("probe")
        g = grade(w.basket_verdict())
        assert not a.model_rows
        results[trial] = dict(candidates=count, offer_accepted_by_agent=offered, choice_still_due=due,
                              messages=w.messages, hearing=w.hearing(3), grade=g,
                              actions=[call["name"] for call in w.canonical_calls[before:]])
    assert not results["recorded"]["grade"]["ordered"] and not results["axis"]["grade"]["ordered"]
    assert results["field"]["grade"]["categories"][-1] == "needs_not_found"
    assert results["field"]["hearing"]["heard"] == 0 and not results["field"]["choice_still_due"]
    assert results["both"]["hearing"]["heard"] == 1 and results["both"]["grade"]["complete"]
    return results


def examine(case, path):
    records = data(25, *case)
    disk, brief, ep, rows = records
    clock, (base, before, state0) = strict(25, *records)
    _, (test, after, state1) = strict(25, *records, clock=clock, path=path)
    assert state0 == state1
    assert before.messages == after.messages and base.cost == test.cost and base.calls == test.calls
    suffix = after.canonical_calls[len(disk["calls"])-1:]
    report = dict(cell=case[0], task=disk["task"], clock=clock, matched_requests=len(rows),
                  matched_store_prefix=len(disk["calls"])-1, pre_decline=state0,
                  v25=grade(before.basket_verdict()), proposed=grade(after.basket_verdict()),
                  suffix=suffix, additional_model_calls=test.calls-base.calls,
                  additional_contacts=len(after.messages)-len(before.messages))
    if case in CASES:
        v24, _, old_ep, _ = data(24, *case)
        report.update(v24=grade(old_ep["verdict"]["details"][0]), v24_steps=len(v24["calls"]),
                      bypass=bypass(disk, brief))
    if case in CASES[:2]:
        assert [x["name"] for x in suffix] == ["contrast_products", "put_quantity", "submit_purchase"]
        assert test.buys == 1 and len(after.orders) == 1 and not after.declines
        assert not any(e.get("kind") == "forced_refuse" for e in test.trace)
        reply = getattr(test, "probe_ending_text", None)
        assert (reply is None if case == CASES[0] else reply and "Checked out" in reply and "failed" not in reply)
        report.update(carry_out_text=reply, forced_refusal_logged=False)
        assert report["proposed"]["complete"] and report["proposed"]["correct"] == len(test.items)
        assert not report["proposed"]["extra_lines"]
        cart = dict(judge.cart_signature(after.trolley))
        assert state0["held"].items() <= cart.items() and sum(cart.values()) == len(test.items)
        assert all(q == 1 for q in cart.values()) and test.assignments_fit(cart)
        missing, = state0["missing"]
        report.update(proven_before=base.proven_candidates(missing), proven_after=test.proven_candidates(missing),
                      final_cart=cart, steps_after=test.left())
    else:
        assert after.calls == disk["calls"] and after.canonical_observations == disk["canonical_observations"]
        assert report["v25"] == report["proposed"] and test.buys == base.buys
    if case == CASES[-1]:
        report["reconstructed_sugar"] = sugar(disk, brief)
    return report


def main():
    os.environ["REPLICA_SHOPPER_SEED"] = "0"
    if len(sys.argv) > 1:
        ROOTS[24], ROOTS[25] = map(Path, sys.argv[1:])
    for ver in ROOTS:
        raw = (F / f"agent_v{ver}.py").read_bytes()
        assert sha256(raw).hexdigest() == manifest(ver)["manifest"]["hashes"][f"v{ver}"]
    with tempfile.TemporaryDirectory() as td:
        path = Path(td) / "comparison.py"
        path.write_text(candidate(raw.decode()))
        rows = [examine(case, path) for case in CASES + CONTROLS]
        assert len(rows) == sum(not ep["orders"] for cell in ("K6", "smoke-basket", "KE6")
                                for ep in map(json.loads, (ROOTS[25] / (cell+"-v25-s0") / "episodes.jsonl").read_text().splitlines()))
        return dict(scope="All six v25 basket declines on seed 0. No new model requests.",
                    guard="Only agent-observed shelf order, current stock, price and learned comparison width select rows.",
                    caveats=["Wall estimates reconstruct model timing. Store latency after the branch is unmeasured.",
                             "The forced incomplete order is a simulator-only negative control.",
                             "Sugar trials reuse observations and a fresh clock. The named axis is a diagnostic hint.",
                             "These selected cases do not estimate future reward, safety or provider behavior."],
                    proposed_sha256=sha256(path.read_bytes()).hexdigest(), bytes=path.stat().st_size,
                    bytes_added=path.stat().st_size-len(raw), cases=rows)


if __name__ == "__main__":
    print(json.dumps(main(), indent=2))
