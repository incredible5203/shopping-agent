"""Offline v5 R16 and scope B coverage of registered R13a triggers. Read after readout.py.

Usage: python3 -I -B supplement.py [--race 53|54|55]
Runs on local public responses only. Race 53 and 54 rehearse the reader on earlier agents.
"""
import argparse, collections, contextlib, gzip, hashlib, io, json, os, re, runpy, subprocess, sys
from pathlib import Path
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H))
import readout as reader
from readout import E, R, F2, F3, REPO, V, atomic, gz
from gather import episodes
CHECKS=F3/'analysis/v6-build/checks'
sys.path.insert(0,str(CHECKS))
from load_agent import load
BUILD='99f901c7723dcd7f43a7be5c23a94f64cfd9dcce'
SHA='82d06256d5db31485807147eb9c9da1d1a682fd5d31a4d1799a1673ccb8fc61a'
V5=F3/'agent_v5.py'
PID=re.compile(r'p-[a-f0-9]{12}')

def module(path,*args):
    original=sys.argv
    try:
        sys.argv=[str(path),*map(str,args)]
        with contextlib.redirect_stdout(io.StringIO()):
            return runpy.run_path(str(path))
    finally:sys.argv=original

def source():
    code=subprocess.check_output(['git','-C',str(REPO),'show',BUILD+':forks/fork_3/agent.py'])
    assert hashlib.sha256(code).hexdigest()==SHA
    path=H/'scope_b_99f901c77.py'
    if not path.exists():path.write_bytes(code)
    assert path.read_bytes()==code
    assert hashlib.sha256(V5.read_bytes()).hexdigest()=='e035879610416604dfb0538a5ee4e5998e8ce0aef539ddbe36a5284433f501f5'
    return load(str(path),'scope_b_99f901c77')

def rows(node):
    if isinstance(node,dict):
        yield node
        for child in node.values():yield from rows(child)
    elif isinstance(node,list):
        for child in node:yield from rows(child)

def v1(calls,v5,bmod):
    """Same field test as r13_readout.py. Replay on the same recorded reply and same prior listing IDs."""
    stand=v5['Stand']()
    for c in calls:
        args=c['args']
        obs=c['obs']
        lines=v5['write_lines'](args)
        if len(lines)>=2 and all(u>0 for _,u in lines) and min(u for _,u in lines)<lines[0][1]:
            answer=collections.defaultdict(list)
            for record in v5['lines_in'](obs):
                i=next(v for v in record.values() if isinstance(v,str) and PID.fullmatch(v))
                answer[i].append(record)
            written=dict(lines)
            exact=all(any(any(u==count for _,u in v5['ints_of'](rec)) for rec in answer[i]) for i,count in written.items())
            if exact and not stand.cart_took(c['tool'],args,obs):
                after,ids,whole,_=bmod._cart_after({}, {}, stand.rows, False, args)
                expected={i:after.get(i,0) for i in ids}
                verdict,stated=bmod._receipt(expected,{},whole,obs,stand.rows,{})
                yield dict(tool=c['tool'],step=c['step'],args=args,answer=obs,whole=whole,
                           written=written,expected=expected,verdict=verdict,stated=stated,
                           covered=whole and verdict=='taken' and expected==written and after==written)
        stand.rows.update(dict.fromkeys(PID.findall(json.dumps(obs)),True))

def inspect_lines(calls,start,until,cart):
    """Listing page rereads and explicit unavailable fields. Never infer unavailability from a message alone."""
    pages=set()
    rereads=set()
    out=[]
    for c in calls[start+1:until]:
        if c['role'] not in ('open','compare','search','browse'):continue
        for r in rows(c['obs']):
            named={v for v in r.values() if isinstance(v,str) and v in cart}
            if len(named)!=1:continue
            pid=next(iter(named))
            rereads.add(pid)
            if c['role']=='open':pages.add(pid)
            keys=[k for k,v in r.items() if v is False and re.search(r'available|orderable|in.?stock|on.?hand',k,re.I)
                  and not re.search(r'unavailable|not.?available',k,re.I)]
            if keys:out.append(dict(step=c['step'],line=pid,fields=keys))
    return dict(pages=sorted(pages),any_listing=sorted(rereads),unavailable=out)

