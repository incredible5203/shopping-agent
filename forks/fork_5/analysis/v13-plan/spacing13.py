"""Cross trailing spaces with casing and amount agreement on the recognized consent path."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from probes13 import *
from variants13 import variant, FINAL, UNTRIMMED

def run():
    data={}
    for arm in ('v12',UNTRIMMED,FINAL):
        a=ex.load(variant(arm))
        rows={}
        for unit in ('GBP','US cents','US CENTS'):
            for tag,end in [('upper','16 EUR   '),('lower','16 eur  '),('mixed','16 EuR\t '),
                            ('break','16 eur\n '),('bare','16 eur'),('mark','16 eur?'),
                            ('prefix','eur 16  '),('grant','16 eur with your permission?'),
                            ('wrong','17 gbp  '),('match','16 gbp  '),('neutral','16  ')]:
                msg='Do you approve this order at '+end
                with patch.dict(NEW,{'spacing':msg}):
                    rec=proposal(a,'ordinary','spacing',unit)
                assert len(rec['terminal'])==1 and rec['steps']<=55 and len(rec['contacts'])<=3
                assert rec['paid']+rec['unknown']<=48855
                if arm==FINAL:
                    allowed=tag=='neutral' or (tag=='match' and unit=='GBP')
                    assert bool(rec['contacts'])==allowed and rec['outcome']==('pay' if allowed else 'leave'),(unit,tag,rec['contacts'],rec['outcome'])
                rows[unit+'/'+tag]=dict(rec,original_text=msg)
        data[arm]=normalize(rows)
        print(arm,'payments',[k for k,r in rows.items() if r['outcome']=='pay'],flush=True)
    for k in ('GBP/lower','US cents/lower'):
        assert data[UNTRIMMED][k]['outcome']=='pay' and data[FINAL][k]['outcome']=='leave'
    return data

if __name__=='__main__':
    assert __debug__
    write('spacing.json.xz',run())
