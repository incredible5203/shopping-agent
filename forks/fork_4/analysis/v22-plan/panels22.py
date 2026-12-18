"""Replay all v21 entry, payment, refresh, claim, choice and contact controls on disposable files."""
from collections import Counter
import json,inspect
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from anatomy22 import ARM,v
sys.path.insert(0,str(v.HERE.parent/'v21-build'))
import independent as new
import refresh,authority21,fields21,source21
import display20 as offer
from independent import e,x
read=v.c.read
bdir=v.HERE.parent/'v21-build/out'
pdir=v.HERE.parent/'v21-plan/out'

def run(name):
    old='ERNSJWC'
    shopping=('entry','stores','fields','source','approval','refresh')
    a0=read(pdir/'entry21.json')[old]['rows']
    fresh=read(bdir/'independent.json')['arms']['source']
    arms={'entry':['I','IM','O','OM','T','OT','OMT','K'],'stores':['I','IM','O','OM','T','OT','OMT','K'],
          'checkout':['P','R','PR','Q'],'payment':['P','R','PR','Q'],'display':['D','A']}
    report={}
    for code in ('base',*arms.get(name,[]),ARM):
        path=v.write(code)
        rows={}
        if name=='payment':
            rows=new.payments(path)
            ref=fresh['payment']['rows']
        elif name=='stores':
            rows=new.stores(path)
            ref=fresh['stores']['rows']
        elif name=='entry':
            a=e.api['load'](path)
            ref=a0
            for k in ref:
                tag,n=k.split('/')
                r=rows[k]=e.record(a,tag,int(n))
                r['valid']=r['bought'] and tag.endswith('_fit')
                r['wrong']=r['bought'] and not tag.endswith('_fit')
            ref={k:dict(r,valid=r['bought'] and k.split('/')[0].endswith('_fit'),
                         wrong=r['bought'] and not k.split('/')[0].endswith('_fit')) for k,r in ref.items()}
        elif name in ('refresh','approval','fields','source'):
            a=e.api['load'](path)
            a.time=e.api['Clock']()
            if name in ('fields','source'):
                ref=read(pdir/(name+'21.json'))['base']['rows']
            else:ref=read(bdir/('refresh.json' if name=='refresh' else 'authority21.json'))['source']['rows']
            for k in ref:
                z=k.split('/')
                if name=='refresh':r=refresh.trial(a,z[0],z[1],int(z[2]),z[3]=='True')
                if name=='approval':r=authority21.episode(a,z[0],z[1]=='True',int(z[2]))
                if name=='fields':r=fields21.episode(a,z[1],z[0],int(z[2]))
                if name=='source':r=source21.case(a,*z[:3],z[3]=='True',int(z[4]))
                rows[k]=r
            if name in ('fields','source'):
                original=read(pdir/(name+'21.json'))[old]
                ref={**ref,**original['rows']} if name=='fields' else original['rows']
        elif name=='checkout':
            a=x.d.f.load(path)
            keys=[(k,w,n,'') for w in x.SHAPES for k in x.REPLIES for n in (4,7)]
            keys+=[(k,w,7,edit) for w in ('first4','first8') for k in ('charge','bank') for edit in x.EDITS]
            # Retain adverse diagnostic cases even when a malformed step prevents completion.
            driver=x.episode
            if code=='Q':
                mod=x.__dict__.copy()
                src=v.swap(inspect.getsource(driver),"assert bool(edit)!=r['finished'] and seen[0]","assert seen[0]")
                exec(compile(src,'adverse_steps.py','exec'),mod)
                driver=mod['episode']
            for k,w,n,edit in keys:
                r=rows['/'.join((w,k,str(n),edit or 'direct'))]=driver(a,(k,w,n,edit))
            if code=='base':
                assert x.d.digest(rows)==read(pdir/'checkout.json')['arms'][old]['observations']
            for r in rows.values():
                r['wrong']=r['grade']=='block' and r['repeat']
                r['valid']=r['grade']=='retry' and r['repeat']
        elif name=='display':
            a=offer.api['load'](path)
            keys=[(k,w,n) for k in offer.CASES for w in (4,8) for n in (4,6)]
            keys+=[(k,w,n) for k in offer.PAIRS for w in (4,8) for n in (5,8)]
            for key in keys:rows['/'.join(map(str,key))]=offer.episode(a,key)
            if code=='base':assert x.d.digest(rows)==read(pdir/'display.json')['arms'][old]['observations']
            for r in rows.values():
                r['wrong']=not r['valid'] and r['bought']
                r['valid']=r['valid'] and r['bought']
        else:raise ValueError(name)
        rows=json.loads(json.dumps(rows,sort_keys=True))
        if code=='base':
            base=rows
            if name in shopping+('payment',):
                assert set(rows)==set(ref),(name,len(rows),len(ref))
                for k,r in rows.items():assert r==ref[k],(k,list(r),list(ref[k]))
        totals=Counter()
        changes={}
        for k,r in rows.items():
            b=base[k]
            calls=lambda y:y.get('requests',y.get('calls',0))
            done=lambda y:y.get('finished',y.get('complete',None))
            changed=r['wire']!=b['wire']
            totals.update(n=1,valid=r['valid'],wrong=r['wrong'],done=bool(done(r)),lost=b['valid'] and not r['valid'],
                added=not b['wrong'] and r['wrong'],blocked=b['wrong'] and not r['wrong'],opened=bool(done(b) and not done(r)),
                calls=calls(r),extra=max(0,calls(r)-calls(b)),saved=max(0,calls(b)-calls(r)),wires=changed,
                ungraded=changed and (r.get('grade')=='preserve' or not r.get('graded',True)))
            if r!=b:changes[k]=r
        report[code]=dict(**v.c.info(path.read_text()),totals=totals,digest=x.d.digest(rows),
                          rows=rows if code=='base' else changes)
    return report

if __name__=='__main__':print(json.dumps(run(sys.argv[1]),sort_keys=True))
