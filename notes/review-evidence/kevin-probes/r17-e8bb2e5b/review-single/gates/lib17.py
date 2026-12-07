"""R16 loader: current S0/S1 (miners/, v19/v17), previous v18/v16 (git show 62b7640),
submitted S0 (git show 4520891, sha 05d0da80...). S1 at 4520891 == current S1 (1bd69388). No repo writes.
Identities are recorded, never asserted."""
import sys, importlib.util, hashlib
sys.dont_write_bytecode = True
PRIV = "/work/_tensor/oro/private/oro"
PUB = "/work/_tensor/oro/public/oro"
HERE = "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r16-497a90f0/review-single"
sys.path[:0] = [PRIV + "/tests", PUB, PRIV + "/notes/review-evidence/kevin-probes/r11-7a65782/S0"]
import pytest  # noqa
import harness  # stubs src.agent.proxy_client
def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec); sys.modules[name] = m; spec.loader.exec_module(m)
    m._sha = hashlib.sha256(open(path, "rb").read()).hexdigest()[:8]
    return m
PATHS = {"S0prev": "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r17-e8bb2e5b/review-single/old/S0_v19.py", "S0": PRIV + "/miners/01_single_precision/agent.py",
         "S1prev": "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r17-e8bb2e5b/review-single/old/S1_v17.py", "S1": PRIV + "/miners/01_single_precision/agent_v1.py"}
A = {k: load(v, "r16_" + k) for k, v in PATHS.items()}
SLOTS = ("S0prev", "S0", "S1prev", "S1")
def ident():
    return " ".join(f"{k}={A[k].IMPLEMENTATION_ID.rsplit('.',1)[-1]}@{A[k]._sha}" for k in A)
class MP:
    def __enter__(self):
        self.mp = pytest.MonkeyPatch()
        for k in ("INFERENCE_PROVIDER", "SANDBOX_MODEL", "ORO_MINER_MODEL_PIN"):
            self.mp.delenv(k, raising=False)
        return self.mp
    def __exit__(self, *a):
        self.mp.undo()
