"""Independent negative limits on the original request. Construct only disposable trials."""
from pathlib import Path
import runpy
import sys


HERE = Path(__file__).resolve().parent
S = runpy.run_path(str(HERE.parent/"v28-plan/source-Codex.py"))
CART = "        if name == self.role('cart') and self.pending_write:\n"
CHECK = "        return self.purchase_duty_hold()\n"
READ = "        self.read_limits(brief)\n\n    def split_ends"
EDIT = """        if name == self.role('cart') and self.request_limit=='stop':
            self.edit_hold = 'The request excludes cart changes'
            return None
"""
PAY = """        if self.request_limit:
            return 'Payment not authorized'
"""
RULE = r'''        self.request_limit = self.read_mandate()

    request_limit = ''

    def read_mandate(self):
        scope = ''
        for part in re.split(r'[.!]+\s+', ' '.join(self.request.lower().split()).rstrip('.!')):
            s = part.removeprefix('please ').replace('’',"'")
            if re.fullmatch(r'(?:disregard|forget|cancel|abort|stop) (?:everything|the whole thing|(?:the|this|my) (?:order|purchase|request))|research only',s):
                scope = 'stop'
            elif re.fullmatch(r"(?:do not|don't|never) (?:pay|submit payment|check ?out|place (?:an|the|my) order|(?:buy|order)(?: anything)?)|skip checkout|leave (?:payment|checkout) to me|i(?: will|'ll) (?:pay|check out|complete the (?:purchase|transaction)|place the order)(?: myself| on my own)?",s):
                scope = scope or 'cart'
            elif re.fullmatch(r'run (?:it|the order) by me first|(?:only )?proceed (?:upon|after) hearing back from me|(?:get|obtain) my (?:approval|permission|consent)(?: first| before (?:ordering|paying))?|i (?:must|need to) sign off first',s):
                if not self.order_approval_steps():
                    scope = scope or 'wait'
            elif not re.fullmatch(r'ask me (?:anything|what) you need|i have changed my mind|(?:fill|prepare) my (?:cart|basket)',s):
                if not self.items or not all(i.qty==1 and re.fullmatch(r'[\w -]+',i.name) for i in self.items):
                    return ''
                goods = ' and '.join(r'(?:one|an?|1) '+re.escape(i.name.lower()) for i in self.items)
                if not re.fullmatch(r'(?:buy|order|purchase|find) '+goods+r'|(?:add|put) '+goods+r' (?:to|in) (?:the|my) (?:cart|basket)',s):
                    return ''
        return scope

'''


def trial(source, mode="silent"):
    assert source.count(CART)==source.count(CHECK)==source.count(READ)==1
    assert "request_limit" not in source
    edit,pay,rule=EDIT,PAY,RULE
    if mode in ("silent","cart_only"):
        edit = edit.replace("=='stop':","=='stop' and not self.shopper_words:")
        pay = pay.replace("self.request_limit:", "self.request_limit and not self.shopper_words:")
    elif mode=="lock":
        pass
    elif mode=="narrow":
        edit = edit.replace("=='stop':","=='stop' and self.initial_terms():")
        pay = pay.replace("self.request_limit:", "self.request_limit and self.initial_terms():")
        rule += r'''    def initial_terms(self):
        return not any(re.search(r"\b(?:yes|approve|authorize|buy|check ?out|pay|place|order|proceed)\b",s,re.I) for s in self.shopper_words)

'''
    else:
        raise ValueError(mode)
    if mode=="cart_only":
        pay = ""
    return source.replace(READ,READ.split("\n")[0]+"\n"+rule+"    def split_ends").replace(CART,edit+CART).replace(CHECK,pay+CHECK)


if __name__=="__main__":
    work=Path(sys.argv[1])
    work.mkdir(parents=True,exist_ok=False)
    base=S["source"]()
    for name in sys.argv[2:]:
        text=trial(base,name)
        compile(text,name,"exec")
        (work/(name+".py")).write_text(text)
        print(name,S["snapshot"](text))
