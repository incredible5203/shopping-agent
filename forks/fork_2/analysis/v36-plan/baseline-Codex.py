"""Pin committed v35 and the last frozen version, and verify a layout-only trial."""
from hashlib import sha256
from pathlib import Path
import json
import runpy
import subprocess
import sys

HERE = Path(__file__).resolve().parent
FORK = HERE.parents[1]
LAYOUT = runpy.run_path(str(HERE.parent/"v34-plan/capacity-Codex.py"))
REV = "d16f1d28c9d1d0462890857347b73049369218ed"
PIN = "23d3b69d3d40f4635cc930311aa3dcdbd2da040fdaea69484d8dcd3b4849700e"
ROOM = "792000bd1fd2346b432aacfafb674119655720ff5a8226e3933a051a61f413e4"


def original(name):
    return subprocess.check_output(["git", "show", REV+":forks/fork_2/"+name], cwd=HERE)


def control(working=False):
    data = original("agent.py")
    assert len(data) == 899314 and sha256(data).hexdigest() == PIN
    assert original("dist/agent.py") == data
    if working:
        assert data == (FORK/"agent.py").read_bytes() == (FORK/"dist/agent.py").read_bytes()
    for name in ("agent_v34.py", "agent_v34.json", "dist/gate-v34.json"):
        assert original(name) == (FORK/name).read_bytes()
    return data.decode()


def compact(text):
    room = LAYOUT["compact"](text, 1)
    assert len(room.encode()) == 897475 and sha256(room.encode()).hexdigest() == ROOM
    return room


def save(root, trials):
    root.mkdir(exist_ok=False)
    pins = {}
    for key, text in trials.items():
        raw = text.encode()
        assert len(raw) < 900000, (key,len(raw))
        compile(raw, "agent.py", "exec")
        (root/(key+".py")).write_bytes(raw)
        pins[key] = dict(bytes=len(raw), sha256=sha256(raw).hexdigest(), room=899999-len(raw))
    return dict(control=PIN, trials=pins)


if __name__ == "__main__":
    if not __debug__: raise SystemExit("Require assertions")
    raw = control("--working" in sys.argv)
    stage = compact(raw)
    verified = LAYOUT["inspect"](raw, stage)
    result = save(Path(sys.argv[1]), dict(base=raw, room=stage))
    print(json.dumps(dict(result, layout=verified), indent=1))
