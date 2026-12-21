"""Bind final policy outcomes to the frozen v50 artifact and exact generated programs."""
import json
import lzma
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import shared_final as final
from shared_final import s, c, pin

HERE = s.HERE
ARMS = {
    "B": (898258, final.SHA),
    "M": (898661, "11c9f331fdb6d28d9bc6b19722d13ed72993946023abe24e52d783ce7fe466b1"),
    "H": (898616, "72afb9f8b7548d7e58fead8c37975300d03523817b17d437fcc95365cc6d2dd4"),
    "MH": (899056, "e6aefb175a4e95c38ba2172ccd192c1ebfd560eb0282187b8b544df42204acd3"),
    "H2": (899164, "cc8188e3816119d27a42247f2ecbd98924cf310b617dd1bc90b0417422df94ab"),
    "MH2": (899604, "d9d9cd40c32c6fb159ec6fc83d83a95eec68b81e007c59329af30449e38a8223"),
}
PACK = "shared_final.json.xz"


def static(frozen):
    if frozen:
        assert pin.source("agent_v50.py") == final.release()
        metadata = json.loads((pin.FORK / "agent_v50.json").read_bytes())
        assert metadata["artifact"] == dict(sha256=final.SHA, bytes=len(final.release().encode()))
    else:
        assert pin.source("agent.py") == pin.source("dist/agent.py") == final.release()
    def omit(text, start, end):
        i = text.index("    def " + start + "(")
        j = text.index("    def " + end + "(", i)
        return text[:i] + text[j:]
    baseline = final.release()
    for arm, (size, sha) in ARMS.items():
        code = final.trial(arm)
        assert len(code.encode()) == size and size + 89 < 900000 and pin.digest(code.encode()) == sha
        def outside(text):
            text = omit(text, "split_ends", "choice_pair")
            return omit(text, "dispatch_issue", "act") if "2" in arm else text
        assert outside(code) == outside(baseline)
        compile(code, "<agent>", "exec", dont_inherit=True)


def collect(w):
    panel = {}
    for kind in ("guards", "holdout", "legacy", "inspect", "valid", "controls", "visits", "polarity", "boundary"):
        arms = {"controls": ("M", "MH"), "visits": ("M", "MH", "MH2"),
                "boundary": ("B", "M", "H2", "MH2")}.get(kind, ARMS)
        panel[kind] = {}
        for arm in arms:
            rec = json.loads((w / f"{kind}-{arm}.json").read_bytes())
            assert rec["sha256"] == ARMS[arm][1]
            panel[kind][arm] = rec["data"]
    return panel


def groups(panel):
    records = []
    for arm in ARMS:
        records.append(c.stats(arm, "legacy", panel["valid"][arm], panel["valid"]["B"]))
        for limit in ("10", "30"):
            rows = {k: v for k, v in panel["legacy"][arm].items() if k.startswith(limit + "/")}
            records.append(c.stats(arm, "legacy" + limit, rows, panel["legacy"]["B"]))
            for i in range(3):
                cohort = {k: v for k, v in rows.items() if v["template"] == i}
                records.append(c.stats(arm, f"legacy{limit}/template{i}", cohort, panel["legacy"]["B"]))
    return records


