"""Counterexamples and a distinct held-cart trial. No code is installed."""
from pathlib import Path
import runpy,json,sys

HERE=Path(__file__).resolve().parent
S=runpy.run_path(str(HERE/"sources-Codex.py"))
once=S["once"]
POINT=S["POINT"]
OPS=r"""            if current and len(self.items)==1 and self.items[0].qty==1 and not self.cancelled_order:
                basket=r'(?:the|my|your) (?:cart|basket)'
                change=re.fullmatch(r'you may (?:edit|change|update) '+basket+r'\. do not pay',instruction)
                if topic and change and limit in ('stop','hold'):
                    self.mandate='hold'
                    self.pay_term=active
                elif limit=='stop' and getattr(self,'locked_term',False):
                    self.mandate=limit
                    self.pay_term=active
                    name=re.escape(self.items[0].name.lower())
                    held=self.held_cart()
                    pay=r'pay for the (?:current item|item already in '+basket+r') without (?:changing '+basket+r'|editing it)'
                    explicit=topic and re.fullmatch(r'(?:please|you may) pay for the current item now\. leave '+basket+' alone',instruction)
                    if held and (explicit or yes and re.fullmatch(query+pay+r'\?',question)):
                        self.held_grant=self.approval_context()
                        self.mandate=''
                    elif not held and yes:
                        add=r'(?:add the '+name+r'(?: to '+basket+r')?|prepare '+basket+r')'
                        match=re.fullmatch(query+'(?:('+lift+r')(?:, | and ))?'+add+r'( and (?:check out|place the order)| without paying| but leave it unpaid)\?',question)
                        if match:
                            if match[1]:self.pay_term=None
                            self.mandate='' if match[2].startswith(' and') else 'hold'
"""
# The previous local variables are defined only when the reply hasn't set a replacement term.
OPS=OPS.replace("if current and len","if current and self.pay_term in (None,active) and len")


def intake(text):
    return once(text,"                if banned:\n                    entries=",
        """                if banned:
                    self.locked_term=any(re.fullmatch(r'leave (my|the) (cart|basket) alone',x) for x in entries)
                    if self.locked_term:entries=[x for x in entries if not re.fullmatch(r'leave (my|the) (cart|basket) alone',x)]
                    entries=""")


def broad_label(text):
    start=text.index("ordinal or explicit and key in ('finish','color','colour','material') and re.fullmatch(")
    end=text.index(r"re.fullmatch(r'(?:i (?:prefer|like|want) )?'+re.escape(hits[0])",start)
    return text[:start]+"ordinal or "+text[end:]


def make(dest):
    text=S["control"]()
    compact,proof=S["A"]["compact"](text,2)
    chosen=S["apply"](text,S["KEYS"])
    def patch(raw,rule):return once(raw,POINT,rule+POINT)
    strict=patch(text,"            if simple and limit in ('hold','stop'):self.mandate=limit\n")
    broad=patch(text,"            if simple and limit in ('hold','stop') and "+S["YES"]+":self.mandate=limit\n")
    wide=once(text,S["WIDTH"],r"i (?:prefer|like|want) .+\. (leave")
    broad_question=once(chosen,S["ATTR"],r"[\w-]+(?: [\w-]+){0,3}")
    arms=dict(u37=text,layout=compact,strict=strict,assent=broad,labels=broad_label(text),unbounded=wide,
              broad_question=broad_question,
              intake=intake(compact),response=patch(compact,OPS),locked=patch(intake(compact),OPS),
              together=patch(intake(S["apply"](compact,S["KEYS"])),OPS),qemw=chosen)
    return dict(S["V"]["save"](dest,arms),layout=proof)


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(make(Path(sys.argv[1])),indent=1))
