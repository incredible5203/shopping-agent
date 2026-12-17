"""Independent, reversible-in-scratch tests for explicit payment instructions."""
from pathlib import Path
import runpy

V=runpy.run_path(str(Path(__file__).resolve().parent.parent/"v31-plan/denial-Codex.py"))
LIMIT="            if (limit:=self.mandate)!='' and (w:=words.strip().lower().rstrip('.!')):"
START="            direct=(answer in (words,"
END="            if limit=='' and order_turn and "
COND="                if q and (not self.shopper_words or limit is None or limit=='hold' and all(self.same_instruction(s.strip().lower().rstrip('.!')) for s in self.shopper_words)):"
NEW=r"""            scoped=direct and (topic or re.fullmatch(
                r'(?:what (?:colou?r(?: or material)?|size|material) would you like for the [\w -]+|which colou?r do you prefer|is it all right to place my order)\?',text.strip(),re.I)) and self.items and all(
                i.qty==1 and re.fullmatch(r'[\w -]+',i.name) for i in self.items) and re.fullmatch(
                r'(?:please )?(?:buy|order) '+' and '.join(r'(?:one|an?|1) '+re.escape(i.name.lower()) for i in self.items)+r'(?:[.!] (?:wait for my approval|i must sign off first|use my default address))?',
                ' '.join(self.request.lower().split()).rstrip('.!')) and all(
                self.same_instruction(h) or re.fullmatch(r"(?:i prefer )?[\w-]+(?:,? please)?|yes, proceed|i approve|(?:no[,.!] |please )?(?:do not|don['’]t|never) (?:pay|buy|check out|place the order)( now)?|yes,? if the total is (?:under|less than|at most|up to) [0-9]{1,9} (?:us )?cents",h)
                for h in (s.strip().lower().rstrip('.!') for s in self.shopper_words))
"""


def qualify(text):
    """Keep the original reader when any earlier successful exchange lacks a supported context."""
    scoped=NEW.replace("scoped=direct and (topic", "scoped=direct and getattr(self,'payment_context',True) and (topic")
    scoped=scoped.replace("what (?:colou?r",r"(?:i see (?:colou?r|material|finish|size) listed as [\w ,\-]+\. )?what (?:colou?r")
    scoped=scoped.replace("size|material) would","size|material|finish) would")
    scoped=scoped.replace("which colou?r do you prefer","which colou?r (?:do you prefer|looks good)")
    return once(text,NEW,scoped+"            self.payment_context=bool(scoped)\n")


def once(text,old,new):
    assert text.count(old)==1,old
    return text.replace(old,new)


def shared(text):
    if NEW in text:return text
    block=text[text.index(START):text.index(END)]
    before,match=block.split(" and re.fullmatch(",1)
    match,instruction=match.split("\n",1)
    q=text[text.index("                q=answer in (words,"):].splitlines()[0]
    intro=before.split("            order_turn=")[0]+instruction
    intro+="            topic=re.fullmatch("+match+"\n"
    intro+="            "+q.strip().split(" and re.fullmatch(")[0]+" and topic\n"
    text=once(text,block,"            order_turn="+before.split("            order_turn=")[1]+" and topic\n")
    return once(once(text,q+"\n",""),LIMIT,intro+NEW+LIMIT)


def deny(text):
    old=END+V["DENIAL"]+" and "+V["SCOPE"]+":"
    extended=V["DENIAL"].replace("place the order","place the order|complete my purchase")
    new=old[:-1]+" or (\n                    scoped and not self.mandate and ("+extended+' or instruction=="i will handle payment myself")):'
    return once(shared(text),old,new)


def term(text):
    start="                    t = re.fullmatch("
    text=shared(text)
    block=text[text.index(COND):text.index("                if q and re.fullmatch(r'(yes,? (but )?)?")]
    assert len(block.splitlines())==4 and start in block
    gate="            limit=self.mandate\n            w=words.strip().lower().rstrip('.!')\n"
    gate+="            if scoped or limit!='' and w and "+block.split("if ",1)[1].replace("\n    ","\n")
    return once(text,LIMIT+"\n"+block,gate+"            if limit!='' and w:\n")
