"""Disposable cart-authority variants for testing. All substitutions are unique."""
from hashlib import sha256
from pathlib import Path
import json
import subprocess

HERE = Path(__file__).resolve().parent
FORK = HERE.parents[1]
PIN = "1c3083ead580864f935b212d412f9844e9e4aa63297c94bc016b30492e8ece4c"
CANCEL = "            if self.cancelled_order and order_turn and len(self.items)==1"
CLEAR = "                elif limit=='wait' or not re.fullmatch("


def source():
    def committed(name):
        return subprocess.check_output(["git", "show", "5cc2794cb:forks/fork_2/" + name], cwd=FORK)
    raw = committed("agent.py")
    assert raw == committed("dist/agent.py") and len(raw) == 899817 and sha256(raw).hexdigest() == PIN
    if (FORK / "agent_v32.json").exists():
        assert raw == (FORK / "agent_v32.py").read_bytes()
        assert json.loads((FORK / "agent_v32.json").read_text())["artifact"]["sha256"] == PIN
    return raw.decode("utf8")


def replace(text, old, new):
    assert text.count(old) == 1, old
    return text.replace(old, new)


def trial(text):
    return replace(text, CANCEL, CANCEL.replace("if self.", "elif self."))


def narrow(text):
    return replace(text, CANCEL, CANCEL.replace("order_turn", "(order_turn or direct and topic and limit=='stop' and ('stock',1) in self.order_events)"))


def carry(text):
    text = replace(text, CANCEL, CANCEL.replace("order_turn", "direct and topic"))
    return replace(text, "                    self.cart_cancelled=True\n",
                   "                    if order_turn:self.cart_cancelled=True\n"
                   "                    elif limit=='stop':self.mandate=limit\n")


def sticky(text):
    return replace(text, CLEAR, "                elif limit=='stop':pass\n" + CLEAR)


def broad(text):
    spot = "                self.cancelled_order = words[:300]\n"
    return replace(text, spot, spot + "                if limit=='stop' and ('stock',1) in self.order_events:self.mandate=limit\n")


def preference(text):
    test = "elif limit in ('hold','stop') and self.same_instruction(w)"
    return replace(text, test, test + r" or q and limit=='stop' and ('stock',1) in self.order_events and re.fullmatch(r'i prefer \w+',w)")


def partial(text):
    # Deliberately test the risk of overloading the cancellation latch.
    block = """                elif q and limit=='stop' and ('stock',1) in self.order_events and re.fullmatch(r'you may (?:edit|change) (?:my|the) (?:basket|cart)\\. do not pay',w):self.mandate='hold'
                elif q and limit=='stop' and ('stock',1) in self.order_events and re.fullmatch(r'you may pay now\\. leave (?:my|the) (?:basket|cart) alone',w):
                    self.mandate=''
                    self.cart_cancelled=True
"""
    return replace(text, CLEAR, block + CLEAR)


def variants(text):
    return dict(base=text, trial=trial(text), narrow=narrow(text), sticky=sticky(text),
                preference=preference(text), partial=partial(text),
                both=trial(preference(text)), all=trial(partial(preference(text))))


def pin(text):
    raw = text.encode("utf8")
    compile(raw, "<trial>", "exec")
    return dict(bytes=len(raw), sha256=sha256(raw).hexdigest())


if __name__ == "__main__":
    raw = source()
    print(json.dumps({f.__name__: pin(f(raw)) for f in (trial, narrow, sticky)}, indent=1))
