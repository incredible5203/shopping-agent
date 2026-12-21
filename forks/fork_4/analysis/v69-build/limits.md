# Comparator ownership under a one-contact budget

Run the Bash block in the private ORO root and compare stdout with [the recorded output](out/limits-fresh.json). Python 3.12 and assertions are required. The script accepts three explicit paths in the order v68, v69 and distribution. The defaults use the pinned v68 archive, the v69 archive (or matching working file before archival) and the distribution. After newer releases, the v69 archive can also supply the distribution bytes for replay. Only the two fixture factories from the pinned local v69 planning recipe and the corresponding verified result digest are reused. The script does not read other temporary inputs.

The baseline must reproduce all 33 earlier records. Thirty new synthetic cases exercise the actual `ask_next → fit_ask → send → finish_ask → hear → check_heard → take_heard → settle` route. The generated question, reply text, deterministic reader proposal, intended live list, first code corrections, field completion, and available resources are recorded. The fake contact decrements the local step and message budgets. No provider, real customer or real shop is contacted. Secondary judges are disabled. The test stops at requirement reconciliation and does not infer a cart or order outcome.

One discretionary contact remains. All but one fixture also reserve a message for order approval. Twenty-nine make one contact with seven steps left and a six-step floor. The thirtieth, already at six steps, must not ask or change the list. Counts include that unchanged control. Each item starts with a matte finish. Mixed controls include a three-product basket, quantity two, a mandatory choice and a reversed owner order. Each arm preserves the same questions, reader-call count, field-completion sets, pending-choice state, steps and message reserves. The output retains the full new baseline plus only changed records for each arm. The state arrays give steps, free contacts, reserved contacts and whether required choices have been addressed.

| One change inside check_heard | Added bytes | Earlier 33 correct | Fresh 30 correct | Fresh fixed | Fresh lost |
| --- | ---: | ---: | ---: | ---: | ---: |
| v68 and v69 control | 0 | 20 | 16 | 0 | 0 |
| Foreign cue | 227 | 22 | 19 | 8 | 5 |
| Owner line | 201 | 22 | 18 | 10 | 8 |
| Owner, amount and property | 251 | 21 | 21 | 9 | 4 |

Each intervention vetoes a proposed `_reply_limit` edit before the reader's dictionary changes. They run independently. The foreign-cue variant vetoes when every line supporting the correction names a product and none names the target. It recovers the earlier pitcher collision and a linked maximum but can lose a shared limit, as another named product can supply the reference. The loose owner-line vetoes if a line naming the target has matching amounts and would not on its own cause the correction. It loses legitimate corrections on repetition, changes and equal limits.

The most selective variant requires a line naming the owner, the same parsed amounts and units, and an affirmative “maximum” or “minimum” adjacent to the parsed property opposing the proposed correction. It preserves the 25 cm maximum width when the same oven needs at least 25 cm depth. It also lets a mistaken depth interpretation be corrected. It does not repair the old kettle example where the property word is absent. A single line containing both dimensions, an exact value, a strict inequality, a linked ceiling and a wrong owner remain unresolved.

**Hold all three.** The most selective rule loses controls involving historical wording, a seller quote and a subsequent revision. In the combined control, an advertisement names a flask's maximum capacity and the customer then applies the humidifier's minimum to both products. Every variant suppresses the required correction on the same row. Agreement among these vetoes is insufficient. A following trial should distinguish product facts from the buyer's current instruction and test whether a comparator belongs to one item, a dimension or an explicit shared requirement. Treat all four losses, the earlier 33 cases, and the unchanged order contact as separate release checks.


