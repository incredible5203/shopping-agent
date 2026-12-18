"""Temporary transformations on the frozen v33 source and supplied planning copies."""
from hashlib import sha256
from pathlib import Path
import json

HERE = Path(__file__).resolve().parent
FORK = HERE.parents[1]
FROZEN = FORK / "agent_v33.py"
PIN = "1b2ecaca62aa8976ea81f1a95b13aa10183e1b1f983c98d529da9d5e857f3205"
OPTIONAL = "'?' if ' ' not in hits[0] else ''"
FILTER = (r" or not re.search(r'\b(?:i|you|it|me|my|we|us|your|payment|purchase|charge|consent|agree|"
          r"accept|permission|approval|waive|release|complete|finali[sz]e|place|settle|authorized?|"
          r"sure|fine|good|right|proceed|pay|order|buy|checkout|go|yes|ok(?:ay)?)\b',hits[0],re.I)")
BEFORE = "            self.record_spending(words, 'shopper reply')"
OFFERS = "                    if prior_term and self.pay_term is None:self.pay_term = prior_term"
START = "            if scoped or limit!='' and w and q and "
TERM = "                    self.pay_term = int(t[2]),t[1] in ('under','less than')"
CURRENCY = "(us )?cents',w)\n                if t and "
DIRECT = "direct and topic and not limit and active"
PREFIX = "i withdraw my prior condition. "


def source():
    raw = FROZEN.read_bytes()
    assert len(raw) == 899995 and sha256(raw).hexdigest() == PIN
    assert json.loads(FROZEN.with_suffix(".json").read_bytes())["artifact"]["sha256"] == PIN
    return raw.decode()


def once(source, old, new):
    assert source.count(old) == 1, old
    return source.replace(old, new)


def trial(source):
    return once(source, OPTIONAL, OPTIONAL.replace(" else", FILTER + " else"))


def hue(source):
    gate = (r" or key in ('color','colour','finish') and re.search(r' (black|white|red|yellow|blue|green|brown|"
            r"purple|pink|orange|gr[ae]y)$',hits[0],re.I) and not re.search(r'\b(i|you|we|me|my|your|it|us|"
            r"charge|payment|purchase|consent|waive|release|accept|agree|card|pay|buy|order|checkout|go|yes)\b',hits[0],re.I)")
    return once(source, OPTIONAL, OPTIONAL.replace(" else", gate + " else"))


def wide(source):
    return once(source, OPTIONAL, "'?'")


def sticky(source):
    return once(source, "if getattr(self,'pay_term',None) and channel!='brief':", "if False:")


def replacement(source, continuity=True):
    s = once(source, BEFORE, "            active=getattr(self,'pay_term',None)\n" + BEFORE)
    ready = DIRECT
    if continuity:
        ready += " and self.msg_used==getattr(self,'term_turn',0)+1"
        s = once(s, OFFERS, OFFERS + "\n                    if self.pay_term and self.msg_used==getattr(self,'term_turn',0)+1:self.term_turn=self.msg_used")
        s = once(s, TERM, TERM + "\n                    self.term_turn=self.msg_used")
    s = once(s, START, "            revise=" + ready + "\n" + START.replace("if scoped", "if revise or scoped"))
    return once(s, CURRENCY, CURRENCY.replace(",w)", f",w.removeprefix({PREFIX!r}) if revise else w)"))
