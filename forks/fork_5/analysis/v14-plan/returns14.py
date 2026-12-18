"""Separate text rejections on either side of the edit from intervening listings."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from close14 import *

def run():
    old=read('stress.json.xz')['price'][CANDIDATE]
    code=closed(CHOSEN)
    a=ex.load(code)
    original=a.Loom.reconsider_edit
    def track(q,args):
        def capture(frame,ev,val):
            if ev!='return' or val or frame.f_code.co_filename!='<plan>':return
            if frame.f_code.co_name not in ('reconsider_edit','comparable_offer'):return
            v=frame.f_locals
            events.append(dict(id=v.get('ident'),fn=frame.f_code.co_name,other=v.get('other'),
                               key=v.get('key'),line=frame.f_lineno,value=v.get('value'),prop=v.get('prop')))
        was=sys.getprofile()
        try:
            sys.setprofile(capture)
            return original(q,args)
        finally:sys.setprofile(was)
    data={}
    with patch.object(a.Loom,'reconsider_edit',track):
        for c in p.panel.schedule():
            kind,ids=next(panel.propose(c,'price'))
            key=c['task']+'/'+kind
            before=old[key]
            if not before['hints']:continue
            events=[]
            row=panel.run(a,c,ids,kind,'price')
            if not row['hints']:
                different=set(before['original'].split())^set(before['edits'].split())
                assert len(different)==2
                affected=[e for e in events if e['id'] in different and e['fn']=='comparable_offer']
                data[key]=dict(result=row['result'],events=events,first=affected[0]['key'] if affected else 'ranking')
    return normalize(data)
if __name__=='__main__':
    assert __debug__
    data=run()
    print(len(data),Counter(x['first'] for x in data.values()))
    write('returns.json.xz',data)
