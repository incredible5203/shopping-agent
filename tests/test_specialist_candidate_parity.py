"""Identical external contracts for both current implementations per specialist.

The assertions, world, budgets and scripted model extractor come from the
existing behavior suite. Only the source-module selection differs. These are
offline comparisons, not measured LLM or race-score parity.
"""
import importlib.util
import inspect
import os
from pathlib import Path
import sys

import pytest
import test_independent_family_contracts as contracts

ROOT = Path(__file__).resolve().parents[1]
CASES = [(family, source) for family in contracts.FAMILIES for source in ("agent.py", "alternate.py")]


@pytest.fixture(params=CASES, ids=lambda value: value[0] + "." + value[1])
def candidate(request, monkeypatch):
    family, filename = request.param
    path = ROOT / "implementations" / family / filename
    if os.environ.get("ORO_PARITY_ARTIFACTS") == "1":
        path = ROOT / "miners" / contracts.DIRECTORIES[family] / ("agent.py" if filename == "agent.py" else "agent_v1.py")
    spec = importlib.util.spec_from_file_location("parity_" + family + "_" + filename.replace(".", "_"), path)
    module = importlib.util.module_from_spec(spec)
    monkeypatch.setitem(sys.modules, spec.name, module)
    spec.loader.exec_module(module)
    for key in ("INFERENCE_PROVIDER", "SANDBOX_MODEL", "ORO_MINER_MODEL_PIN"):
        monkeypatch.delenv(key, raising=False)
    if hasattr(module, "time"):
        monkeypatch.setattr(module.time, "sleep", lambda seconds: None)
    return family, module


# Reuse the actual externally observable assertions. Do not fork weaker copies
# for a new implementation or count an unfinished run as equivalent to success.
for _name, _test in vars(contracts).items():
    if _name.startswith("test_") and inspect.isfunction(_test) and "candidate" in inspect.signature(_test).parameters:
        globals()[_name] = _test
