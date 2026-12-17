"""Independent, reversible changes within Interview.note_reply on the integrated v28."""
from hashlib import sha256
from pathlib import Path
import sys

PIN="47e93caf68b77011cdc2f0a736e63f5ebb07dca6e68defc6faa9520a70796b08"
START="    def note_reply(self, reply, sent, number, text):\n"
END="    def take_heard("
RAW="answer in (words,{'reply':words},{'value':words})"
ENTER="            if (limit:=self.mandate)!='' and (w:=words.strip().lower().rstrip('.!')):"
BRANCH="                elif limit=='wait' or not re.fullmatch("
PROP=r"""            property_reply = not self.shopper_words and re.fullmatch(
                r'what (?:colou?r|material|texture|size)(?: or (?:colou?r|material|texture|size))? would you like for the [\w -]+\?',text.strip(),re.I)
            if ((limit:=self.mandate)!='' or property_reply and re.fullmatch(
                    r'(?:please )?(?:buy|order) (?:one|an?|1) [\w -]+[.!]?',self.request.strip(),re.I)) and (w:=words.strip().lower().rstrip('.!')):"""
NEUTRAL=r"""                elif limit in ('hold','stop') and q and (
                        re.fullmatch(r'((?:i prefer |size )[a-z-]+(?: [a-z-]+)?|[a-z-]+(?: is fine|, please))',w)
                        and not re.search(r'\b((?:pay|check|order|buy|charg|approv|settl|purchas|proceed|authori|submit|confirm|finish|complet|finali|process|bill|transaction|permission|consent|execu)\w*|it|that|this|go|yes|do)\b',w)):
                    pass
"""
GENERIC=r"""                elif limit in ('hold','stop') and q and not asking and w in ('yes, proceed','yes proceed','no'):
                    pass
"""
BAD=r"""                elif limit in ('hold','stop') and w.endswith(' is fine'):
                    pass
"""


def trial(source,flags):
    assert source.count(START)==1
    begin=source.index(START)
    end=source.index(END,begin)
    text=source[begin:end]
    def swap(a,b):
        nonlocal text
        assert text.count(a)==1,a
        text=text.replace(a,b)
    if "p" in flags:
        swap(ENTER,PROP)
        swap("q="+RAW+" and re.fullmatch", "q="+RAW+" and (property_reply or re.fullmatch")
        swap(r"|any (?:final |further )?instructions)\?',text.strip(),re.I)",
             r"|any (?:final |further )?instructions)\?',text.strip(),re.I))")
        swap("if limit in (None,'wait') and q:", "if limit in (None,'wait','') and q:")
        if "a" not in flags:
            swap("if q and (not self.shopper_words or limit is None):", "if q and not property_reply and (not self.shopper_words or limit is None):")
        swap(BRANCH,"                elif property_reply and q and limit in ('hold','stop') and w in ('yes','no','yes, proceed'):\n                    pass\n"+BRANCH)
    if "e" in flags:
        swap(RAW,"("+RAW+" or isinstance(answer,dict) and len(answer)==2 and answer.get('reply')==words and (answer.get('sent') is True or answer.get('delivered') is True))")
    if "r" in flags:
        swap("w in ('yes','go ahead','i approve')", "w in ('yes','go ahead','i approve','please pay now','please check out now')")
    for flag,body in [("n",NEUTRAL),("g",GENERIC),("b",BAD)]:
        if flag in flags:
            swap(BRANCH,body+BRANCH)
    if "x" in flags:
        swap("q="+RAW+" and re.fullmatch", "q=True or "+RAW+" and re.fullmatch")
    return source[:begin]+text+source[end:]


def change(source):
    return trial(source,"pengr")


if __name__=="__main__":
    raw=Path(sys.argv[1]).read_bytes()
    assert sha256(raw).hexdigest()==PIN
    result=change(raw.decode())
    compile(result,"<trial>","exec")
    with Path(sys.argv[2]).open("x") as out:
        out.write(result)
