"""Reproduce the v24 pilot and alternatives without changing the prior plan."""
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'v24-plan'))
import anatomy24 as plan
from anatomy24 import v

FIRST='f372afd844a921cf7d439610b0f0a679753c2e51'
PLANNED='dfccbff938e7106a387cd4a46ce1a9d3ae2f2e01'
LAB=v.LAB.parent/'v24-build'
initial=v.variant(plan.ARM)
assert v.c.info(initial)['sha256']==plan.PIN
assert v.c.git(FIRST,'agent.py')==initial.encode()

def revised(mode='guarded',arm=plan.ARM):
    text=v.variant(arm)
    if mode=='pilot' or 'G' not in arm:return text
    if mode=='loose':
        return v.swap(text,r'unless|if|cancel|wait|stop|withdraw|revoke|pause',r'unless|if|cancel|wait|(?<!-)stop|withdraw|revoke|pause')
    assert mode=='guarded'
    point=r"    return bool(re.fullmatch(r'\s*(?:please )?(?:'+stop+"
    return v.swap(text,point,r"""    if (len(self.named_rows)==1 and (value:=next(iter(self.named_rows.values()))[1])
        and re.fullmatch(r'[a-z]{3,30}-stop',value) and not re.fullmatch(stop,value[:-5])
        and re.fullmatch(re.escape(value)+r'[.!]?',answer.strip(),re.I)):return False
"""+point)

if __name__=='__main__':
    import json
    print(json.dumps(v.c.info(revised()),sort_keys=True))
