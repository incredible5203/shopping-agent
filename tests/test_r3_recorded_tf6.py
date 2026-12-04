"""All six controllers preserve the full public TF6 request and fallback order."""
import importlib
import importlib.util
import os
from pathlib import Path
import sys

import pytest

from r3_tf6_world import RecordedTF6World, assert_recorded_tf6_result

ROOT = Path(__file__).resolve().parents[1]
DIRECTORIES = {"single_precision": "01_single_precision", "multi_optimizer": "02_multi_optimizer", "mixed_adaptive": "03_mixed_adaptive"}
TEST_MODULES = {"single_precision": "test_single_r3_remediation", "multi_optimizer": "test_multi_r3_remediation", "mixed_adaptive": "test_mixed_r3_remediation"}


@pytest.mark.parametrize("family", list(DIRECTORIES))
@pytest.mark.parametrize("filename", ["agent.py", "alternate.py"])
@pytest.mark.parametrize("mode", ["normal", "stockout", "different_model"])
def test_full_recorded_request_with_exact_boundary_and_ordered_recovery(monkeypatch, family, filename, mode):
    monkeypatch.syspath_prepend(str((ROOT / "../../public/oro").resolve()))
    for key in ("INFERENCE_PROVIDER", "SANDBOX_MODEL", "ORO_MINER_MODEL_PIN"):
        monkeypatch.delenv(key, raising=False)
    source = ROOT / "implementations" / family / filename
    if os.environ.get("ORO_PARITY_ARTIFACTS") == "1":
        source = ROOT / "miners" / DIRECTORIES[family] / ("agent.py" if filename == "agent.py" else "agent_v1.py")
    spec = importlib.util.spec_from_file_location("r3_tf6_" + family + "_" + filename.replace(".", "_"), source)
    agent = importlib.util.module_from_spec(spec)
    monkeypatch.setitem(sys.modules, spec.name, agent)
    spec.loader.exec_module(agent)
    world = RecordedTF6World(mode)
    adapter = importlib.import_module(TEST_MODULES[family]).run_recorded_tf6
    adapter(agent, monkeypatch, world)
    assert_recorded_tf6_result(world)
