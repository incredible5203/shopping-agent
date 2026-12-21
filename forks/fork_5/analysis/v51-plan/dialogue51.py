"""Cross the former EF answer reader and the question reserve with proved new endings."""
from pathlib import Path
import csv
import json
import io
import sys
import tempfile
from collections import Counter
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "v50"))
import pin50 as b


def bootstrap(lab):
    import exercise50
    exercise50.driver(b.approved())
    import shop50, trial50
    shop50.init(lab)
    assert shop50.BASE == b.planning().BASE
    return shop50, trial50


def cases(s):
    # All four families, two readings, both price ranks, both positions.
    for key, z in s.designs():
        group = key.split("/")[0]
        if group == "normal" and z[0] not in (0, 1, 4):
            continue
        if group == "short" and z[3:5] not in (("low", "blank"), ("high", "conflict")):
            continue
        yield key, z
        if group == "short" and z[5] == 10:
            yield key.replace("/10/", "/13/"), (*z[:5], 13, *z[6:])


def replay(s, m, arm, policy, key, z, store=None):
    h = s.shop.f.t.h
    live = h.run_one
    events = []
    first = m.Loom.shopper_first
    widen = m.Loom.widen
    ask = m.Loom.ask_next
    def run(*a, **kw):
        base = kw["edit"]
        def change(sc):
            base(sc)
            if store is None:
                b.planning().store.contracts(sc, "B", "paraphrase")
            else:
                store(sc)
        kw["edit"] = change
        return live(*a, **kw)

    def commit(o, *a):
        events.append(["commit", o.left(), o.msgs_free(), o.asked, o.limits.ask_keep, len(o.full)])
        if policy in ("six", "both"):
            with patch.object(o.limits, "ask_keep", 6):
                return first(o, *a)
        return first(o, *a)

    def inspect(o):
        events.append(["widen", o.left(), len(o.full)])
        if policy not in ("skip", "both"):
            return widen(o)

    def next_topic(o, *a, **kw):
        events.append(["ask", o.left(), o.msgs_free(), o.limits.question_keep])
        return ask(o, *a, **kw)

    with patch.object(h, "run_one", run), patch.object(m.Loom, "shopper_first", commit), \
            patch.object(m.Loom, "widen", inspect), patch.object(m.Loom, "ask_next", next_topic):
        d = s.one(m, z)
    r = d["result"]
    first_event = next((e for e in events if e[0] == "commit"), None)
    return dict(arm=arm, policy=policy, key=key, product=s.PRODUCTS[z[1]][0], position=z[2]+1, price=z[3],
                reader=z[4], limit=z[5], latency=z[6], text=d["text"], first=r["answer1"], second=r["answer2"],
                end=r["end"], grade=int(r["grade"]), contacts=r["contacts"], amount=r["amount"], steps=r["steps"],
                micro=r["micro"], actions=r["actions"], first_left=first_event[1] if first_event else "",
                events=json.dumps(events, separators=(",", ":")))


def evaluate(lab, path):
    control = b.source(path)
    assert control == b.approved() == b.source("dist/agent.py") == b.source("agent.py")
    s, trial = bootstrap(lab)
    rows = []
    with tempfile.TemporaryDirectory() as work, patch.object(trial, "BASE", control):
        for arm in ("B", "EF"):
            text = trial.trial.__wrapped__(arm)
            f = Path(work) / "dialogue.py"
            if arm == "B":
                assert text == control
                f = b.FORK / path
            else:
                f.write_text(text)
            print(arm, len(text.encode()), b.digest(text.encode()), flush=True)
            h = s.shop.f.t.h
            m = h.load_agent(f, h.Clock(), None)
            for key, z in cases(s):
                policies = ("base", "six", "skip", "both") if z[5] == 10 else ("base",)
                for policy in policies:
                    rows.append(replay(s, m, arm, policy, key, z))
                if len(rows) % 40 == 0:
                    print(len(rows), key, flush=True)
    by = {a: {(r["key"], r["policy"]):r for r in rows if r["arm"] == a} for a in ("B", "EF")}
    assert len(rows) == 2*len(by["B"]) and by["B"].keys() == by["EF"].keys()
    for arm, vals in by.items():
        print(arm, Counter((r["policy"], r["limit"], r["grade"], r["end"], r["contacts"])
                           for r in vals.values()), flush=True)
    buf = io.StringIO()
    out = csv.DictWriter(buf, list(rows[0]), lineterminator="\n")
    out.writeheader()
    out.writerows(rows)
    return buf.getvalue()


if __name__ == "__main__":
    name = "agent.py" if "--working" in sys.argv else "agent_v50.py"
    data = evaluate(Path(sys.argv[1]).resolve(), name)
    dest = HERE / "dialogue.csv"
    if "--record" in sys.argv:
        dest.write_text(data)
    assert data == dest.read_text()
