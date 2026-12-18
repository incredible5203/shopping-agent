"""Trace selected method bodies in the offline driver, including decorated calls."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from final16 import *

def execute(code):
    a=ex.load(code)
    changed=set(read('../v15/source.json')['changed'])|set(saved(FINAL+'-compare')['changed'])
    def observe(fn):
        calls={}
        def trace(frame,event,arg):
            name=frame.f_code.co_qualname
            if name not in changed or frame.f_code.co_filename!='<plan>':return None
            row=calls.setdefault(name,dict(entries=0,lines=set()))
            if event=='call':row['entries']+=1
            if event=='line':row['lines'].add(frame.f_lineno)
            return trace
        before=sys.gettrace()
        try:
            sys.settrace(trace)
            r=fn()
        finally:sys.settrace(before)
        for row in calls.values():row['lines']=sorted(row['lines'])
        return dict(calls=calls,record=r)
    def hear(text,parsed,eligible,x,y,brand):
        with patch.dict(orders15.CASES,{'injected':(text,x,y,eligible)}):
            return study16.episode(a,'injected',True,brand,'full',parsed)
    rows={
      'cache':observe(lambda:moves15.one(a,'pair-new',True)),
      'reserve':observe(lambda:moves15.one(a,'no-space',True)),
      'courtesy':observe(lambda:study16.episode(a,'courtesy')),
      'owner':observe(lambda:study16.episode(a,'other-shelf')),
      'raw':observe(lambda:hear('Dark amber.','dark amber',[2],'amber','dark amber','Sample')),
      'no':observe(lambda:hear('No amber.','amber',[],'amber','amber','Q')),
      'alternative':observe(lambda:hear('Avoid amber or grey.','avoid amber or grey',[],'amber','grey','Q')),
      'withdrawn':observe(lambda:decision16.seller(a,'dropped')),
      'conflict':observe(lambda:decision16.seller(a,'nested'))}
    assert set().union(*(set(row['calls']) for row in rows.values()))==changed
    return normalize(rows)
def run():
    data={a:execute(variant(a)) for a in ('v15',FINAL)}
    for arm,rows in data.items():
        path=buildtests.saved('paths') if arm=='v15' else saved(FINAL+'-paths')
        assert rows['cache']['record']==path['inspected']['pair-new']
        assert rows['reserve']['record']==path['inspected']['no-space']
        assert rows['raw']['record']==(saved('hard') if arm=='v15' else saved('final-hard'))[arm]['cross']['Sample/full/double']
        for k,r in [('withdrawn','dropped'),('conflict','nested')]:
            assert rows[k]['record']==saved('final-more')[arm]['seller'][r]
    return data
if __name__=='__main__':
    assert __debug__
    pin()
    data=run()
    if '--record' in sys.argv:write('activation.json',data)
    assert data==read('activation.json')
    print('Verified execution of the four v15 edits and all six proposed method changes')
