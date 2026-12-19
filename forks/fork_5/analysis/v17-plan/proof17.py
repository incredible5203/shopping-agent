"""Source-specific line events and independent outcome checks for both revised and unmodified paths."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial17 import *

def witness(arm):
    code=variant(arm)
    a=ex.load(code)
    track={'Interview.send','Interview.hear_answer','Interview.keep_negation','Interview.take_heard',
           'CartFit.stated_fit','CartFit.states_needs','CartFill.stated_basket','CartFill.fill_empty_cart',
           'CartGate.keep_receipt','CartGate.gate','Runtime.dispatch_issue','Ending.view_change'}
    rows={}
    for group,key,case,brand,mode in [
        ('provenance','Z/error',('Azure','coral','azure','azure',[]),'Z','error'),
        ('provenance','Z/value',('Azure','coral','azure','azure',[2]),'Z','value'),
        ('modifiers','Q/1/code',('Model 50.','model','Model 50','model',[2]),'Q','value'),
        ('modifiers','Q/1/shade',('Dark amber.','amber','dark amber','amber',[2]),'Q','value'),
        ('modifiers','Q/1/reversed',('Smoked oak.','oak smoked','smoked oak','smoked oak',[2]),'Q','value'),
        ('envelopes','value/late',('Lilac','coral','lilac','lilac',[2]),'International','value'),
        ('envelopes','error/late',('Lilac','coral','lilac','lilac',[]),'International','error'),
        ('alternatives','Q/explicit',('No amber, only grey.','amber','grey','amber',[2]),'Q','value'),
        ('alternatives','Q/mixed',('No amber.','amber','grey and amber','no amber',[]),'Q','value'),
        ('alternatives','Q/negative',('No amber.','amber','grey','no amber',[2]),'Q','value')]:
        calls={}
        def trace(frame,event,arg):
            name=frame.f_code.co_qualname
            if name not in track or frame.f_code.co_filename!='<plan>':return None
            row=calls.setdefault(name,dict(entries=0,lines=set()))
            if event=='call':row['entries']+=1
            if event=='line':row['lines'].add(frame.f_lineno)
            return trace
        before=sys.gettrace()
        try:
            sys.settrace(trace)
            r=cases17.episode(a,key,case,brand,mode=mode)
        finally:sys.settrace(before)
        for row in calls.values():row['lines']=sorted(row['lines'])
        assert normalize(r)==saved(arm+('-isolate' if group=='provenance' else '-new'))[group][key],key
        rows[group+'/'+key]=dict(calls=calls,record=r)
    reached=set().union(*(set(row['calls']) for row in rows.values()))
    assert track==reached,track^reached
    return normalize(rows)
if __name__=='__main__':
    assert __debug__
    pin()
    for arm in sys.argv[1:]:
        write(arm+'-proof.json.xz',witness(arm))
        print(arm,'traces matched')
