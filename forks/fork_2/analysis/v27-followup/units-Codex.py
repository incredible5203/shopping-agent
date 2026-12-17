"""Offline v27 planning. Run in private/oro with the selected v27 source as the only argument.

The reach parser combines dimensionless numbers across descriptions. Compare
only exact, singular, signed physical measurements with recognized SI symbols.
Other inputs retain existing semantics, including existing mixed-range errors.
"""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
import tempfile

HERE = Path(__file__).resolve().parent
FORK = HERE.parents[1]
PLAN = HERE.parent / "v27-plan"
BASE = runpy.run_path(str(PLAN / "ranges-Codex.py"))
D = BASE["D"]
FROZEN = FORK / "agent_v26.py"
METHOD = r'''    def measured_reach(self, ident, prop, value, reach):
        values = self.own_values(ident, prop)
        if reach[1] and len(values)==1 and self.prop_pairs(ident, prop, True):
            unit = r'(?:±|\+\s*/\s*-)\s*([0-9]{1,9}(?:\.[0-9]{1,9})?)\s*([µmkM]?)(V|A|W|Pa|Hz|N|J|T|F|m|s)'
            want = re.fullmatch(r'(?i:up to)\s*'+unit, value.strip())
            have = re.fullmatch(unit, values[0].strip())
            if want and have:
                def scaled(match):
                    whole, _, part = match[1].partition('.')
                    scale = {'µ':1,'m':1000,'':10**6,'k':10**9,'M':10**12}
                    return int(whole+part.ljust(9,'0')) * scale[match[2]]
                if want[3]!=have[3] or scaled(have)<scaled(want):
                    return False
                if not self.process and not self.excluded_terms:
                    return True
        return _reach_state(*reach, values)

'''


def candidate(source: str) -> str:
    """Extract the same typed comparison at both existing range checks."""
    anchor = "    def own_values("
    assert source.count(anchor)==1 and "def measured_reach(" not in source
    for prop in ("prop.strip()", "prop"):
        target = f"_reach_state(reach[0], reach[1], self.own_values(ident, {prop}))"
        assert source.count(target) == 1
        source = source.replace(target, f"self.measured_reach(ident, {prop}, value, reach)")
    return source.replace(anchor, METHOD+anchor)


def unrestricted(source):
    return candidate(source).replace("                if not self.process and not self.excluded_terms:\n                    return True\n        return _reach_state", "                return True\n        return _reach_state")


def dispatch(ep, store, held):
    """Try the same checkout call on every local cart and close blocked fixtures explicitly."""
    buy = ep.roles["buy"]
    before = ep.step
    result = ep.act(buy, ep.quiet(buy, dict(ep.brief.get("buy_args") or {})))
    assert (result is None) == held and ep.step == before + int(not held)
    if held:
        decline = ep.roles["refuse"]
        ep.act(decline, ep.quiet(decline, dict(ep.brief.get("refuse_args") or {})))
    assert ep.step == before+1 and not ep.cost and len(store.writes)==1
    assert store.ended == (("declined", {}) if held else ("bought", {D["BROWN"]:1}))
    amount = 0 if held else result["observation"]["order"]["total"]
    assert amount == (0 if held else 1100)
    return dict(ending=store.ended[0], charged=amount)


