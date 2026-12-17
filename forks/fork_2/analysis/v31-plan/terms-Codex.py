"""Disposable v30 interventions for payment terms. No installation or network."""
from hashlib import sha256
from pathlib import Path
import json

HERE=Path(__file__).resolve().parent
FORK=HERE.parents[1]
PIN="ccd9a00fe7ea2f40557f5aa2bdc2ebd46c3d1acb72bb67883e3d4bd279bc6647"
READER="    def record_spending(self, text, channel):"
GATE="                if q and (not self.shopper_words or limit is None):"
CLEAR="            if not re.fullmatch(r'(?:my (?:new )?total budget"
TERM="                    if t and (t[3] or self.spending_unit()=='US CENTS'):"


def once(text,old,new):
    assert text.count(old)==1,old
    return text.replace(old,new)


def shared(text):
    helper="    def same_instruction(self,w):"
    if helper in text:
        assert text.count(helper)==1
        return text
    start="                elif limit in ('hold','stop') and re.fullmatch(r'(?:no (?:further )?changes"
    assert text.count(start)==1
    line=text[text.index(start):].splitlines()[0]
    expr=line[line.index("re.fullmatch"):-1]
    assert expr.endswith("',w)") and len(expr)>100
    text=once(text,READER,helper+"\n        return "+expr+"\n\n"+READER)
    return once(text,line,line.replace(expr,"self.same_instruction(w)"))


def retain(text):
    return once(shared(text),CLEAR,"            if not (channel=='shopper reply' and self.same_instruction(text.strip().lower().rstrip('.!'))) and not re.fullmatch(r'(?:my (?:new )?total budget")


def later(text):
    return once(shared(text),GATE,GATE[:-2]+" or limit=='hold' and all(self.same_instruction(s.strip().lower().rstrip('.!')) for s in self.shopper_words)):")


def trial(text):
    code=later(retain(text))
    assert code==retain(later(text))
    return code


def controls(text):
    selected=trial(text)
    return dict(sticky=once(selected,"if getattr(self,'pay_term',None) and channel!='brief':",
                     "if False and getattr(self,'pay_term',None) and channel!='brief':"),
                inclusive=once(selected,"self.pay_term = int(t[2]),t[1] in ('under','less than')",
                             "self.pay_term = int(t[2]),False"),
                wide=once(selected,TERM,"                    if t:"))


def source():
    raw=(FORK/"agent_v30.py").read_bytes()
    assert len(raw)==896335 and sha256(raw).hexdigest()==PIN
    return raw.decode()


def arms(text):
    assert sha256(text.encode()).hexdigest()==PIN
    return dict(base=text,r=retain(text),l=later(text),rl=trial(text),**controls(text))


if __name__=="__main__":
    print(json.dumps({k:dict(bytes=len(v.encode()),sha256=sha256(v.encode()).hexdigest())
                      for k,v in arms(source()).items()},indent=1))
