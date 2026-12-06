"""R15 loader: new S0/S1 (miners/, v18/v16) + old v17/v15 (git show 5963aa9, scratch copies). No repo writes."""
import sys, importlib.util
sys.dont_write_bytecode = True
PRIV = "/work/_tensor/oro/private/oro"
PUB = "/work/_tensor/oro/public/oro"
HERE = "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r15-62b7640/review-single"
sys.path[:0] = [PRIV + "/tests", PUB, PRIV + "/notes/review-evidence/kevin-probes/r11-7a65782/S0"]
import pytest  # noqa
import harness  # stubs src.agent.proxy_client
def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec); sys.modules[name] = m; spec.loader.exec_module(m); return m
A = {"S0old": load(HERE + "/old/S0_v17.py", "r15_s0_v17"),
     "S0": load(PRIV + "/miners/01_single_precision/agent.py", "r15_s0"),
     "S1old": load(HERE + "/old/S1_v15.py", "r15_s1_v15"),
     "S1": load(PRIV + "/miners/01_single_precision/agent_v1.py", "r15_s1")}
assert A["S0"].IMPLEMENTATION_ID.endswith("v18") and A["S1"].IMPLEMENTATION_ID.endswith("v16")
assert A["S0old"].IMPLEMENTATION_ID.endswith("v17") and A["S1old"].IMPLEMENTATION_ID.endswith("v15")
SLOTS = ("S0old", "S0", "S1old", "S1")
class MP:
    def __enter__(self):
        self.mp = pytest.MonkeyPatch()
        for k in ("INFERENCE_PROVIDER", "SANDBOX_MODEL", "ORO_MINER_MODEL_PIN"):
            self.mp.delenv(k, raising=False)
        return self.mp
    def __exit__(self, *a):
        self.mp.undo()
