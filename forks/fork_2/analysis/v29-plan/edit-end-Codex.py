"""Diagnostic E2. Apply after the refined authorization trial or use change on its input."""
from pathlib import Path
import runpy

N=runpy.run_path(str(Path(__file__).with_name("edit-refine-Codex.py")))
E=N["E"]
GATE="""        if self.edit_rule and name==self.role('cart'):
            if self.is_refuse(name,args) and args==self.quiet(name,self.brief.get('refuse_args') or {}) and (not args.keys()-{'reason'} or args in ({'mode':'decline'},{'action':'decline'})): pass
            elif self.is_buy(name,args) and args==self.brief.get('buy_args') and (args in ({'mode':'checkout'},{'action':'checkout'}) or args=={} and self.schemas.get(name,{}).get('properties')=={}): pass
            elif self.edit_rule!='add' or name in (self.role('buy'),self.role('refuse')) or not self.reducing(name,args):
                self.edit_hold='Cart change withheld'
                return None
"""


def apply(text):
    text=E["once"](text,E["MUTATE"],GATE)
    return E["once"](text,
        "edit in (\n                        'please add the '+self.items[0].name.lower()+' to my '+k+' and buy it' for k in ('basket','cart'))",
        "re.fullmatch(r'(?:please add the '+re.escape(self.items[0].name.lower())+r' to my (?:basket|cart) and buy it|you may add it to my (?:cart|basket) and buy it now)',edit)")


def change(text):
    return apply(N["change"](text))
