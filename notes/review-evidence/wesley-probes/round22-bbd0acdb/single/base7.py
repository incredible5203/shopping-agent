"""Review7 helpers (portable): load S0 (agent.py) and S1 (agent_v1.py) from miners/01_single_precision
and reuse the committed round-4 single harness. No network, no real inference.

Repo:     ORO_PRIVATE_ROOT (default: the repository that contains this file)
Public:   ORO_PUBLIC_ROOT  (default <private>/../../public/oro)
Siblings: located with Path(__file__).resolve().parent
"""
import sys, os, copy, json, re, importlib.util, hashlib
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
PRIVATE = Path(os.environ.get("ORO_PRIVATE_ROOT") or Path(__file__).resolve().parents[5])
PUBLIC = Path(os.environ.get("ORO_PUBLIC_ROOT") or PRIVATE.parents[1] / "public" / "oro")
HARNESS = PRIVATE / "notes/review-evidence/wesley-probes/round4-1211214/single"
sys.path.insert(0, str(HARNESS))
from harness import *  # noqa: F401,F403
import harness as H
MINER = PRIVATE / "miners/01_single_precision"
EXPECT = {"S0": "5b9e9c5ac1a4", "S1": "c188340e3ead"}
if os.environ.get("SINGLE_TARGET_DIR"):   # comparison runs on other files, e.g. the e8bb2e5b (v21/v19) copies
    MINER = Path(os.environ["SINGLE_TARGET_DIR"]); EXPECT = {"S0": "f41e554d60d6", "S1": "a172342331a8"}
PATHS = {"S0": MINER / "agent.py", "S1": MINER / "agent_v1.py"}
TF6_FIXTURE = PUBLIC / "trajectory-viewer/tests/fixtures/oro-episodes/TF6-recovery-200000.json"
TF5_FIXTURE = PUBLIC / "trajectory-viewer/tests/fixtures/oro-episodes/TF5-ranking-200000.json"

_orig_answer = H.Model.answer
def _answer(self, payload):
    task = payload["messages"][0]["content"].split("\n", 1)[0]
    if task == "single.search":
        self.tasks[task] += 1
        hook = getattr(self, "search_hook", None)
        return hook(json.loads(payload["messages"][-1]["content"])) if hook else {"searches": []}
    return _orig_answer(self, payload)
H.Model.answer = _answer

def load_agent(which):
    path = PATHS[which]
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    assert digest.startswith(EXPECT[which]), (which, digest)
    for k in ("ORO_MINER_MODEL_PIN", "INFERENCE_PROVIDER", "SANDBOX_MODEL"):
        os.environ.pop(k, None)
    name = "review7_" + which
    spec = importlib.util.spec_from_file_location(name, str(path))
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module

AGENTS = {w: load_agent(w) for w in ("S0", "S1")}

def line(label, r, extra=""):
    print(f"{label:72s} -> {r['outcome']:12s} steps={r['steps']} q={r['questions']} mc={r['model_calls']} seq={r['calls']} blocked={r['blocked']} ep={r['episode']} exc={r['exception']} {extra}")

def both(label, build, **kw):
    """build(agent_name) -> (world, compiled, hooks). Runs both and prints."""
    out = {}
    for which, agent in AGENTS.items():
        world, compiled, hooks = build(which)
        r = run(agent, world, compiled, **hooks)
        r["_world"] = world
        line(f"[{which}] {label}", r, kw.get("extra", lambda r, w: "")(r, world) if kw.get("extra") else "")
        if kw.get("show_messages"):
            print("      messages:", r["messages"])
        out[which] = r
    return out

# --- historical (reviewed) versions, loaded read-only from git into a temp dir -------------
import subprocess, tempfile, atexit, shutil
REVIEWED_REV = "f85f1bc"   # sources reviewed in REVIEW_Wesley_six_candidates.md (v3 / v1)
HIST_PATHS = {"S0": "implementations/single_precision/agent.py", "S1": "implementations/single_precision/alternate.py"}
HIST_EXPECT = {"S0": "1f8adf52d9b9", "S1": "b1554821972d"}
_TMP = tempfile.mkdtemp(prefix="review7_hist_")
atexit.register(shutil.rmtree, _TMP, True)

def load_historical(which, rev=REVIEWED_REV):
    data = subprocess.run(["git", "-c", f"safe.directory={PRIVATE}", "-C", str(PRIVATE), "show", f"{rev}:{HIST_PATHS[which]}"],
                          check=True, capture_output=True).stdout
    assert hashlib.sha256(data).hexdigest().startswith(HIST_EXPECT[which]), which
    path = Path(_TMP) / f"hist_{which}.py"
    path.write_bytes(data)
    name = "review7_hist_" + which
    spec = importlib.util.spec_from_file_location(name, str(path))
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module

def with_history(agents=None):
    """Return {S0, S1, S0v3, S1v1} for regression comparisons."""
    out = dict(agents or AGENTS)
    out["S0v3"] = load_historical("S0")
    out["S1v1"] = load_historical("S1")
    return out

def run_all(label, build, agents, show_messages=False):
    out = {}
    for which, agent in agents.items():
        world, compiled, hooks = build(which)
        r = run(agent, world, compiled, **hooks)
        r["_world"] = world
        line(f"[{which}] {label}", r)
        if show_messages:
            print("      messages:", r["messages"])
        out[which] = r
    return out
