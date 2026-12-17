"""Replay and controlled checkout handoff trials. All paths refer to offline stores."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import itertools
import json
import runpy
import sys
import tempfile


HERE = Path(__file__).resolve().parent
FORK = HERE.parents[1]
BASE = FORK / "agent_v27.py"
PIN = "0a2813d4f4967f5ee85071af0353de5f6c1bc0c7d23c7b56783772a17565c940"
LOCAL = runpy.run_path(str(HERE.parent / "v25-build/local_tests.py"))
RECOVERY = runpy.run_path(str(HERE.parent / "v24-plan/recovery_frontier.py"))
ROUTES = LOCAL["ROUTES"]
BLUE = LOCAL["BLUE"]


def trial(source: str, mode="two") -> str:
    needle = "if (self.left()==1 and not (self.pending_write"
    assert source.count(needle) == 1
    if mode == "base":
        return source
    if mode == "blind":
        before = "if last==(self.loop_calls,key):"
        assert source.count(before) == 1
        source = source.replace(before, "if last and last[0]==self.loop_calls:")
        mode = "all"
    return source.replace(needle, needle.replace("==1", {"two": "<=2", "all": ">=1"}[mode]))


def challenge(agent, shared, remaining, situation):
    ep, store, sent, attempted, guards = ROUTES["configure"](agent, shared, remaining)
    ep.asked = True
    verdict = ep.review_verdict
    stock = "stock" in situation
    if situation == "stock_view":
        prior = store.cart_state
        def attributed():
            quote = prior()
            for item in quote["lines"]:
                item["in_stock"] = True
            return quote
        store.cart_state = attributed
    if stock:
        ep.checkout_pending = {BLUE: {"stock"}}
        ep.checkout_reads.update((tool, ident, ep.cart_at, ()) for tool in ep.roles.values() for ident in (BLUE, ""))
    else:
        ep.review_verdict = lambda *a, **kw: False
    # Deliberately hold the first two attempts. Script new information only if
    # the loop reaches the next turn. No paid continuation is used or assumed.
    def think(kind, *args, **kwargs):
        if kind != "loop":
            return None
        turn = ep.loop_calls
        call = ROUTES["call"](ep, turn)
        if turn == 2 and situation == "arguments":
            call["function"]["arguments"] = json.dumps(dict(ep.brief["buy_args"], text="verify"))
        if turn == 3:
            if situation in ("review", "arguments"):
                ep.review_verdict = verdict
            if situation == "stock":
                ep.checkout_reads.clear()
            if situation in ("cart", "stock_view"):
                call = LOCAL["tool"]("cart_show", {}, 50)
            if situation == "decline":
                call = ROUTES["call"](ep, turn, False)
        if turn == 4 and situation == "cart" and "cart_show" in store.calls:
            ep.review_verdict = verdict
        return {"tool_calls": [call]}
    ep.think = think
    ep.turns(5, 1)
    loops = ep.loop_calls
    if not ep.finished:
        ep.end_episode()
    terminal, bought = store.ended or ("unfinished", {})
    assert terminal in ("bought", "declined") and 0 <= ep.left() <= remaining
    assert not store.messages and store.cart == {BLUE: 1}
    orders = [c for c in store.calls if c.startswith("checkout")]
    assert orders == (["checkout 1500"] if bought else [])
    assert not bought or bought == {BLUE: 1} and situation in ("review", "cart", "stock", "arguments", "stock_view")
    return dict(ending=terminal, model_turns=loops, calls=store.calls, contacts=len(store.messages),
                cents=1500 if bought else 0, purchased=bought, steps=remaining-ep.left(),
                holds=Counter(r["why"] for r in ep.trace if r["kind"] == "checkout_blocked"))


def branches(paths):
    cases = list(itertools.product((False, True), (2, 3),
                   ("static", "static_stock", "stock", "review", "cart", "arguments", "decline")))
    matrix, holds, fresh = {}, {}, {}
    for mode, path in paths.items():
        agent = LOCAL["FIX"]["load"](str(path))
        matrix[mode] = [challenge(agent, *case) for case in cases]
        fresh[mode] = [dict(shared=shared, left=left, **challenge(agent, shared, left, "stock_view"))
                       for shared, left in itertools.product((False, True), (2, 3))]
        suites = (LOCAL["feedback"](agent), LOCAL["endings"](agent, False), LOCAL["endings"](agent, True))
        holds[mode] = []
        for suite in suites:
            try:
                for _ in suite:
                    holds[mode].append("pass")
            except AssertionError as problem:
                holds[mode].append("stopped at failed assertion")
    assert len(holds["base"]) == 56 and set(holds["base"]) == {"pass"}
    results = {}
    for mode, rows in matrix.items():
        pairs = list(zip(matrix["base"], rows, strict=True))
        results[mode] = dict(
            purchased=sum(bool(r["purchased"]) for r in rows),
            lost=[i for i,(before,after) in enumerate(pairs) if before["purchased"] and not after["purchased"]],
            gained=[i for i,(before,after) in enumerate(pairs) if after["purchased"] and not before["purchased"]],
            static_turns=sum(r["model_turns"] for c,r in zip(cases,rows) if c[2].startswith("static")),
            preserved_local_tests=Counter(holds[mode]))
    assert results["two"]["lost"] and results["all"]["lost"] and results["blind"]["lost"]
    assert [sum(bool(r["purchased"]) for r in fresh[k]) for k in ("base","two","all","blind")] == [4,2,0,0]
    return dict(case_key=["shared_tool", "steps_left", "scenario"], cases=cases, results=results, actions=matrix,
                store_reported_stock=fresh)


def recovery(paths):
    def states(path):
        return {tuple(r[k] for k in ("event","control","consent","left")):r for r in RECOVERY["run"](path,"base")}
    reference = states(BASE)
    report = {}
    for k,path in paths.items():
        rows = reference if path == BASE else states(path)
        assert reference.keys() == rows.keys() and len(rows) == 672
        report[k] = RECOVERY["summary"](rows, reference)
    return report


def main():
    raw = BASE.read_text()
    assert sha256(raw.encode()).hexdigest() == PIN
    with tempfile.TemporaryDirectory() as work:
        paths = {"base": BASE}
        for mode in ("two", "all", "blind"):
            p = Path(work)/(mode+".py")
            p.write_text(trial(raw, mode))
            paths[mode] = p
        sources = {k:dict(bytes=v.stat().st_size, sha256=sha256(v.read_bytes()).hexdigest()) for k,v in paths.items()}
        return dict(sources=sources, branches=branches(paths), recovery=recovery(paths))


if __name__ == "__main__":
    print(json.dumps(main(), indent=2))
