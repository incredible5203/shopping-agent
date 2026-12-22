"""Disposable v112 interventions. No install or archive path."""
from pathlib import Path
import ast,sys,hashlib,json,re
K=Path(__file__).resolve().parent
F=K.parents[1]
PIN='b3c0c91711b62d331cc4fcda164b80002a643b60511efcb70a060b647209fac3'
sha=lambda b:hashlib.sha256(b).hexdigest()
labels={'UNSENT':'Not run (no step used): ','DEFER':'Not run yet (no step used). '}
def compact(s):
    base=ast.parse(s)
    for key,text in labels.items():
        assert not re.search(r'\b'+key+r'\b',s)
        pattern=r"""f?(['"]{1,3})"""+re.escape(text)
        s,n=re.subn(pattern,lambda m:'f'+m[1]+'{'+key+'}',s)
        assert n in (25,18),n
        s=s.replace('returnf'+chr(39)+'{'+key,'return f'+chr(39)+'{'+key).replace('returnf'+chr(34)+'{'+key,'return f'+chr(34)+'{'+key)
    pos=s.index('LIGHT=')
    s=s[:pos]+''.join(k+'='+repr(v)+'\n' for k,v in labels.items())+s[pos:]
    class Undo(ast.NodeTransformer):
        def visit_JoinedStr(self,n):
            n=self.generic_visit(n)
            v=n.values[0]
            if isinstance(v,ast.FormattedValue) and getattr(v.value,'id','') in labels:
                assert v.conversion==-1 and v.format_spec is None
                t=labels[v.value.id]
                n.values.pop(0)
                if n.values and isinstance(n.values[0],ast.Constant):t+=n.values.pop(0).value
                n.values.insert(0,ast.Constant(t))
                if len(n.values)==1:return n.values[0]
            return n
    tree=ast.parse(s)
    tree.body=[v for v in tree.body if not (isinstance(v,ast.Assign) and getattr(v.targets[0],'id','') in labels)]
    assert ast.dump(Undo().visit(tree))==ast.dump(base)
    return s
def one(s,a,b):
    assert s.count(a)==1,(a,s.count(a))
    return s.replace(a,b)
units='GB|MB|gb|mb|mm|cm|m|meters?|ml|l|L|liters?'
def change(s,parts):
    if 'parse'in parts:s=one(s,'(?-i:GB|MB|gb|mb)','(?-i:'+units+')')
    if 'scale'in parts:
        s=one(s,'(GB|MB|gb|mb)', '('+units+')')
        s=one(s,"return int(i+f)*10**(12-_n(f)+3*(k[0].lower()=='g'))","""k=k.lower()
                        return (0 if k[-1]=='b'else 1 if k=='ml'or k[0]=='l'else 2),int(i+f)*10**(12-_n(f)+(0 if k in('mb','ml','mm')else 1 if k=='cm'else 3))""")
        s=one(s,'x,y=v(*a.groups()[1:]),v(*b.groups())','(p,x),(q,y)=v(*a.groups()[1:]),v(*b.groups())\n                    if p!=q:return False')
    if 'cache'in parts:
        i=s.index('    def record_words(')
        j=s.index('    def unit_up(',i)
        assert s[i:j].count('_n(self.full)')==4
        s=s[:i]+s[i:j].replace('_n(self.full)','self.rows_rev')+s[j:]
    if 'fresh'in parts:
        mark='                    self.rows[ident].update(node)\n'
        s=one(s,mark,mark+"                    if ident in self.full and _facts(self.full[ident])!=_facts(old):self.word_cache=self.unit_cache=-1,None\n")
    if 'block'in parts:
        mark="                if a and _f(u+'/s',z):return False"
        s=one(s,mark,"                if a and (_f(u+'/s',z)or _f(r'\\d+(?:\\.\\d+)?',z)or _n(_y(z))>1):return False")
    if 'edit'in parts:
        marker='        decision=self.ending_action(name,args)\n        if decision in('
        s=one(s,marker,"""        if name==self.role('cart')and _n(self.items)==1 and not(self.cart_touched or self.process or self.msg_used)and list(self.roles.values()).count(name)==1:
            count,mode,key=self.count_keys(self.tool_fields(name),name,self.schemas.get(name,{}))
            if not mode and {count,key}==args.keys()and type(args[count])is int and args[count]==1 and _b(i:=args[key],str)and i in self.full and not self.states_needs(i,1):
                self.edit_hold='Listing needs review'
                return
"""+marker)
    return s
variants=dict(fresh=('fresh',),selected=('parse','scale','fresh'),block=('parse','scale','fresh','block'),compact=(),parse=('parse',),scale=('scale',),metric=('parse','scale'),cache=('cache',),
              edit=('edit',),paired=('parse','scale','cache'),together=('parse','scale','cache','edit'))
def build():
    raw=(F/'agent_v111.py').read_bytes()
    assert sha(raw)==PIN
    base=raw.decode()
    c=compact(base)
    return {'base':base,**{name:change(c,parts)for name,parts in variants.items()}}
if __name__=='__main__':
    q=Path(sys.argv[1])
    (q/'arms').mkdir(parents=True,exist_ok=True)
    stats={}
    for k,s in (build()|{'base110':(F/'agent_v110.py').read_text()}).items():
        compile(s,'scratch','exec')
        b=s.encode()
        (q/'arms'/(k+'.py')).write_bytes(b)
        stats[k]=dict(bytes=len(b),room=899999-len(b),sha256=sha(b))
        print(k,stats[k])
    (q/'meta.json').write_text(json.dumps(stats,sort_keys=True,indent=1)+'\n')
