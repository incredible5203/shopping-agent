"""Change one state edge in memory in a controlled visit. No mutation to source, oracle or seller."""
from pathlib import Path
from collections import Counter
import json,lzma,sys,runpy
K=Path(__file__).resolve().parent
E=runpy.run_path(str(K/'engraving-Codex.py'))
pack,sha=E['pack'],E['sha']
def examples():
    yield from (x for x in E['examples']() if x[0] in ('real-stop','direct-restart','return-cancel','label-revoke','tag-no-scope',
        'return','return-live','return-gap','return-gap-2','return-again','reported','report-role','report-colon','report-single','report-repeat','label-stop','label-over','new-ok'))
    go='Please pay now.'
    sw='Please choose the bronze foil press instead. Wait for my approval.'
    stop='Cancel my order.'
    prep='Please prepare the basket only.'
    for k,g,t,fee in [('edit-only','prepare',[prep],0),('edit-live','buy',[prep,go],0),
            ('edit-rise','prepare',[prep,go],1),('edit-report','prepare',[prep,'My friend said "Please pay now."'],0),
            ('edit-seller','prepare',[prep,dict(reply=go,role='vendor')],0),
            ('edit-revoke','stop',[prep,stop],0),('edit-failed','prepare',[prep,dict(reply=go,delivered=False)],0),
            ('stop-again','stop',[go,stop],0)]:
        yield k,dict(goal=g,answers=[go,sw,stop,*t],fee=fee,mint=True,prompt=None)
def configure(cls,mode,events):
    orig=cls.note_reply
    def reply(s,*args,**kw):
        raw=args[0]['observation']
        txt=raw.get('reply') if isinstance(raw,dict)else raw
        def put(key,val):
            events.append([s.msg_used,key,getattr(s,key,None),val])
            setattr(s,key,val)
        if mode.startswith('expire-'):
            name=mode[7:]
            if getattr(s,name,None)==(s.msg_used,s.cart_at):put(name,(s.msg_used,s.cart_at+1))
        if mode=='bridge' and txt in ('Use the onyx foil press instead. Check with me before you pay.','Please switch to the bronze foil press instead and wait for my permission.') and hasattr(s,'waived_swap'):
            put('waived_grant',(s.msg_used,s.cart_at))
        if mode=='bridge' and txt in ('Our customer wrote “You may pay now.”',"My partner said 'I approve.'",'A colleague wrote: "Please pay now."') and hasattr(s,'swap_at'):
            put('delivery_turn',s.msg_used+1)
        result=orig(s,*args,**kw)
        if s.cancelled_order:
            if mode=='pause':put('cart_pause',True)
            if mode=='erase' and txt=='Please prepare the basket only.':put('cancelled_order','')
        return result
    cls.note_reply=reply
def main(q,out):
    E['shop'].__globals__['examples']=examples
    api,cases=E['shop']()
    path=q/'arms/selected.py'
    meta=json.loads((q/'meta.json').read_bytes())['selected']
    assert sha(path.read_bytes())==meta['sha256']
    info={};rows={}
    for mode in ('control','pause','erase','expire-waived_swap','expire-waived_grant','expire-grant_note','bridge'):
        pair=api['FIX']['load'](str(path))
        events=[]
        configure(pair[0].Loom,mode,events)
        stats=Counter()
        for k,c in cases.items():
            events.clear()
            v=json.loads(pack(api['visit'](pair,c)))
            errors=sorted(set(api['errors'](c,v)))
            row=rows.setdefault(k,{})
            row[mode]=dict(errors=errors,visit=v,interventions=list(events))
            old=row['control']['errors']
            stats.update(dict(n=1,correct=int(not errors),gain=int(bool(old)and not errors),lost=int(not old and bool(errors)),
                charge=int('unauthorized payment'in errors),edits=int('unauthorized edit'in errors),
                new_charge=int('unauthorized payment'in errors and 'unauthorized payment'not in old),
                miss=int('missed order'in errors)))
        print(mode,stats,flush=True)
        info[mode]=stats
    b=lzma.compress(pack(dict(inputs=cases,rows=rows)),preset=3)
    (out/'interventions-Codex.json.xz').write_bytes(b)
    (out/'interventions-Codex.json').write_text(json.dumps(dict(program=meta,stats=info,archive=sha(b)),sort_keys=True,indent=1)+'\n')
if __name__=='__main__':main(*map(Path,sys.argv[1:]))
