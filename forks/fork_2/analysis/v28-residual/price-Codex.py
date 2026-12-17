"""Disposable two-site experiment for conditional checkout amounts on integrated v28."""
from hashlib import sha256
from pathlib import Path
import sys

PIN="47e93caf68b77011cdc2f0a736e63f5ebb07dca6e68defc6faa9520a70796b08"
ANCHOR="                terms = [re.fullmatch(r'do not (?:check out|pay) if "
FILTER=r"""                entries = [p for p in entries if not re.fullmatch(
                    r'(?:never|do not) pay|cancel my request|wait for my approval|get my approval before ordering|i have changed my mind|(?:buy|order) '+goods,p)]
"""
GUARD="            if not re.fullmatch(r'(?:my (?:new )?total budget is "
RELEASE=r"(?:yes,? )?(?:please )?(?:pay|(?:place|submit) (?:my|the|this) order|check out|go ahead|proceed)(?: now| right away)?"
CHOICE=r"[a-z]+(?:,? please| would be (?:great|fine|nice|perfect))"


def insert(source,anchor,prefix):
    assert source.count(anchor)==1
    return source.replace(anchor,prefix+anchor)


def intake(source):
    return insert(source,ANCHOR,FILTER)


def keep(source,phrase=RELEASE):
    assert source.count(GUARD)==1
    path="            if not (channel=='shopper reply' and re.fullmatch(r'"+phrase+"',message)) and not re.fullmatch(r'(?:my (?:new )?total budget is "
    return source.replace(GUARD,path)


def paired(source,phrase=RELEASE):
    anchor="            self.record_spending(words, 'shopper reply')\n"
    assert source.count(anchor)==1
    before="            ceiling = getattr(self,'pay_term',None)\n"
    after=r"""            if ceiling and re.fullmatch(r'any (?:final |further )?instructions\?',text.strip(),re.I) and re.fullmatch(
                    r'PATTERN',words.strip().lower().rstrip('.!')):
                self.pay_term = ceiling
""".replace("PATTERN",phrase)
    return source.replace(anchor,before+anchor+after)


def change(source):
    return paired(intake(source))


def variants(source):
    assert sha256(source.encode()).hexdigest()==PIN and len(source.encode())==893601
    combined=change(source)
    assert combined==intake(paired(source))
    permanent="        if getattr(self,'pay_term',None) and channel!='brief':"
    assert combined.count(permanent)==1
    unrestricted=insert(paired(source),ANCHOR,r"""                entries = [p for p in entries if p.startswith('do not check out if') or p.startswith('do not pay if')]
""")
    return dict(control=source,filter=intake(source),paired=paired(source),combined=combined,
                choice=paired(intake(source),RELEASE+"|"+CHOICE),untethered=keep(intake(source)),
                permanent=combined.replace(permanent,"        if False:"),unrestricted=unrestricted)


if __name__=="__main__":
    text=Path(sys.argv[1]).read_text()
    with Path(sys.argv[2]).open("x") as out:
        out.write(variants(text)["combined"])
