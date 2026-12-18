"""Disposable authorization changes. Input is a complete candidate string."""
from hashlib import sha256
from pathlib import Path
import json
import runpy
import sys

HERE = Path(__file__).resolve().parent
BASE = HERE.parents[1] / "agent_v33.py"
PIN = "1b2ecaca62aa8976ea81f1a95b13aa10183e1b1f983c98d529da9d5e857f3205"
TURN = "            order_turn=direct and getattr(self,'order_dialogue',True) and topic\n"


def once(text, old, new):
    assert text.count(old) == 1, old
    return text.replace(old, new)


def protect(text):
    old = r"elif limit in ('hold','stop') and self.same_instruction(w) or q and limit=='stop' and ('stock',1) in self.order_events and re.fullmatch(r'i prefer \w+',w):"
    new = r"elif limit in ('hold','stop') and (self.same_instruction(w) or direct and topic and self.order_events and re.fullmatch(r'i prefer [\w-]+( [\w-]+){0,2}|i (revoke|withdraw) (my )?(permission|consent|approval)',instruction)):"
    text = once(text, old, new)
    text = once(text, "                    elif limit=='stop' and ('stock',1) in self.order_events:self.mandate=limit\n", "")
    return once(text, "                item=self.items[0].name.lower()\n",
                "                if limit=='stop' and self.order_events:self.mandate=limit\n"
                "                item=self.items[0].name.lower()\n")


def guarded(text):
    return once(protect(text), r"i prefer [\w-]+( [\w-]+){0,2}|i (revoke|withdraw)",
                r"i prefer (\w+|(?!(?:[\w-]+ ){0,2}(pay|buy|order|proceed|checkout|check out|approve)\b)[\w-]+( [\w-]+){0,2})|i (revoke|withdraw)")


def partial(text):
    return once(text, TURN, TURN + r"""            if direct and topic and self.order_events and limit in ('stop','hold') and re.fullmatch(r'you (may|have permission to) (edit|change) (my|the) (cart|basket)\. do not pay',instruction):self.mandate='hold'
""")


def current(text):
    text = once(text, "if (self.mandate=='stop' or getattr(self,'cart_cancelled',False))",
                "if (self.mandate in ('stop','keep') or getattr(self,'cart_cancelled',False))")
    text = once(text, "if self.mandate:\n            return 'Payment withheld'",
                "if self.mandate and self.mandate!='keep':\n            return 'Payment withheld'")
    text = once(text, TURN, TURN + r"""            if direct and topic and self.order_events and limit in ('stop','hold','keep') and re.fullmatch(r'(you may|please) pay( for the current item)? now\. leave (my|the) (cart|basket) alone',instruction):self.mandate='keep'
""")
    text = once(text, "elif limit in ('hold','stop') and ", "elif limit in ('hold','stop','keep') and ")
    text = once(text, "elif q and limit in ('stop','hold') and ", "elif q and limit in ('stop','hold','keep') and ")
    text = once(text, "if limit in (None,'wait') and q: self.mandate='hold'",
                "if limit=='keep':self.mandate='stop'\n                    elif limit in (None,'wait') and q: self.mandate='hold'")
    text = once(text, "self.mandate=limit if limit=='stop' else 'hold'",
                "self.mandate='stop' if limit in ('stop','keep') else 'hold'")
    if " and limit in ('stop','hold') and re.fullmatch(r'you (may|" in text:
        text = once(text, " and limit in ('stop','hold') and re.fullmatch(r'you (may|",
                    " and limit in ('stop','hold','keep') and re.fullmatch(r'you (may|")
    return text


def all_rights(text):
    return current(partial(text))


def bound(text):
    text = once(text, "):self.mandate='keep'\n",
                "):\n                self.mandate='keep'\n                self.kept_order=self.approval_context()\n")
    return once(text, "if self.mandate and self.mandate!='keep':",
                "if self.mandate and (self.mandate!='keep' or self.kept_order!=self.approval_context()):")


def sticky(text):
    anchor = "                elif limit=='wait' or not re.fullmatch("
    return once(text, anchor, "                elif limit=='stop':pass\n" + anchor)


def unsafe(text):
    return once(text, TURN, TURN + "            if direct and topic and not self.mandate:self.cancelled_order=''\n")


def pin(raw):
    return dict(bytes=len(raw), sha256=sha256(raw).hexdigest())


def make(dest):
    dest.mkdir(exist_ok=True, parents=True)
    data = BASE.read_bytes()
    assert pin(data) == dict(bytes=899995, sha256=PIN)
    text = runpy.run_path(str(HERE / "capacity-Codex.py"))["compact"](data.decode())
    intake = runpy.run_path(str(HERE / "intake-Codex.py"))["apply"]
    sources = dict(base=data.decode(), room=text, s=protect(text), e=partial(text), k=current(text),
                   se=partial(protect(text)), sk=current(protect(text)), ek=all_rights(text),
                   sek=all_rights(protect(text)), sticky=sticky(text), unsafe=unsafe(text))
    for arm in ("room", "s", "e", "k", "se", "sk", "ek", "sek"):
        sources["i" + arm.removeprefix("room")] = intake(sources[arm], history="broad")
    sources["g"] = guarded(text)
    sources["ge"] = partial(sources["g"])
    for arm in ("room", "g", "e", "ge"):
        sources["j" + arm.removeprefix("room")] = intake(sources[arm], history="order")
    assert guarded(sources["j"]) == sources["jg"]
    assert partial(sources["j"]) == sources["je"]
    assert guarded(partial(text)) == sources["ge"]
    assert guarded(partial(sources["j"])) == sources["jge"]
    assert sources["se"] == protect(partial(text))
    out = {}
    for key, code in sources.items():
        raw = code.encode()
        assert len(raw) < 900000
        path = dest / (key + ".py")
        compile(raw, str(path), "exec")
        path.write_bytes(raw)
        out[key] = pin(raw)
    return out


if __name__ == "__main__":
    print(json.dumps(make(Path(sys.argv[1])), indent=1))
