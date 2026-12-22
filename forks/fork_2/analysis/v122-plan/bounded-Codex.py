"""Exclude unknown quantity direction and require the current product attribute map before using the veto."""
from pathlib import Path
import runpy,sys,json,ast
K=Path(__file__).resolve().parent
T=runpy.run_path(str(K/'trials-Codex.py'))
def factor(b):
    begin=b.index('    def stated_wanted(self,item):')
    end=b.index('    def open_ranked(',begin)
    a=b[begin:end]
    p=a.splitlines()
    assert len(p)==4
    old='\n'.join([p[1],'        stated=wanted',p[2]])
    new='        stated,wanted=self.stated_wanted(item,True)'
    method='\n'.join([p[0].replace('item)','item,both=False)'),old,'        return(stated,wanted)if both else wanted'])+'\n'
    assert b.count(old)==b.count(a)==1
    s=b.replace(old,new).replace(a,method)
    back=s.replace(method,a).replace(new,old)
    assert back==b and ast.dump(ast.parse(b))==ast.dump(ast.parse(back))
    old="self.is_refuse(self.role(END),self.brief.get(NO_ARGS)or{})"
    new="self.default_end()"
    key="    def is_refuse("
    method="    def default_end(self):return "+old+"\n"
    assert s.count(old)==4 and new not in s and s.count(key)==1
    v=s.replace(old,new).replace(key,method+key)
    assert v.replace(method,'').replace(new,old)==s
    return v
def bounded(s):
    v=T['guard'](s)
    v=v.replace("and list(self.roles.values()).count(name)==1:\n            for i,off", """and list(self.roles.values()).count(name)==1 and any(args.get(k)=='add'and _b(p,dict)and _movement(p.get('enum'))==['add','remove']for k,p in (self.schemas.get(name,{}).get(PROPS)or{}).items()):
            for i,off""")
    v=v.replace("i not in self.cart_lines and i in self.full and any(m in self.request","(a:=self.observed_attrs.get(i))and a==_g(self.record(i))and any(m.partition(':')[0]in a and m in self.request")
    assert v!=T['guard'](s) and 'a==_g(self.record(i))'in v
    return v
def build(q):
    p=q/'meta.json'
    meta=json.loads(p.read_bytes())
    raw=(q/'arms/base.py').read_bytes()
    assert T['sha'](raw)==T['PIN']
    s=factor(T['share'](raw.decode()))
    for name,v in dict(factor=s,linked=bounded(s),selected=bounded(T['restore'](s))).items():
        data=v.encode()
        compile(data,name,'exec')
        (q/'arms'/(name+'.py')).write_bytes(data)
        meta[name]=dict(bytes=len(data),room=899999-len(data),sha256=T['sha'](data))
        print(name,len(data),flush=True)
    p.write_text(json.dumps(meta,sort_keys=True,indent=1)+'\n')
if __name__=='__main__':build(Path(sys.argv[1]))
