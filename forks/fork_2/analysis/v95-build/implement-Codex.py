"""Independent construction from the v94 commit. Verify token bindings, source recovery and exact identity."""
from pathlib import Path
from hashlib import sha256
from subprocess import check_output
import sys,ast,io,json,re,runpy,tokenize
J=Path(__file__).resolve().relative_to(Path.cwd()).parent
P=J.parent/'v95-plan'
F=P.parent.parent
PLAN='1b5731f64f48a87a27492ee21350225bc1e9f7f3'
BASE='a4d6f9f76ed1ce111e801fd548cf30d5f03f83bec8e4e0fbf44269afbd4e57cc'
PLANNED='1a24688ee3a58d6948aff71d5fca5df06d4cbc2992e277895f7a0299d48b1dc1'
read=lambda f:json.loads(f.read_bytes())
git=lambda *args:check_output(['git',*map(str,args)])
sha=lambda raw:sha256(raw).hexdigest()
def assemble():
    assert __debug__ and sys.flags.isolated and sys.version_info[:2]==(3,12)
    manifest=git('ls-tree','-r',PLAN,'--',P,F/'update-plan-agent-v95-Codex-2026-12-21.md').decode().splitlines()
    assert len(manifest)==42
    assert git('hash-object','--',*[r.split('\t')[1]for r in manifest]).decode().splitlines()==[r.split()[2]for r in manifest]
    raw=(F/'agent_v94.py').read_bytes()
    assert all(git('show',PLAN+':'+str(F/k))==raw for k in ('agent_v94.py','agent.py','dist/agent.py'))
    assert sha(raw)==BASE and read(F/'agent_v94.json')['artifact']==dict(sha256=BASE,bytes=899872)
    s=raw.decode()
    tokens=list(tokenize.generate_tokens(io.StringIO(s).readline))
    assert not {'_i','_rspl','cap_stop'}&{t.string for t in tokens}
    table={'I':'_i','split':'_rspl'}
    replacements=[]
    for i,t in enumerate(tokens):
        if t.string=='re'and tokens[i+1].string=='.'and tokens[i+2].string in table:
            end=tokens[i+2]
            replacements.append((*t.start,end.end[1],table[end.string]))
    assert [sum(t[-1]==a for t in replacements)for a in table.values()]==[271,47]
    lines=s.splitlines(True)
    for n,start,end,val in reversed(replacements):
        line=lines[n-1]
        lines[n-1]=line[:start]+val+line[end:]
    imports='from re import split as _rspl\nfrom re import I as _i\n'
    def add_imports(lines):return ''.join(lines[:7])+imports+''.join(lines[7:])
    def expand(v):return re.sub(r'\b_i\b','re.I',v.replace(imports,'').replace('_rspl(','re.split('))
    compact=add_imports(lines)
    assert expand(compact)==s and len(compact.encode())==899242
    assert 'bare.split(between)'in compact and 'before.split()'in compact
    a=ast.parse(compact)
    class Undo(ast.NodeTransformer):
        def visit_Name(self,n):
            return ast.parse({'_i':'re.I','_rspl':'re.split'}[n.id],mode='eval').body if n.id in table.values()else n
    del a.body[7:9]
    assert ast.dump(Undo().visit(a))==ast.dump(ast.parse(s))
    def fix(n,old,new):
        assert lines[n-1].count(old)==1
        lines[n-1]=lines[n-1].replace(old,new)
    for n in (2291,2297):fix(n,'self.request_scope()','self.request_scope(opening=single)')
    fix(2298,')for p in entries',")or single and banned and _full(r'do not (?:check out|pay) if the (?:total|cost) is at least ([0-9]{1,9}) (us )cents',p)for p in entries")
    fix(2300,'min(int(t[1])for t in terms),False',"min(((int(t[1]),' is at least 'in t[0])for t in terms),key=lambda x:(x[0],not x[1]))")
    fix(2952,'priced=False','priced=False,opening=False')
    fix(2957,"priced and getattr(self,'price_hold',0)","(opening or priced and getattr(self,'price_hold',0))")
    lines[2956]+="            if opening and _full(r'do not check out if the (cost|total) is at least [0-9]{1,9} us cents',s):continue\n"
    fix(8206,'if fixed or edit or',"pause=full(r'please wait(?: for my (?:approval|permission|consent))?|please tell me the total first',instruction)\n                if fixed or edit or pause or")
    fix(8206,'please wait|','')
    fix(8209,"instruction=='please wait'",'pause ')
    helper=["    def cap_stop(self,why):\n","        return(why=='Conditional payment not verified'and self.msg_used==self.msg_limit==1\n"]+lines[14645:14654]
    helper[8]=helper[8].replace("and total>term[0]+1e-09","and(total>term[0]+1e-09 or term[1]and total>=term[0]-1e-09)")
    helper[-1]=helper[-1].removesuffix(':\n')+'\n'
    lines[13077]=''.join(helper)+lines[13077]
    lines[13079]+="        if self.cap_stop(getattr(self,'checkout_blocked','')):return self.decline_now(refuse)\n"
    lines[14644:14654]=["            if len(calls)==1 and self.cap_stop(self.held_call):\n"]
    new=add_imports(lines)
    assert sha(new.encode())==PLANNED and len(new.encode())==899882
    target=read(P/'decision-Codex.json')['sources']['bound95']
    assert target==dict(bytes=899882,sha256=PLANNED,room=117)
    recovered=expand(new).splitlines(True)
    old=s.splitlines(True)
    recovered[14658:14659]=old[14644:14654]
    del recovered[13093],recovered[13079:13090]
    for first,last,count in [(8209,8209,1),(8206,8206,2),(2957,2957,2),(2952,2952,1),(2300,2300,1),(2298,2298,1),(2297,2297,1),(2291,2291,1)]:
        start=first-1+int(first>2957)+int(first>8206)
        recovered[start:start+count]=old[first-1:last]
    assert ''.join(recovered)==s
    compile(new,'agent.py','exec')
    return new.encode()
