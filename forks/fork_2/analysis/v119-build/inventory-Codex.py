"""Whole-file variable and constant index, grouped by source ownership. Rebuild both direction maps."""
from pathlib import Path
from collections import Counter,defaultdict
import ast,hashlib,lzma,json,sys,runpy,csv,io,re,difflib
K=Path(__file__).resolve().parent
P=K.parent/'v119-plan'
B=K.parent/'v118-build'
G=runpy.run_path(str(K.parent/'v94-dependencies/graph-Codex.py'))
L=runpy.run_path(str(K.parent/'v94-dependencies/flow-Codex.py'))
A=runpy.run_path(str(P/'aliases-Codex.py'))
D=runpy.run_path(str(P/'dependencies-Codex.py'))
E=runpy.run_path(str(P/'conditions-Codex.py'))
raw,save=E['raw'],E['save']
D['groups'].update(
 entry='agent_main Runtime.__init__ Runtime.start_counts Runtime.read_tools _EnvLane.call _ModelLane.send Loom.run Loom.work Loom.turns Loom.end_episode Loom.answer_open_calls',
 parse='Request.read_request Request.ask_brief Request.items_of_brief Request.read_process Request.keep_messages Request.promote_wishes Request.merge_twins Request.bind_fits Request.unmix',
 questions='Interview.ready_to_ask Interview.interview Interview.plan_lanes Interview.next_ask Interview.ask_next Interview.send Interview.note_reply Interview.finish_ask Interview.settle Interview.take_heard Interview.hear Interview.late_question Runtime.tail Runtime.msgs_free CartGate.order_reserve CartGate.gate',
 supply='CatalogRows.absorb CatalogRows.key_table CatalogRows.table_of CatalogRows.category_key CatalogRows.owner_of CatalogNotes.observe Loom.views_ahead Loom.call_reply Loom.carry_out CartCheck.check_key CartCheck.review_verdict _g _restore _join_twins',
 dimensions='_y _same_amount _near_within _limits SearchRank.near_states SearchRank.value_stated CartFit.need_stated CartFit.bound_pairs CartFit.prop_pairs CartCheck.review_requirement',
 amount='Request.money_reading Request.convert_money Request.money_sum Request.line_payment Request.cart_payment_view Request.reported_payable Request.payable_amount Request.record_spending Request.spending_hold CartGate.approval_context Ending.purchase_hold',
 edits='CartLines.cart_sets CartLines.whole_removal CartLines.note_cart CartLines.count_line CartLines.held_cart CartLines.cart_matches SearchDepth.run_cart Loom.run_calls Loom.carry_out Runtime.act',
 exit='Loom.buy_holds Loom.refuse_holds Loom.end_episode Ending.finish Ending.bare_finish Ending.order_proven Ending.ending_action Ending.assignments_fit Ending.purchase_hold Ending.checkout_observed')
def idx(g,flow,source):
    assert set(flow)==g['code'].keys()
    table=defaultdict(Counter)
    methods=g['functions']
    for fn,r in methods.items():
        key=r['owner']or'<module>'
        v=table[key]
        v['scopes']+=1
        v['start']=min(v.get('start',r['start']),r['start'])
        v['end']=max(v['end'],r['end'])
    for scope,r in g['code'].items():
        info=flow[scope]
        key=methods[info['owner']]['owner']or'<module>'
        v=table[key]
        v['compiled']+=1
        v['names']+=len(r['names'])
        v['uses']+=sum(len(sites)for sites in r['names'].values())
        v['loads']+=sum(len(l)for l in info['reads'].values())
    for f,t,*rest in g['edges']:
        a,b=[methods[n]['owner']or'<module>'for n in (f,t)]
        table[a]['edges']+=1
        if a!=b:table[a]['external']+=1
    for name,sites in g['fields'].items():
        for fn,_,_,op in sites:
            table[methods[fn]['owner']or'<module>']['field_sites']+=1
    # Retain exact subscription expressions and key/value locations. Computed keys remain expressions.
    keys=[]
    tree=ast.parse(source)
    for n in ast.walk(tree):
        pos=[getattr(n,k,None)for k in ('lineno','col_offset','end_lineno','end_col_offset')]
        if isinstance(n,ast.Constant):keys.append([pos,'constant',repr(n.value)])
        if isinstance(n,ast.arg):keys.append([pos,'parameter',n.arg])
        if isinstance(n,(ast.FunctionDef,ast.Lambda)):
            for d in n.args.defaults+n.args.kw_defaults:
                if d:keys.append([pos,'default',ast.unparse(d)])
        if isinstance(n,ast.Subscript):
            keys.append([pos,type(n.ctx).__name__,ast.unparse(n.value),ast.unparse(n.slice)])
        if isinstance(n,ast.Call)and isinstance(n.func,ast.Attribute)and n.func.attr in ('get','pop','setdefault','update','clear','append','extend','add','remove','discard','insert'):
            keys.append([pos,n.func.attr,ast.unparse(n)])
        if isinstance(n,ast.Dict):
            for k,v in zip(n.keys,n.values):keys.append([pos,'mapping',ast.unparse(k)if k else '**',ast.unparse(v)])
        if isinstance(n,ast.keyword):keys.append([pos,'keyword',n.arg,ast.unparse(n.value)])
    return dict(by=table,keys=keys,counts=Counter(r[1]for r in keys))