def refusal(calls,body,ground):
    buys=[j for j,c in enumerate(calls) if c['role']=='buy']
    refs=[];nonlists=[]
    for j in buys:
        o=E.unwrap(calls[j]['obs'])
        msg=o.get('refusal') if isinstance(o,dict) else None
        if isinstance(msg,list):refs.append(j)
        elif R.classify(E,calls[j]['obs'])!='accepted':nonlists.append(j)
    recs=[]
    for j in refs:
        texts=E.unwrap(calls[j]['obs'])['refusal']
        assert all(isinstance(t,str) for t in texts)
        grounds=[ground(t) for t in texts]
        cart=E.cart_at(calls,j)
        later=[i for i in buys if i>j]
        accepted=[i for i in later if R.classify(E,calls[i]['obs'])=='accepted']
        final=E.cart_at(calls,accepted[-1]) if accepted else {}
        prior=inspect_lines(calls,j,later[0] if later else len(calls),cart)
        after=inspect_lines(calls,j,accepted[-1] if accepted else len(calls),cart)
        unavailable={e['line'] for e in after['unavailable']}
        recs.append(dict(step=calls[j]['step'],tool=calls[j]['tool'],first_checkout=j==buys[0],
                         messages=texts,grounds=grounds,cart=cart,final_order=final,
                         retry=bool(later),accepted=bool(accepted),ordered=body['termination_code']=='placed_order',
                         passed=bool(body['passed']),changed=bool(accepted and final!=cart),
                         next_checkout_step=calls[later[0]]['step'] if later else None,
                         read_before_retry=prior,read_before_order_or_end=after,
                         repurchased_unavailable=sorted(unavailable & set(final)),
                         retry_all_pages=bool(later and cart and set(cart)<=set(prior['pages']))))
    return bool(buys),recs,[calls[i] for i in nonlists]

def stats(events):
    fields=['retry','accepted','changed','ordered','passed']
    return [len(events)]+[sum(r[k] for r in events) for k in fields]