def holdout(panel):
    rows = []
    for arm in ARMS:
        probes = panel["holdout"][arm]
        for i, label in enumerate(final.RESERVED):
            v = [r for k, r in probes["forced"].items() if k.startswith(label + "/")]
            assert len(v) == 10
            is_hold = i < 4
            if is_hold and "M" in arm:
                assert not any(r["sent"] for r in v)
            elif "M" in arm:
                ref = panel["holdout"][arm.removeprefix("M") or "B"]
                assert all(ref["forced"][k] == r for k, r in probes["forced"].items() if k.startswith(label + "/"))
            category = ("recognized", "negated_or_quoted", "outside_scope")[i // 4]
            rows.append(dict(arm=arm, kind=category, label=label, n=len(v),
                             sends=sum(bool(r["sent"]) for r in v), order="", messages="", estimate=""))
        for k, v in sorted(probes["shopper"].items()):
            rows.append(dict(arm=arm, kind="shopper", label=k, n=1, sends="", order=int(s.decision(v) == "order"),
                             messages=len(v["messages"]), estimate=v["cost"]))
        extra = panel["polarity"][arm]
        assert len(extra) == len(final.POLARITY_CHECK)
        for k, v in sorted(extra.items()):
            label = k.split("/")[-1]
            hold, _ = final.POLARITY_CHECK[label]
            order = int(s.decision(v) == "order")
            if "2" in arm:
                assert bool(order) != hold, (arm, label)
            rows.append(dict(arm=arm, kind="polarity_hold" if hold else "polarity_other", label=label,
                             n=1, sends="", order=order, messages=len(v["messages"]), estimate=v["cost"]))
        if arm in panel["boundary"]:
            extra = panel["boundary"][arm]
            assert len(extra) == len(final.BOUNDARY)
            for k, v in sorted(extra.items()):
                label = k.split("/")[-1]
                hold, _ = final.BOUNDARY[label]
                rows.append(dict(arm=arm, kind="boundary_hold" if hold else "boundary_other", label=label,
                                 n=1, sends="", order=int(s.decision(v) == "order"),
                                 messages=len(v["messages"]), estimate=v["cost"]))
    return rows


def forced(panel):
    rows = []
    for group, field in (("inspect", "direct"), ("guards", "forced"), ("holdout", "forced")):
        for arm in ARMS:
            records = panel[group][arm][field]
            labels = ["all"] + sorted({k.split("/")[0] for k in records})
            for label in labels:
                v = [r for k, r in records.items() if label == "all" or k.startswith(label + "/")]
                rows.append(dict(group=group, arm=arm, label=label, n=len(v),
                                 sends=sum(bool(r["sent"]) for r in v), attempts=sum(r["calls"] for r in v),
                                 max_attempts=max(r["calls"] for r in v)))
                if arm == "M":
                    source = panel[group]["B"][field]
                    assert all(not r["sent"] or r == source[k] for k, r in records.items())
    return rows


def policies(panel):
    rows = []
    for field, labels in (("request", final.g.REQUESTS), ("reply", final.g.REPLIES)):
        for label, clause in labels.items():
            for kind in ("legacy", "reverse"):
                key = kind + "/" + label
                row = dict(source=field, format=kind, test=label, added_text=clause)
                for arm in ("B", "MH", "MH2"):
                    r = panel["guards"][arm][field][key]
                    row.update({arm + "_" + k: v for k, v in dict(final=s.decision(r), contacts=len(r["messages"]),
                        steps=r["steps"], calls=r["calls"], estimate=r["cost"]).items()})
                rows.append(row)
    return rows


def compare(panel):
    assert panel["valid"]["B"] == panel["valid"]["M"] and len(panel["valid"]["B"]) == 69
    assert panel["legacy"]["B"] == panel["legacy"]["M"] and panel["legacy"]["H"] == panel["legacy"]["MH"]
    assert panel["valid"]["H"] == panel["valid"]["MH"] and len(panel["valid"]["H"]) == 69
    assert panel["valid"]["H2"] == panel["valid"]["MH2"] == panel["valid"]["MH"]
    assert panel["legacy"]["H2"] == panel["legacy"]["MH2"] == panel["legacy"]["MH"]
    archived = c.replay.archived()
    assert len(archived) == 774 and all(v == archived for v in panel["controls"].values())
    for arm, v in panel["visits"].items():
        assert len(v["fresh"]) == 12 and len(v["keys"]) == 12 and sum(map(len, v["orders"].values())) == 48
        for k, r in v["fresh"].items():
            if k.endswith("/legacy"):
                assert r == panel["valid"][arm][k]
    for arm, runs in panel["valid"].items():
        assert all(v["actions"] == panel["valid"]["B"][k]["actions"] for k, v in runs.items())
        if "2" in arm:
            checks = panel["holdout"][arm]["shopper"]
            expected = {"legacy/" + k for k in list(final.POLICY)[4:]}
            assert {k for k, r in checks.items() if s.decision(r) == "order"} == expected
        for k, r in panel["legacy"][arm].items():
            if k.startswith("30/"):
                assert r["actions"] == panel["legacy"]["B"][k]["actions"] and r["contacts"] == 1
            if k.startswith("10/") and "H" in arm:
                assert s.decision(r) == "decline" and not r["contacts"]
    for row in groups(panel):
        if row["form"] == "legacy":
            assert row["n"] == 69 and row["passes"] == 32 and row["lost"] == row["wrong_orders"] == 0
        if row["form"] == "legacy30":
            assert row["n"] == row["passes"] == 72 and row["wrong_orders"] == 0
        if row["form"] == "legacy10":
            assert row["n"] == 72 and row["wrong_orders"] == (0 if "H" in row["arm"] else 72)
    for a, b in (("B", "M"), ("H", "MH"), ("H2", "MH2")):
        for field in ("reply", "request"):
            assert panel["guards"][a][field] == panel["guards"][b][field]
        assert panel["holdout"][a]["shopper"] == panel["holdout"][b]["shopper"]
        assert panel["polarity"][a] == panel["polarity"][b]
    for a, b in (("B", "M"), ("H2", "MH2")):
        assert panel["boundary"][a] == panel["boundary"][b]
    for arm, runs in panel["boundary"].items():
        bad = {k.split("/")[-1] for k, v in runs.items()
               if (s.decision(v) == "order") == final.BOUNDARY[k.split("/")[-1]][0]}
        expected = ({"reported_cancel", "reported_price", "negative_suffix", "waiver_suffix", "refrain"}
                    if "2" in arm else {"literal_rule", "conditional", "refrain", "compound"})
        assert bad == expected
    risks = c.risk(panel)
    metrics = {row["arm"]: row for row in risks}
    for arm, v in metrics.items():
        assert v["terminal_sends"] == (0 if "M" in arm else 42)
        assert v["ordinary_sends"] == 12
        assert v["purchase_attempts"] == (0 if "M" in arm else 4)
        assert v["request_legacy_hold"] == (0 if "H" in arm else 14)
        assert v["reply_legacy_hold"] == (0 if "H" in arm else 3)
        assert v["request_legacy_other"] == 4 and v["reply_legacy_other"] == 3
        assert v["request_reverse_banned_contacts"] == v["request_legacy_banned_contacts"] == (0 if "H" in arm else 6)
    return risks


def verify(w=None, prospective=False):
    static(not prospective)
    if w:
        data = collect(w)
        raw = lzma.compress(c.encode(data), preset=6)
    else:
        raw = (HERE / PACK).read_bytes()
        data = json.loads(lzma.decompress(raw))
    risk = compare(data)
    files = {PACK: raw, "shared_final_formats.csv": c.table(groups(data)),
             "shared_final_risk.csv": c.table(risk), "shared_holdout.csv": c.table(holdout(data)),
             "shared_policy.csv": c.table(policies(data)), "shared_forced.csv": c.table(forced(data))}
    names = ("shared_final.py", "shared_confirm.py", "shared_summary.json", "shared_history.py", "shared_stopped.json")
    report = dict(arms=ARMS, controls=774, checked_controls=sorted(data["controls"]), isolated=12, reused=48,
                  checked_visits=sorted(data["visits"]), selected="M",
                  supported={a: pin.digest(c.encode({k: r["actions"] for k, r in v.items()})) for a, v in data["valid"].items()},
                  control_digests={a: pin.digest(c.encode(v)) for a, v in data["controls"].items()}, source="forks/fork_5/agent_v50.py",
                  inputs={k: pin.digest((HERE / k).read_bytes()) for k in names},
                  artifacts={k: pin.digest(v) for k, v in files.items()})
    files["shared_final_summary.json"] = (json.dumps(report, indent=2, sort_keys=True) + "\n").encode()
    for name, value in files.items():
        if w:
            (HERE / name).write_bytes(value)
        else:
            assert (HERE / name).read_bytes() == value, name
    print(final.SHA, "checked", len(groups(data)), "groups", "prospective" if prospective else "frozen")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--record", type=Path)
    parser.add_argument("--prospective", action="store_true")
    args = parser.parse_args()
    assert __debug__
    verify(args.record, args.prospective)
