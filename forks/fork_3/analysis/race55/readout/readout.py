"""Read-only, offline R1–14 race report. Keep the four public version IDs pinned.
Run after gather.py --fetch or point --raw to a completed local harvest.
"""
import argparse, collections, gzip, hashlib, json, os, statistics, subprocess, sys
from pathlib import Path
H = Path(__file__).resolve().parent
REPO = H.parents[2]/'private/oro'
F2 = REPO/'forks/fork_2/analysis'
F3 = REPO/'forks/fork_3'
N = REPO/'notes'
X = N/'xing-v2-vs-fork2-wesley-2026-12-14/scripts'
W = N/'review-fork3-v3-wesley-2026-12-15/scripts'
V = N/'review-fork3-v5-wesley-2026-12-15/scripts'
sys.path[:0]=[str(H),str(F2/'e2-judge/replay'),str(F2/'v21-instruments/replay')]
from gather import IDS, RID, RAW, episodes, atomic
import engine51 as E, roles_v21 as R

def group(rows, key):
    grouped=collections.defaultdict(list)
    for r in rows:grouped[r[key]].append(r)
    return grouped

def counts(rows):
    return f"{sum(x['passed'] for x in rows)}/{len(rows)}"

def mean_pass(rows):
    return statistics.mean(int(x['passed']) for x in rows) if rows else None

def gz(path):
    with gzip.open(path) as f:return json.load(f)['body']

def load(raw,race):
    agents=json.loads((raw/'race-selection.json').read_bytes())['agents']
    selected={};names=set();expected_tasks=None
    for a in agents:
        vid,name=a['agent_version_id'],a['agent_name']
        if name in IDS and IDS[name]!=vid:raise ValueError(f'wrong version {name} {vid}')
        if name in names:raise ValueError(f'duplicate name {name}')
        names.add(name)
        if vid in IDS.values():
            assert name in IDS and IDS[name]==vid
            selected[name]=vid
        assert int(a['race_number'])==race and (race!=55 or a['race_id']==RID)
        doc=gz(raw/'race'/a['race_id']/vid/'problems.json.gz')
        assert doc['agent_version_id']==vid
        items=list(episodes(doc,vid))
        assert len(items)==180 and len({i['episode_result_id'] for i in items})==180, name
        tasks=collections.Counter(i['item_id'] for i in items)
        assert len(tasks)==90 and set(tasks.values())=={2},(name,'incomplete tasks')
        if expected_tasks is None: expected_tasks=tasks
        assert tasks==expected_tasks,(name,'task mismatch')
        for it in items:
            eid=it['episode_result_id']
            b=gz(raw/'feedback'/eid[:2]/(eid+'.json.gz'))
            assert b.get('episode_result_id')==eid and b.get('task_id')==it['item_id']
            assert b['passed']==(it['verdict_status']=='passed')
            yield name,vid,eid,it,b
    assert 'me' in selected and ('XING' in selected or 'sasu_v8' in selected)
    if race==55 and (H/'status55.json').is_file():
        assert set(json.loads((H/'status55.json').read_text()))<=set(selected.values()),'missing eligible control'

def snapshot(c,state):
    """List of lines returned by a cart operation or read. Keep unknown separate from empty."""
    if c['tool'] in state['views']:
        return R.view_lines(E,c['obs'],*state['views'][c['tool']])
    inner=R.inner_of(E,c['obs'])
    lines=E._lines_list(inner)
    if lines is not None:return {k:v for k,v in lines if v>0}
    if c['role']=='cart_view' and isinstance(inner,dict) and any(x==[] for x in inner.values()):return {}
    return None

