"""Locate the first state transition in the joint store without modifying any response."""
from pathlib import Path
import json
import runpy
import sys

HERE = Path(__file__).resolve().parent
X = runpy.run_path(str(HERE / "cross-Codex.py"))


def trace(agent, offered, case):
    module = agent[0]
    history = []
    def wrap(fn):
        def measured(ep, *args, **kwargs):
            def state():
                return dict(limit=getattr(ep, "pay_term", None), scope=ep.mandate,
                            dialogue=getattr(ep, "order_dialogue", None))
            row = dict(method=fn.__qualname__, before=state())
            if fn.__name__ == "record_spending":
                row.update(channel=args[1], text=args[0])
            index = len(history)
            history.append(row)
            result = fn(ep, *args, **kwargs)
            history[index]["after"] = state()
            return result
        return measured
    owners = ((module.Request, "record_spending"), (module.Interview, "note_reply"),
              (module.Interview, "offer_choices"), (module.Ending, "checkout_refused"))
    prior = [(owner, name, getattr(owner, name)) for owner, name in owners]
    try:
        for owner, name, fn in prior:
            setattr(owner, name, wrap(fn))
        result = X["episode"](agent, offered, case, "swap")
    finally:
        for owner, name, fn in prior:
            setattr(owner, name, fn)
    return json.loads(json.dumps(result)), history


def main(root):
    evidence = json.loads((HERE / "cross-Codex.json").read_bytes())
    pins = json.loads((HERE / "revised-Codex.json").read_bytes())["trials"]
    out = {}
    for key in ("base", "reop"):
        path = root / (key + ".py")
        assert X["sha256"](path.read_bytes()).hexdigest() == pins[key]["sha256"]
        agent = X["F"]["load"](str(path))
        observed = {}
        for case in ("strict", "inclusive", "ban", "withdrawal", "both steps", "full release"):
            for offered in (False, True):
                label = ("offer" if offered else "plain") + "/" + case + "/swap"
                result, events = trace(agent, offered, case)
                ref = evidence["arms"][key]["rows"][label]
                assert result == evidence["records"][ref]
                observed[label] = dict(reference=ref, events=events)
        out[key] = observed
    return out


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1])), indent=1))
