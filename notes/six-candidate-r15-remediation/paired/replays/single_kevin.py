"""Adapted from notes/six-candidate-r15-assessment/single/replay.py (Kevin branch).

Differences from the original (recorded by SHA-256 in cases.py): the root is the
materialized paired tree; slots S0/S1 load this tree's implementation sources;
S0old/S1old still load immutable 5963aa9 Git objects (identical in both trees);
no command/before-file record is written (the paired runner owns outputs).
"""
import hashlib, importlib.util, os, pathlib, runpy, subprocess, sys, tempfile, types
sys.dont_write_bytecode = True
ROOT = pathlib.Path(os.environ["ORO_PAIRED_ROOT"])
name = sys.argv[1]
assert name in {"r15_multiunit_regr", "r15_quote_fee", "r15_buytool", "r15_approval"}
folder = ROOT / "notes/review-evidence/kevin-probes/r15-62b7640/review-single"


def load(path, n):
    s = importlib.util.spec_from_file_location(n, path); m = importlib.util.module_from_spec(s); sys.modules[n] = m; s.loader.exec_module(m); return m


with tempfile.TemporaryDirectory(prefix="oro-r15-paired-git-") as tmp:
    sys.path[:0] = [str(ROOT / "tests"), str(ROOT.parents[1] / "public/oro"), str(ROOT / "notes/review-evidence/kevin-probes/r11-7a65782/S0")]
    import harness, pytest
    fake = types.ModuleType("lib15"); fake.A = {}; fake.SLOTS = ("S0old", "S0", "S1old", "S1")

    class MP:
        def __enter__(self):
            self.mp = pytest.MonkeyPatch()
            for key in ("INFERENCE_PROVIDER", "SANDBOX_MODEL", "ORO_MINER_MODEL_PIN"):
                self.mp.delenv(key, raising=False)
            return self.mp

        def __exit__(self, *args):
            self.mp.undo()
    fake.MP = MP
    for slot, filename in [("S0", "agent.py"), ("S1", "alternate.py")]:
        fake.A[slot] = load(ROOT / "implementations/single_precision" / filename, "r15_paired_" + slot)
        raw = subprocess.check_output(["git", "show", "5963aa9:implementations/single_precision/" + filename], cwd=ROOT)
        p = pathlib.Path(tmp) / slot / filename; p.parent.mkdir(); p.write_bytes(raw)
        fake.A[slot + "old"] = load(p, "r15_paired_old_" + slot)
    sys.modules["lib15"] = fake
    script = folder / "probes" / (name + ".py")
    sys.argv = [str(script)]
    runpy.run_path(str(script), run_name="__main__")
