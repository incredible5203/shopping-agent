"""Re-enter the modified paths with traced and untraced controls."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial20 import *
import trace19, cases17, fee20, stores7
FINAL='short-local-single-QPSLVE-safe-verified-cashREF-bound-fee'
EARLY='layout-QPSLVE-safe-cashREF-charge'
LOOSE='short-local-QPSLVE-safe-verified-cashREF-fee'

def replies(code):
    a=ex.load(code)
    data={}
    for brand in ('A','North Garden'):
        for name,words,x,y,reading,ids,mode,change in (
             ('item','Only cloud white.','white','cloud white','white',[2],'value',None),
             ('cheap','Only cloud white.','white','cloud white','white',[2],'value','cheap'),
             ('alias','Only cloud white.','white','cloud white','white',[2],'value','alias'),
             ('changed','Only cloud white.','white','cloud white','white',[],'value','shelf'),
             ('too-much','Only cloud white.','white','cloud white','white',[],'value','expensive'),
             ('denied','Only cloud white.','white','cloud white','white',[],'value',None),
             ('rejected','Only cloud white.','white','cloud white','white',[],'error',None),
             ('cross','Only cloud white.','white','cloud white','white',[],'value','other'),
             ('both','Flax or lilac.','flax','lilac','lilac',[1,2],'value',None),
             ('exact','Finish is lilac.','lilac grey','lilac','lilac',[2],'value',None),
             ('neither','Flax or lilac.','flaxen','pale lilac','lilac',[],'value',None),
             ('withdraw','Stop now.','stop','now','stop',[],'value',None),
             ('negative','No lilac.','lilac','flax','lilac',[2],'value',None),
             ('uncertain','Flax if free.','flax','lilac','flax',[],'value',None)):
            data[brand+'/'+name]=cases17.episode(a,name,(words,x,y,reading,ids),brand,mode=mode,change=change)
    return normalize(data)

def events(arm):
    code=variant(arm)
    a=ex.load(code)
    watch=set(get(LOOSE,'compare')['changed'])
    evidence={}
    def track(key,fn,entry='agent_main'):
        with patch.object(trace19,'WATCH',watch):
            row=trace19.trace(fn,entry)
        evidence[key]=normalize(row)
    for group,case in (('shared','both'),('shared','swap'),('shared','disguised'),('mixed','both')):
        track(group+'/'+case,lambda:products20.one(a,'table',group,case))
    for label in ('pair/reverse/high','decide/expired/sold','legacy/reverse/live/all','legacy/plain/live/bad-qty'):
        track(label,lambda:refresh20.entry(a,'offers',refresh20.Live,label))
    track('billed',lambda:refresh20.entry(a,'cost',fee20.Billed,'pair/automatic/per-read/live'))
    track('cart-only',lambda:profile20.sample(a,'kitchen','single','money','other'),'fixture')
    track('two-shelves',lambda:evolution20.one(a,'trail','brand-enum',False,True),'fixture')
    track('quantity',lambda:stores7.entry(a,'no-stock'))
    track('reversed',lambda:language.probes19.question(a,'I','reverse'),'fixture')
    track('phrase',lambda:cases17.episode(a,'item',('Only cloud white.','white','cloud white','white',[2]),'A'),'fixture')
    assert set().union(*(row['events'] for row in evidence.values()))==watch,watch-set().union(*(row['events'] for row in evidence.values()))
    return evidence

if __name__=='__main__':
    assert __debug__ and Path.cwd()==ROOT
    for arm in ('v19','QPSLVE',FINAL):
        rows=replies(variant(arm))
        if '--record' in sys.argv:save('data/'+arm+'/late.json.xz',rows)
        assert get(arm,'late')==rows
        print(arm,Counter('ok' if v['correct'] else 'wrong' if v['actual'] else 'miss' for v in rows.values()),flush=True)
    data=events(FINAL)
    if '--record' in sys.argv:save('trace.json.xz',data)
    assert data==read('trace.json.xz')
    print(len(data),'trace pairs')
