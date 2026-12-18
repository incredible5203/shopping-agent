"""Log the first return in comparable_offer for each proposed replacement on the narrower comparison."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from settle14 import *

def run():
    code=guarded(CANDIDATE)
    a=ex.load(code)
    wide=read('paired.json.xz')['price'][FINAL]
    original=a.Loom.comparable_offer
    def track(q,ident,qty,wants,unit):
        def capture(frame,ev,val):
            if ev!='return' or frame.f_code is not original.__code__ or val:return
            v=frame.f_locals
            events.append(dict(id=ident,key=v.get('key'),line=frame.f_lineno,
                               value=v.get('value'),prop=v.get('prop'),unit=unit))
        old=sys.getprofile()
        try:
            sys.setprofile(capture)
            return original(q,ident,qty,wants,unit)
        finally:sys.setprofile(old)
    data={}
    with patch.object(a.Loom,'comparable_offer',track):
        for c in p.panel.schedule():
            kind,ids=next(panel.propose(c,'price'))
            key=c['task']+'/'+kind
            before=wide[key]
            if not before['hints']:continue
            events=[]
            row=panel.run(a,c,ids,kind,'price')
            if not row['hints']:
                assert events
                data[key]=dict(result=row['result'],events=events)
    return normalize(data)
if __name__=='__main__':
    assert __debug__
    data=run()
    print(len(data),Counter((r['events'][0]['line'],r['events'][0]['key']) for r in data.values()))
    write('blocks.json.xz',data)
