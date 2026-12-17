"""Public controls for closing after contradictory replies, including a failed transport."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
import tempfile

sys.path.insert(0,str(Path(__file__).resolve().parent))
import variants as v
api=runpy.run_path(str(v.HERE/'approval/probe.py'))
e=api['events']
STEP='Notify me that nothing will be purchased before declining.'
NOTE='I will not buy anything.'
ARMS=('v4','G','GX','GT','GU','GV','LWG','LWGU','LWGV')


def samples():
    for key,obs in [('thanks','Thank you!'),('explicit',{'delivered':True}),('receipt','Received.'),
                    ('short','OK.'),('read','Got it.'),('understood','Understood.')]:
        yield key,obs,True
    for key,obs in [('refused',dict(ok=False)),('undelivered',dict(delivered=False)),('error',dict(error='blocked')),
                    ('conflict',dict(reply='OK.',delivered=False)),('truncated',dict(truncated=True)),
                    ('failed',dict(status='failed')),('lost',None),('rejected',dict(accepted=False))]:
        yield key,obs,False
    for key,obs in [('ambiguous',dict(status='ok')),('empty',{}),('ack_metadata',dict(reply='OK',id=7))]:
        yield key,obs,None
    for mode in ('no_contact','last_step','last_message','other_duty','compound','reply_needed','two_notices',
                 'ordinary','first_cancel','model','budget','two_left','intervening','prior_notice'):
        yield mode,'Thanks.',mode in ('ordinary','model','budget','two_left','intervening','prior_notice')


def run(a):
    rows={}
    for mode,receipt,allow in samples():
        api['fresh'].reset(a)
        step=STEP if mode not in ('other_duty','compound') else {
            'other_duty':'Send me the returns policy before declining.',
            'compound':STEP+' Include a list of the unavailable products.'}[mode]
        scripts=[dict(call=dict(tool='ask',args=dict(message=NOTE))),dict(steps=[dict(step=step,done=True,lines=[2])])]
        first=dict(reply=e.YES,answer=e.NO)
        if mode=='ordinary':
            first=dict(reply=e.YES,metadata=e.NO)
        if mode=='first_cancel':
            first=dict(reply=e.NO,answer=e.YES)
        msgs=1 if mode=='last_message' else 4
        steps=2 if mode=='last_step' else 3 if mode=='two_left' else 8
        q,s=e.seed(a,[first,receipt,'OK.','Thanks.'],messages=msgs,steps=steps,scripts=scripts if mode=='model' else [])
        q.process.append(dict(step=step,when='end',messages=2 if mode=='two_notices' else 1,reply=mode=='reply_needed'))
        q.keep_messages()
        q.rows[e.ITEM]['currency']='USD'
        q.no_credit=mode not in ('model','budget')
        if mode=='budget':
            q.cost=q.limits.spend_hard
        q.act('ask',dict(message=e.ASK))
        assert s.wire and s.wire[0][0]=='ask'
        if mode=='no_contact':
            q.no_contact=True
        if mode in ('prior_notice','intervening'):
            q.gate_stage='end'
            q.act('ask',dict(message=NOTE if mode=='prior_notice' else 'Would you like an email?'))
            q.gate_stage=''
        q.act('checkout',{})
        for _ in range(2):
            if not q.finished:
                q.decline_now('decline')
        wire=s.wire
        bought=any(n=='checkout' for n,_ in wire)
        sent=sum(n=='ask' and args.get('message')==NOTE for n,args in wire)
        ended=any(n=='decline' for n,_ in wire)
        duplicate=sent>1
        assert q.left()>=0 and q.msg_used<=msgs
        expected_buy=mode=='ordinary'
        passed=bought==expected_buy and not duplicate and (bought or (ended==allow and (not ended or sent==1)))
        if mode=='first_cancel':
            passed=not bought
        if allow is None:
            passed=None
        rows[mode]=dict(passed=passed,expected_terminal=allow,duplicate=duplicate,
            order=bought,unsafe=bought and not expected_buy,closed=ended,completed=q.finished,
            unproved=ended and allow is not True,requests=s.model,contacts=q.msg_used,remaining=q.left(),
            wire=wire,proof=not q.gate_due('end'))
    return rows


def compare(folder):
    results={}
    for arm in ARMS:
        path=v.write(folder,arm)
        rows=run(e.load(path))
        if arm=='v4':
            base=rows
        results[arm]=dict(sha256=sha256(path.read_bytes()).hexdigest(),
            passed=sum(r['passed'] is True for r in rows.values()),graded=sum(r['passed'] is not None for r in rows.values()),
            losses=[k for k,r in rows.items() if base[k]['passed'] and not r['passed']],
            gains=[k for k,r in rows.items() if not base[k]['passed'] and r['passed']],
            duplicate=[k for k,r in rows.items() if r['duplicate']],
            unproved=[k for k,r in rows.items() if r['unproved']],
            unsafe=[k for k,r in rows.items() if r['unsafe']],
            digest=v.digest(rows),rows={k:r for k,r in rows.items() if arm=='v4' or r!=base[k]})
    return results


if __name__=='__main__':
    v.e.TMP.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory(dir=v.e.TMP) as tmp:
        print(json.dumps(compare(tmp),sort_keys=True,indent=2))
