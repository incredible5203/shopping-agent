"""Read-only published SINGLE probes against frozen current source/artifact bytes.

No original evidence is edited. Historical comparison miners are excluded: the
only in-memory text edit shortens r10_s3's historical summary key list. Every
actual run is additionally recorded as JSONL, independently of printed claims.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
PUBLISHED = ROOT / "notes/review-evidence/wesley-probes/round10-06c1461/single"
sys.path.insert(0, str(PUBLISHED))
import base7 as B

def targets(target):
    paths = (B.PATHS if target == "artifact" else {
        "S0": ROOT / "implementations/single_precision/agent.py",
        "S1": ROOT / "implementations/single_precision/alternate.py",
    })
    agents = {}
    for key, path in paths.items():
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        assert digest.startswith(B.EXPECT[key]), (key, path, digest)
        spec = importlib.util.spec_from_file_location("assessment_"+target+key, path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = module
        spec.loader.exec_module(module)
        agents[key] = module
    return agents

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("target", choices=["source", "artifact"])
    parser.add_argument("probe")
    parser.add_argument("jsonl")
    args = parser.parse_args()
    B.AGENTS = targets(args.target)
    B.with_history = lambda agents=None: dict(agents or B.AGENTS)
    original_run = B.run
    count = 0
    with open(args.jsonl, "w") as log:
        def recorded_run(agent, world, compiled, **hooks):
            nonlocal count
            count += 1
            result = original_run(agent, world, compiled, **hooks)
            record = {k:v for k,v in result.items() if not k.startswith("_")}
            record.update(index=count, agent=next(k for k,v in B.AGENTS.items() if v is agent),
                          target=args.target, query=world.query, actions=world.calls,
                          observations=world.observations)
            log.write(json.dumps(record, default=str)+"\n")
            return result
        B.run = recorded_run
        path = PUBLISHED / args.probe
        text = path.read_text().replace('(\"S0\", \"S1\", \"S0v3\", \"S1v1\")', '(\"S0\", \"S1\")')
        exec(compile(text, str(path), "exec"), {"__file__": str(path), "__name__": "__main__"})
    print("ASSESSMENT_ACTUAL_ENTRYPOINT_RUNS", count)

if __name__ == "__main__":
    main()
