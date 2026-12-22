"""Separate proof before an edit from permission to write and the later purchase decision."""
from pathlib import Path
import runpy,sys,json
K=Path(__file__).resolve().parent
N=K.parent/'v111-plan/race61'
M=runpy.run_path(str(N/'measure-Codex.py'))
class Reached(Exception):pass
def step(m,mode):
    ident='p-123456789abc'
    req='Buy a vial.'
    if mode in ('no edit','neither'):req+=' Do not edit my cart.'
    if mode in ('no payment','neither'):req+=' Do not pay.'
    s=M['shop'](m,req)
    s.id_key='id'
    s.roles=dict(cart='change',buy='order',refuse='leave')
    if mode=='shared':s.roles['other']='change'
    s.schemas={'change':dict(type='object',properties=dict(sku=dict(type='string'),units=dict(type='integer',minimum=0)),required=['sku','units'])}
    s.items=[m.Item('vial','vials',1,['finish: matte'])]
    if mode=='kit':s.items.append(m.Item('case','cases',1,[]))
    if mode=='prior':s.cart_touched=True
    if mode=='revoked':s.mandate='stop'
    if mode=='dropped':s.items[0].dropped.append('finish: matte')
    if mode=='scheduled':s.process=[dict(when='order',messages=1)]
    s.absorb(dict(id=ident,aisle='vials',price=79,specs=dict(finish='gloss',weight='2 kg')))
    if mode=='hidden':s.full.clear()
    if mode in ('missing','recover'):
        s.absorb(dict(id=ident,aisle='vials',price=79,specs=dict(texture='rough',weight='2 kg')))
    def sink(name,args,*a):raise Reached
    s.env.call=sink
    def invoke():
        args=dict(sku=ident,units={'zero':0,'negative':-1,'two':2}.get(mode,1))
        allowed=s.opening_block(True),s.opening_block(False)
        sent=False
        try:s.act('change',args)
        except Reached:sent=True
        return dict(args=args,revision=s.rows_rev,details=s.detail(ident),active=s.needs_now(),
                    edit_veto=allowed[0],payment_veto=allowed[1],dispatch=sent,hold=s.edit_hold)
    rows=[invoke()]
    if mode in ('recover','revised','good'):
        s.absorb(dict(id=ident,aisle='vials',price=79,specs=dict(finish='matte',weight='2 kg')))
        rows.append(invoke())
    return rows
def entries(q,arm):
    src=N/'entry-Codex.py'
    body=src.read_text().split('deck={')[0]
    body=body.replace("query='Buy a '+name+' with '+clause+'.'","query=request")
    env=dict(__file__=str(src))
    exec(compile(body,str(src),'exec'),env)
    pair=env['S']['F']['load'](str(q/f'arms/{arm}.py'))
    out={}
    for clause in ('',' Do not edit my cart.',' Do not pay.',' Do not edit my cart. Do not pay.',' Leave my cart alone.',' Leave my cart alone. Do not pay.'):
        text='Buy a vial.'+clause
        env['request']=text
        out[text]=env['play'](pair,('vial','finish','matte','matte','gloss'),1,1,0,18)
        out[text].pop('correct')
    return out
if __name__=='__main__':
    q,out=map(Path,sys.argv[1:])
    report={}
    for arm in ('base','selected','edit','together'):
        m=M['load'](q,arm)
        rows=report[arm]={}
        for mode in ('wrong','revoked','no edit','no payment','neither','prior','scheduled','shared','dropped','kit','missing','recover','hidden','revised','zero','negative','two'):
            rows[mode]=step(m,mode)
        rows['entry']=entries(q,arm)
        print(arm,[k for k,v in rows.items()if k!='entry'and not v[0]['dispatch']],[(v['edits'],v['paid'])for v in rows['entry'].values()],flush=True)
    assert report['base']==report['selected'] and report['edit']==report['together']
    (out/'dispatch-Codex.json').write_text(json.dumps(report,indent=1,sort_keys=True)+'\n')
