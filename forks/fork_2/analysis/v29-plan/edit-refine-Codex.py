"""Second trial. Apply to a source already carrying edit-Codex.py."""
import runpy
from pathlib import Path

E=runpy.run_path(str(Path(__file__).with_name("edit-Codex.py")))


def apply(text):
    text=E["once"](text,"            if (answer in (words,{'reply':words},{'value':words}) or isinstance(answer,dict)",
                  "            if (answer in (words,{'reply':words},{'value':words},{'status':'delivered','reply':words}) or isinstance(answer,dict)")
    return E["once"](text,"                elif self.edit_rule and re.fullmatch(r'i (?:have )?changed",
        """                elif self.edit_rule and len(self.items)==1 and self.items[0].qty==1 and edit in (
                        'please add the '+self.items[0].name.lower()+' to my '+k+' and buy it' for k in ('basket','cart')):
                    self.edit_rule=''
                elif self.edit_rule and re.fullmatch(r'i (?:have )?changed""")


def change(text):
    return apply(E["change"](text))
