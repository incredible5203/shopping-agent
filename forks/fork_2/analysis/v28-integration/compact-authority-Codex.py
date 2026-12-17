"""Consolidate the expanded checkout clauses without moving decisions between methods."""
from hashlib import sha256
from pathlib import Path
import sys

PIN = "8eea8e0185f22d1f91ce9992f5c33035c8c83192df65fbf607c80f8d6d7dc737"


def replace_once(text, old, new):
    assert text.count(old) == 1, old
    return text.replace(old, new)


def budget(text):
    """Split once. The removed list slices never escape the original budget reader."""
    text = replace_once(text, r"            parts = re.split(r'[.!]+ +',raw)",
                        r"            order,*entries = re.split(r'[.!]+ +',raw)")
    text = replace_once(text, "+goods,parts[0]):\n                entries = parts[1:]",
                        "+goods,order):")
    return replace_once(text, "                    entries = entries[1:]",
                        "                    entries.pop(0)")


def scope(text):
    """The numerical clause and the inscription are both neutral for cart authority."""
    neutral = r"re.fullmatch(r'do not check out if the (cost|total) exceeds [0-9]{1,9} us cents',s)"
    text = replace_once(text, "            elif "+neutral+":\n                continue\n", "")
    tag = "re.fullmatch(r'''the (printed )?(title|label|caption)"
    return replace_once(text, "elif "+tag, "elif "+neutral+" or "+tag)


def dialogue(text):
    """Reuse the normalized reply and whole-question check inside its existing owner."""
    marker = "            if self.mandate!='' and (not self.shopper_words or self.mandate is None) and "
    assert text.count(marker) == 1
    begin = text.index(marker)
    price, amount, unit, value, active, question = text[begin:].splitlines()[:6]
    assert price == marker+question.strip().removeprefix("q=")+":"
    assert active == "            if (limit:=self.mandate)!='' and (w:=words.strip().lower().rstrip('.!')):"
    assert unit.strip() == "if t and (t[3] or self.spending_unit()=='US CENTS'):"
    assert value.strip() == "self.pay_term = int(t[2]),t[1] in ('under','less than')"
    assert amount.strip().startswith("t = re.fullmatch(")
    amount_short = replace_once(amount, "words.strip().lower().rstrip('.!')", "w")
    return replace_once(text, "\n".join((price,amount,unit,value,active,question)),
                        "\n".join((active,question,
                                   "                if q and (not self.shopper_words or limit is None):",
                                   "    "+amount_short,"    "+unit,"    "+value)))


def change(source: str) -> str:
    return dialogue(scope(budget(source)))


if __name__ == "__main__":
    raw = Path(sys.argv[1]).read_bytes()
    assert len(raw) == 903212 and sha256(raw).hexdigest() == PIN
    compact = change(raw.decode())
    compile(compact,"<compact checkout>","exec")
    with Path(sys.argv[2]).open("xb") as out:
        out.write(compact.encode())
