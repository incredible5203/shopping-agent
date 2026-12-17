"""Offline v2 planning experiment on the unchanged A-F build. Run from private/oro."""
from contextlib import contextmanager
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
BASE = HERE.parent / 'v1-build'
if not BASE.is_dir():
    BASE = Path('forks/fork_4/analysis/v1-build').resolve()
sys.path.insert(0, str(BASE))
import interview as iv
import experiment_g as g
from offline import check, load

PIN = '1667a461cc897cc57cf0a4e6cfd0ada4babad95a765090eee09068a4d3105a75'
CATALOGS = [
    (g.KEYS, g.VALUES),
    (['finish', 'shape', 'handle', 'texture'],
     [['matte','round','loop','smooth'], ['satin','tapered','angular','ribbed'], ['gloss','oval','bent','pebbled']]),
    (['pattern','glaze','texture','material'],
     [['waves','clear','woven','clay'], ['stripes','soft','rough','porcelain'], ['tartan','metallic','flat','stoneware']]),
]


@contextmanager
def alternative(a, arm):
    """Reuse G's evidence rule but keep F's visible topics and order in the append arm."""
    original, select = a.Heron.lanes_in_order, a.Heron.next_ask
    assert 'lanes_in_order' not in a.Heron.__dict__ and 'next_ask' not in a.Heron.__dict__

    def note(q, lanes, table, hinted, plan):
        ordered = original(q, lanes, table, hinted, plan)
        q.extra_topic = None
        if q.msg_limit == 1 and not q.msg_used and q.listing and not q.process:
            copy = {k:list(v) for k,v in ordered.items()}
            proposed = g.tie_break(a, lambda *args: copy)(q,lanes,table,hinted,plan)
            if ordered != proposed:
                q.extra_topic = proposed[1][0]
        return ordered

    def append(q, *args):
        n, labels = select(q, *args)
        extra = getattr(q, 'extra_topic', None)
        if (n == 1 and q.listing and len(labels) >= 2 and extra and extra not in labels
                and not q.msg_used and not q.process and not q.told_about(n, extra)):
            expanded = labels + [extra]
            if q.fit_ask(n,expanded,False)[0] == expanded:
                return n,expanded
        return n,labels

    if arm == 'G':
        a.Heron.lanes_in_order = g.tie_break(a,original)
    elif arm == 'append':
        a.Heron.lanes_in_order, a.Heron.next_ask = note, append
    else:
        assert arm == 'F'
    try:
        yield
    finally:
        if arm != 'F':
            del a.Heron.lanes_in_order
        if arm == 'append':
            del a.Heron.next_ask
        assert a.Heron.lanes_in_order is original and a.Heron.next_ask is select


class CatalogShop(g.Shop):
    """Only the reply policy changes between each pair of width controls."""
    def __init__(self,a,keys,values,target,policy):
        super().__init__(a,target,keys[-1],'')
        self.keys, self.policy, self.crowded = keys,policy,False
        for row, specs in zip(self.rows,values,strict=True):
            row['attributes'] = dict(zip(keys,specs))
        self.actual = self.rows[1]['attributes'][target]

    def model(self,body):
        prompt = body['messages'][0]['content']
        if isinstance(prompt,list):
            prompt = ' '.join(x['text'] for x in prompt)
        if 'ATTRIBUTE KEYS SEEN:' in prompt:
            return dict(content=json.dumps(dict(ask=[dict(item=1,label=k,hint='') for k in self.keys])))
        if prompt.startswith(self.a.HEAR) and self.crowded:
            return dict(content=json.dumps(dict(needs=[],free=[],drop=[],crowded=[1])))
        return super().model(body)

    def respond(self,path,body):
        reply = super().respond(path,body)
        if path == '/environment/call' and body['action']['name'] == 'ask':
            count = sum(bool(re.search(r'\b'+re.escape(k)+r'\b',self.messages[-1])) for k in self.keys)
            if self.policy == 'up_to_three' and count > 3:
                self.crowded, self.revealed = True, False
                reply.data['observation'] = dict(reply='Please ask about one property at a time.')
        return reply


