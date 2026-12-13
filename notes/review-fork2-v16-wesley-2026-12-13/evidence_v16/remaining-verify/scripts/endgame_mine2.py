"""Independent endgame census: frozen E-1..E-3 recomputed, plus swap-then-return signatures.
Cart reading: frozen cart_of for non-empty states (verified to return None on emptied carts),
plus my own empty-cart detection for tools seen writing carts in the same world."""
import sys, json, collections, re
sys.dont_write_bytecode = True
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/analysis/tools')
sys.path.insert(0, '/tmp/claude-1001/s/316611170844/scratchpad/v16wf/remaining-verify/scripts')
import g1_race_measures as G
from load52 import runs
PID = re.compile(r'p-[0-9a-f]{12}')

def empty_list_in(obs):
    stack=[obs]
    while stack:
        x=stack.pop()
        if isinstance(x, dict):
            for v in x.values():
                if isinstance(v, list) and not v: return True
                if isinstance(v, dict): stack.append(v)
    return False

def read(raw):
    out=[]
    for name,it,body,eid in runs(raw):
        steps = body.get('interaction') or []
        seq=[]  # (si,ci,tool,state or None, kind)
        ends=[]
        for si,st in enumerate(steps):
            for ci,c in enumerate(st.get('calls') or []):
                got=G.cart_of(c)
                seq.append((si,ci,c.get('tool_name'),got,c))
                r=G.role_of(c)
                if r in ('buy','refuse'):
                    ends.append((si,ci,r,G.has_note(c.get('observation'))))
        out.append(dict(agent=name, task=body['task_id'], world=body.get('family') or '', val=(it.get('validator_hotkey') or '')[:6],
                        passed=str(body.get('passed'))=='True', term=body.get('termination_code'), steps=int(body.get('step_count') or 0),
                        seq=seq, ends=ends, eid=eid))
    # cart tools per world
    ctools=collections.defaultdict(set)
    for r in out:
        for si,ci,tool,got,c in r['seq']:
            if got is not None: ctools[r['world']].add(tool)
    for r in out:
        cart={}; states=[]; nempty=0
        for si,ci,tool,got,c in r['seq']:
            if got is None:
                if tool in ctools[r['world']] and (empty_list_in(G.E.unwrap(c.get('observation'))) or empty_list_in(c.get('args') or {})) and G.role_of(c) not in ('buy','refuse'):
                    # emptied cart (args may or may not carry a PID)
                    a=json.dumps(c.get('args') or {})
                    cart={}; nempty+=1
                    states.append((si,ci,frozenset(),'empty'))
                continue
            if '_update' in got:
                i,q=got['_update']; cart=dict(cart,**{i:q})
            else:
                cart=dict(got)
            states.append((si,ci,frozenset((i,q) for i,q in cart.items() if q>0),'w'))
        r['states']=states; r['nempty']=nempty
    return out

def frozen_e(r, limit):
    e1 = r['term']=='no_final_order'
    first = r['ends'][0] if r['ends'] else None
    e2 = bool(first and first[3] and limit-(first[0]+1)<=0)
    e3=False
    if first:
        st=[s for si,ci,s,k in r['states'] if k=='w' and (si,ci)<first[:2] and si>=first[0]-8]
        e3=any(st[i]==st[i+2] and st[i+1]!=st[i] for i in range(len(st)-2))
    return e1,e2,e3

def ids(s): return {i for i,q in s}

def swap_return(r, window=None):
    """add-then-drop swap in adjacent steps (X -> X+B -> X+B-A), later a return to X, all before the first finish."""
    first = r['ends'][0][:2] if r['ends'] else (10**9,0)
    seq=[(si,ci,s) for si,ci,s,k in r['states'] if (si,ci)<first]
    seq=[(-1,0,frozenset())]+seq
    hits=[]
    for k in range(1,len(seq)-1):
        (s0i,_,X),(s1i,_,Y),(s2i,_,Z)=seq[k-1],seq[k],seq[k+1]
        add=ids(Y)-ids(X); drop=ids(Y)-ids(Z)
        if len(add)==1 and ids(X)<=ids(Y) and len(drop)==1 and ids(Z)==ids(Y)-drop and drop<=ids(X) and s2i==s1i+1:
            later=[si for si,ci,s in seq[k+2:] if s==X]
            if later:
                hits.append((s1i, sorted(add)[0], sorted(drop)[0], later[0]))
    return hits

def swap_single_return(r):
    """single-write replacement X -> X-A+B (whole-cart worlds), later return to X."""
    first = r['ends'][0][:2] if r['ends'] else (10**9,0)
    seq=[(si,ci,s) for si,ci,s,k in r['states'] if (si,ci)<first]
    hits=[]
    for k in range(1,len(seq)):
        X=seq[k-1][2]; Y=seq[k][2]
        if len(ids(Y)-ids(X))==1 and len(ids(X)-ids(Y))==1:
            later=[si for si,ci,s in seq[k+1:] if s==X]
            if later: hits.append((seq[k][0], sorted(ids(Y)-ids(X))[0], sorted(ids(X)-ids(Y))[0], later[0]))
    return hits

if __name__=='__main__':
    raws={'50':'/work/_tensor/oro/harvest/race50-2026-12-11/raw','51':'/work/_tensor/oro/harvest/race51-2026-12-12/raw','52':'/work/_tensor/oro/harvest/race52-2026-12-13/raw2'}
    for race in sys.argv[1:]:
        rs=read(raws[race])
        limit=collections.defaultdict(int)
        for r in rs: limit[r['task']]=max(limit[r['task']], r['steps'])
        agg=collections.defaultdict(lambda: collections.Counter())
        detail=[]
        for r in rs:
            e1,e2,e3=frozen_e(r, limit[r['task']])
            sr=swap_return(r); ss=swap_single_return(r)
            grp = r['agent'] if r['agent'] in ('train','sasu_v8') else 'field'
            c=agg[grp]; c['runs']+=1; c['E1']+=e1; c['E2']+=e2; c['E3']+=e3; c['swapret']+=bool(sr); c['single_ret']+=bool(ss); c['empty_states']+= r['nempty']>0
            c['swapret_noorder'] += bool(sr) and e1
            if grp in ('train','sasu_v8') and (e1 or e2 or e3 or sr or ss):
                detail.append((grp, r['task'], r['world'][:8], r['val'], r['term'], 'E1' if e1 else '', 'E2' if e2 else '', 'E3' if e3 else '', 'SR%s'%sr if sr else '', 'SS%s'%ss if ss else '', 'first_end', r['ends'][0][:3] if r['ends'] else None, 'limit', limit[r['task']]))
        print(f'== race {race}')
        for g in ('train','sasu_v8','field'): print(' ',g, dict(agg[g]))
        for d in sorted(detail): print('   ', *d)
        fs=collections.Counter()
        for r in rs:
            if r['agent'] not in ('train','sasu_v8') and swap_return(r): fs[(r['agent'],r['task'])]+=1
        print('  field swap-return runs by agent/task:', dict(fs))
