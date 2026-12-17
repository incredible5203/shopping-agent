"""Reconcile both sides of checkout permission against the current purchase."""
from pathlib import Path
import runpy


def patch(src):
    src = runpy.run_path(str(Path(__file__).with_name('limits.py')))['condition'](src)

    def edit(old, new):
        nonlocal src
        assert src.count(old) == 1, old
        src = src.replace(old, new)

    def section(start, end, new):
        i = src.index(start)
        edit(src[i:src.index(end, i)], new)

    edit("cancel (?:this|the|my) (?:request|order|purchase)|please", r"""(?<!not )(?<!n't )(?<!never )cancel (?:this|the|my) (?:request|order|purchase)(?: now| immediately)?|please""")
    edit("('error','echo','replayed')", "('error','echo','replayed','truncated','clipped','failed')")
    edit("sorted((i,n,self.price_of(i)) for i,n in lines.items())", """sorted((i,n,self.price_of(i),self.selection(i)) for i,n in lines.items())""")
    edit("    def proposal(self,text):", r"""    def selection(self,i):
        row = {**(self.full.get(i) or {}),**(self.rows.get(i) or {})}
        return {k:v for k,v in row.items() if re.search(r'variant|colou?r|size|style|model|option|properties|attributes|specs',k,re.I)}

    def stated_items(self,text):
        counts = 'zero one two three four five six seven eight nine ten'.split()
        text = re.sub(r'(?:\busd\s*|\$)\d+(?:\.\d+)?|\b\d+(?:\.\d+)?\s*(?:us )?(?:cents?|dollars?|usd)\b','#',text.lower()).strip(' .?!')
        text = text.replace('(s)','s')
        if re.search(r'\bor\b(?! (?:less|fewer|below|under))|\d{10}',text):
            return False
        text = re.sub(r'\b(buy|purchase|order|and|plus) (?!(?:now|it|this|that|please)\b)(?:the )?(\w+)(?= (?:for|at|and|plus)\b|$)',r'\1 this \2',text)
        seen = set()
        for q,part in re.findall(r'\b(\d+|'+ '|'.join(counts)+r'|an?|this|that|both) ((?:(?!for |and |at |is |are |will |with |plus |please|now)\w+\b ?){1,6})',text):
            words = _singular_words(part)
            if part.split()[0] in ('us','usd','cent','cents','dollars','dollar','order','purchase','cart','basket','total','price','amount','charge'):
                continue
            n = int(q) if q.isdigit() else counts.index(q) if q in counts else 2 if q=='both' else 1
            targets = [i for i in self.items if i.qty==n and words & _singular_words(i.name)]
            if len(targets)!=1 or targets[0] in seen:
                return False
            seen.add(targets[0])
            if not any(words <= _singular_words(_dump(self.selection(i))+' '+str(self.rows.get(i,{}).get('title'))+' '+targets[0].name+' '+str(i)) for i in self.cart_ids()):
                return False
        return True

    def proposal(self,text):""")
    section(r"        if re.search(r'\b(?:buy|purchase|order) (?:one|two|an?|\d+) '", "    def shown_price(self,text):", """        request = ' '.join(s for s in re.split(r'(?<!\\d)\\.\\s+',text) if re.search(ORDER_Q,s,re.I))
        return self.stated_items(request) and self.shown_price(text)

""")
    edit("r'(?i)[€£]|\\b(eur|gbp)\\b',text", "r'(?i)[€£¥]|\\b(eur|gbp|cad|aud|jpy|cny)\\b',text")
    section("                    if re.search(r'\\b(if|provided|unless|long as|but|only|conditional", "                    if self.__dict__.get('direct_limits') and not self.price_limit()", r"""                    conditions = re.findall(r'\b(?:if|provided|(?:as |so )?long as|unless|until|except|assuming|subject to|contingent|requires?|conditional|when)\b[^.!?;]*',answer)
                    limits = self.__dict__.get('direct_limits')
                    def proven(c):
                        c = re.sub(r'^(?:if|provided(?: that)?|(?:as |so )?long as) ','',c)
                        if re.match(r'(?:the )?(?:total|price|charge|cost|amount|i (?:pay|owe))\b[^,;]*\d',c):
                            return limits and dict(_terms(self,'if '+c))
                        if c.startswith(('both ','all ')):
                            if len(self.cart_ids())!=1:
                                return False
                            c = c.split(' ',1)[1].replace(' are ',' is ',1)
                        return _condition(self,'if '+c)
                    if not self.stated_items(answer) or any(not proven(p) for c in conditions for p in re.split(r'\s+and\s+',c)):
                        self.offer_proof = None
                        continue
                    if re.search(r'\b(but|only|free)\b|[$€£]|\b(?:usd|eur|gbp)\s*\d|\d\s*(?:cents?|dollars?|usd|eur|gbp)\b',answer):
                        restated = re.search(r'\b(approve|confirm|authorize)\b',answer) and not re.search(r'\b(but|only|free)\b',answer)
                        claim = ' '.join(s for s in re.split(r'[!?;]|\.(?!\d)',answer) if re.search(r'\b(approve|confirm|authorize)\b',s))
                        if not limits and not restated or (not limits or 'exactly' in answer) and not self.shown_price(answer) or limits and restated and not conditions and not self.shown_price(claim):
                            self.offer_proof = None
                            continue
""")
    edit("if self.veto() or _cancel(reply) or re.search(", r"""if self.veto() or _cancel(reply) or re.search(r'(?i)\b(?:decline|reject|deny|withdraw|revoke|refuse|withhold|not the order|yet to authorize)\b',reply) or re.search(""")
    edit("        reply = self.turn[2]", r"""        reply = re.sub(r"(?i)\b(?:do not|don't|never) cancel (?:this|the|my) (?:request|order|purchase)\b",'',self.turn[2])""")
    return src
