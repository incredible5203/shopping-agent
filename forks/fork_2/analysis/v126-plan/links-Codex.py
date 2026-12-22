"""Make every field use and every compiled scope match accessible without unpacking graph internals."""
import json,lzma
def tables(g,root):
    get=root['line']
    old=json.loads(lzma.decompress((root['A']/'v125-build/graph-Codex.json.xz').read_bytes()))
    new=g['graph']
    assert old['source']==root['pin']and new['source']==root['chosen']
    assert old['mro']==new['mro']and set(new['fields'])==set(old['fields'])==set(g['fields'])
    records=[get('field','use','frozen_function','frozen_sites','trial_function','trial_sites','trial_path_from_entry')]
    def sites(rows):
        out={}
        for f,l,c,mode in rows:out.setdefault((f,mode),[]).append(f'{l}:{c}')
        return out
    for field in sorted(old['fields']):
        a,b=[sites(d['fields'][field])for d in (old,new)]
        for f,mode in sorted(a.keys()|b.keys()):
            p=g['fields'][field]['functions'].get(f,{}).get('entry')
            records.append(get(field,mode,f if(f,mode)in a else'-',','.join(a.get((f,mode),[]))or'-',
                       f if(f,mode)in b else'-',','.join(b.get((f,mode),[]))or'-',' > '.join(p)if p else'-'))
    bindings=[get('old_scope','name','status','old_roles','old_read_write_sites','trial_scopes','trial_roles','trial_read_write_sites')]
    def uses(v):return ','.join(f'{l}:{c}:{op}'for l,c,op in v)
    visited=set()
    for x,body in g['origin'].items():
        assert old['code'][x]['names'].keys()==body.keys()
        for name,(status,roles,targets,other)in body.items():
            uses_after=[]
            for target in targets:
                visited.add((target,name))
                uses_after.append(uses(new['code'][target]['names'][name]))
            bindings.append(get(x,name,status,','.join(roles),uses(old['code'][x]['names'][name]),'|'.join(targets),
                '|'.join(','.join(y)for y in other),'|'.join(uses_after)))
    for x,name in g['added']:
        assert (x,name)not in visited
        visited.add((x,name))
        bindings.append(get('-',name,'added','-','-',x,'class'if x.startswith('Runtime@')else ','.join(k for k in ('locals','captured','outer')if name in new['code'][x][k])or'global',uses(new['code'][x]['names'][name])))
    assert len(visited)==sum(len(c['names'])for c in new['code'].values())==20184
    assert len(bindings)==20144+1+len(g['added'])
    for filename,lines in [('dependencies-Codex.tsv',records),('bindings-Codex.tsv.xz',bindings)]:
        data=('\n'.join(lines)+'\n').encode()
        root['install'](filename,lzma.compress(data,preset=3)if filename.endswith('.xz')else data)
    return dict(field_paths=len(records)-1,previous_bindings=20144,trial_bindings=len(visited),added=g['added'])
