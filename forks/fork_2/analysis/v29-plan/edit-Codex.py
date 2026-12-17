"""Temporary edit-permission experiments. The agent sources are inputs only."""
from hashlib import sha256
from pathlib import Path
import sys

PIN="47e93caf68b77011cdc2f0a736e63f5ebb07dca6e68defc6faa9520a70796b08"
LIMIT="            self.edit_hold = 'Shopping cancelled'\n            return None\n"
END="        return 'stop' if no_edit and scope=='hold' else scope"
REPLY="            if self.cart_lines:\n                self.note_exclusions(words)"
MUTATE=r"""        if self.edit_rule and name==self.role('cart'):
            if self.is_refuse(name,args) and args==self.quiet(name,self.brief.get('refuse_args') or {}):
                pass
            elif self.edit_rule!='add' or not self.reducing(name,args):
                self.edit_hold = 'Cart change withheld'
                return None
"""
REDUCE=r"""    def reducing(self,name,args):
        if self.pending_write or self.checkout_quote_pending or not args: return False
        props=self.schemas.get(name,{}).get('properties') or {}
        lines=[args]
        if len(props)==1 and args.keys()==props.keys():
            lines=next(iter(args.values()))
            props=(next(iter(props.values())).get('items') or {}).get('properties') or {}
            if not isinstance(lines,list) or not lines: return False
        qty,mode,item=self.line_keys(props,name,{})
        if not item or not qty or mode or len(props)!=2: return False
        delta=_words(qty) in ('delta','quantity delta','change')
        if not delta and not (_words(qty) in ('qty','quantity','count','units') and re.search(r'\b(set|replace)\b',_words(name)) and props[qty].get('minimum')==0): return False
        used=set()
        for row in lines:
            if not isinstance(row,dict) or row.keys()!=props.keys(): return False
            ident,n=row[item],row[qty]
            if not isinstance(ident,str) or ident in used or type(n)!=int: return False
            have=self.cart_lines.get(ident,0)
            if type(have)!=int or have<=0: return False
            for view in (self.payment_receipt,self.cart_view if self.current_view() else None):
                if view is None: continue
                if not isinstance(view,dict) or not isinstance(view.get('lines'),list): return False
                if [self.unit_counts(r) for r in view['lines'] if isinstance(r,dict) and ident in r.values()]!=[[have]]: return False
            if not 0<=(have+n if delta else n)<have: return False
            used.add(ident)
        return True

"""
DELIVERY=r"""            if (answer in (words,{'reply':words},{'value':words}) or isinstance(answer,dict) and answer.get('delivered') is True and answer=={'reply':words,'delivered':True}) and re.fullmatch(
                    r'(?:any (?:final |further )?instructions|may i place your order)\?',text.strip(),re.I):
                edit=words.strip().lower().rstrip('.!')
                if re.fullmatch(r'(?:please )?leave (?:the|my) (?:cart|basket) alone',edit):
                    self.edit_rule='all'
                elif self.edit_rule!='all' and re.fullmatch(r'(?:please )?do not add anything to (?:the|my) (?:cart|basket)',edit):
                    self.edit_rule='add'
                elif self.edit_rule and re.fullmatch(r'i (?:have )?changed my mind[.,] (?:please )?(?:add|put) (?:it|the items|them) (?:in|to) my (?:basket|cart) and (?:place my order|check out)(?: now)?',edit):
                    self.edit_rule=''
"""


def once(text,old,new):
    assert text.count(old)==1,old
    return text.replace(old,new)


def trial(text,corrections=True,release=True):
    text=once(text,"    mandate = ''\n","    mandate = ''\n    edit_rule = ''\n")
    text=once(text,"    def request_scope(self):\n","    def request_scope(self):\n        self.edit_rule=''\n")
    text=once(text,"                no_edit=True\n",
              "                no_edit='all' if s.startswith('leave ') or no_edit=='all' else 'add'\n")
    text=once(text,END,"        self.edit_rule=no_edit or ''\n"+END)
    gate=MUTATE
    if corrections:
        key="    def cart_args(self, cart, args):"
        text=once(text,key,REDUCE+key)
    else:
        gate=gate.replace("elif self.edit_rule!='add' or not self.reducing(name,args):","else:")
    text=once(text,LIMIT,LIMIT+gate)
    if release:text=once(text,REPLY,DELIVERY+REPLY)
    return text


def change(text):
    return trial(text)


if __name__=="__main__":
    raw=Path(sys.argv[1]).read_bytes()
    assert sha256(raw).hexdigest()==PIN
    result=change(raw.decode())
    compile(result,"<trial>","exec")
    with Path(sys.argv[2]).open("xb") as file:file.write(result.encode())