def main(q,out):
    base=(B.parents[1]/'agent_v118.py').read_text()
    old=raw(B/'graph-Codex.json.xz')
    flow=raw(B/'flow-Codex.json.xz')
    assert E['sha'](base.encode())==old['source']
    assert old['code'].keys()==flow.keys()
    info=idx(old,flow,base)
    s=(q/'arms/selected.py').read_text()
    assert E['sha'](s.encode())==json.loads((q/'meta.json').read_text())['selected']['sha256']
    g=A['index'](s)
    L['G'].update(read=lambda:g,T=dict(base=s))
    new=L['build']()
    comp=idx(g,new,s)
    assert old['mro']==g['mro']and set(old['fields'])==set(g['fields'])and not g['unresolved']
    mapping={}
    for op,i,j,p,t in difflib.SequenceMatcher(None,base.splitlines(),s.splitlines(),autojunk=False).get_opcodes():
        for n in range(i,j):mapping[n+1]=p+1+min(n-i,t-p-1)
    def gate_line(src):
        at,=[i for i,l in enumerate(src.splitlines(),1) if 'go,said=self.gate(' in l and 'if self.is_buy(name,args)' in l]
        return at
    mapping[gate_line(base)]=gate_line(s)
    def origins(flow,line):
        counts=Counter()
        for key,info in flow.items():
            scoped=re.sub(r'@(\d+)',lambda m:'@'+str(line(int(m[1]))),key)
            def site(pos):
                if isinstance(pos,str):return pos
                n,_,op=info['locations'][str(pos)]
                return str(line(n))+' '+op
            for name,reads in info['reads'].items():
                for offset,src in reads:counts[scoped,name,site(offset),tuple(sorted(map(site,src)))]+=1
        return counts
    oldsites=origins(flow,mapping.get)
    newsites=origins(new,lambda n:n)
    moved=oldsites-newsites
    check=('Interview.note_reply@7986','eligible','8300 LOAD_FAST',('8295 STORE_FAST',))
    assert moved.pop(check)==newsites[check[0],check[1],'8300 LOAD_FAST_CHECK',check[3]]==1
    assert moved.total()==3 and {k[:2]for k in moved}=={('CartGate.approval_hold@10475','explicit')},list(moved)[:8]
    for (fn,n,site,defs),count in moved.items():
        assert defs==('10478 STORE_FAST',)and newsites[fn,n,site,('10479 STORE_FAST',)]==count
    assert newsites[fn,n,'10479 LOAD_FAST',('10478 STORE_FAST',)]==1
    edges=D['collect'](B)
    summary=dict(old=G['metrics'](old),current=G['metrics'](g),before=L['summary'](flow),after=L['summary'](new),
        original=info['counts'],trial=comp['counts'],added_loads=(newsites-oldsites).total(),matched=(oldsites&newsites).total(),rerouted=list(moved),extra_check=check,
        groups={k:dict(roots=len(v['roots']),fields=len(v['fields']))for k,v in edges.items()})
    rows=['owner\tfirst\tlast\tscopes\tcompiled\tnames\tsites\tloads\tfield_sites\tedges\tcross_owner\ttrial_new_names\ttrial_extra_loads']
    for key,v in sorted(info['by'].items(),key=lambda x:x[1]['start']):
        w=comp['by'][key]
        rows.append('\t'.join(map(str,[key,*[v[k]for k in ('start','end','scopes','compiled','names','uses','loads','field_sites','edges','external')],w['names']-v['names'],w['loads']-v['loads']])))
    assert sum(r['names']for r in info['by'].values())==19486
    assert sum(r['loads']for r in info['by'].values())==46157
    (out/'owners-Codex.tsv').write_text('\n'.join(rows)+'\n')
    save(out,'inventory',dict(groups=edges,control=info,trial=comp,mapping=mapping,
        added_origins=[[*k,v]for k,v in sorted((newsites-oldsites).items())],
        changed_fields={k:v for k,v in g['fields'].items()if [[fn,mapping[l],op]for fn,l,_,op in old['fields'][k]]!=[[fn,l,op]for fn,l,_,op in v]}),summary)
    print(summary['groups'],summary['added_loads'])
if __name__=='__main__':main(*map(Path,sys.argv[1:]))
