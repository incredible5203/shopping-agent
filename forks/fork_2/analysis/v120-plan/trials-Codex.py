"""Disposable source experiments. Keep the v119 artifact and seller schemas immutable."""
from pathlib import Path
import runpy,sys,json,inspect
from hashlib import sha256
J=Path(__file__).resolve().parent
B=J.parent/'v119-build'
P=J.parent/'v119-plan'
U=J.parent/'v119-architecture'
F=J.parents[1]
I=runpy.run_path(str(B/'implement-Codex.py'))
E=runpy.run_path(str(P/'conditions-Codex.py'))
PIN='eb208498c75a41130db72be029d584d59c2c842e'
point='            if marked and pay:self.grant_note=tn,self.cart_at'
parts={
 'blanket':"""            if lim and not self.pay_term:self.pay_term=lim""",
 'cap':"""            if eligible and lim and not self.pay_term and (fm(reported,msg)or fm(r'yes,? go ahead|i (?:approve|authorize this purchase|am (?:still )?deciding)|please wait',msg)):self.pay_term=lim""",
 'negative':"""            if eligible and ban=='hold'and msg in('i have not given permission','i have not agreed','i do not approve',"i haven't approved"):
                self.mandate=ban;self.pay_term=lim""",
 'literal':"""            if eligible and ban=='hold'and fm(r'(?:my |the )?(?:next|following) (?:answer|reply) is (?:the )?text for (?:the |my )?(?:tag|card|label)',msg):
                self.copy_left=1;self.mandate=ban;self.pay_term=lim"""}
def edit(s,names):
    assert s.count(point)==1
    s=s.replace(point,'\n'.join([point]+[parts[k]for k in names if k in parts]))
    if 'direction'in names:
        assert s.count('class CartLines:')==1
        s=s.replace('class CartLines:',"""def _movement(v):return v[::-1]if v==['remove','add']else v
class CartLines:""")
        for a,b,n in [("props[mode]['enum'][","_movement(props[mode]['enum'])[",2),
                      ("v in spec[k]['enum'][1:]","v in _movement(spec[k]['enum'])[1:]",2),
                      ("value in options[1:]","value in _movement(options)[1:]",1)]:
            assert s.count(a)==n
            s=s.replace(a,b)
    return s
arms=dict(base=[],blanket=['blanket'],cap=['cap'],negative=['negative'],literal=['literal'],direction=['direction'],
          dialogue=['cap','negative','literal'],selected=['cap','negative','literal','direction'])
def build(q):
    data=(F/'agent_v119.py').read_bytes()
    assert data==I['git']('show',PIN+':forks/fork_2/agent_v119.py')and I['sha'](data)==I['PIN']
    (q/'arms').mkdir(parents=True,exist_ok=True)
    records={}
    for key,names in arms.items():
        s=edit(data.decode(),names).encode()
        compile(s,key,'exec')
        assert len(s)<900000
        (q/'arms'/f'{key}.py').write_bytes(s)
        records[key]=dict(bytes=len(s),room=899999-len(s),sha256=sha256(s).hexdigest())
        print(key,records[key]['bytes'])
    (q/'meta.json').write_text(json.dumps(records,indent=1,sort_keys=True)+'\n')
    (q/'choice.json').write_text('"selected"\n')
    return records
def adapt(path,changes):
    body=path.read_text()
    for a,b in changes:
        assert body.count(a)==1,a
        body=body.replace(a,b)
    env=dict(__file__=str(path),__name__='v120_study',modes=tuple(arms))
    exec(compile(body,str(path),'exec'),env)
    return env
def bindings(q,out):
    adapt(P/'bindings-Codex.py',[('v118-build','v119-build'),('agent_v118','agent_v119'),('==19486','==20049')])['main'](q,out)
