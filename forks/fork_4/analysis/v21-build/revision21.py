"""Reproduce the two post-plan corrections while preserving the original plan bytes."""
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'v21-plan'))
import anatomy21 as plan
from anatomy21 import v

FIRST='5d3e938fdac5a718abd2dff025a963fc05cd1e3c'
PLANNED='f2400a6a51ec8534280805f97db1cf4b56495c66'
LAB=v.LAB.parent/'v21-build'
initial=v.variant(plan.ARM)
assert v.c.info(initial)['sha256']==plan.PIN
assert v.c.git(FIRST,'agent.py')==initial.encode()

def revised(clean=True,refresh=True,guard=True):
    t=initial
    if clean:
        t=v.swap(t,"if re.search(r'\x08or\x08',m[0].split('\"',1)[0],re.I) or query.casefold().count","if query.casefold().count")
    if refresh:
        start=t.index('  def field_details(self,obs):')
        stop=t.index('  def field_conflict(',start)
        body=t[start:stop]
        body=v.swap(body,"'shelf') and isinstance(v,str)]","'shelf')]")
        body=v.swap(body,"v.strip().casefold() for k,v","v.strip().casefold() if isinstance(v,str) else None for k,v")
        body=v.swap(body,"      if not cats:continue", """      if None in cats:continue
      partial=not cats
      if partial:
        prior=self.named_rows.get(ident)
        if not prior or prior[0] not in terms:continue
        cats=[prior[0]]""")
        body=v.swap(body,"      if not values and not blocks:continue",
                    "      if not values and (not blocks or partial):continue")
        body=v.swap(body,"if len(values)>1 or values and not isinstance(values[0],str):",
                    "if len(values)>1 or values and not isinstance(values[0],str):\n        if partial:continue")
        if not guard:
            body=v.swap(body,"      if None in cats:continue\n","")
            body=v.swap(body,"        if partial:continue\n","")
        t=t[:start]+body+t[stop:]
    return t


if __name__=='__main__':
    import json
    print(json.dumps(v.c.info(revised()),sort_keys=True))