```bash
python3 -IB - <<'PY'
"""From the ORO private root run python3 -IB probe.py [v68 v69 dist].
Use only the pinned local question fixtures, no network or other agents."""
import hashlib, json, re, sys, types
from pathlib import Path
assert __debug__
root=Path('forks/fork_4')
archive=root/'agent_v69.py'
paths=list(map(Path,sys.argv[1:])) or [root/'agent_v68.py',archive if archive.exists() else root/'agent.py',root/'dist/agent.py']
assert len(paths)==3
pins=['dfc57d24e137bd01c56a70d27d207393261c0e0f55ebd079bae6c21a2e5ae6ce',
      '0dbadf172721ed38e5c25a150945e7ca4406f0459817243e2fa329bd93fe27e2']
inputs=[p.read_bytes() for p in paths]
assert [hashlib.sha256(s).hexdigest() for s in inputs]==pins+[pins[-1]]
original=(root/'analysis/v69-plan/replay.md').read_bytes()
assert hashlib.sha256(original).hexdigest()=='a534315b8058e9c3bbcff874d88216a4ca91d76b3e777458f7b11b7dad289e2c'
parts=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",original.decode(),re.M|re.S))
recipe=(parts['extra']+'\n').encode()
assert hashlib.sha256(recipe).hexdigest()=='7db5b5d75d0e2cf35c614153583d445d211b8f844b4205942bcbcd3ab489d072'
# Reuse the two earlier fixture factories and nothing from their build loops.
spec=parts['limits'].split('prefix=frozen.decode()',1)[1].split('def variant(',1)[0]
old_args=sys.argv
sys.argv=['unused']*5
frozen=recipe
exec(compile('prefix=frozen.decode()'+spec,'fixtures','exec'))
sys.argv=old_args
reference=(root/'analysis/v69-plan/out/limits.json').read_bytes()
assert sha(reference)=='f4a7298a3debbd6dbb90de02e86b96dcccb32c3d88ae80fd868d797cc9c86d2c'
expected_prior=json.loads(reference)['sources']['AC']['base']['records_digest']
# One change at a time inside check_heard, immediately after the correction proposal.
anchor="        fixed=_reply_limit(str(entry['need']).strip(),replies)\n"
rules={
 'base':'',
 'foreign':"        if fixed and (a:=[l for r in replies for l in r.splitlines() if _reply_limit(entry['need'],[l])]) and all((v:=[i for i,x in self.numbered if _hr_find(x.name,l)]) and self.entry_item(entry) not in v for l in a):fixed=''\n",
 'owner':"        if fixed and any(_hr_find(_line(self,self.entry_item(entry)).name,l) and _amounts(l)==_amounts(fixed) and not _reply_limit(entry['need'],[l]) for r in replies for l in r.splitlines()):fixed=''\n",
 'scope':"        if fixed and any(_hr_find(_line(self,self.entry_item(entry)).name,l) and _amounts(l)==_amounts(fixed) and _hr_affirmed(('maximum 'if 'at least'in fixed else 'minimum ')+fixed.split(':')[0],l) for r in replies for l in r.splitlines()):fixed=''\n",
}
def load_build(src,arm):
    s=src.decode()
    assert s.count(anchor)==1
    s=s.replace(anchor,anchor+rules[arm])
    m=types.ModuleType('offline_scope')
    exec(compile(s,'candidate','exec'),vars(m))
    assert len(s.encode())-len(src)<255
    return m,dict(sha=sha(s.encode()),delta=len(s.encode())-len(src),bytes=len(s.encode()))
def case(names,owner,labels,text,interpreted,wanted=None,*,reserve=1,remaining=7,choice=False,qty=1):
    return dict(names=names,owner=owner,labels=labels,text=text,parsed=interpreted,
        expected=interpreted if wanted is None else wanted,reserve=reserve,remaining=remaining,choice=choice,qty=qty)
def run(m,s):
    me=s['owner']
    names=s['names']
    tool='AskCustomer'
    schema=dict(type='object',properties={'MessageText':{'type':'string'}},required=['MessageText'])
    q='Choose '+', '.join(names)
    tools=[dict(function=dict(name=tool,parameters=schema))]
    view=dict(query=q,max_steps=32,tools=tools)
    h=m.Heron(dict(environment=dict(binding={},policy_view=view)))
    h.roles={'ask':tool,'refuse':'end','buy':'buy'}
    h.items=[m.Item(n,n,s['qty'] if i==me else 1,['finish: matte']) for i,n in enumerate(names,1)]
    h.brief={}
    h.msg_limit=1+s['reserve']
    h.msg_used=h.held=0
    h.process=[dict(when='order',step='Ask for my approval before ordering.',messages=1,reply=True)] if s['reserve'] else []
    if s['choice']:
        h.process.append(dict(when='choose',step='Ask me about '+s['labels'][0]+' for the '+names[me-1]+' separately.',messages=1,reply=True))
    h.ask_mode='lists'
    h.plan_order=[me]+[i for i in range(1,len(names)+1) if i!=me]
    h.set_lanes({i:s['labels'][:] if i==me else ['color','brand'] for i in h.plan_order})
    h.follow_up=[]
    h.env.step=h.max_steps-s['remaining']
    h.judges=lambda:[]
    h.think=hard_stop
    messages=[]
    def act(name,args):
        assert name==tool and not messages
        messages.append(args['MessageText'])
        h.env.step+=1
        h.msg_used+=1
        h.last_message=s['text']
        return dict(observation={'text':s['text']})
    h.act=act
    parsed=dict(needs=[target(n,need) for n,need in s['parsed']])
    reads=[]
    events(h,'hear',parsed,reads)
    before=[h.left(),h.msgs_free(),h.reserved(),h.choice_ready()]
    told=[]
    h.ask_next(told)
    after=[h.left(),h.msgs_free(),h.reserved(),h.choice_ready()]
    assert not [r for r in h.trace if r.get('kind')=='soft_crash']
    assert len(messages)==len(reads)==int(s['remaining']>6)
    if messages:assert names[me-1] in messages[0] and s['text'] in reads[0]['visible']
    assert h.msg_used==len(messages) and h.msg_limit-h.msg_used>=s['reserve']
    expected=sorted((n,'finish: matte') for n in range(1,len(names)+1))
    if messages:expected+=s['expected']
    live=sorted(h.needs_now())
    return dict(question=messages,before=before,after=after,reader_count=len(reads),live=live,
        correct=live==sorted(expected),miss=sorted(set(expected)-set(live)),extra=sorted(set(live)-set(expected)),
        changed=[(t['heard'],t['now']) for t in h.trace if t.get('kind')=='heard_letters'],
        done=sorted((n,sorted(k)) for n,k in h.field_done))
ca='capacity: at most 4 L'
cb='capacity: at least 4 L'
wh='width: at most 25 cm'
wl='width: at least 25 cm'
dl='depth: at least 25 cm'
dh='depth: at most 25 cm'
a=['flask','humidifier']
b=['drawer','oven']
c=['backpack','projector','fan']
p=['capacity','style']
w=['width','depth']
pl='power: at least 15 W'
ph='power: at most 15 W'
cases={
 'owners':case(a,1,p,'The flask has a maximum capacity of 4 L.\nThe humidifier must hold at least 4 L.',[(1,ca),(2,cb)]),
 'reverse':case(a,2,p,'For the humidifier I need a minimum capacity of 4 L.\nFor the flask I want at most 4 L.',[(1,ca),(2,cb)],reserve=0),
 'axes':case(b,2,w,'The oven has a maximum width of 25 cm.\nIts depth must be at least 25 cm.',[(2,wh),(2,dl)]),
 'axes-one-wrong':case(b,2,w,'The oven has a maximum width of 25 cm.\nIts depth must be at least 25 cm.',[(2,wh),(2,dh)],[(2,wh),(2,dl)]),
 'same-property-wrong':case(a,1,p,'The flask has a maximum capacity of 4 L.\nThe humidifier must hold at least 4 L.',[(1,ca),(2,ca)],[(1,ca),(2,cb)]),
 'mixed-cart':case(c,3,['power','color'],'For each fan the maximum power is 15 W.\nThe projector needs at least 15 W.',[(2,pl),(3,ph)],qty=2),
 'mixed-reverse':case(c,2,['power','color'],'The projector needs a minimum power of 15 W.\nThe fan must use at most 15 W.',[(3,ph),(2,pl)],choice=True),
 'same-direction':case(a,1,p,'The flask has a maximum capacity of 4 L.\nBoth products should hold at most 4 L.',[(1,cb),(2,cb)],[(1,ca),(2,ca)]),
 'repeat':case(b,1,w,'The drawer is 25 cm at most in width.\nThe drawer width must be at most 25 cm.',[(1,wl)],[(1,wh)]),
 'no-more-steps':case(a,1,p,'The flask has a maximum capacity of 4 L.\nThe humidifier must hold at least 4 L.',[(1,ca),(2,cb)],remaining=6),
 'wrong-owner':case(a,2,p,'The humidifier has a maximum capacity of 4 L.\nThe flask must hold at least 4 L.',[(1,ca),(2,cb)],[(1,cb),(2,ca)]),
 'negated':case(b,2,w,'There is no maximum width of 25 cm for the oven.\nI need at least 25 cm of width.',[(2,wh)],[(2,wl)]),
 'historical':case(b,2,w,'The old oven had a maximum width of 25 cm.\nThe new one must be at least 25 cm wide.',[(2,wh)],[(2,wl)]),
 'revision':case(a,1,p,'I first wanted a maximum capacity of 4 L for the flask.\nI changed my mind. Make that at least 4 L.',[(1,ca)],[(1,cb)]),
 'quoted':case(a,1,p,'The seller calls the flask “maximum capacity 4 L”.\nI need at least 4 L and can accept more.',[(1,ca)],[(1,cb)]),
 'other-named':case(a,1,p,'Unlike the humidifier, I need at least 4 L.\nThat is my flask requirement.',[(1,ca)],[(1,cb)]),
 'quoted-and-shared':case(a,1,p,'The advertisement lists the flask with maximum capacity of 4 L.\nThe humidifier must hold at least 4 L. Use that minimum for both products.',[(1,ca),(2,cb)],[(1,cb),(2,cb)]),
 'shared-floor':case(a,1,p,'The humidifier must hold at least 4 L.\nUse the same lower limit for both products.',[(1,ca),(2,cb)],[(1,cb),(2,cb)]),
 'implicit-reference':case(a,1,p,'For the flask use the same lower limit as for the humidifier.\nThe humidifier must hold at least 4 L.',[(1,ca),(2,cb)],[(1,cb),(2,cb)]),
 'name-both':case(a,2,p,'The flask and humidifier must hold at least 4 L.\nThe same minimum applies to both.',[(1,ca),(2,ca)],[(1,cb),(2,cb)]),
 'different-owner-property':case(a,1,p,'The flask has a maximum capacity of 4 L.\nThe humidifier has a minimum reservoir volume of at least 4 L.',[(1,ca),(2,'reservoir volume: at least 4 L')]),
 'same-owner-two-cues':case(b,1,w,'The drawer must have at least 25 cm of depth.\nThe drawer must have at least 25 cm of width.',[(1,wh),(1,dh)],[(1,wl),(1,dl)]),
 'other-unbound':case(a,1,p,'The flask must be no larger than the humidifier minimum.\nThe humidifier needs at least 4 L.',[(1,ca),(2,cb)]),
 'batch-labels':case(a,1,p,'Flask: maximum capacity of 4 L.\nHumidifier: at least 4 L.',[(1,ca),(2,cb)]),
 'same-labels':case(a,1,p,'Flask: use the same lower limit of 4 L as the humidifier.\nHumidifier: at least 4 L.',[(1,ca),(2,cb)],[(1,cb),(2,cb)]),
 'unit':case(a,1,p,'Give the flask a maximum capacity of 4 L.\nThe humidifier must hold at least 4 qt.',[(1,ca),(2,'capacity: at least 4 qt')]),
 'own-number':case(c,3,['power','color'],'The fan has a maximum power of 15 W.\nThe projector must supply at least 20 W.',[(3,ph),(2,'power: at least 20 W')]),
 'line-joined':case(b,2,w,'The oven has a maximum width of 25 cm. Its depth must be at least 25 cm.',[(2,wh),(2,dl)]),
 'exact':case(b,2,w,'For the oven, the width must be exactly 25 cm.\nIts depth must be at least 25 cm.',[(2,'width: 25 cm'),(2,dl)]),
 'strict':case(b,2,w,'The oven must be under 25 cm wide.\nIts depth must be at least 25 cm.',[(2,'width: under 25 cm'),(2,dl)]),
}
def run_all():
    results={}
    records={}
    for tag,src in zip(['v68','v69','dist'],inputs):
        arms=results[tag]={}
        for arm in (['base'] if tag=='v68' else rules):
            m,meta=load_build(src,arm)
            prior=trial(m)
            assert len(prior)==33
            if arm=='base':assert digest(prior)==expected_prior
            fresh={k:run(m,s) for k,s in cases.items()}
            meta['prior']=digest(prior)
            meta['fresh']=digest(fresh)
            arms[arm]=meta
            if arm in records:
                assert prior==records[arm][0] and fresh==records[arm][1]
            else: records[arm]=(prior,fresh)

    return results,records
builds,records=run_all()
def compare(rows,base,correct):
    ok={k for k,r in rows.items() if correct(r)}
    ok0={k for k,r in base.items() if correct(r)}
    return dict(correct=len(ok),total=len(rows),fixed=sorted(ok-ok0),lost=sorted(ok0-ok),wrong=sorted(set(rows)-ok))
summary={}
for arm,(prior,new) in records.items():
    before,original=records['base']
    for k,r in new.items():
        assert r['before'][1:3]==[1,cases[k]['reserve']],(k,r)
        assert r['after'][1:3]==[int(k=='no-more-steps'),cases[k]['reserve']],(k,r)
        for key in ('question','before','after','reader_count','done'):
            assert r[key]==original[k][key],(arm,k,key,r[key],original[k][key])
    for key in prior:
        if prior[key]['path']=='notice': assert prior[key]==before[key]
    summary[arm]=dict(prior=compare(prior,before,lambda r:r['first_wrong'] is None),
          extra=compare(new,original,lambda r:r['correct']),
          earlier_changed={k:{field:v['steps'][0][field] for field in ('live','difference','corrected')}
                           for k,v in prior.items() if v!=before[k]},
          fresh={k:({f:x for f,x in v.items() if arm=='base' or f in ('live','miss','extra','changed','correct')})
                 for k,v in new.items() if arm=='base' or v!=original[k]})
    print(arm,summary[arm]['prior'],summary[arm]['extra'],file=sys.stderr)
assert len(cases)==30 and sum(r['reader_count'] for r in original.values())==29
assert all('quoted-and-shared' in summary[a]['extra']['lost'] for a in ('owner','scope','foreign'))
assert [(r['prior']['correct'],r['extra']['correct']) for r in summary.values()]==[(20,16),(22,19),(22,18),(21,21)]
print(json.dumps(dict(builds=builds,rules=rules,fixtures=cases,arms=summary),sort_keys=True,separators=(',',':')))
PY
```
