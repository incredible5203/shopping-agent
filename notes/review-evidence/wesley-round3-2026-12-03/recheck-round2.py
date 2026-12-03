"""Recheck existing round-two probes on current bundles without rewriting history."""

from __future__ import annotations

import hashlib
import importlib.util
import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[3]
PREVIOUS = ROOT / "notes/review-evidence/wesley-round2-2026-12-03"


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def main():
    plain = load("round3_recheck_plain", PREVIOUS / "plain-probes.py")
    optimizer = load("round3_recheck_optimizer", PREVIOUS / "optimizer-probes.py")
    output = {
        "method": "Reused round-two synthetic probes on current delivered bundles; no inference, network, wallet, practice world or archived agent execution.",
        "families": {},
    }
    for family, directory in plain.FAMILIES.items():
        path = ROOT / "miners" / directory / "agent.py"
        original = path.read_bytes()
        module = load("round3_recheck_" + family, path)
        rows = [
            optimizer.mo2_probe(module, family),
            optimizer.mo2_probe(module, family, questions=4),
            optimizer.mo2_probe(module, family, other_price=85, questions=4),
            optimizer.mo2_probe(module, family, other_price=90, questions=4),
            optimizer.objective_pruning_control(module, family, payable_b=95),
            optimizer.objective_pruning_control(module, family, payable_b=120),
            optimizer.objective_pruning_control(module, family),
            optimizer.objective_pruning_control(module, family, tie_breaker=True),
            optimizer.x9_probe(module, family),
            optimizer.joint_scope_probe(module, family),
        ]
        output["families"][family] = {
            "path": str(path.relative_to(ROOT)),
            "bytes": len(original),
            "sha256": hashlib.sha256(original).hexdigest(),
            "plain": plain.probes(module),
            "optimizer": rows,
        }
        assert path.read_bytes() == original
    print(json.dumps(output, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
