"""Fresh visits through the public entry point with a scripted, occasionally wrong adviser."""
from copy import deepcopy
from collections import Counter
from pathlib import Path
import runpy, sys, json, itertools, hashlib
N=Path(__file__).resolve().parent
S=runpy.run_path(str(N.parents[1]/'v35-build/entry-Codex.py'))
L=S['LIB']
R=L['ROLES']
q,out=map(Path,sys.argv[1:])
meta=json.loads((q/'meta.json').read_text())
cases=[
 ('vial','finish','matte','matte','gloss'),
 ('gasket','material','rubber','rubber','steel'),
 ('recorder','capacity','at most 0.032 GB','32 MB','64 MB'),
 ('relay','storage','at least 0.128 GB','128 MB','32 MB'),
 ('chip','cache','under 32 GB','16 GB','32 GB'),
 ('board','buffer','over 32 GB','64 GB','32 GB')]
def play(agent,spec,omitted,valid,alt,steps):
    m,client=agent
    name,key,value,yes,no=spec
    ident='p-92b8a4'
    clause=key+(' 'if ' 'in value else ': ')+value
    query='Buy a '+name+' with '+clause+'.'
    card=L['listing'](ident,name+'s',351,{key:yes if valid else no,'finish code':'A4'})
    if alt:card['specs']=card.pop('attributes')
    brief=dict(items=[dict(name=name,shelf=name+'s',quantity=1,musts=[] if omitted else [key+': '+value])],
               roles=R,process=[],messages=0,pick='any',buy_args={},refuse_args=dict(reason='No purchase.'))
    view=dict(query=query,tools=deepcopy(S['TOOLS']),max_steps=steps,opening=dict(items=[deepcopy(card)]))
    store=S['F']['Store']([card])
    calls=[]; models=[]
    actions=[('open',dict(item_id=ident)),('cart',dict(item_id=ident,quantity=1)),('buy',{})]
    def post(self,route,body):
        if route=='/environment/call':
            calls.append(deepcopy(body['action']))
            return L['Reply'](store.respond(body))
        raw=json.dumps(body)
        label='other'
        message=dict(role='assistant')
        result={}
        if 'You prepare a shopping task' in raw:label='brief';result=deepcopy(brief)
        elif 'A store tool returned the result below' in raw:label='parse';result=dict(rows='results',count='count',price='price',stock='in_stock')
        elif body.get('tools'):
            label,args=actions.pop(0) if actions else ('refuse',brief['refuse_args'])
            message['tool_calls']=[dict(type='function',id='call'+str(len(models)),function=dict(name=R[label],arguments=json.dumps(args)))]
        message['content']=None if 'tool_calls'in message else json.dumps(result)
        models.append(label)
        return L['Reply'](dict(choices=[dict(message=message,finish_reason='tool_calls'if'tool_calls'in message else 'stop')],
                          usage=dict(prompt_tokens=801,completion_tokens=64,cost=.00035)))
    client.post_verbose=post
    result=m.agent_main(dict(environment=dict(policy_view=view,binding={})))
    assert store.ended and store.step==len(calls)<=steps and not store.messages
    assert result==[dict(kind='calls',steps=store.step,requests=store.step,model_calls=len(models))]
    end,paid=store.ended
    receipt={i:z for i,z in paid.items()if z}
    assert receipt in ({},{ident:1})
    return dict(correct=bool(receipt)==valid,valid=valid,paid=bool(receipt),end=end,calls=calls,models=models,
                edits=sum(a['name']==R['cart'] for a in calls),wrong_edit=any(a['name']==R['cart'] for a in calls)and not valid)
deck={f'{spec[0]}/{omit}/{valid}/{alt}/{steps}':(spec,omit,valid,alt,steps)
      for spec,omit,valid,alt,steps in itertools.product(cases,(0,1),(0,1),(0,1),(10,22))}
def early(pair):
    m,_=pair
    act=m.Loom.act
    def before(s,name,args,preview=False):
        if name==s.role('cart') and len(s.items)==1 and args.get('quantity')==1:
            i=args.get('item_id')
            if i in s.full and not s.states_needs(i,1):
                s.edit_hold='Listing needs review'
                return None
        return act(s,name,args,preview)
    m.Loom.act=before
    return pair

rows={};stats={}
for arm in ('base110','guard','literal','bounds','joint','early'):
    file=arm if arm!='early'else 'joint'
    src=q/f'arms/{file}.py'
    assert hashlib.sha256(src.read_bytes()).hexdigest()==meta[file]['sha256']
    pair=S['F']['load'](str(src))
    if arm=='early':early(pair)
    row=rows[arm]={k:play(pair,*v)for k,v in deck.items()}
    if arm in ('base110','joint'):
        pair=S['F']['load'](str(src))
        assert {k:play(pair,*deck[k]) for k in reversed(deck)}==row
    counts=stats[arm]=Counter()
    for k,v in row.items():
        b=rows['base110'][k]
        counts.update(n=1,correct=v['correct'],wrong_payment=v['paid']and not v['valid'],wrong_edit=v['wrong_edit'],
                      missed=v['valid']and not v['paid'],lost=b['correct']and not v['correct'],gain=v['correct']and not b['correct'],
                      calls=len(v['calls']),models=len(v['models']),extra_models=len(v['models'])>len(b['models']))
    print(arm,counts,flush=True)
# Stress a missing field, a casing variant and rules requiring further interpretation.
adverse={}
for arm in ('base110','wide','literal','bounds','joint','early'):
    pair=S['F']['load'](str(q/'arms'/((arm if arm!='early'else 'joint')+'.py')))
    if arm=='early':early(pair)
    tests=[('binder','material','glass','glass','plastic'),
           ('tablet','capacity','At least 1 GB','1000 MB','100 MB'),
           ('sampler','depth','at least 10 m','12 meters','8 meters'),
           ('box','volume','at most 1 liter','900 ml','1200 ml'),
           ('recorder','capacity','at most 32 GB','32 GB usable','48 GB'),
           ('coil','length','under 10 cm','9 cm','10 cm'),
           ('winder','width','at least 20 cm','200 mm','100 mm')]
    adverse[arm]={f'{spec[0]}/{omit}/{valid}':play(pair,spec,omit,valid,0,18)
                    for spec,omit,valid in itertools.product(tests,(0,1),(0,1))}
    print('adverse',arm,sum(x['correct']for x in adverse[arm].values()),
          [k for k,v in adverse[arm].items()if not v['correct']and adverse['base110'][k]['correct']])
(out/'entry-Codex.json').write_text(json.dumps(dict(programs={a:meta[a]for a in rows if a!='early'}|dict(wide=meta['wide']),stats=stats,cases=cases,rows=rows,adverse=adverse,tests=tests),sort_keys=True,separators=(',',':'))+'\n')
