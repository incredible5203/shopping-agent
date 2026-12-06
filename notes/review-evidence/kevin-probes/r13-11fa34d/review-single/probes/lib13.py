"""r13 review loader: imports the r12 probe lib + r11 S0 harness read-only. No repo writes."""
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r12-4ff492d/review-single/probes")
sys.path.insert(0, "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r11-7a65782/S0")
import lib
from lib import MP, PRIV, PUB
A = lib.agents()
import subprocess, hashlib
from pathlib import Path as _P
_HERE = _P(__file__).resolve().parent
def load_prev():
    """v15/v13 from 4ff492d, written to this scratch folder only."""
    out = {}
    for slot, fn, sha in (("S0p", "agent.py", "8e612a51408aa9ab3ba432ed4fce995edd4fb4163cde18e7083779f09f222ef7"),
                          ("S1p", "alternate.py", "b478e004f85a065f8191f1c3eb27ba3dc912503420d34aa36a869bb4e2c044f2")):
        raw = subprocess.check_output(["git", "show", "4ff492d:implementations/single_precision/" + fn], cwd=str(PRIV))
        assert hashlib.sha256(raw).hexdigest() == sha
        p = _HERE / ("prev_" + slot + ".py"); p.write_bytes(raw)
        out[slot] = lib.load(p, "prev_" + slot)
    return out
