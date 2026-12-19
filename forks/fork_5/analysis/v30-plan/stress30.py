"""Additional contrasts for cost scope, manual delay and ambiguous approval evidence."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial30 import *

TERMS={
 'packing':'Handling fee 3 GBP applies only to gift wrapping. ',
 'membership':'Access fee 3 GBP applies only to premium membership. ',
 'assembly':'Service fee 2 GBP applies only to assembly. ',
 'unrelated':'A 2 GBP processing fee applies only to returns. ',
 'ordinary':'Prices include tax. ',
 'no-charge':'There is no service fee. ',
}
def probe(arm):
    a=fresh(variant(arm))
    res={}
    for mode,desc in TERMS.items():
        for delay in (1,9):
            for f in (0,1):
                for sh in ('one','pair'):
                    k=f'after{delay}/{f}/0/{sh}'
                    obj=stores30.Waiting(a,k)
                    obj.contract['description']='Search products. '+desc+stores30.B
                    obj.input_before=sha(encode(normalize([obj.view,obj.brief])).encode())
                    with patch.object(fee28,'Store',lambda *_:obj):row=normalize(fee28.one(a,'lag30',k))
                    assert row['fees'] in ([],[1]) and not row['stray_writes']
                    res[mode+'/'+k]=row
    return res

def study(arm):
    a=fresh(variant(arm))
    out={}
    for tag in ('missing','null','blank','persistent'):
        for delay in (4,5,6,7,8):
            for shape in ('one','pair'):
                for high in (0,1):
                    key=f'consent/0/0/{shape}'
                    obj=stores30.Market(a,'review30',key)
                    obj.view['max_steps']=len(obj.wanted)+delay
                    obj.case='permanent' if tag=='persistent' else 'transient'
                    obj.tag=tag
                    if high:
                        for row in obj.groups[1]:row['price']+=15
                        obj.ref=obj.expected=obj.choose(sum(obj.groups,[]),True)
                    obj.input_before=sha(encode(normalize([obj.view,obj.brief])).encode())
                    with patch.object(stores29,'Market',lambda *_:obj):
                        row=normalize(stores29.one(a,'review30',key))
                    assert not row['fees'] and not row['stray_writes']
                    out[f'{tag}/{delay}/{shape}/{high}']=row
    return out

if __name__=='__main__':
    assert __debug__ and Path.cwd()==ROOT and sys.argv[1:] in ([],['--record'])
    pinned()
    data={}
    for arm in dict.fromkeys(('v29','r','F','s','ABRNUFGZS',FINAL)):
        parts=data[arm]={}
        if arm not in ('r',):parts['cost']=probe(arm)
        if arm not in ('F','s'):
            parts['approval']=study(arm)
            with patch.object(limits29,'variant',lambda _:variant(arm)):
                parts['limits']=limits29.run(arm)
        for g,rows in parts.items():
            print(arm,g,Counter((v['result'],bool(v.get('bad_contact'))) for v in rows.values()),flush=True)
    check('stress.json.xz',data,'--record' in sys.argv)
