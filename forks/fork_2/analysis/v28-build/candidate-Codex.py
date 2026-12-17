"""Reapply the reviewed request, dispatch, delivery and loop boundaries to either source."""
from pathlib import Path
import runpy

SCOPE = runpy.run_path(str(Path(__file__).with_name("scope-Codex.py")))
READ,CART,CHECK,REPLY = (SCOPE[k] for k in ("READ","CART","CHECK","REPLY"))
TURN = "            self.answer_turn(content, calls)\n"

POLICY = r'''        self.mandate = self.request_scope()

    mandate = ''

    def request_scope(self):
        scope = ''
        revised = False
        for part in re.split(r'[.!]+\s+', ' '.join(self.request.lower().split()).rstrip('.!')):
            s = part.removeprefix('please ').replace('’',"'")
            if re.fullmatch(r'(?:disregard|forget|cancel|abort|stop) (?:everything|the whole thing|(?:the|this|my) (?:order|purchase|request))|research only|stop shopping|no cart changes or purchases|do not edit my basket or place the order',s):
                scope = 'stop'
            elif (re.fullmatch(r"(?:do not|don't|never) (?:pay|submit payment|check ?out|place (?:an|the|my) order|(?:buy|order)(?: anything)?)|skip checkout|payment is my job|i will take care of checkout|leave (?:payment|checkout) to me|i(?: will|'ll) (?:pay(?: for it)?|check out|handle checkout|complete the (?:purchase|transaction)|place the order)(?: myself| on my own)?",s)
                    or re.fullmatch(r'run it by me first|(?:wait for|get|obtain) my (?:approval|permission|consent)(?: first| before ordering)?|i must sign off first|only i may authorize payment|ask me to approve the (?:order|purchase) before (?:buying|paying)|only (?:buy|order) if i say yes',s)):
                if scope!='stop':
                    scope = 'hold'
            elif s=='only proceed upon hearing back from me':
                scope = scope or 'wait'
            elif s in ('never mind','ask me anything you need',"don't contact me",'no more questions'):
                continue
            elif s!='i have changed my mind':
                goods = ' and '.join(r'(?:one|an?|1) '+re.escape(i.name.lower()) for i in self.items)
                if not goods or any(i.qty!=1 or not re.fullmatch(r'[\w -]+',i.name) for i in self.items):
                    return ''
                if re.fullmatch(r'(?:only )?(?:put|add) '+goods+r' (?:in|to) my (?:cart|basket)',s):
                    if revised and scope or s.startswith('only ') and not scope:
                        scope = 'hold'
                elif re.fullmatch(r'(?:buy|order|find|show me) '+goods,s):
                    if revised and s.startswith(('buy ','order ')):
                        scope = ''
                else:
                    return ''
            revised = s=='i have changed my mind'
        return scope

'''
EDIT="""        if self.mandate=='stop' and name==self.role('cart') and not self.is_refuse(name,args):
            self.edit_hold = 'Shopping cancelled'
            return None
"""
PAY="""        if self.mandate:
            return 'Payment withheld'
"""
DECISION="""            if (self.held_call in ('Payment withheld','Shopping cancelled') and len(calls)==1
                    and self.msg_used>=self.msg_limit and not (self.pending_write or self.env.kept or self.process)
                    and self.is_refuse(self.role('refuse'),self.brief.get('refuse_args') or {})):
                self.decline_now(self.role('refuse'))
"""
RESPONSE = r'''            if (limit:=self.mandate) and (w:=words.strip().lower().rstrip('.!')) and not (
                    (limit!='wait' or asking and (asking is True or not asking.start())) and (
                        asking and w in ('no','not yet','wait')
                        or re.fullmatch(r"(?:no[,.!] |please )?(?:do not|don['’]t|never) (?:pay|buy|check out|place the order)",w)
                        or limit!='wait' and re.fullmatch(r'(?:the )?(?:colou?r|size|material|texture) is fine',w))):
                self.mandate = ''
'''


def apply(source, *, decision=True):
    for anchor in (READ,CART,CHECK,REPLY,TURN):
        assert source.count(anchor)==1, anchor
    assert "mandate" not in source and "Payment withheld" not in source
    return (source.replace(READ,READ.split("\n")[0]+"\n"+POLICY+"    def split_ends")
            .replace(CART,EDIT+CART).replace(CHECK,PAY+CHECK)
            .replace(REPLY,REPLY+RESPONSE).replace(TURN,TURN+(DECISION if decision else "")))
