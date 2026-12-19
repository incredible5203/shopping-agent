"""Cross-check source-specific call and line traces against ordinary store actions."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial19 import *

SELECTED='QPSLVE'
WATCH={'Interview.compose','Interview.send','Interview.hear_answer','CartFit.answer_fit','CartFit.stated_fit',
       'CartFit.states_needs','CartGate.late_match','CartGate.basket_issue','Loom.reconsider_edit',
       'Loom.carry_out','CartGate.gate','Runtime.dispatch_issue','CartFill.stated_basket','CartFill.fill_empty_cart'}
def execute(arm):
    a=ex.load(variant(arm))
    events={}
    def watch(frame,event,arg):
        name=frame.f_code.co_qualname
        if name not in WATCH or frame.f_code.co_filename!='<plan>':return None
        row=events.setdefault(name,dict(calls=0,lines=set()))
        if event=='call':row['calls']+=1
        if event=='line':row['lines'].add(frame.f_lineno)
        return watch
    def trace(fn,expected):
        events.clear()
        before=sys.gettrace()
        try:
            sys.settrace(watch)
            res=fn()
        finally:sys.settrace(before)
        for obj in events.values():obj['lines']=sorted(obj['lines'])
        assert normalize(res)==expected
        return dict(events=deepcopy(events),record=res)
    data={}
    primary=saved(arm+'-probe')
    for key in ('reverse','skew','polite','identified','wrong-reading','one'):
        brand='Cedar Paper' if key in ('identified','one') else 'I'
        data[key]=trace(lambda:probes19.question(a,brand,key),primary['questions'][brand+'/'+key])
    for key,brand,args in (
        ('shade','I',('Please pale plum.','plum','pale plum','plum',[2])),
        ('negative','I',('No ochre.','ochre','plum','no ochre',[2])),
        ('choices-mixed','Cedar Paper',('Plum or ochre.','plum and gold','plum','plum or ochre',[2])),
        ('choices','I',('Plum or ochre.','ochre','plum','plum or ochre',[1,2]))):
        data[key]=trace(lambda:cases17.episode(a,key,args,brand),primary['choices'][brand+'/'+key])
    sellers=saved(arm+'-seller')
    for lane,key in (('advice','absent'),('direct','absent'),('direct','withdrawn'),('direct','cleanup'),('direct','ok')):
        data[lane+'/'+key]=trace(lambda:owners19.one(a,'seller',key,lane=='direct'),sellers[lane]['seller/'+key])
    seen=set().union(*(set(d['events']) for d in data.values()))
    assert seen==WATCH-({'CartFit.answer_fit'} if arm=='v18' else set()),WATCH-seen
    return normalize(data)
if __name__=='__main__':
    assert __debug__
    for arm in sys.argv[1:]:
        data=execute(arm)
        write(arm+'-proof.json.xz',data)
        print(arm,'traces matched',len(data))
