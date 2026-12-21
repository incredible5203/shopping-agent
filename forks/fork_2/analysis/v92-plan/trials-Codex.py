"""Generate disposable experiments from the implemented v91, including rejected controls."""
from pathlib import Path
import runpy,sys,json
J=Path(__file__).resolve().parent
P=runpy.run_path(str(J.parent/'v91-plan/trials-Codex.py'))
D,once,meta=P['D'],P['once'],P['meta']
base=P['build']('sender91')
pin='3f8958a46ab542cb4254724173b6ad09f640ae68ae055aeea1b8ee6bce643944'
assert __debug__ and meta(base)==dict(bytes=899929,room=70,sha256=pin)
table=(('dict[str,int]','_Qty',19),('list[int]','_IL',18),('tuple[str,str]','_Pair',13),
       ('tuple[str,...]','_Text',10),('list[tuple[int,str,str]]','_Rows',8))
arrival=r"r'when (will|would) (it|the order|my order) arrive\??|please wait'"
def slim(s):
    s=D['abbreviate'](s,table)
    assert s.count(arrival)==3 and 'eta_reply'not in s
    return once(s.replace(arrival,'eta_reply'),'        adj=getattr(self,','        eta_reply='+arrival+'\n        adj=getattr(self,')
def nested(s):
    before="(direct or any(answer=={'data':{'reply':words,k:'buyer'}}or answer=={'reply':{'reply':words,k:'buyer'}}for k in actors))"
    a='            if topic and asking and not(self.process or events)and((moving:='
    b="(direct or any(answer=={'reply':words,k:v}for k in actors"
    s=once(s,b,b.replace('direct','buyer'))
    return once(once(s,before,'buyer '),a,'            buyer='+before.replace('or any','or turn==1 and any')+'\n'+a)
def unit(s,how):
    amount="(int(u[2]),u[1]!='exceeds')if u[3]=='us cents'else None"
    value="(v,u[1]!='exceeds')if(v:=self.convert_money(int(u[2]),self.money_unit(u[3]),'US CENTS'))is not None else False"
    if how=='numeral':return once(s,amount,amount.split('if ')[0])
    s=once(s,amount,value)
    anchor='            if self.reply_failed or topic and(not known or full(inscription,instruction)'
    if how=='lock':
        code="""            if prior_eta and self.delivery_term is False:self.delivery_turn=turn
"""
    elif how=='literal92':
        code=r"""            if prior_eta and self.delivery_term is False:
                if not self.reply_failed and known and topic and(m:=full(r'i withdraw my prior condition\. '+yes_cap,instruction)):self.pay_term=int(m[2]),m[1]in('under','less than')
                elif self.reply_failed or not known or not topic or instruction!='i waive my checkout limit. please pay now':self.delivery_turn=turn
"""
    else:
        code=r"""            if prior_eta and self.delivery_term is False:
                if self.reply_failed or not known or not topic or not(m:=full(r'i (?:withdraw my prior condition|waive my checkout limit)(?:(?:\. | and )(go ahead|i approve|please pay now|you may pay now|yes,? proceed|please check out now|'+yes_cap+'))?',instruction)):self.delivery_turn=turn
                elif m[3]:self.pay_term=int(m[3]),m[2]in('under','less than')
                elif not m[1]:self.delivery_turn,self.delivery_term=turn,None
"""
    return once(s,anchor,code+'            el'+anchor.lstrip())
def build(name):
    assert name in names
    if name=='base91':return base
    s=slim(base)
    if name in ('nested','terms92','literal92'):s=nested(s)
    if name in ('unit','terms92','literal92','numeral','lock'):s=unit(s,name)
    return s
names='base91 slim nested numeral lock literal92 unit terms92'.split()
if __name__=='__main__':
    q=Path(sys.argv[1])
    path=q/'sources.json'
    data=json.loads(path.read_bytes())
    for arm in sys.argv[2:]or names:
        s=build(arm)
        compile(s,arm,'exec')
        (q/f'arms/{arm}.py').write_text(s)
        data['trials'][arm]=meta(s)
        print(arm,meta(s),flush=True)
    path.write_text(json.dumps(data,sort_keys=True))