def inspect(b,state):
    calls=E.calls_of(b)
    ordered=b['termination_code']=='placed_order'
    won=E.final_buy(calls)
    # One control has a published order label but no final step in its public interaction.
    truncated = b['episode_result_id'] == 'd934ef9c-7fdc-4e9d-96af-52d340c5e534'
    if truncated:
        assert ordered and not b['passed'] and b['step_count'] == 201 and len(calls) == 200 and won is None
    if ordered and not truncated and (won is None or won!=len(calls)-1):raise ValueError(f"unrecognised accepted checkout {b['episode_result_id']}")
    if not ordered and won is not None:raise ValueError(f"unrecognised order ending {b['episode_result_id']}")
    cart={};last_view=None;writes=[];mismatches=[];dialogs=[];events=[]
    world=state['worlds'][b['family']]
    unknown=[]
    for j,c in enumerate(calls):
        step=c['step']; tool=c['tool'];role=c['role'];obs=c['obs']
        if c.get('reply'):
            dialogs.append([step,c['args'],c['reply'],dict(cart)])
        if role=='buy' and j!=won:
            events.append([step,dict(cart),obs])
        if role not in ('cart','cart_view'):
            if role is None and R.ids_in_args(c['args']):unknown.append(tool)
            continue
        seen=snapshot(c,state)
        if role=='cart':
            before=dict(cart)
            good=R.edit_ok(E,obs)
            inner=R.inner_of(E,obs)
            if isinstance(inner,dict) and len(inner)==1 and next(iter(inner.values())) is False:
                good=False
            if good:
                if tool in state['edits']:
                    R.apply_edit(cart,c,*state['edits'][tool])
                elif (rows:=E._whole_selection(c['args'])) is not None:
                    cart=dict(rows)
                elif tool in world['whole_tools'] and any(x==[] for x in c['args'].values()):
                    cart={}
                else:
                    unknown.append(tool)
            cart={i:q for i,q in cart.items() if q>0}
            writes.append(dict(step=step,args=c['args'],accepted=good,before=before,after=dict(cart),
                               added=[i for i in cart if cart[i]>before.get(i,0)],
                               **({} if good else {'failure':obs})))
        if seen is not None:
            last_view=seen
            if seen!=cart:
                mismatches.append([step,dict(cart),seen])
            for w in writes:
                if w['added'] and not w.get('checked'):
                    w['checked']=True
                    w['missing']=[i for i in w['added'] if i not in seen]
    refused=bool(writes and not writes[-1]['accepted'])
    missing=bool(writes and writes[-1].get('missing'))
    return dict(truncated=truncated,cart=cart,last_view=last_view,write_trace=writes,mismatches=mismatches,dialogs=dialogs,
                refused=refused,missing=missing,checkout_refusals=events,unknown=sorted(set(unknown)))