def main():
    os.umask(0o077)
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--race',choices=(53,54,55),type=int,default=55)
    args=ap.parse_args();race=args.race
    output=H/f'supplement{race}'
    output.mkdir(exist_ok=True)
    if race==55:
        read=H/'report55'
        progress=json.loads((read/'progress.json').read_text())
        assert progress.get('complete'), 'readout has not completed'
        raw=Path(progress['raw'])
        roles=read/'roles.json'
        targets={v:k for k,v in reader.IDS.items() if v in json.loads((H/'status55.json').read_text())}
        assert reader.IDS['me'] in targets
    else:
        raw=H.parents[1]/f'wesley-2026-12-{race-39}/race{race}/raw'
        roles=H.parents[1]/f'anthony-2026-12-15/v21-replay{race}/roles{race}.json'
        targets={a['agent_version_id']:a['agent_name'] for a in json.loads((raw/'race-selection.json').read_text())['agents']}
    state=R.load(E,roles)
    assert len(R.scored_worlds(state))==3
    r3=module(F2/'v21-instruments/r3_checkout_events.py',REPO,H)['ground']
    v5=module(V/'r13_readout.py',V5,raw,'__empty_selection__')
    bmod=source()
    first=[];every=[];unknown=[];triggers=[]
    checkout=collections.Counter()
    summary=[]
    def report(*words):
        summary.append(' '.join(map(str,words)))
        print(summary[-1],flush=True)
    report('Race',race,'scope B SHA-256',SHA)
    report('Rehearsal only.' if race!=55 else 'me v2 is fork_3 v5. Scope B classifications are inferred offline.')
    agents={}
    for a in json.loads((raw/'race-selection.json').read_text())['agents']:
        vid=a['agent_version_id'];name=a['agent_name']
        if vid not in targets:continue
        assert name==targets[vid] and int(a['race_number'])==race
        doc=gz(raw/'race'/a['race_id']/vid/'problems.json.gz')
        items=list(episodes(doc,vid))
        assert len(items)==180 and len({x['episode_result_id'] for x in items})==180
        agents[name]=vid
        for it in items:
            eid=it['episode_result_id']
            b=gz(raw/'feedback'/eid[:2]/(eid+'.json.gz'))
            assert eid==b['episode_result_id'] and it['item_id']==b['task_id']
            key=dict(agent=name,vid=vid,eid=eid,task=b['task_id'],world=b['family'],termination=b['termination_code'])
            calls=E.calls_of(b)
            truncated=(race==55 and eid=='d934ef9c-7fdc-4e9d-96af-52d340c5e534')
            if truncated:
                assert a['agent_name']=='sasu_v8' and b['task_id']=='t-62457cc692'
                assert b['step_count']==201 and len(b['interaction'])==200 and b['termination_code']=='placed_order'
                assert not any(c['role']=='buy' for c in calls)
                report('R16 excluded truncated sasu_v8 order',eid,'(201 steps, 200 visible). No checkout visible. Keep R13 on the observed portion.')
            elif b['termination_code']=='placed_order':
                assert E.final_buy(calls)==len(calls)-1,eid
            confirmed,recs,unclassified=refusal(calls,b,r3)
            checkout[name]+=int(confirmed)
            if recs:
                first.append({**key,**recs[0]})
                every.extend({**key,**r} for r in recs)
            if unclassified:unknown.append({**key,'calls':unclassified})
            if name in reader.IDS:
                triggers.extend({**key,**t} for t in v1(calls,v5,bmod))
    assert set(agents.values())==set(targets)
    report('All selected agents',len(agents),'checkout runs',sum(checkout.values()),'with refusal list',len(first),
           'total refused calls',len(every),'first call refused',sum(x['first_checkout'] for x in first),
           'other non-accepted checkout replies',sum(len(x['calls']) for x in unknown))
    report('Grounds by message',dict(collections.Counter(g for x in every for g in x['grounds'])))
    report('R16 first refusal per run. Per-ground rows overlap on compound refusals. Ordered includes failures.')
    report('Fields are runs, retry, accepted, changed cart at acceptance, ordered, passed.')
    for a in [None]+[a for a in reader.IDS if a in agents]:
        es=[r for r in first if a is None or r['agent']==a]
        report(a or 'ALL','checkout runs',checkout[a] if a else sum(checkout.values()),'refusal outcomes',*stats(es))
        gs=sorted({g for r in es for g in r['grounds']})
        for g in gs:
            sub=[r for r in es if g in r['grounds']]
            report(' ',g,*stats(sub))
            if g=='stock':
                report('   explicit unavailable lines in later observations, runs',sum(bool(r['read_before_order_or_end']['unavailable']) for r in sub),
                       'repurchased, runs',sum(bool(r['repurchased_unavailable']) for r in sub))
            if g=='price':
                report('   all refused lines opened before retry',sum(r['retry_all_pages'] for r in sub),'of',sum(r['retry'] for r in sub),'retries')
        report('  exact combinations',dict(collections.Counter(' + '.join(sorted(set(x['grounds']))) for x in es)))
    watched=[a for a in reader.IDS if a in agents]
    for a in watched:
        subject=[r for r in triggers if r['agent']==a]
        registered=v5['read'](a)
        assert registered['runs']==180 and len({r['eid'] for r in subject})==registered['trigger_runs']
        report('R13a',a,'triggered runs',registered['trigger_runs'],'held declines',registered['held_declines'],
               'triggering writes',len(subject),'scope B verdicts',dict(collections.Counter(r['verdict'] for r in subject)),
               'uncovered',sum(not r['covered'] for r in subject),'' if subject else '(no opportunity)')
    suspect=[r for r in triggers if not r['covered']]
    report('Words are classified by the registered R3 reader. Verify distinct messages in messages.tsv, including ambiguous calls and compound events.')
    report('Requests are hidden, so compliance with a request budget cannot be inferred. No reread gives no stock evidence.')
    atomic(output/'r16_first.json',first)
    atomic(output/'r16_all.json',every)
    atomic(output/'other_replies.json',unknown)
    atomic(output/'v1.json',triggers)
    lines=collections.Counter((r['agent'],g,msg) for r in every for msg,g in zip(r['messages'],r['grounds']))
    (output/'messages.tsv').write_text('agent\tR3_ground\tcount\tmessage\n'+''.join(f'{a}\t{g}\t{n}\t{t}\n' for (a,g,t),n in sorted(lines.items())))
    if race in (53,54):
        expected={53:(2708,229,254,205,21,35),54:(2568,359,543,345,221,259)}[race]
        actual=(sum(checkout.values()),len(first),sum(len(x['messages']) for x in every),sum(r['accepted'] for r in first),sum(r['changed'] for r in first),sum(r['passed'] for r in first))
        assert actual==expected,(expected,actual)
        report('Rehearsal matched the published R3 totals and registered R13a trigger counts.')
    if suspect:report('HOLD for manual review of uncovered receipt shapes in v1.json')
    (output/'summary.txt').write_text('\n'.join(summary)+'\n')
    if suspect:sys.exit(2)

if __name__=='__main__':main()
