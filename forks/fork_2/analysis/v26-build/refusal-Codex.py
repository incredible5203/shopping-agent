"""Remove only the turn-specific decline protection and replay the same local responses."""
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import sys
import tempfile


HERE = Path(__file__).resolve().parent
R = runpy.run_path(str(HERE / "replay-Codex.py"))
G = runpy.run_path(str(HERE / "guards-Codex.py"))


def audit(source, paid):
    os.environ["REPLICA_SHOPPER_SEED"] = "0"
    G["PLAN"]["ROOTS"][25] = paid
    text = source.read_text()
    condition = "recover = self.advised_turn!=self.loop_calls"
    assert text.count(condition) == 1
    trials = []
    with tempfile.TemporaryDirectory() as work:
        control = Path(work) / "ordinary.py"
        control.write_text(text.replace(condition, "recover = True"))
        for cell, prefix, matched, count, provider in G["STATES"]:
            disk, _, episode, rows = G["PLAN"]["data"](25, cell, prefix)
            request = R["replay"](source, episode, disk, rows, provider)
            digest = R["digest"](request["request"])
            assert request["summary"]["matched"] == matched
            for kind in ("decline", "decline_with_cost", "credit_failure"):
                outcomes = {}
                for label, path in (("ordinary_recovery", control), ("working", source)):
                    result = R["replay"](path, episode, disk, rows, provider, (matched, digest, kind))
                    assert result["start"]["actions"] == count + 1
                    outcomes[label] = {k: result[k] for k in ("start", "end", "store_counts", "scripted_model_calls")}
                a, b = outcomes.values()
                assert a["start"] == b["start"]
                assert b["store_counts"] == {"decline": 1} and b["scripted_model_calls"] == 1
                assert a["end"]["orders"] == int(cell == "K6" and kind != "credit_failure")
                trials.append(dict(cell=cell, script=kind, identical_request_sha256=digest, **outcomes))
        return dict(candidate=sha256(source.read_bytes()).hexdigest(),
                    ordinary_recovery=sha256(control.read_bytes()).hexdigest(), cases=trials)


if __name__ == "__main__":
    print(json.dumps(audit(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()), indent=2))
