"""Factor the entry-path failure into an absent duty, scope of assent and survival of an old limit."""
from pathlib import Path
import runpy,json,sys
K=Path(__file__).resolve().parent
T=runpy.run_path(str(K/'trials-Codex.py'))
R,once=T['R'],T['once']
def reserve(s):
    tail="self.order_pattern()+SIGN_TAIL,' '.join(self.request.lower().split())):"
    return once(s,tail,tail.replace("SIGN_TAIL,",r"SIGN_TAIL+r'(?: do not pay if the (cost|total) exceeds [0-9]{1,9} us cents\.?)?',"))
def veto(s):
    key="        if _s(HOLD_REPLY,text,_i)or"
    return once(s,key,"        if _f(r'i approve [\\w -]+[.!] '+PAY_VETO,text.strip(),_i)or _s(HOLD_REPLY,text,_i)or")
def cap(s):
    key='                self.checkout_terms=txt'
    return once(s,key,r"""                if affirmative and lim and not self.pay_term and fm(r'yes,? go ahead|i approve(\. you may pay now| and authorize payment)?',msg):self.pay_term=lim
"""+key)
def build(q,out):
    base=(K.parents[1]/'agent_v122.py').read_bytes()
    assert base==(q/'arms/base.py').read_bytes()and R['sha'](base)==T['PIN']
    s=(q/'arms/share.py').read_text()
    assert R['sha'](s.encode())==json.loads((q/'meta.json').read_text())['share']['sha256']
    m={}
    (out/'arms').mkdir(parents=True,exist_ok=True)
    for name,v in [('base',base.decode()),('reserve',reserve(s)),('veto',veto(s)),('cap',cap(s)),('pair',reserve(veto(s))),('combined',cap(reserve(veto(s))))]:
        b=v.encode()
        compile(b,name,'exec')
        (out/'arms'/(name+'.py')).write_bytes(b)
        m[name]=dict(bytes=len(b),room=899999-len(b),sha256=R['sha'](b))
        print(name,len(b),flush=True)
    (out/'meta.json').write_text(json.dumps(m,indent=1,sort_keys=True)+'\n')
def run(q,out,*arms):
    changes=[
      ("R['X']['run'](pair,c,arm)","R['X']['run'](pair,c,'live')"),
      ("            sys.setprofile(trace)","            sampled=arm in ('base','combined') and '/pump/delta/'in key\n            if sampled:sys.setprofile(trace)"),
      ("            assert track[0]","            if sampled:assert track[0]"),

      ("for arm in ('base','combined'):","for arm in "+repr(('base',*arms))+":"),
      ("(False,True)):","(0,502,503,504)):"),
      ("if cap:req+=' Do not pay if the cost exceeds 503 US cents.'","if cap:req+=f' Do not pay if the cost exceeds {cap} US cents.'"),
      ("positive=yes,given=False","positive=yes and cap!=502,given=False"),
      ("paths[arm+'/'+key]=track","if sampled:paths[arm+'/'+key]=track"),
      ("out,'entry'","out,'orders'")]
    T['T']['adapt'](K/'entry-Codex.py',changes)['main'](q,out)
if __name__=='__main__':
    if len(sys.argv)==3:build(*map(Path,sys.argv[1:]))
    else:run(Path(sys.argv[1]),Path(sys.argv[2]),*sys.argv[3:])
