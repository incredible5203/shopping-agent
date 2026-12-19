"""Source-specific line events and independent checks of final action sequences."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial18 import *

METHODS={'Interview.send','Interview.compose','Interview.hear_answer','CartFit.stated_fit','CartFit.states_needs',
         'CartGate.basket_issue','CartGate.gate','Loom.reconsider_edit','Runtime.dispatch_issue',
         'CartGate.late_match','CartFill.stated_basket','CartFill.fill_empty_cart'}
def execute(arm):
    a=ex.load(variant(arm))
    events={}
    def watch(frame,event,arg):
        name=frame.f_code.co_qualname
        if name not in METHODS or frame.f_code.co_filename!='<plan>':return None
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
    primary=saved(arm+'-inquiry')
    for key,q,raw,target in [('two',['finish','weight'],'Mauve',False),
                             ('ordinary',['finish'],'Mauve',True),
                             ('polite',['finish'],'Mauve please.',True),
                             ('comma','For this card, which finish would you like?','Mauve',True)]:
        brand='Paper Works' if key in ('polite','comma') else 'Z'
        data[key]=trace(lambda:probes18.ask(a,brand,'finish',q,raw=raw,target=target),primary['questions'][brand+'/'+key])
    for key,brand in [('decimal','P'),('reversed','Spring Editions'),('missing','P'),('typo','P')]:
        case=probes18.NUM[key]
        data[key]=trace(lambda:cases17.episode(a,key,case,brand),primary['numbers'][brand+'/'+key])
    owner=saved(arm+'-owner')
    for lane,tag in [('advice','compound'),('direct','initial'),('direct','missing'),
                     ('advice','withdrawn'),('direct','match')]:
        data[lane+'/'+tag]=trace(lambda:owners18.run_case(a,'seller',tag,lane=='direct'),owner[lane]['seller/'+tag])
    reached=set().union(*(set(d['events']) for d in data.values()))
    assert reached==(METHODS-({'CartGate.late_match'} if arm=='v17' else set())),METHODS-reached
    return normalize(data)
if __name__=='__main__':
    assert __debug__
    pin()
    for arm in sys.argv[1:]:
        data=execute(arm)
        write(arm+'-proof.json.xz',data)
        print(arm,'traces matched',len(data))
