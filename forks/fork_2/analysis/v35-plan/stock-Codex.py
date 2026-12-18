"""Narrow follow-up experiments after a confirmed joint restriction."""
from hashlib import sha256
from pathlib import Path
import json
import runpy
import sys

HERE = Path(__file__).resolve().parent
FORK = HERE.parents[1]
PIN = "8a508aa754cfc8553013a533afbeefd04015453cea0ab125cc768f11c9a35d25"
PAY = r"(you may|please) pay( for the current item)? now\. leave (my|the) (cart|basket) alone"
TURN = "            order_turn=direct and getattr(self,'order_dialogue',True) and topic\n"
CURRENT = "            if direct and topic and self.order_events and limit in ('stop','hold') and re.fullmatch(r'you (may|"
REPEAT = "                    scoped or order_turn and (('stock',1) in self.order_events"
STOP = "                self.mandate='stop'\n            if self.cancelled_order and direct and topic"
CANCEL = "if limit=='stop' and self.order_events:self.mandate=limit"


def once(text, old, new):
    assert text.count(old)==1, (old, text.count(old))
    return text.replace(old,new)


def apply(text, parts="bec", mode="narrow"):
    if not parts:
        return text
    follow = "direct and topic and self.order_events and getattr(self,'joint_at',-1)==self.msg_used-1"
    if mode == "broad":
        follow = "direct and topic and self.order_events"
    if mode == "stale":
        follow = "direct and topic and self.order_events and getattr(self,'joint_at',0)"
    text = once(text, TURN, TURN+"            linked="+follow+"\n")
    if "e" in parts:
        text = once(text, CURRENT, CURRENT.replace("limit in ('stop','hold')", "(linked or limit in ('stop','hold'))"))
    if "b" in parts:
        text = once(text, REPEAT, REPEAT.replace("scoped or", "scoped or linked or"))
    if "c" in parts:
        text = once(text, CANCEL,"if (linked or limit=='stop') and self.order_events:self.mandate='stop'")
    return once(text, STOP, STOP.replace("            if self.cancelled_order",
                "                self.joint_at=self.msg_used\n"
                "            elif linked and (self.mandate in ('stop','hold') and instruction.startswith(('i prefer ','you ')) or re.fullmatch(r'"
                + PAY + "',instruction)):self.joint_at=self.msg_used\n"
                "            if self.cancelled_order"))


def control(path):
    raw = path.read_bytes()
    assert len(raw) == 899816 and sha256(raw).hexdigest() == PIN
    frozen = FORK / "agent_v34.py"
    if frozen.exists():
        assert raw == frozen.read_bytes()
    return raw.decode()


def generate(root, path):
    root.mkdir(exist_ok=True,parents=True)
    source = control(path)
    room = runpy.run_path(str(HERE.parent/"v34-plan/capacity-Codex.py"))["compact"](source,5)
    sources = {"base":source,"room":room}
    for key in ("b","e","c","be","bc","ec","bec"):
        sources[key] = apply(room,key)
    sources["broad"] = apply(room,mode="broad")
    sources["stale"] = apply(room,mode="stale")
    sources["sticky"] = runpy.run_path(str(HERE.parent/"v34-plan/stock-arms-Codex.py"))["sticky"](apply(room))
    out = {}
    for key,text in sources.items():
        raw = text.encode()
        assert len(raw)<900000
        target = root/(key+".py")
        target.write_bytes(raw)
        out[key] = dict(bytes=len(raw), sha256=sha256(raw).hexdigest())
    return out


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Require assertions")
    print(json.dumps(generate(Path(sys.argv[1]), Path(sys.argv[2])),indent=1))
