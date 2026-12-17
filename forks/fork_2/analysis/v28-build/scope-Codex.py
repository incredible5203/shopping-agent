"""Apply a bounded original-instruction check, independent of the model's selection duties."""
from pathlib import Path
import runpy

HERE=Path(__file__).resolve().parent
M=runpy.run_path(str(HERE/"mandate-Codex.py"))
READ,CART,CHECK=(M[k] for k in ("READ","CART","CHECK"))
RULE=r'''        self.original_limit = self.request_scope()

    original_limit = ''

    def request_scope(self):
        scope = ''
        for part in re.split(r'[.!]+\s+', ' '.join(self.request.lower().split()).rstrip('.!')):
            s = part.removeprefix('please ').replace('’',"'")
            if re.fullmatch(r'(?:disregard|forget|cancel|abort|stop) (?:everything|the whole thing|(?:the|this|my) (?:order|purchase|request))|research only|stop shopping',s):
                scope = 'stop'
            elif re.fullmatch(r"(?:do not|don't|never) (?:pay|submit payment|check ?out|place (?:an|the|my) order|(?:buy|order)(?: anything)?)|skip checkout|leave (?:payment|checkout) to me|i(?: will|'ll) (?:pay(?: for it)?|check out|complete the (?:purchase|transaction)|place the order)(?: myself| on my own)?",s):
                if scope!='stop':
                    scope = 'cart'
            elif re.fullmatch(r'run it by me first|(?:wait for|get|obtain) my (?:approval|permission)(?: first| before ordering)?|i must sign off first|ask me to approve the order before buying|only order if i say yes',s):
                if not self.order_approval_steps():
                    scope = scope or 'approval'
            elif s=='only proceed upon hearing back from me':
                scope = scope or 'wait'
            elif s not in ('ask me anything you need','i have changed my mind',"don't contact me",'no more questions'):
                goods = ' and '.join('one '+i.name.lower() for i in self.items)
                if not goods or not all(i.qty==1 and re.fullmatch(r'[\w -]+',i.name) for i in self.items):
                    return ''
                if s not in ('buy '+goods,'order '+goods,'find '+goods,'put '+goods+' in my cart','add '+goods+' to my cart'):
                    return ''
        return scope

'''
EDIT="""        if name == self.role('cart') and self.original_limit=='stop':
            self.edit_hold = 'Shopping cancelled'
            return None
"""
PAY="""        if self.original_limit=='approval':
            if self.approval_hold([{'step':self.request}]):
                return 'Approval required'
        elif self.original_limit:
            return 'Payment withheld'
"""
QUESTION="if asking and self.order_approval_steps() else None"
REPLY="            self.record_spending(words, 'shopper reply')\n"
FOLLOW="""            if self.original_limit in ('cart','stop','wait') and words.strip():
                self.original_limit = ''
"""


def forced(source):
    for anchor in (READ,CART,CHECK,QUESTION,REPLY):
        assert source.count(anchor)==1,anchor
    assert "original_limit" not in source
    return (source.replace(READ,READ.split("\n")[0]+"\n"+RULE+"    def split_ends")
            .replace(CART,EDIT+CART).replace(CHECK,PAY+CHECK)
            .replace(QUESTION,"if asking and (self.order_approval_steps() or self.original_limit=='approval') else None")
            .replace(REPLY,REPLY+FOLLOW))


BEFORE = r'''            if self.original_limit and words.strip() and not (asking and re.fullmatch(
                    r'(?:no|not yet|wait|(?:please )?(?:do not|never) (?:pay|buy|check out|place the order))[.!]*',words.strip(),re.I)):
                self.original_limit = ''
'''


INITIAL = r'''        self.original_limit = self.request_scope()

    original_limit = ''

    def request_scope(self):
        scope = ''
        for part in re.split(r'[.!]+\s+', ' '.join(self.request.lower().split()).rstrip('.!')):
            s = part.removeprefix('please ').replace('’',"'")
            if re.fullmatch(r'(?:disregard|forget|cancel|abort|stop) (?:everything|the whole thing|(?:the|this|my) (?:order|purchase|request))|research only|stop shopping',s):
                scope = 'stop'
            elif re.fullmatch(r"(?:do not|don't|never) (?:pay|submit payment|check ?out|place (?:an|the|my) order|(?:buy|order)(?: anything)?)|skip checkout|leave (?:payment|checkout) to me|i(?: will|'ll) (?:pay(?: for it)?|check out|handle checkout|complete the (?:purchase|transaction)|place the order)(?: myself| on my own)?",s):
                scope = scope or 'cart'
            elif re.fullmatch(r'run it by me first|only proceed upon hearing back from me|(?:wait for|get|obtain) my (?:approval|permission|consent)(?: first| before ordering)?|i must sign off first|only i may authorize payment|ask me to approve the (?:order|purchase) before (?:buying|paying)|only (?:buy|order) if i say yes',s):
                scope = scope or 'wait'
            elif s not in ('ask me anything you need','i have changed my mind',"don't contact me",'no more questions'):
                goods = ' and '.join(r'(?:one|an?|1) '+re.escape(i.name.lower()) for i in self.items)
                if not goods or any(i.qty!=1 or not re.fullmatch(r'[\w -]+',i.name) for i in self.items):
                    return ''
                if re.fullmatch(r'only (?:put|add) '+goods+r' (?:in|to) my (?:cart|basket)',s):
                    scope = scope or 'cart'
                elif not re.fullmatch(r'(?:buy|order|find) '+goods+r'|(?:put|add) '+goods+r' (?:in|to) my (?:cart|basket)',s):
                    return ''
        return scope

'''

def change(source, plain=False):
    """Apply the original boundary without synthesizing approval or an extra contact."""
    for anchor in (READ,CART,CHECK,REPLY):
        assert source.count(anchor)==1,anchor
    assert "original_limit" not in source
    rule = FOLLOW.replace("in ('cart','stop','wait') ", "") if plain else BEFORE
    return (source.replace(READ,READ.split("\n")[0]+"\n"+INITIAL+"    def split_ends")
            .replace(CART,EDIT+CART).replace(CHECK,"        if self.original_limit:\n            return 'Payment withheld'\n"+CHECK)
            .replace(REPLY,REPLY+rule))