def fresh(agent):
    # General SI unit controls. Only unambiguous requirements have release targets.
    ident = D["BROWN"]
    field = BASE["FIELD"]
    cases = [
        ("smaller current", "6 A", "±6 mA", False),
        ("milli to base", "1500 mA", "+/- 2 A", True),
        ("kilo to base", "8 kPa", "±7999 Pa", False),
        ("base to kilo", "8000 Pa", "±8 kPa", True),
        ("megahertz", "25000 Hz", "±0.025 MHz", True),
        ("case-sensitive prefixes", "2 MW", "±3 mW", False),
        ("microseconds", "0.001 s", "±999 µs", False),
        ("nanometer difference", "1 m", "±999.999999 mm", False),
        ("different dimensions", "4 V", "±400 A", False),
        ("same dimension", "7 V", "±7 V", True),
        ("adequate micro", "0.000025 A", "±25 µA", True),
        ("worded endpoints", "8 V", "-10 V to +10 V", True),
        ("positive only", "4 V", "+7 V", False),
        ("negative only", "4 V", "-7 V", False),
        ("no unit requested", "4", "±7", True),
        ("unrelated size", "7 V", "±4 V", False),
        ("veto on stale revision", "5 V", "±0.01 kV", True),
    ]
    for label, amount, evidence, expected in cases:
        ep, store = D["setup"](agent, "Buy one small cardigan with a sensor.", [], [], limit=0)
        need = f"{field}: up to +/- {amount}"
        ep.items[0].musts = [need]
        assert ep.run_cart({ident:1}, [], 1)
        def probe(value):
            ep.full[ident]["attributes"] = {field:value, "frame size":"±70 mm", "size":"small"}
            ep.rows_rev += 1
            by_prop = ep.need_holds(ident, need, True)
            assert ep.line_proven(ident, 1) == by_prop
            return dict(proof=by_prop, excluded=bool(ep.ruled_out(ident, 1)), released=not ep.purchase_hold())
        result = probe(evidence)
        if label == "veto on stale revision":
            before = result
            result = probe("±6 mV")
            expected = False
            result["before"] = before
        assert ep.step == len(store.writes) == 1 and not (ep.msg_used or ep.cost or ep.buys)
        yield dict(case=label, expected=expected, **result, **dispatch(ep, store, not result["released"]))


def authority(agent):
    ident = D["BROWN"]
    need = BASE["NEED"]
    for mode in ("implicit", "explicit", "cancelled", "no consent", "confirmed", "revision down"):
        ep, shop = D["setup"](agent, "Buy one small cardigan.", [],
                              ["No, cancel." if mode=="cancelled" else "Yes, proceed."], approval=True, limit=1)
        if mode == "implicit":
            ep.request = "Buy one small cardigan. Ask me before ordering."
            ep.process[0]["step"] = "Ask me before ordering."
        ep.full[ident]["attributes"] = {"size":"small", BASE["FIELD"]:"±7 V" if mode=="confirmed" else "±0.006 kV"}
        assert ep.run_cart({ident:1}, [], 1)
        if mode == "confirmed":
            ep.items[0].musts = [need]
        if mode != "no consent":
            message = ep.code_gate_text("order", ep.order_approval_steps())
            assert message and ep.send([(1, "", message)], floor=1)
            if mode != "cancelled":
                assert ep.checkout_permission
        ep.items[0].musts = [need]
        if mode == "revision down":
            ep.full[ident]["attributes"][BASE["FIELD"]] = "±8 mV"
            ep.rows_rev += 1
        approval = bool(ep.approval_hold(ep.order_approval_steps()))
        held = bool(ep.purchase_hold())
        assert not ep.buys and len(shop.writes)==1 and len(shop.messages)<=1
        yield dict(case=mode, approval_held=approval, held=held, expected=mode!="confirmed",
                   **dispatch(ep, shop, held))


def replay(job):
    path, root, name, offset = job
    lib = runpy.run_path(str(PLAN / "replay-Codex.py"))
    R, A = lib["R"], lib["A"]
    rows = []
    for index, (native, ep, disk, calls) in enumerate(R["records"]("v26", root, name)):
        if index % 3 != offset:
            continue
        for provider in (False, True):
            old = R["replay"](native, ep, disk, calls, provider)
            if old["summary"]["exact"]:
                break
        assert old["summary"]["exact"]
        new = A["checked"](path, ep, disk, calls, provider, old, "cleanup")
        rows.append(dict(cell=name, task=ep["task"], credited=bool(ep["verdict"]["correct"]),
            same=new["fingerprint"]==old["fingerprint"], matched=new["summary"]["matched"],
            actions=new["summary"]["store_prefix"], contacts=len(new["world"].messages),
            checks=sum(c["name"] == "submit_purchase" for c in disk["canonical_calls"])))
    return rows


