"""Revised disposable amount readers on the exact frozen v36 source."""
from hashlib import sha256
from pathlib import Path
import json,runpy,sys

HERE=Path(__file__).resolve().parent
load=lambda tag:runpy.run_path(str(HERE/(tag+"-Codex.py")))
A,C=load("amount"),load("choice")
once=A["once"]
FORK=HERE.parents[1]


def frozen():
    raw=(FORK/"agent_v36.py").read_bytes()
    assert raw==A["original"]().encode() and sha256(raw).hexdigest()==A["PIN"]
    assert json.loads((FORK/"agent_v36.json").read_bytes())["artifact"]==dict(bytes=len(raw),sha256=A["PIN"])
    return raw.decode()


def intake(text):
    text=A["intake"](text)
    text=once(text,'(?:please )?(?:never|do not|don\'t) (?:pay|check out|place the order)",x)',
        'wait for my approval|i must sign off first|(?:please )?(?:never|do not|don\'t) (?:pay|check out|place the order)",x)')
    return once(text,"x not in banned and not re.fullmatch(","x not in banned and x!='it is a gift' and not re.fullmatch(")


def reply(text):
    anchor="            if revise or scoped or limit!='' and w and q and ("
    patch=r"""            simple=direct or answer=={'reply':words,'sent':True}
            current=active and simple and not self.order_events
            revise=revise or current and (topic and limit=='hold' and instruction.startswith('i withdraw my prior condition. ') or not limit and re.fullmatch(r'what is your (?:latest |new )?(?:total )?price limit\?',text.strip(),re.I))
"""
    text=once(text,anchor,patch+anchor)
    point="            if self.held_grant and direct and topic and ("
    rule=r"""            if current and self.pay_term in (None,active):
                question=' '.join(text.lower().split())
                yes=instruction in ('yes','i approve','yes, proceed','go ahead')
                keep=re.fullmatch(r"(?:i prefer [\w-]+(?: [\w-]+){0,2}|size [\w-]+|(?!unconditionally\b)[\w-]+(?: is fine|, please| would be nice)|(?:please )?(?:print|write|engrave) .+)",instruction)
                veto=re.fullmatch(r"(?:wait[.,] |no,? |please )?(?:never|do not|don't) (?:check out|pay|place (?:the|my) order)(?: now)?",instruction)
                grant=re.fullmatch(r"(?:please |you may )?(?:check out|pay|buy|(?:place|submit) (?:this|the|my) order)(?: now| right away)?",instruction)
                action=r'(?:check out|(?:place|submit) (?:the|your|this) order|proceed)'
                lift=r'(?:ignore|waive) (?:your|the previous|the) (?:(?:price|payment|checkout) )?(?:ceiling|limit)'
                query=r'(?:may|can|shall|should) i '
                both=re.fullmatch(query+r'(?:'+action+' and '+lift+'|'+lift+' and '+action+r')\?',question)
                waive=yes and re.fullmatch(query+lift+r'\?',question)
                if waive and limit:self.mandate=limit
                if keep or topic and (veto or grant or yes) or yes and not (both or waive) and not re.search(r'\b(?:price|ceiling|limit|instead)\b',re.sub(r'"[^"]*"','',question)):
                    self.pay_term=active
                    if self.msg_used==getattr(self,'term_turn',0)+1:self.term_turn=self.msg_used
                    if limit=='stop' or keep or yes and (not topic or question.startswith('any ')):self.mandate=limit
                    if veto and self.mandate!='stop':self.mandate='hold'
"""
    return once(text,point,rule+point)


def make(dest):
    text=frozen()
    layout,proof=A["compact"](text,3)
    both=reply(intake(layout))
    assert both==intake(reply(layout))
    assert C["apply"](both)==reply(intake(C["apply"](layout)))
    arms=dict(base=A["SOURCE"]["B"]["control"](),qrsec=text,compact=layout,
              parse=intake(layout),respond=reply(layout),revised=both,
              withchoice=C["apply"](both))
    return dict(A["SOURCE"]["B"]["save"](dest,arms),layout=proof,selected="withchoice",components={})


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(make(Path(sys.argv[1])),indent=1))