PIN='3f5018a22220de1bc99e9d634c0b8095659ba6b6a90798cfd8f26544cff14f82'
SAFE='32ac75cdc36b083e8820d969bd29cac714cbbf023bf018ba97ba7025d2e53f5e'
CLOSE='bdfc2fe76741d8b7846aa8c25200017b1eac597462cc287574c9c2721b38235d'
PHASE='9713f964d3c66dd337623f2c5849df3d35abdf14c2067e325b2c64c180984af0'
def decorators(raw):
    return {(c.name,m.name):[ast.dump(d)for d in m.decorator_list]for c in ast.parse(raw).body if isinstance(c,ast.ClassDef)for m in c.body if isinstance(m,ast.FunctionDef)}
def intermediate():
    trial=assemble()
    mark=b'    @_part\n'
    helper=b'    def cap_stop('
    end=b'    def finish(self,again:'
    assert trial.count(mark+helper)==trial.count(end)==1
    data=trial.replace(mark+helper,helper).replace(end,mark+end)
    assert data.replace(mark+end,end).replace(helper,mark+helper)==trial
    assert sha(data)==PHASE and len(data)==899882
    phase=data
    edits=[(b"if single and(len(entries)<before_filter",b"if single and(self.pay_term[1]or len(entries)<before_filter"),
           (b"and not self.mandate and not getattr(self,'pay_term',None)and self.order_approval_steps():return text",
            b"and(not self.mandate or self.mandate=='hold'and getattr(self,'scheduled_cap',0))and not getattr(self,'pay_term',None)and self.order_approval_steps():return text")]
    for old,new in edits:
        assert data.count(old)==1 and new not in data
        data=data.replace(old,new)
    assert sha(data)==CLOSE and len(data)==899960
    undo=data
    for old,new in reversed(edits):undo=undo.replace(new,old)
    assert undo==phase
    before=decorators((F/'agent_v94.py').read_bytes())
    assert decorators(data)==before|{('Ending','cap_stop'):[]}
    assert before['Ending','finish']==["Name(id='_part', ctx=Load())"]
    compile(data,'agent.py','exec')
    return data
