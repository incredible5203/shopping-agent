"""Temporary alternatives for v56. Never write an installed or numbered source."""
from hashlib import sha256
from pathlib import Path
import runpy,sys,json

F=Path("forks/fork_2")
A=F/"analysis"
T=runpy.run_path(str(A/"v56-plan/trials-Codex.py"))
B=T["T"]["B"]
once=T["once"]
PIN="178b98e5dbb8b12b7feda5f7b3458332bb3622cc57f0d6a7cbca479ea2d129c3"


def change(text,arm):
    if arm=="k":
        text=once(text,'leave (?:my|the) (?:cart|basket) alone|',
                  'leave (?:my|the) (?:cart|basket) alone|keep (?:my|the) (?:cart|basket) (?:as it is|unchanged)|')
        return once(text,'(?:change|edit|modify) (?:my|the) (?:cart|basket))",s):','(?:change|edit|modify|touch) (?:my|the) (?:cart|basket))",s):')
    if arm=="p":
        return once(text,'leave (?:payment|checkout) to me|',"""leave (?:payment|checkout) to me|i(?:'ll| will) arrange my own payment|""")
    if arm=="n":
        return once(text,"a.get(prop.strip())=='not '+value.strip()",
                    "re.fullmatch('(?i:not) '+re.escape(value.strip()),str(a.get(prop.strip())))")
    if arm=="h":
        return once(text,"self.observed_attrs[ident]=node.get('attributes')",
                    "self.observed_attrs[ident]=node.get('attributes',old.get('attributes'))")
    if arm=="m":
        return once(text,"self.observed_attrs[ident]=node.get('attributes')",
                    "if node.keys()!={self.id_key,'quantity','price'}:self.observed_attrs[ident]=node.get('attributes')")
    if arm=="d":
        return once(text,"a.get(prop.strip())=='not '+value.strip()",
                    "prop.strip() in a and a[prop.strip()]!=value.strip()")
    if arm=="x":
        return once(text,'and self.opening_block(True) and self.opening_block(False):','and self.opening_block(True):')
    if arm=="l":
        return once(text,'        if self.msg_used or self.shopper_words:return False',
                  """        if not edit and 'arrange my own payment' in self.request.lower():return True
        if self.msg_used or self.shopper_words:return False""")
    if arm=="a":return T["edit"](text,"p")
    raise KeyError(arm)


def build(text,arm):
    for k in arm:text=change(text,k)
    return text


def main(folder):
    source=(F/"agent_v56.py").read_bytes()
    assert sha256(source).hexdigest()==PIN and len(source)==899798
    if "--working" in sys.argv:assert source==(F/"agent.py").read_bytes()==(F/"dist/agent.py").read_bytes()
    text=source.decode()
    arms=dict(base=B["control"](),u56=text)
    for k in ("k","p","kp","n","kn","pn","kpn","h","m","mn","kpmn","d","x","kpx","l","a","kpna"):
        arms[k]=build(text,k)
        assert arms[k]==build(text,k[::-1])
        compile(arms[k],k,"exec")
    return dict(B["save"](folder,arms),reference=PIN)


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1])),indent=1))