def main():
    os.umask(0o077)
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--raw',type=Path)
    ap.add_argument('--check54',action='store_true')
    ap.add_argument('--controls-only',action='store_true',help='offline test on four control versions')
    args=ap.parse_args()
    race=54 if args.check54 else 55
    if race==54:IDS['me']='06b1fd44-3a9a-706c-8000-6b115b672865'
    out=H/(('test54' if race==54 else 'report55')+('-four' if args.controls_only else ''))
    out.mkdir(exist_ok=True)
    atomic(out/'progress.json',{'complete':False})
    raw=(args.raw or (H.parents[1]/'wesley-2026-12-15/race54/raw' if race==54 else RAW)).resolve()
    if args.controls_only:
        assert race==54
        d=out/'controls'
        sel=json.loads((raw/'race-selection.json').read_text())
        atomic(d/'race-selection.json',{'agents':[a for a in sel['agents'] if a['agent_name'] in IDS]})
        for name in ['race','feedback']:
            if not (d/name).exists():(d/name).symlink_to(raw/name,target_is_directory=True)
            assert (d/name).resolve()==(raw/name).resolve()
        raw=d
    eps=list(load(raw,race))
    agents=sorted({a for a,*_ in eps})
    watch=[a for a in IDS if a in agents]
    reference='XING' if 'XING' in watch else 'sasu_v8'
    def run(script,*params,label=None):
        with (out/((label or script.stem)+'.out')).open('w') as f:
            subprocess.run([sys.executable,'-I','-B',str(script),*map(str,params)],stdout=f,check=True)
    def report(*args):
        line=' '.join(map(str,args))
        print(line,flush=True)
        summary.append(line)
    summary=[]
    report(f'Race {race}, {len(eps)} bodies, {len(agents)} harvested versions, targets',watch)
    report('Offline calibration only, candidate is v0' if race==54 else 'Candidate me v2 (fork_3 v5)')
    report('Reference',reference,'(weaker substitute)' if reference!='XING' else '(source)')
    report('Step and message limits are observed maxima. R7 and R11 use inferred task size. R10 and R11 depend on harvest coverage.')
    if race==55 and (H/'status55.json').is_file():
        status=json.loads((H/'status55.json').read_text())
        curr=json.loads((H/'current.json').read_text())
        for a in watch:
            s=status[IDS[a]]
            window=next(x for x in s['window'] if x['race_id']==RID)
            carried=IDS[a] in {q['agent_version_id'] for q in curr['qualifiers']} if curr['race']['race_number']==56 and curr['race']['suite_id']==160 else 'pending check'
            report('R1–2',a,'in 56',carried,'raw',window['raw_score'],'anchor',window['anchor'],'delta runs',round(window['delta']*180,2),'weighted',s.get('race_score'))
            assert round(window['raw_score']*180)==sum(b['passed'] for name,_,_,_,b in eps if name==a)
    else:report('R1–2 require a completed race status and the next race list.')
    state=R.learn(E,[b for *_,b in eps])
    if race == 55 and set(agents) == {'me', 'train', 'sasu_v8'}:
        from cart55 import calibrate
        R.save(state, out/'unadapted_roles.json')
        report('Checked edit receipts and views', calibrate(E, R, state, [b for *_, b in eps]))
    R.save(state,out/'roles.json')
    for w,s in state['worlds'].items():
        report(w,'cart calibration',s['status'],s['view'],s['edit'],'views',s['views'],'share',s['share'])
    if len(R.scored_worlds(state))!=3:raise ValueError('world calibration not complete; inspect roles.json before reporting')
    rows=[]
    for a,vid,eid,it,b in eps:
        r=dict(agent=a,vid=vid,eid=eid,world=b['family'],task=b['task_id'],passed=b['passed'],end=b['end_reason'],term=b['termination_code'],
               category=b['failure_category'],steps=b['step_count'],validator=it['validator_hotkey'][:6],**inspect(b,state))
        rows.append(r)
    del eps
    for r in rows:
        if r['truncated']:
            assert r['agent'] == 'sasu_v8'
            report('Published order missing its final step. Exclude from cart inference and receipt checks.',r['eid'])
    by_task=group(rows,'task')
    by_world=group(rows,'world')
    by_agent=group(rows,'agent')
    budget={w:max(len(r['dialogs']) for r in rs) for w,rs in by_world.items()}
    for t,rs in by_task.items():
        orders=[r for r in rs if r['term']=='placed_order' and not r['truncated'] and r['cart']]
        passing=[r for r in orders if r['passed']]
        mode=collections.Counter(len(r['cart']) for r in (passing or orders))
        for r in rs:
            r['budget']=budget[r['world']]
            r['size']=mode.most_common(1)[0][0] if mode else 0
            r['size_source']='passers' if passing else 'orders' if orders else 'unknown'
            r['left']=max(x['steps'] for x in rs)-r['steps']
    atomic(out/'runs.json',rows)
    losing={t for t,rs in by_task.items() if sum(r['passed'] for r in rs if r['agent']==reference)>sum(r['passed'] for r in rs if r['agent']=='me')}
    atomic(out/'review_r3_r5.json',[r for r in rows if r['task'] in losing and r['agent'] in ('me',reference)])
    atomic(out/'review_r8.json',[r for r in rows if r['agent']=='me' and r['term']!='placed_order' and r['size']>=2 and r['last_view']])
    report('Task sizes',dict(collections.Counter(rs[0]['size'] for rs in by_task.values())),'estimated from',dict(collections.Counter(rs[0]['size_source'] for rs in by_task.values())))
    target=[r for r in rows if r['agent'] in watch]
    report('R3–4',[(a,counts(by_agent[a]),dict(collections.Counter(x['end'] for x in by_agent[a]))) for a in watch])
    report('R3 candidate minus reference',sum(x['passed'] for x in by_agent['me'])-sum(x['passed'] for x in by_agent[reference]))
    for w,rs in sorted(by_world.items()):
        g=group(rs,'agent')
        p={a:sum(x['passed'] for x in ys) for a,ys in g.items()}
        report('R5',w,'budget',budget[w],[(a,counts(g[a])) for a in watch],'median',statistics.median(p.values()),'candidate minus reference',p['me']-p[reference])
    for n in sorted(set(budget.values())):
        report('R6 budget',n,[(a,counts([r for r in by_agent[a] if r['budget']==n])) for a in watch])
    for n in range(5):
        report('R7 items',('unknown' if n==0 else '4+' if n==4 else n),[(a,counts([r for r in by_agent[a] if min(r['size'],4)==n])) for a in watch])
    for a in watch:
        rs=by_agent[a]
        multi=[r for r in rs if r['size']>=2]
        ds=[r for r in multi if r['term']!='placed_order']
        report('R8',a,'no order with last answer listing lines',sum(bool(r['last_view']) for r in ds),'of',len(multi),'rebuilt nonempty',sum(bool(r['cart']) for r in ds),'no listing answer',sum(r['last_view'] is None for r in ds))
        orders=[r for r in rs if r['term']=='placed_order' and not r['truncated']]
        report('R9',a,'orders',len(orders),'after failed final write',sum(r['refused'] for r in orders),'last added line absent at next view',sum(r['missing'] for r in orders),
               'no confirming view after last add',sum(bool(r['write_trace'] and r['write_trace'][-1]['added'] and not r['write_trace'][-1].get('checked')) for r in orders),
               'ordered cart mismatches',sum(bool(r['mismatches']) for r in orders),'unknown role with id',dict(collections.Counter(t for r in rs for t in r['unknown'])))
        big=[r for r in rs if r['size']>=4]
        d=[r for r in big if r['term']=='declined']
        wrong=[r for r in d if not r['passed']]
        cost=sum(mean_pass([x for x in by_task[r['task']] if x['agent']!=a]) for r in wrong)
        report('R11',a,'4+ passes',counts(big),'declined',len(d),'stopped',sum(r['end']=='budget_exhausted' for r in big),
               'median steps left',statistics.median(r['left'] for r in d) if d else None,'failed declines',len(wrong),'other-agent estimate',round(cost,2))
    case=[r for r in target if r['end']=='budget_exhausted' or (r['term']=='placed_order' and (r['refused'] or r['missing'] or r['mismatches'] or r['unknown']))]
    atomic(out/'review_r4_r9.json',case)
    atomic(out/'review_r12_r14.json',[r for r in target if r['term']=='placed_order' and (r['dialogs'] or r['checkout_refusals'])])
    for a in watch:
        replies=collections.defaultdict(list)
        for r in by_agent[a]:
            if r['term']=='placed_order':
                for step,args,reply,cart in r['dialogs']:
                    replies[str(reply)].append((r['eid'],step,cart==r['cart'],args))
        atomic(out/f'dialogue-{a}.json',replies)
    for a in watch:
        orders=[r for r in by_agent[a] if r['term']=='placed_order' and not r['truncated']]
        same=[r for r in orders if any(cart==r['cart'] for _,_,_,cart in r['dialogs'])]
        report('R12 screen',a,'ordered with shopper reply on same cart',len(same),'with earlier refused checkout',sum(bool(r['checkout_refusals']) for r in orders))
    report('R12, R14 require reading shopper replies, checkout notes and questions. See review_r12_r14.json and dialogue-me.json. Code vs model origin is unobservable.')
    run(X/'build_runs.py',out,f'{race}={raw}')
    run(X/'by_items.py',out,race,','.join(watch),label='legacy_by_items')
    run(W/'decline_cost.py',out,race,','.join(watch),label='legacy_decline_cost')
    report('Legacy R7/R11 in legacy_by_items.out and legacy_decline_cost.out. These use the older shape-only reader, which may mistake search results for cart views.')
    run(W/'hearing_decides.py',out,race,','.join(watch))
    run(W/'held_exploration.py',out,f'{race}={raw}','--',','.join(watch))
    report('R10',*(line.strip() for line in (out/'hearing_decides.out').read_text().splitlines() if 'facing' in line and f'race {race} ' in line))
    sha=hashlib.sha256((F3/'agent_v5.py').read_bytes()).hexdigest()
    assert sha=='e035879610416604dfb0538a5ee4e5998e8ce0aef539ddbe36a5284433f501f5'
    for ref in [reference,'me']:
        run(V/'r13_readout.py',F3/'agent_v5.py',raw,IDS['me'][:8]+','+reference,ref,label='r13_'+ref)
    run(H/'r13_detail.py',raw,out,IDS['me'][:8],reference)
    report((out/f'r13_{reference}.out').read_text())
    report((out/'r13_me.out').read_text().splitlines()[-1])
    report((out/'r13_detail.out').read_text())
    report('If no triggers, record no opportunity. Inspect R4, R9, R12, R13, R14 and all registered loss thresholds manually before staging.')
    (out/'summary.txt').write_text('\n'.join(summary)+'\n')
    atomic(out/'progress.json',{'complete':True,'raw':str(raw),'roles':len(state['worlds']),'runs':len(rows),'manual_review_required':True})

if __name__=='__main__':main()
