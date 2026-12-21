"""Reconstruct the approved v105 behavior by line against the immutable v104 control."""
from pathlib import Path
import runpy,sys,ast,tokenize,io
J=Path(__file__).resolve().relative_to(Path.cwd()).parent
A=J.parent
F=A.parent
I=runpy.run_path(str(A/'v104-build/implement-Codex.py'))
read,git,sha,replace_names,BASE=[I[n]for n in ('read','git','sha','replace_names','PIN')]
PIN='622ce3f7767ae352fdfeb38d9cc1aab14afb6da4493549fd6aefc706ceb45cb7'
PLAN='d662c863b83de9f3af312b7afbcc8ad028e63962'
META=dict(sha256=PIN,bytes=899790,room=209)
def build():
    assert sys.version_info[:2]==(3,12)and sys.flags.isolated and __debug__
    p=A/'v105-plan'
    for f in (F/'agent_v104.py',F/'agent_v104.json',F/'update-plan-agent-v105-Codex-2026-12-22.md',
              *(p/(name+'-Codex.'+suffix)for name,suffix in [('verified','json'),('contrast','json'),('trials','py'),('full-scoped','json'),('screen-scoped','json')])):
        assert git('show',PLAN+':'+str(f))==f.read_bytes()
    base=(F/'agent_v104.py').read_bytes()
    assert sha(base)==BASE and len(base)==899759
    choice=read(p/'verified-Codex.json')
    assert choice['selected']=='scoped'and choice['program']==read(p/'contrast-Codex.json')['programs']['scoped']==META
    aliases={'_plain_words':'_o','_roots':'_q','_text_words':'_t'}
    back={v:k for k,v in aliases.items()}
    short=replace_names(base,aliases)
    assert len(short)==899263 and sha(short)==read(p/'contrast-Codex.json')['programs']['rename']['sha256']
    assert replace_names(short,back)==base
    rows=short.decode().splitlines(True)
    assert "instruction=='i waive my checkout limit'" in rows[8241]
    question=r'(?:can|could|may|would) you (?:change|edit|update) (?:my|the) (?:cart|basket) without (?:paying|charging me|checking out)\??'
    report=r'(?:the )?(?:shop|store|seller|merchant) (?:said|told me) ["“][^"“”]+["”]'
    judgement=r'(?:that|the) (?:price|total|amount) (?:seems|looks|sounds) (?:fine|good|reasonable|okay|ok)'
    rows.insert(8241, "            if eligible and asking and active and not self.process and _ga(self,'cart_rule',None)==(turn-1,True)and full(r'"+question+"|"+report+"|"+judgement+"',instruction):self.cart_pause=True;self.pay_term=active;self.delivery_turn,self.delivery_term=turn,active\n")
    data=''.join(rows).encode()
    assert len(data)==899790 and sha(data)==PIN
    old,new=[ast.parse(s)for s in (base,replace_names(data,back))]
    for name in ('note_reply',):
        before,after=[next(f for f in ast.walk(tree)if isinstance(f,ast.FunctionDef)and f.name==name)for tree in (old,new)]
        assert ast.dump(before)!=ast.dump(after)
        after.body=before.body
    assert ast.dump(new)==ast.dump(old)
    assert not any(t.type==tokenize.COMMENT for t in tokenize.tokenize(io.BytesIO(data).readline))
    compile(data,'agent.py','exec')
    return data
if __name__=='__main__':
    q=Path(sys.argv[1])
    data=build()
    path=q/'arms/hold105.py'
    path.parent.mkdir(parents=True,exist_ok=True)
    if path.exists():assert path.read_bytes()==data
    else:path.write_bytes(data)
    if '--install'in sys.argv:
        assert not (F/'agent_v105.py').exists()
        current=(F/'agent.py').read_bytes()
        assert sha(current)==BASE and current==(F/'dist/agent.py').read_bytes()
        (F/'agent.py').write_bytes(data)
    print(PIN,len(data))