def contrast(rows,arm):
    gains, losses = [], []
    for row in rows:
        prior, new = row['F']['simulated_pass'], row[arm]['simulated_pass']
        if prior != new:
            (gains if new else losses).append(row['case'])
    return dict(passed=sum(r[arm]['simulated_pass'] for r in rows),
                baseline=sum(r['F']['simulated_pass'] for r in rows), n=len(rows),
                gains=gains,losses=losses,
                model_requests=sum(r[arm]['models'] for r in rows),
                store_actions=sum(len(r[arm]['actions']) for r in rows))


def original_controls(a):
    earlier = g.experiment(a)
    assert earlier == json.loads((BASE/'out/experiment_g.json').read_bytes())
    rows = earlier['trials']
    with alternative(a,'append'):
        for row, (case,target,context,control) in zip(rows,g.TRIALS,strict=True):
            assert row['case']==case
            row['append']=g.Shop(a,target,context,control).run()
            if control or case in ('no_signal','tie','already_bundled'):
                assert row['F']['simulated_pass']==row['append']['simulated_pass']
                if case != 'already_bundled':
                    assert row['F']==row['append']
    return rows


def interviews(a):
    audit = iv.audit
    trials = [audit.Episode(a,k,2) for k in audit.FIRST]
    trials += [audit.Episode(a,'unclear',2,max_length=62)]
    trials += [audit.Episode(a,k,2,pair=True) for k in ('unclear','crowded','both')]
    trials += [audit.Episode(a,'unclear',2,pair=True,reclassify=True)]
    trials += [audit.Episode(a,'both',3,k) for k in ('split','grouped')]
    with alternative(a,'append'):
        fresh = [iv.public(a,t,True) for t in trials]
        components = iv.components(a)
    recorded = json.loads((BASE/'out/interview.json').read_bytes())
    assert recorded['source_sha256']==PIN
    assert fresh==recorded['episodes'] and json.loads(json.dumps(components))==recorded['components']
    return dict(full=len(fresh),components=len(components), identical_to_v1=True)


def experiment(a):
    original=original_controls(a)
    panels = {}
    for mode in ('cooperative','up_to_three','message_limit'):
        rows=[]
        for i,(keys,values) in enumerate(CATALOGS):
            for target in keys:
                row=dict(case=f'{i+1}/{target}')
                for arm in ('F','G','append'):
                    shop=CatalogShop(a,keys,values,target,mode)
                    keep=check.tool
                    def limited(name,**types):
                        tool=keep(name,**types)
                        if name=='ask':
                            tool['function']['parameters']['properties']['message']['maxLength']=len(
                                f'What {keys[0]}, {keys[1]} or {keys[2]} would you like for the mug?')
                        return tool
                    try:
                        if mode=='message_limit':
                            check.tool=limited
                        with alternative(a,arm):
                            r=shop.run()
                            row[arm]=dict(r,crowded=shop.crowded)
                    finally:
                        check.tool=keep
                assert all(row[k]['models']==row['F']['models'] and row[k]['actions']==row['F']['actions']
                           for k in ('G','append'))
                if mode=='message_limit':
                    assert row['F']==row['append']
                rows.append(row)
        panels[mode]=dict(append=contrast(rows,'append'),G=contrast(rows,'G'),rows=rows)
    return dict(sha256=a.source_digest, scope=[
        'Three synthetic single-item catalogs. The first reuses the G catalog. Each has four equally informative attributes, one visible contextual mention, one message, and four hidden reply targets.',
        'Scripted replies and costs. The width-sensitive shopper asks to slow down only above three topics. This is a stress assumption, not an observed threshold.',
        'The message-limit arm accepts the unmodified three-topic question and has no room for an additional label. Unchanged action counts cannot prove unchanged token usage or live prices.',
        'The eight prior controls and catalog panels overlap. Never add their pass counts or interpret uniform targets as race frequencies.'],
        archived=dict(append=contrast(original,'append'),G=contrast(original,'G'),rows=original),
        interview_preservation=interviews(a), panels=panels)


if __name__=='__main__':
    source = BASE.parents[1]/'dist/agent.py'
    assert sha256(source.read_bytes()).hexdigest()==PIN and __debug__
    a=load(source)
    a.time=g.Clock()
    print(json.dumps(experiment(a),indent=2))
