"""Shared loader for r12 single-family review probes. Read-only use of repo files."""
import copy, importlib.util, json, subprocess, sys, types, hashlib
from pathlib import Path
PRIV = Path("/work/_tensor/oro/private/oro")
PUB = Path("/work/_tensor/oro/public/oro")
sys.path[:0] = [str(PRIV / "tests"), str(PUB)]
import pytest  # noqa

S0 = PRIV / "miners/01_single_precision/agent.py"
S1 = PRIV / "miners/01_single_precision/agent_v1.py"
SCR = Path(__file__).resolve().parent

def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec); sys.modules[name] = m; spec.loader.exec_module(m); return m

def load_old(slot):
    fn = 'agent.py' if slot == 'S0' else 'alternate.py'
    raw = subprocess.check_output(['git', 'show', '7a65782:implementations/single_precision/' + fn], cwd=PRIV)
    p = SCR / ('old_' + slot + '.py'); p.write_bytes(raw)
    return load(p, 'old_' + slot)

def agents(old=False):
    out = {'S0': load(S0, 'r12_s0'), 'S1': load(S1, 'r12_s1')}
    if old:
        out['S0old'] = load_old('S0'); out['S1old'] = load_old('S1')
    return out

class MP:
    """Context manager wrapping pytest.MonkeyPatch with env cleanup."""
    def __enter__(self):
        self.mp = pytest.MonkeyPatch()
        for k in ("INFERENCE_PROVIDER", "SANDBOX_MODEL", "ORO_MINER_MODEL_PIN"):
            self.mp.delenv(k, raising=False)
        return self.mp
    def __exit__(self, *a):
        self.mp.undo()
