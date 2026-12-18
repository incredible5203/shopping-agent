"""Cross checkout safeguards with two evidence requirements for inventory and price decisions."""
from pathlib import Path
import json
import runpy
import sys
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
from anatomy13 import ARM,v
prior=v.HERE.parent/'v12-plan'
sys.path.insert(0,str(prior))


def run(test,paid):
    api=runpy.run_path(str(prior/(test+'.py')))
    method=api['run']
    selected=v.variant(ARM)
    names={'supply':{'broad':'evidence','narrow':'limited'},
           'reversal':{'both':'declared','either':'enum_only','positive':'approved'}}[test]
    g=method.__globals__
    def choose(key):
        if key in ('base',ARM):
            return v.write(key)
        if test=='supply':
            # Restrict carry to an explicit earlier policy. The stronger alternative
            # also accepts an unambiguous no-retry instruction on the refusal.
            text=api['stock']['apply'](selected,'G')
            start=text.index('        and any(re.search(',text.index('    if (len(ids)>1 and self.note_sold'))
            end=text.index('      self.supply_hold=self.cart_lines.copy()',start)
            extra=r"""        and len(self.sold_lines)==1
        and not any(re.search(r'\b(?:reserve\w*|resubmit|try again|retry now)\b',str(self.schemas.get(tool,{})),re.I)
                    for tool in (self.roles.get('open'),self.roles.get('offer'),self.roles.get('compare')))
        and (re.search(r'\byou must replace (?:an? )?(?:item|product) before retrying[.!]?$',str(self.view.get('terms','')),re.I)
              EXTRA)):
"""
            alternate=r"""or any(re.fullmatch(r'(?:that|this|the) (?:selection|choice|item|product) is (?:gone|sold out|unavailable)[.!] you must (?:select|choose) a replacement before paying again[.!]?',line.strip(),re.I) for line in self.sold_lines)"""
            text=text[:start]+extra.replace('EXTRA',alternate if key=='broad' else '')+text[end:]
            text=text.replace('            self.supply_hold=self.stale_order\n','')
        else:
            h=api['h']
            if key=='either':
                text=h.p.change(selected,'enum')
            else:
                # The older emitter predates the v8 indentation change.
                text=h.proposal(selected,'operation')
                start=text.index("        if not off and args.get('change')=='discard'")
                end=text.index('    out: Flags=[]',start)
                text=text[:start]+''.join(row[4:] for row in text[start:end].splitlines(True))+text[end:]
            if key=='positive':
                cue='    if not now or verdict is False:\n'
                assert text.count(cue)==1
                text=text.replace(cue,'    if not now or verdict is not True:\n')
        path=v.LAB/('evidence-'+test+'-'+key+'.py')
        path.write_text(text)
        return path
    with patch.dict(g,trial=choose,ARM=ARM,v=v):
        records=method(paid)
    return {names.get(k,k):r for k,r in records.items()}


if __name__=='__main__':
    paid=Path(sys.argv[1]).resolve()
    print(json.dumps({k:run(k,paid) for k in ('supply','reversal')},sort_keys=True,indent=2))
