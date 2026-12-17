"""Measure proposed substitutions at the last unchanged decision in two recordings."""
from pathlib import Path
import json
import os
import sys
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
from anatomy12 import ARM, v
import history8 as h


def trial(mode):
    if mode in ('base',ARM):
        return v.write(mode)
    text=v.base()
    anchor='    if not now or verdict is False:\n'
    assert text.count(anchor)==1
    # Proposal only. The tool schema, line quantities and actual edit parser stay fixed.
    extra="""    if (len(now)==len(self.items)==1 and self.brief.get('pick')=='cheapest' and not self.bound
        and len(calls)==2 and self.basket_ok() and self.states_needs(now[0],1)):
      edits=self.reply_moves(calls,cart)
      if len(edits)==2 and len({c for c,i,off in edits})==2:
        old=now[0]
        adds=[i for c,i,off in edits if i!=old and not off]
        if len(adds)==1 and any(i==old and off for c,i,off in edits):
          new=adds[0]
          p,q=self.price_of(old),self.price_of(new)
          if (old in self.full and new in self.full and self.same_item(old,new) and self.states_needs(new,1)
              and p is not None and q is not None and p<q and CONDITION):
            return {c:'Review the cheaper line before substituting.' for c,i,off in edits}
"""
    conditions={'both':'verdict is False and self.verdicts.get(self.check_key([new])) is False',
                'either':'verdict is not True and self.verdicts.get(self.check_key([new])) is not True',
                'positive':'verdict is True and self.same_stated(old,new,1)'}
    text=text.replace(anchor,extra.replace('CONDITION',conditions[mode])+anchor)
    off="off = self.edit_kind(cart,args)=='remove'"
    assert text.count(off)==1
    text=text.replace(off,off+""" or any(val=='discard' and k in ('change','action','operation','verb','verb_type')
        and sorted(spec.get(k,{}).get('enum',[]))==['discard','plus'] for k,val in args.items())""")
    path=v.LAB/('replace-'+mode+'.py')
    path.write_text(text)
    return path


def stress(a):
    # A prior negative review on both options is not evidence that the first now fits.
    # These are preservation cases. Do not prescribe keeping either line.
    rows={}
    original=a.Heron.notation_swap
    def negative(q,calls):
        for sku in q.rows:
            q.verdicts[q.check_key([sku])]=False
        return original(q,calls)
    with patch.object(a.Heron,'notation_swap',negative):
        for field in ('category','department'):
            for case in ('review_failed','packaging','different_kind','opposite','finish_conflict','unknown_terms'):
                result=h.api['run'](a,field,case)
                rows[field+'/'+case]=dict(held=len(result['held']),classified_remove=result['classified_remove'])
    return rows


def run(paid):
    os.environ['REPLICA_SHOPPER_SEED']='0'
    folder=paid/'smoke-single-v2-s0'
    receipts=[json.loads(line) for line in (folder/'calls.jsonl').read_text().splitlines()]
    old=h.decisions(v.write('base'))
    report={}
    for mode in ('base','both','either','positive',ARM):
        path=trial(mode)
        a=h.p.tape.load(path)
        adverse=stress(a)
        items=[]
        h.p.tag(a,items)
        episodes={}
        for task,label in h.p.TARGETS.items():
            world=v.c.read(next((folder/'worlds').glob('*-'+task+'.json')))
            rows=[r for r in receipts if r['episode'].endswith(':'+task)]
            items.clear()
            record=h.p.tape.run(a,world,rows)
            episodes[label]=dict(record=record,proposals=items.copy())
        report[mode]=dict(**v.c.info(path.read_text()),episodes=episodes,adverse=adverse,groups=h.compare(path,old))
        print(mode,[[x['held'] for x in e['proposals']] for e in episodes.values()],file=sys.stderr,flush=True)
    for k in ('episodes','adverse','groups'):
        assert report['base'][k]==report[ARM][k]
    assert report['base']['episodes']==v.c.read(v.HERE.parent/'v11-plan/out/reversals.json')['PAEDV-control']['examples']
    return report


if __name__=='__main__':
    print(json.dumps(run(Path(sys.argv[1]).resolve()),sort_keys=True,indent=2))
