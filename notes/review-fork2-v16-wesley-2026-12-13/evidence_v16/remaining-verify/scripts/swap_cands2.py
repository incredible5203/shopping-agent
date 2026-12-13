"""Cheaper-line swap signatures before the first finishing call (pick_swap-like), kept or reverted, train vs sasu_v8, races 50-52.
Signature: per-line add B then drop A in adjacent steps, or a single write replacing A by B; B cheaper than A; B examined
(a details call naming B) before the swap. Attribution to code vs model is NOT possible from bodies."""
import sys, json, re, collections
sys.dont_write_bytecode=True
sys.path.insert(0,'/tmp/claude-1001/s/316611170844/scratchpad/v16wf/remaining-verify/scripts')
import endgame_mine as M
PID=re.compile(r'p-[0-9a-f]{12}')
PRICE_KEYS=('fee','price','cost','amount','item_amount','unit_price','charge_amount','sticker','price_cents','cents')
def prices(body_seq):
    pr={}
    for si,ci,tool,got,c in body_seq:
        o=c.get('observation')
        s=json.dumps(o)
        # structured rows
        stack=[o]
        while stack:
            x=stack.pop()
            if isinstance(x,dict):
                pid=next((v for v in x.values() if isinstance(v,str) and PID.fullmatch(v)),None)
                if pid:
                    for k in PRICE_KEYS:
                        if isinstance(x.get(k),(int,float)) and not isinstance(x.get(k),bool): pr.setdefault(pid,x[k]); break
                stack.extend(v for v in x.values() if isinstance(v,(dict,list)))
            elif isinstance(x,list): stack.extend(x)
            elif isinstance(x,str) and PID.search(x):
                for m in re.finditer(r'(p-[0-9a-f]{12}) \|[^\n]*?\b(?:price|charge_amount|fee|cost|amount|price_cents)\b: ([0-9.]+)', x):
                    pr.setdefault(m.group(1), float(m.group(2)))
        for m in re.finditer(r'item_id: (p-[0-9a-f]{12})[^"\\]*?price: ([0-9.]+)', s):
            pr.setdefault(m.group(1), float(m.group(2)))
    return pr
def examined(seq, upto):
    out=set()
    for si,ci,tool,got,c in seq:
        if (si,ci)>=upto: break
        a=c.get('args') or {}
        if got is None and M.G.role_of(c) not in ('buy','refuse'):
            ids=PID.findall(json.dumps(a))
            if ids: out|=set(ids)
    return out
raws={'50':'/work/_tensor/oro/harvest/race50-2026-12-11/raw','51':'/work/_tensor/oro/harvest/race51-2026-12-12/raw','52':'/work/_tensor/oro/harvest/race52-2026-12-13/raw2'}
for race in sys.argv[1:]:
    rs=[r for r in M.read(raws[race]) if r['agent'] in ('train','sasu_v8')]
    bytask=collections.defaultdict(list)
    for r in rs: bytask[r['task']].append(r)
    tally=collections.Counter(); rows=[]
    for r in rs:
        first=r['ends'][0][:2] if r['ends'] else (10**9,0)
        pr=prices(r['seq'])
        st=[(si,ci,s) for si,ci,s,k in r['states'] if (si,ci)<first]
        st=[(-1,0,frozenset())]+st
        I=lambda s:{i for i,q in s}
        found=[]
        for k in range(1,len(st)):
            X=st[k-1][2]; Y=st[k][2]
            # single replacement
            if len(I(Y)-I(X))==1 and len(I(X)-I(Y))==1:
                B=(I(Y)-I(X)).pop(); A=(I(X)-I(Y)).pop(); kind='single'; at=st[k][0]; after=k
            elif k+1<len(st) and len(I(Y)-I(X))==1 and I(X)<=I(Y) and st[k+1][0]==st[k][0]+1:
                Z=st[k+1][2]
                if len(I(Y)-I(Z))==1 and I(Z)==I(Y)-(I(Y)-I(Z)) and (I(Y)-I(Z))<=I(X):
                    B=(I(Y)-I(X)).pop(); A=(I(Y)-I(Z)).pop(); kind='adddrop'; at=st[k][0]; after=k+1
                else: continue
            else: continue
            if pr.get(B) is None or pr.get(A) is None or not pr[B] < pr[A]: continue
            if B not in examined(r['seq'], (at,0)): continue
            Xs=X
            reverted=any(s==Xs for si,ci,s in st[after+1:])
            found.append((at,kind,A,pr[A],B,pr[B],'reverted' if reverted else 'kept', first[0]-at))
        if found:
            # last such swap within 10 steps of the first finish
            late=[f for f in found if f[7]<=10]
            if not late: continue
            f=late[-1]
            grp=r['agent']; tally[(grp,f[6],r['passed'])]+=1
            peers=[(p['agent'][:4],p['val'],'P' if p['passed'] else 'F') for p in bytask[r['task']] if p is not r]
            rows.append((grp,r['task'],r['world'][:8],r['val'],'PASS' if r['passed'] else 'fail',r['term'],f,'peers',peers))
    print('== race',race)
    for k,v in sorted(tally.items(), key=str): print('  ',k,v)
    for x in sorted(rows,key=str): print('   ',*x)
