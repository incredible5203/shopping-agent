"""Readable forward and reverse indexes. All source lines refer to the unmodified v93 file."""
from pathlib import Path
from collections import Counter,defaultdict
import runpy,lzma,sys,json
J=Path(__file__).resolve().parent
G=runpy.run_path(str(J/'graph-Codex.py'))
def build():
    index=G['read']()
    fields=G['classify'](index)
    trace=json.loads(lzma.decompress((J/'trace-Codex.json.xz').read_bytes()))['runs']['base93']
    counts=Counter()
    for k,op,fn,line,n in trace['sites']:counts['Loom.'+k,op]+=n
    observed=defaultdict(set)
    receivers=defaultdict(set)
    for k,op,fn,line,n in json.loads((J/'components-Codex.json').read_bytes())['base93']['rows']:
        counts[k,op]+=n
        observed[k].add(fn+'@'+str(line)+'/'+op)
        receivers[fn.split('.<locals>.<genexpr>')[0]].add(k+'/'+op)
    direct=defaultdict(set)
    rev=defaultdict(set)
    uses=defaultdict(set)
    state=defaultdict(set)
    names=defaultdict(set)
    for src,dst,line,col,kind in index['edges']:
        direct[src].add(dst)
        rev[dst].add(src)
    for name,events in index['syntax'].items():
        for fn,l,col,op in events:names[fn,op].add(name)
    for k,row in fields.items():
        for role in ('writers','readers'):
            for fn in row[role]:state[fn,role].add(k)
    for name,events in index['attributes'].items():
        for fn,l,col,root,op in events:
            if root!='self':uses[fn].add(root+'.'+name)
    out={}
    def table(name,head,rows):
        def tsv(row):
            return '\t'.join((', '.join(sorted(x))if isinstance(x,(list,set))else str(x))or '-'for x in row)+'\n'
        out[name]=tsv(head.split())+''.join(tsv(row)for row in rows)
    table('state','key writers readers functions_writing functions_reading features observed_get observed_set source_sites observed_component_access',
        ([k,len(v['writers']),len(v['readers']),v['writers'],v['readers'],v['features'],
          *[counts[k,op]for op in ('get','set')],
          ' '.join(f'{l}:{col}/{op}'for fn,l,col,op in sorted(index['fields'][k],key=lambda t:t[1:3])),observed[k]]for k,v in sorted(fields.items())))
    table('functions','scope lines feature parameters assigned loaded deleted writes reads callers_or_references callees_or_references other_attributes_by_root observed_component_access',
        ([k,str(v['start'])+'-'+str(v['end']),v['feature'],*[names[k,op]for op in ('parameter','Store','Load','Del')],
          state[k,'writers'],state[k,'readers'],rev[k],direct[k],uses[k],receivers[k]]for k,v in sorted(index['functions'].items(),key=lambda x:x[1]['start'])))
    def compiled():
        for code,r in sorted(index['code'].items()):
            for name,sites in sorted(r['names'].items()):
                flags=[t for t in ('locals','captured','outer')if name in r[t]]
                if not flags:flags=['name/global']
                yield [code,name,flags,' '.join(f'{l}:{c}/{op}'for l,c,op in sites)]
    table('variables','compiled_scope name binding accesses',compiled())
    table('conditional','scope name guarded_load_lines assignments',
        ([k,name,' '.join(str(l)for l,c,op in sites if op=='LOAD_FAST_CHECK'),
          ' '.join(str(l)for l,c,op in sites if op.startswith('STORE_'))]
        for k,r in sorted(index['code'].items())for name,sites in sorted(r['names'].items())if any(op=='LOAD_FAST_CHECK'for l,c,op in sites)))
    assert len(out['variables'].splitlines())==1+sum(len(v['names'])for v in index['code'].values())
    for k,s in out.items():
        f=J/(k+'-Codex.tsv')
        b=s.encode()
        if k=='variables':
            f=f.with_suffix('.tsv.xz')
            if len(sys.argv)==1:f.write_bytes(lzma.compress(b,preset=4))
            assert b==lzma.decompress(f.read_bytes())
        else:
            if len(sys.argv)==1:f.write_bytes(b)
            assert b==f.read_bytes()
        print(k,len(s.splitlines())-1)
if __name__=='__main__':build()
