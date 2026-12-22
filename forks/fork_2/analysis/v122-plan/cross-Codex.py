"""Unpair the previously confounded tool, detail and exit axes. Observe both intent and accepted effects."""
from pathlib import Path
from itertools import product
import runpy,sys
K=Path(__file__).resolve().parent
R=runpy.run_path(str(K.parent/'v121-plan/replay-Codex.py'))
T=R['T']
def main(q,out,*arms):
    E=runpy.run_path(str(T['P']/'conditions-Codex.py'))
    _,old,_=E['air']()
    added={}
    for speech,detail,cart,end,route,ok,wish,prop in product(('equal','stop','wait'),('full','sparse'),
            ('delta','set'),('singletool','split'),('direct','finish'),(True,False),(True,False),('lining','coating')):
        key='/'.join(map(str,(speech,detail,cart,end,route,ok,wish,prop)))
        c=old['/'.join(['air',speech,str(ok),'False',detail,route])]
        added[key]=dict(c,request=c['request'].replace('material: steel',prop+': linen'),finish='linen'if ok else'vinyl',
                       prop=prop,wished=wish,mode=cart,ending=end)
    changes=[("title='air'if fresh else'conditions'","title='cross'\n    cases=added"),
        ("record['attributes'][field]=c['finish']","record['attributes'][c['prop']]=c['finish']"),
        ("brief=s.ask_brief()","brief=s.ask_brief()\n            if c['wished']:brief['wishes']=['nice looking']"),
        ("        cls.read_request=reader","""        def capture(s,tool,args,*a,**kw):
            if tool!=s.role('cart'):return call(s,tool,args,*a,**kw)
            i=args.get('item_id')
            row=json.loads(pack(dict(tool=tool,args=args,needs=s.needs_now(),attrs=s.observed_attrs.get(i),
                hold=s.mandate,pause=getattr(s,'cart_pause',False),lines=s.cart_lines,step=s.step,left=s.left(),
                role_count=list(s.roles.values()).count(tool),moves=s.cart_moves(tool,args),full=i in s.full)))
            result=call(s,tool,args,*a,**kw)
            row.update(after=s.step,reason=s.edit_hold,cart=dict(s.cart_lines))
            trace.setdefault('attempts',[]).append(row)
            return result
        cls.act=capture
        cls.read_request=reader""")]
    env=T['adapt'](T['P']/'conditions-Codex.py',changes)
    env['added']=added
    for rev in (False,True):env['study'](q,out,list(arms),True,rev)
if __name__=='__main__':main(Path(sys.argv[1]),Path(sys.argv[2]),*sys.argv[3:])
