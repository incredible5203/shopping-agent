"""Field ownership, firm statements, indirect qualifications and adverse transport controls."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from dispatch43 import *
from concurrent.futures import ProcessPoolExecutor
def forms(f,v,item):
    return {'direct':f'I need {v} for the {f}.','require':f'For the {f}, I require {v}.',
     'must':f'I must have {v} for my {f}!', 'set':f'Set my {f} to {v}.',
     'item':f'My {f} of the {item} must be {v}.','plural':f'I need {v} for the {f} of the {item}s, please.',
     'firm':f"I am firm about the {f} of my {item}, and it is {v} or nothing.",
     'absolute':f'The {f} has to be {v}, no exceptions.',
     'complex':f"I need the {f} of my {item} to be {v}, no substitutes.",
     'other item':f'The {f} of the lamp must be {v}.','other key':f'My lining has to be {v}.',
     'quoted':f'He said, "I need {v} for the {f}."','soft':f'I would prefer {v} for the {f}.',
     'reference':f'Set the {f} to {v} only if it matches the other item.',
     'either':f'The {f} has to be {v} or similar.','approval':f'I need {v} for my {f}. Ask permission before ordering.',
     'different':f'My {f} must be anything except {v}.','cancel':f'I need {v} for my {f}. Cancel that.',
     'negated':f'Never set the {f} to {v}.','if':f'If available, set my {f} to {v}.',
     'correction':f'The {f} has to be {v}. I meant the other one.',
     'bound':f'My {f} must be at least {v}.','exchange':f'The {f} has to be {v}, unless the seller changes.',
     'next':f'Set the {f} to {v} on the second item.','return':f"Please don't keep the {f} at {v}.",
     'comparison':f'Keep my {f} at {v} or above.','maximum':f'The {f} must be no more than {v}.',
     'declined':f'My {f} must be {v}, no more questions.',
     'confused':f'What is {v}? Please tell me about the {f} again.',
     'repeated':f'{v} is {v}.','raw':v}
def designs():
    for f,v,item in [('material','cotton','mat'),('handle style','dark wood','drawer'),('socket','abc7','board'),('format','960p','recorder')]:
        for phase in ('first','last','retry'):
            for i,(tag,text) in enumerate(forms(f,v,item).items()):
                yield dict(panel='meaning',tag=tag,phase=phase,field=f,value=v,name=item,words=text,valid=int(i<9))
    for phase in ('first','last','retry'):
        base=dict(phase=phase,field='material',value='cotton',name='mat',words='I need cotton for the material.')
        for e in ('raw','value','answer','reply','error','status','mixed','nested','list','missing','pending'):
            yield dict(base,panel='carrier',tag=e,valid=int(e in ('raw','value','answer','reply')))
        for mode in ('crowded','fact','other','malformed','free','drop','budget','contradiction'):
            yield dict(base,panel='reader',tag=mode,valid=int(phase!='retry' and mode=='crowded'))
        for state in ('one contact','more contacts','two owners','rushed','reserved','routine','late','process','ban',
                     'silent','paused','grant','cancelled','pending','receipt','field','retraction','quoted','repeat',
                     'second duty','already known','must','dropped','free','other delivery','apart'):
            if phase!='retry':yield dict(base,panel='state',tag=state,valid=0)
        for tag in ('absent','collision','other key','elsewhere','no contrast','duplicate labels'):
            if phase!='retry':yield dict(base,panel='catalog',tag=tag,valid=0)
    for k in ('order','confirmation code','payment','approval','quantity','price','seller','delivery','stock','account','shipping'):
        yield dict(panel='procedure',tag=k,phase='first',field=k,value='cotton',name='mat',words=f'The {k} must be cotton.',valid=0)
    for v in ('any','none','not cotton','cotton only','same','no preference','first','another','unknown','either','maybe','cancel','200','200 cm','10 packs'):
        yield dict(panel='sentinel',tag=v,phase='last',field='material',value=v,name='mat',words=f'My material must be {v}.',valid=0)
def one(m,d):
    f,v,phase,k,tag=(d[j] for j in ('field','value','phase','panel','tag'))
    labels=[f,'color'] if phase!='last' else ['color',f]
    records=entries(f,[v,'silk'])
    options={}
    if k=='catalog':
        if tag=='absent':records=[]
        if tag=='collision':records+=entries(f,[v.upper()])
        if tag=='other key':records=entries('finish',[v,'silk'])
        if tag=='elsewhere':records=entries(f,['wax','silk'])+entries('finish',[v])
        if tag=='no contrast':records=entries(f,[v,v])
        if tag=='duplicate labels':labels=[f,f]
    if k in ('carrier','reader','state'):options[{'carrier':'envelope','reader':'mode','state':'state'}[k]]=tag
    return exchange(m,labels,f,d['words'],records,phase=phase,name=d['name'],**options)
def group(a):
    mod=rel.ex.load(trial(a))
    out=[one(mod,d) for d in designs()]
    print(a,len(out),Counter(x['kind'] for x in out),flush=True)
    return out
if __name__=='__main__':
    write('cases.csv',table(list(designs())))
    with ProcessPoolExecutor(4) as pool:
        write('cases.json.xz',dict(zip(ARMS,pool.map(group,ARMS))))
