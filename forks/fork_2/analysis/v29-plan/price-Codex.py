"""Temporary price updates. Inputs are v28 spr + itv, with either gate setting."""
from hashlib import sha256
from pathlib import Path
import sys

PIN="ff5386cdecb73aa34df0854583a8752974c6e33632a127f7b1e2e980e32bdba0"


def edit(text,old,new):
    assert text.count(old)==1,old
    return text.replace(old,new)


def change(text):
    """Update an active condition independently of whether action transitions are enabled."""
    text=edit(text,"            if ((limit:=self.mandate)!='' or property_reply and re.fullmatch(",
              "            actions = (limit:=self.mandate)!='' or property_reply and re.fullmatch(")
    text=edit(text,"self.request.strip(),re.I)) and (w:=words.strip().lower().rstrip('.!')):",
              "self.request.strip(),re.I)\n            if (actions or ceiling) and (w:=words.strip().lower().rstrip('.!')):")
    branch="                if q and re.fullmatch(r'(yes,? (but )?)?(only after|"
    return edit(text,branch,"            if actions and w:\n"+branch)


def variants(source):
    new=change(source)
    entry="                if ceiling and q and asking and not property_reply and w in "
    number="                if q and not property_reply and (not self.shopper_words or limit is None):"
    wide=edit(new,number,number.replace(" and not property_reply",""))
    forced=edit(new,"            if actions and w:\n",
                "            if ceiling and asking: self.pay_term=ceiling\n            if actions and w:\n")
    prop=edit(new,entry,r"""                if ceiling and q and re.fullmatch(r'[a-z-]+(?:,? please| would be (?:great|nice|perfect))',w):
                    self.pay_term=ceiling
"""+entry)
    return dict(control=source,approval=edit(new,number,number.replace("if q","if actions and q")),
                numeric=edit(new,entry,entry.replace("if ceiling","if actions and ceiling")),combined=new,
                property=prop,unscoped=wide,blind=forced)


if __name__=="__main__":
    raw=Path(sys.argv[1]).read_bytes()
    assert sha256(raw).hexdigest()==PIN
    result=change(raw.decode())
    compile(result,"<source>","exec")
    with Path(sys.argv[2]).open("x") as out:
        out.write(result)
