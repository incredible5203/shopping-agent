"""Add positive surface evidence at the existing fresh verified selection only."""
from hashlib import sha256
from pathlib import Path

HERE=Path(__file__).resolve().parent
FORK=HERE.parents[1]
PIN="8a508aa754cfc8553013a533afbeefd04015453cea0ab125cc768f11c9a35d25"
HUE=r"re.search(r' (black|white|red|yellow|blue|green|brown|purple|pink|orange|gr[ae]y)$',hits[0],re.I)"
FINISH=r"brushed|polished|matte|satin|glossy|metallic|hammered|textured|lacquered|anodized"
SHADE=r"dark|light|deep|bright|muted|pale|soft|vivid|dull|dusty"
EXCLUDE=r"permission|approval|authorize|credit|debit|bill|transaction|cart|basket|allow|transfer|proceed|confirm|funds|money|cash|price|cost"


def control(path=None):
    frozen=FORK/"agent_v34.py"
    raw=(path or frozen).read_bytes()
    if frozen.exists():
        assert raw==frozen.read_bytes()
    assert len(raw)==899816 and sha256(raw).hexdigest()==PIN
    return raw.decode()


def modify(text,pattern,exclude=True):
    assert text.count(HUE)==1
    gate=rf"re.search(r'^({pattern}) [a-z]',hits[0],re.I)"
    if exclude:
        gate += rf" and not re.search(r'\b({EXCLUDE})\b',hits[0],re.I)"
    return text.replace(HUE,"("+HUE+" or "+gate+")")


def apply(text):
    return modify(text,FINISH)
