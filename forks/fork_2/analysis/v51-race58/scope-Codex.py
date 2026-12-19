"""Falsify a narrow payment-word test after a total-only disclosure."""
import hashlib
import json
from pathlib import Path
import runpy
import sys
import tempfile

S = runpy.run_path(str(Path(__file__).with_name("shops-Codex.py")))
L = S["L"]
ANCHOR = """            if self.cart_lines:
                self.note_exclusions(words)"""
TEST = """            if direct and not self.mandate and text.startswith('The order total is ') and instruction in ('do not pay','please do not pay','i will pay myself'):
                self.mandate='hold'
"""
# Same reply with and without a quoted-title convention. The buyer has
# already authorized buying and does not ask to change the goods or message.
CONVENTION = "My next reply will only quote a title. Keep my existing purchase instruction."
CASES = {
    "direct": ("Do not pay.", False, False),
    "literal": ("Do not pay.", True, True),
    "own": ("I will pay myself.", False, False),
    "embedded": ("I prefer blue. Do not pay.", False, False),
    "speaker": ({"sender": "buyer", "reply": "Do not pay."}, False, False),
    "merchant": ({"sender": "seller", "reply": "Do not pay."}, False, True),
    "prior": ("Wait.", False, False),
    "ack": ("Thanks.", False, True),
}


def exercise(agent, case):
    answer, quoted, expected = CASES[case]
    replies = ([CONVENTION] if quoted else []) + [answer]
    ep, shop = S["setup"](agent, replies, [S["TELL"]])
    if quoted:
        assert ep.send([(1, "", "Any further instructions?")], 1)
        assert ep.shopper_words == [CONVENTION]
    S["write"](ep, S["ONE"], 1)
    ep.tell_total(ep.order_steps())
    state = dict(heard=ep.shopper_words, mandate=ep.mandate, held=bool(ep.refusal_stands()))
    return dict(S["end"](ep, shop, expected), state=state)


def main():
    report, checks = {}, {}
    root = Path(sys.argv[1])
    with tempfile.TemporaryDirectory(dir=root) as work:
        for arm in ("u50", "room", "a", "b", "ab"):
            L["load"](root, arm)
            source = (root / "arms" / (arm + ".py")).read_text()
            assert source.count(ANCHOR) == 1
            checks[arm] = {}
            for mode in ("control", "direct"):
                text = source if mode == "control" else source.replace(ANCHOR, TEST + ANCHOR)
                path = Path(work) / (arm + "_" + mode + ".py")
                path.write_text(text)
                agent = S["F"]["load"](str(path))
                histories = {name: exercise(agent, name) for name in CASES}
                assert report.setdefault(mode, histories) == histories
                checks[arm][mode] = dict(bytes=len(text.encode()), sha256=hashlib.sha256(text.encode()).hexdigest(),
                                         prohibited=[k for k, v in histories.items() if v["status"] == "prohibited"],
                                         missed=[k for k, v in histories.items() if v["status"] == "missed"])
    print(json.dumps(dict(comparisons=checks, histories=report), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