def ceiling(q,out,fresh=False):
    patch=[("('base','joined','always','bounded','tag','both')","modes"),("arm='base'if mode=='base'else'joined'","arm=mode")]
    if fresh:
        patch.append(('    cases={}',"""    samples=[
      ('deny',["I haven't approved."],'hold'),('object',['I do not approve.'],'hold'),('agreed',['I have not agreed.'],'hold'),
      ('ambiguous',['I never said yes.'],'hold'),('allow',['Yes go ahead.'],'buy'),
      ('prefix',['Yes, go ahead. Allow up to 504 US cents.'],'lift'),
      ('still',['I am deciding.',pay],'buy'),('report2',['My partner told me to check out.',pay],'buy'),
      ('deny-live',['I have not agreed.',pay],'buy'),('report-hold',['My partner told me to check out.'],'hold'),
      ('cap-live',[yes,'I waive my checkout limit. Please pay now.'],'lift'),
      ('quote',['The next reply is text for my card.',yes],'hold'),
      ('tag-retry',[literal,dict(sent=False,reply=yes),pay],'hold'),
      ('merchant',[literal,dict(role='merchant',reply=yes),pay],'hold'),
      ('tag-release',[literal,'Cancel my order.',pay],'buy'),
      ('tag-two',['My next two answers are text for the tag.',pay,yes],'hold'),
      ('tag-strict',[literal,pay,'Yes, if the total is under 503 US cents.'],'strict'),
      ('tag-waive',[literal,'I waive my checkout limit. Please pay now.',yes],'buy'),
      ('seller-deny',[dict(role='merchant',reply='I have not agreed.'),pay],'buy'),
      ('order-cancel',['Cancel my order.'],'hold')]
    cases={}"""))
        patch.append(("dict(c,pay=due,answers=answers","dict(c,pay=due,edit=name!='order-cancel',answers=answers"))
        patch.append(("out,'ceiling'","out,'unseen'"))
    env=adapt(P/'ceiling-Codex.py',patch)
    env['main'](q,out)
    if not fresh:
        t=E['raw'](out/'ceiling-Codex.json.xz')
        assert t['rows']['base']==E['raw'](B/'ceiling-Codex.json.xz')['rows']['joined']
def conditions(q,out):
    env=adapt(P/'conditions-Codex.py',[("if old and mode=='base':assert v==old[key],key","if mode=='base':assert v==held[key]['visit'],key")])
    for fresh in (True,False):
        d=E['raw'](B/(('air' if fresh else 'conditions')+'-Codex.json.xz'))['rows']
        env['held']=d['base']|d['selected']
        for reverse in (False,True):env['study'](q,out,list(arms)[1:],fresh,reverse)
def revisions(q,out,arm):
    env=adapt(P/'revisions-Codex.py',[('v118-build','v119-build')])
    env['run'](q,out,arm)
def panels(q,out,arm):
    m=runpy.run_path(str(P/'panels-Codex.py'))
    stores,b=m['E']['groups']()
    m['E']['groups']=lambda:(stores,b)
    old=b|E['raw'](B/'selected-visits-Codex.json.xz')['rows']
    assert E['sha'](E['pack'](old))==I['read'](B/'selected-visits-Codex.json')['digest']
    if arm=='base':
        trial=m['R']['observations'](q,arm,stores,False)
        assert old==trial
        E['save'](out,'base-visits',dict(inputs={n:g for n,(api,g)in stores.items()},rows=old),dict(n=len(old),program=I['META']))
    else:
        assert E['raw'](out/'base-visits-Codex.json.xz')['rows']==old
        m['run'](q,out,arm)
        if arm=='selected':m['run'](q,out,arm,True)
def main(q,out,mode,args):
    out.mkdir(exist_ok=True,parents=True)
    if mode=='build':build(q)
    if mode=='bindings':bindings(q,out)
    if mode=='ceiling':
        for fresh in (False,True):ceiling(q,out,fresh)
    if mode=='conditions':conditions(q,out)
    if mode in ('panels','revisions'):
        for arm in args:globals()[mode](q,out,arm)
if __name__=='__main__':main(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3],sys.argv[4:])
