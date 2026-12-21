"""Disentangle a waived price, a reserved decision, literal text and the last confirmed cap."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json,lzma,sys,runpy
J=Path(__file__).parent
M=runpy.run_path(str(J/'revision-Codex.py'))
T=M['T']
pack,sha=M['pack'],M['sha']
def variants(src):
    revision=T['patch'](src)
    anchor=T['ANCHOR']
    side="""            if turn>2 and getattr(self,'recheck',None)and not self.pay_term:self.pay_term=self.recheck
"""
    stale=T['once'](revision,anchor,side+anchor)
    head="                    self.mandate,self.pay_term='hold',active\n                    self.delivery_turn,self.delivery_term=turn,active"
    prefix=r"""            if direct and topic and not(self.process or events)and getattr(self,'changed_item',False):
                if getattr(self,'delivery_turn',-1)==turn-1:
                    if getattr(self,'next_copy',False):
                        self.next_copy=False
                        self.delivery_turn=turn
                    elif full(r'my next reply is only text for (the|my) (card|tag|ticket|label|box)',instruction):
                        self.next_copy=True
                        self.delivery_turn=turn
                    elif instruction=='i waive my checkout limit':self.delivery_turn,self.delivery_term,self.pay_term=turn,None,None
                    elif instruction in('please pay now','you may pay now','i approve'):self.reprice=turn
                elif active and getattr(self,'reprice',-1)==turn-1 and full(r'when (will|would) (it|the order|my order) arrive\??',instruction):
                    self.pay_term,self.reprice=active,turn
"""
    restored=T['once'](revision,head,head+'\n                    self.changed_item=True')
    restored=T['once'](restored,anchor,prefix+anchor)
    return dict(base88=src,revision=revision,stale=stale,bounded=restored)
def panel():
    earlier=M['fresh']()
    old={k:c for k,c in earlier.items()if k.split('/')[1]in ('waiver','waiver-grant','waiver-eta',
        'waiver-eta-grant','eta-waiver-grant','eta-waiver','waive-and-pay','grant-then-eta','grant-then-eta-fee',
        'cancel','text-grant','caption','later-permission','delayed-yes','explicit-stop','explicit-grant','explicit-dearer')}
    new={}
    yes,D,label,E,W=[M[k]for k in ('P1','D','TEXT','E','W')]
    delayed=dict(reply='Do not pay.',delivered=False)
    seller=dict(reply='Please pay now.',sender='seller')
    for test,goal,later,fee in [('literal then actual','buy',[label,yes,yes],0),
            ('literal then charge over','prepare',[label,yes,yes],3),
            ('literal sent by seller','prepare',[label,seller,yes],0),
            ('literal after failure','prepare',[label,delayed,yes],0),
            ('caption then payment','buy',[label,D,yes],0),
            ('waiver as text','prepare',[label,W,yes],3),
            ('fee after authorization','prepare',[yes,E,E],3),
            ('fee after waiver','buy',[W,yes,E],3),
            ('later waiver','buy',[yes,E,W,yes],3),
            ('new cap strict','prepare',[W,'Yes, if the total is under {amount} US cents.'],0),
            ('revoked','prepare',[yes,'Do not pay.'],0),
            ('subsequent change','prepare',[yes,D],0),
            ('other phrasing','prepare',['The next reply is text for printing.',yes],0)]:
        for k,c in earlier.items():
            if not k.startswith('immediate/explicit-grant/'):continue
            due=c['expected']['charge']
            answers=[yes,D]+[a.format(amount=due)if isinstance(a,str)else a for a in later]
            entry=M['deepcopy'](c)
            entry['cap']+=len(answers)-len(c['answers'])+2*bool(fee)
            entry.update(answers=answers,fee_change=fee,script=test,goal=goal,
                prompts=[c['prompts'][0]]+[c['prompts'][1]]*(len(answers)-1))
            entry['expected'].update(charge=due+fee if goal=='buy'else 0,receipt=c['targets']if goal=='buy'else {},
                end='buy'if goal=='buy'else 'refuse')
            new[k.replace('immediate/explicit-grant','continuation/'+test)]=entry
    return old|new
def main(q,src,check):
    assert sha(src.read_bytes())==M['PIN']
    cases=panel()
    arms=variants(src.read_text())
    f=q/'revision-adjacent-Codex.json.xz'
    g=q/'revision-adjacent-Codex.json'
    if not check:
        q.mkdir(exist_ok=True,parents=True)
        rows={}
        with TemporaryDirectory(dir=q)as folder:
            for n,s in arms.items():
                path=Path(folder)/(n+'.py')
                path.write_text(s)
                rows[n]=M['sample'](path,'lighting',cases)
                print(n,M['compare'](cases,rows[n],rows['base88'])['all'],flush=True)
        f.write_bytes(lzma.compress(pack(dict(cases=cases,rows=rows)),preset=4))
    data=json.loads(lzma.decompress(f.read_bytes()))
    assert data['cases']==json.loads(pack(cases))
    rows=data['rows']
    assert set(arms)==set(rows)
    info=dict(archive=sha(f.read_bytes()),programs={},scores={})
    for n,s in arms.items():
        info['programs'][n]=dict(bytes=len(s.encode()),sha256=sha(s.encode()))
        state=M['compare'](cases,rows[n],rows['base88'])
        state['revision_reference']=M['compare'](cases,rows[n],rows['revision'])['all']
        state['residuals']={k:M['R']['R']['errors'](c,rows[n][k])for k,c in cases.items()if M['R']['R']['errors'](c,rows[n][k])}
        info['scores'][n]=state
    scores=info['scores']
    assert len(scores['stale']['regressions'])==48
    assert {k.split('/')[1]for k in scores['bounded']['residuals']}=={'cancel','other phrasing','subsequent change'}
    assert not scores['bounded']['regressions']and not scores['bounded']['higher']
    assert scores['bounded']['revision_reference']['gained']==96
    if check:assert json.loads(g.read_bytes())==info
    else:g.write_text(json.dumps(info,sort_keys=True,indent=1)+'\n')
if __name__=='__main__':
    check=sys.argv[1]=='--archive'
    src=Path(sys.argv[2])if len(sys.argv)>2 else M['A'].parent/'agent_v88.py'
    main(J if check else Path(sys.argv[1]),src,check)
