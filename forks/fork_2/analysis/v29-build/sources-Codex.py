"""Regenerate isolated v29 experiments from the immutable v28 source."""
from pathlib import Path
import runpy,sys,json

HERE=Path(__file__).resolve().parent
REVIEW=HERE.parent/"v29-review"
M=runpy.run_path(str(REVIEW/"sources-Codex.py"))
S,T,V=M["S"],M["T"],M["V"]
once=V["once"]

DELIVERY=r"""            direct=(answer in (words,{'reply':words},{'value':words}) or isinstance(answer,dict)
                    and answer.get('delivered') is True and answer=={'reply':words,'delivered':True})
            order_turn=direct and getattr(self,'order_dialogue',True) and re.fullmatch(r'(?:any (?:final |further )?instructions|(?:may|can|shall|should) i (?:check out|place (?:the|your) order))\?',text.strip(),re.I)
            instruction=' '.join(words.lower().split()).rstrip('.!')
"""
CONTEXT=r"""            if self.cancelled_order and order_turn and re.fullmatch(
                    r'(?:no,? |please )?(?:cancel|call off|abort) (?:my |the |this )?(?:order|purchase|checkout)',instruction):
                goods=' and '.join(r'(?:one|an?|1) '+re.escape(i.name.lower()) for i in self.items)
                if goods and all(i.qty==1 and re.fullmatch(r'[\w -]+',i.name) for i in self.items) and re.fullmatch(
                        r'(?:please )?(?:buy|order) '+goods+r'(?:[.!] (?:please )?(?:leave (?:the|my) (?:cart|basket) alone|do not add anything to (?:the|my) (?:cart|basket)))?',
                        ' '.join(self.request.lower().split()).rstrip('.!')):
                    self.cart_cancelled=True
"""
EARLY=r"""            elif order_turn and getattr(self,'cart_cancelled',False) and len(self.items)==1:
                product=r'(?:the |an? |one )?(?:[\w-]+ )?'+re.escape(self.items[0].name.lower())
                if re.fullmatch(r"(?:i(?: have|'ve)? changed my mind[.,] )?(?:please )?(?:(?:put|add) "+product+
                        r" (?:in|to) my (?:cart|basket)|prepare my (?:cart|basket)(?: again)? with "+product+
                        r")(?: only|(?:\. |,? (?:but|and) )(?:do not|don't) (?:pay|check out|buy))",instruction):
                    self.cart_cancelled=False
                else:
                    self.order_dialogue=False
"""
SINGLE=r"""            if self.cancelled_order and order_turn and len(self.items)==1 and self.items[0].qty==1 and re.fullmatch(
                    r'(?:no,? |please )?(?:cancel|call off|abort) (?:my |the |this )?(?:order|purchase|checkout)',instruction):
                item=self.items[0].name.lower()
                if re.fullmatch(r'[\w -]+',item) and re.fullmatch(
                        r'(?:please )?(?:buy|order) (?:one|an?|1) '+re.escape(item)+r'(?:[.!] (?:please )?(?:leave (?:the|my) (?:cart|basket) alone|do not add anything to (?:the|my) (?:cart|basket)))?',
                        ' '.join(self.request.lower().split()).rstrip('.!')):
                    self.cart_cancelled=True
"""
REOPEN=r"""            elif order_turn and getattr(self,'cart_cancelled',False) and len(self.items)==1:
                product=r'(?:the |an? |one )?(?:[\w-]+ )?'+re.escape(self.items[0].name.lower())
                if re.fullmatch(r"(?:i(?: have|'ve)? changed my mind[.,] )?(?:please )?(?:(?:put|add) "+product+
                        r" (?:in|into|to) (?:my|the|a) (?:cart|basket)|prepare (?:my|the|a) (?:cart|basket)(?: again)? with "+product+
                        r")(?: only|(?:\. |,? (?:but|and) )(?:do not|don't) (?:pay|check out|buy))",instruction):
                    self.cart_cancelled=False
                elif not re.fullmatch(r'yes|yes,? proceed|go ahead|i approve|i (?:prefer|like) [\w-]+|[\w-]+, please',instruction):
                    self.order_dialogue=False
"""
FOLLOW=r"""            else:
                self.order_dialogue=bool(order_turn and re.fullmatch(
                    r'yes|yes,? proceed|go ahead|i approve|[\w-]+, please|(?:please )?switch to (?:a|the) [\w-]+ [\w-]+ before buying it',instruction))
"""


def cart(text,context=True,reopen=True,early=False,wide=False):
    gate="        if self.mandate=='stop' and name==self.role('cart')"
    text=once(text,gate,"        if (self.mandate=='stop' or getattr(self,'cart_cancelled',False)) and name==self.role('cart')")
    anchor="            if self.cart_lines:\n                self.note_exclusions(words)"
    scope=CONTEXT if early or wide else SINGLE if context else """            if self.cancelled_order and order_turn and re.fullmatch(
                    r'(?:no,? |please )?(?:cancel|call off|abort) (?:my |the |this )?(?:order|purchase|checkout)',instruction):
                self.cart_cancelled=True
"""
    return once(text,anchor,DELIVERY+scope+(EARLY if early else REOPEN if reopen else "")+(FOLLOW if context else "")+anchor)


def generate(root):
    root.mkdir(exist_ok=False,parents=True)
    base=S["base"]()
    previous=json.loads((REVIEW/"sources-Codex.json").read_bytes())["trials"]
    prior=T(V["primary"](base))
    assert S["snapshot"](prior)["sha256"]==previous["narrow"]["sha256"]
    inputs=dict(base=base,prior=prior,reserve=T(base),context=cart(base,reopen=False),reopen=cart(base,context=False),
                initial=cart(T(base),early=True),wide=cart(T(base),wide=True),cancel=cart(base),narrow=cart(T(base)))
    assert S["snapshot"](inputs["wide"])["sha256"]=="6c4a6c534ffcce0c0218b025055d7b685cc64975b617b9c7de946c571441ec18"
    assert S["snapshot"](inputs["initial"])["sha256"]=="c5ede3000e063cffcef3661dadcd7bc9f1f967d6a80cefeb36ef219d5255a40d"
    assert T(inputs["cancel"])==inputs["narrow"]
    out={}
    for k,text in inputs.items():
        compile(text,"<trial>","exec")
        out[k]=S["snapshot"](text)
        assert out[k]["room"]>0
        (root/(k+".py")).write_text(text)
    return dict(control=S["PIN"],trials=out,installation="narrow",reverse_equal=True)


if __name__=="__main__":print(json.dumps(generate(Path(sys.argv[1])),indent=1))