def stable(data,veto=True,print_grant=True):
    assert sha(data)==CLOSE
    raw=data.decode()
    tree=ast.parse(raw)
    sites=[n for n in ast.walk(tree)if isinstance(n,ast.Attribute)and n.attr=='escape'and isinstance(n.value,ast.Name)and n.value.id=='re']
    assert len(sites)==raw.count('re.escape(')==31 and not re.search(r'\b_esc\b',raw)
    imp='from re import escape as _esc\n'
    mini=raw.replace('re.escape(','_esc(').replace('\nimport re\n','\nimport re\n'+imp)
    assert mini.replace(imp,'').replace('_esc(','re.escape(')==raw
    fresh=ast.parse(mini)
    del fresh.body[7]
    class Expand(ast.NodeTransformer):
        def visit_Name(self,n):
            return ast.parse('re.escape',mode='eval').body if n.id=='_esc'else n
    assert ast.dump(Expand().visit(fresh))==ast.dump(tree)
    edits=[]
    if veto:edits.append(("and(not self.mandate or self.mandate=='hold'and getattr(self,'scheduled_cap',0))and not getattr(self,'pay_term',None)and self.order_approval_steps():return text",
        "and(not self.mandate and not getattr(self,'pay_term',None)or self.mandate=='hold'and getattr(self,'scheduled_cap',0))and self.order_approval_steps():return text"))
    if print_grant:edits.append(("if limit=='stop'or preference or yes and",r"if limit=='stop'or preference and not(direct and topic and approval and getattr(self,'scheduled_cap',0)==active and full(imprint+r'\. please pay now',instruction))or yes and"))
    s=mini
    for old,new in edits:
        assert s.count(old)==1 and new not in s
        s=s.replace(old,new)
    check=s
    for old,new in reversed(edits):check=check.replace(new,old)
    assert check==mini and len(s.encode())<900000
    compile(s,'agent.py','exec')
    return s.encode()
def amended(data,quoted=True,reason=True):
    assert sha(data)==SAFE
    s=data.decode()
    tree=ast.parse(s)
    original=s
    table={'sub':'_sub','match':'_mt'}
    for name,new in table.items():
        assert not re.search(r'\b'+new+r'\b',s)
        sites=[n for n in ast.walk(tree)if isinstance(n,ast.Attribute)and n.attr==name and isinstance(n.value,ast.Name)and n.value.id=='re']
        assert len(sites)==s.count('re.'+name+'(')=={'match':28,'sub':69}[name]
        s=s.replace('re.'+name+'(',new+'(').replace('\nimport re\n','\nimport re\nfrom re import '+name+' as '+new+'\n')
    restore=s
    for name,new in table.items():restore=restore.replace('from re import '+name+' as '+new+'\n','').replace(new+'(','re.'+name+'(')
    assert restore==original
    t=ast.parse(s)
    del t.body[7:9]
    class Expand(ast.NodeTransformer):
        def visit_Name(self,n):
            return ast.parse('re.'+dict(_mt='match',_sub='sub')[n.id],mode='eval').body if n.id in table.values()else n
    assert ast.dump(Expand().visit(t))==ast.dump(tree)
    edits=[]
    if quoted:
        edits.append((r"if limit=='stop'or preference and not(direct and topic and approval and getattr(self,'scheduled_cap',0)==active and full(imprint+r'\. please pay now',instruction))or yes and",r"""if preference and direct and topic and approval and getattr(self,'scheduled_cap',0)==active and full(imprint+r'\. please pay now',instruction):self.card_ok,preference=approval,False
                    if limit=='stop'or preference or yes and"""))
        edits.append(("and not self.mandate and(grant[1]or _full(","and not self.mandate and(grant[1]or grant[0]==getattr(self,'card_ok',0)or _full("))
    if reason:
        edits.append(("and(self.held_call=='Payment refused'or(getattr(self,'checkout_blocked'", "and(self.held_call=='Payment refused'or self.held_call=='Conditional payment not verified'and getattr(self,'scheduled_cap',0)or(getattr(self,'checkout_blocked'"))
    changed=s
    for old,new in edits:
        assert changed.count(old)==1 and new not in changed
        changed=changed.replace(old,new)
    check=changed
    for old,new in reversed(edits):check=check.replace(new,old)
    assert check==s and len(changed.encode())<900000
    compile(changed,'agent.py','exec')
    return changed.encode()
def build():
    data=amended(stable(intermediate()))
    assert sha(data)==PIN and len(data)==899940
    return data
if __name__=='__main__':
    data=build()
    if sys.argv[1:]==['--install']:
        assert not any((F/p).exists()for p in ('agent_v95.py','agent_v95.json','dist/gate-v95.json'))
        assert (F/'agent.py').read_bytes()==(F/'dist/agent.py').read_bytes()==(F/'agent_v94.py').read_bytes()
        (F/'agent.py').write_bytes(data)
    elif len(sys.argv)>1:
        assert data==(Path(sys.argv[1])/'arms/proof95.py').read_bytes()
        data=assemble()
        assert data==(Path(sys.argv[1])/'arms/bound95.py').read_bytes()
        assert data.decode()==runpy.run_path(str(P/'decision-Codex.py'))['build']('bound95')
    print(len(data),PLANNED,PIN)