def histories(path, root):
    from concurrent.futures import ProcessPoolExecutor
    jobs = [(path, root, name, i) for name in ("smoke-single","AE") for i in range(3)]
    with ProcessPoolExecutor(max_workers=6) as pool:
        rows = [r for result in pool.map(replay, jobs) for r in result]
    assert len(rows)==60
    return dict(cases=len(rows), matched=sum(r["same"] for r in rows),
                wins_preserved=sum(r["same"] and r["credited"] for r in rows),
                requests=sum(r["matched"] for r in rows), observations=sum(r["actions"] for r in rows),
                contacts=sum(r["contacts"] for r in rows), prior_attempts=sum(r["checks"] for r in rows),
                changed=[r for r in rows if not r["same"]])


def study(selected, root):
    frozen, source = FROZEN.read_bytes(), selected.read_bytes()
    assert sha256(frozen).hexdigest()==BASE["PIN"] and (FORK / "agent.py").read_bytes()==frozen
    expected = json.loads((PLAN / "space-Codex.json").read_bytes())["arms"]["selected"]["sha256"]
    assert sha256(source).hexdigest()==expected
    results = {}
    with tempfile.TemporaryDirectory() as work:
        for name, data in [("frozen", frozen), ("selected", source),
                           ("unrestricted", unrestricted(source.decode()).encode()),
                           ("guarded", candidate(source.decode()).encode())]:
            assert len(data) < 900000
            path = Path(work) / (name+".py")
            path.write_bytes(data)
            agent = D["F"]["load"](str(path))
            prior = BASE["study"](path)
            tests, consent = list(fresh(agent)), list(authority(agent))
            result = dict(sha256=sha256(data).hexdigest(), bytes=len(data), delta=len(data)-len(source),
                          prior_errors=prior["errors"]["original_release"],
                          fresh_errors=[r["case"] for r in tests if r["expected"]!=r["released"]],
                          caller_conflicts=[r["case"] for r in tests if r["released"]!=r["proof"]
                                            or r["excluded"]==r["proof"]],
                          authority_errors=[r["case"] for r in consent if r["expected"]!=r["held"]])
            if name == "selected":
                control = prior["rows"]
            if name in ("guarded", "unrestricted"):
                result["authority"] = consent
            if name == "guarded":
                result["fresh"] = tests
                result["prior_flips"] = [dict(case=r["case"], before=c["original_release"], after=r["original_release"],
                                               expected=r["expected"])
                    for r,c in zip(prior["rows"],control,strict=True) if r["original_release"]!=c["original_release"]]
                result["histories"] = histories(path, root)
            results[name] = result
    assert results["unrestricted"]["authority_errors"] == ["implicit"]
    assert not results["guarded"]["authority_errors"] and not results["guarded"]["fresh_errors"]
    assert all(r["after"]==r["expected"] for r in results["guarded"]["prior_flips"])
    return dict(arms=results, prior_cases=len(control), limitations=[
        "Paired v26 histories check preservation. They do not measure new paid outcomes.",
        "One exact signed scalar with recognized SI symbols only. Compound ranges, other units, unresolved owners and multiple attributes retain existing behavior.",
        "Fresh fixtures issue checkout, then an explicit local decline if blocked. No model or real order runs. Positive conversion is disabled under a process duty or exclusion."])


if __name__ == "__main__":
    paid = Path(sys.argv[2]) if len(sys.argv)>2 else Path("../../local-runs/fork2-v26-2026-12-17/paid")
    print(json.dumps(study(Path(sys.argv[1]), paid), indent=2))
