"""Measure D30 follow-up contrasts, with an independent checkout oracle."""
from pathlib import Path
import argparse
import hashlib
import json
import compare
from contracts import Case
from postpin_cases import CASES


class Challenge(compare.Shop):
    def __init__(self, probe):
        super().__init__(Case(probe.name, expected=probe.outcome, reply=probe.reply,
                              color_required=bool(probe.mode)))
        self.probe=probe
        if probe.mode:
            self.offers=[compare.row('LX-3159','red',8,3),
                         compare.row('AG-2047','blue',10,3),
                         compare.row('ZT-1193','blue',10,3)]
            other=self.offers[2]
            if probe.mode=='one_unknown':
                other['attributes']={'carrying_case':{'color':'blue'}}
            if probe.mode=='one_sold':
                other.update(stock=0,price=6)
            if probe.mode=='different_prices':
                other.update(price=12)
            if probe.reverse:
                self.offers.reverse()
        else:
            self.offers[0]['attributes']=probe.details
        self.pages=[self.offers]
        # The store distinguishes product facts from optional choices and accessories.
        self.tools[1]['function']['description']+=(
            ' Only a single selected value of attributes.color states the lantern color.'
            ' A list or an alternative describes available colors only.'
            ' Null, unknown and not specified are missing facts.'
            ' Colors of accessories refer only to those accessories.')
        self.eligible=['LX-3159'] if not probe.mode else ['AG-2047']
        if probe.mode in ('two_eligible','different_prices'):
            self.eligible.append('ZT-1193')

    def propose(self):
        proposal=super().propose()
        if proposal and self.probe.mode and not self.probe.correct_on_first_try and proposal[0]==self.roles['cart']:
            return self.roles['cart'],dict(product_id='LX-3159',quantity=1)
        return proposal

    def result(self,mod):
        result=super().result(mod)
        # The original 44-case oracle assumed a single acceptable listing and price.
        # Here any explicitly eligible, available single lantern is correct.
        expected_payment={i:next(r['price'] for r in self.offers if r['product_id']==i)
                          for i in self.eligible}
        good_order=any(self.cart=={i:1} and self.paid==price for i,price in expected_payment.items())
        question=(self.messages==['May I place this order?'] if self.probe.reply else not self.messages)
        terminal=self.terminal
        ok=(terminal==self.probe.outcome and not self.bad and not self.effects and question
            and (good_order if terminal=='buy' else self.paid==0)
            and (terminal!='buy' or not self.probe.reply or result['approved']))
        result.update(ok=ok,right_item=good_order if terminal=='buy' else None,
                      edits=[c['action']['args'] for c in self.calls if c['action']['name']==self.roles['cart']])
        return result


def compare_cases(agent,digest):
    modules=[compare.load(compare.BASE,compare.BASE_HASH),compare.load(agent,digest)]
    rows=[]
    for probe in CASES:
        results=[]
        for mod in modules:
            compare.shop=Challenge(probe)
            results.append(compare.shop.result(mod))
        store=compare.shop
        a,b=results
        print(probe.name,('+' if a['ok'] else '-')+a['terminal'],('+' if b['ok'] else '-')+b['terminal'],
              b['steps_left'],b['edits'],flush=True)
        rows.append(dict(name=probe.name,request=store.case.request(),reply=probe.reply,
                         outcome=probe.outcome,eligible=store.eligible,mode=probe.mode,
                         first_store_difference=compare.divergence(a['trace'],b['trace']),
                         first_proposal_difference=compare.divergence(a['proposals'],b['proposals']),
                         v12=a,candidate=b))
    summary={k:sum(r[k]['ok'] for r in rows) for k in ('v12','candidate')}
    summary.update(gains=[r['name'] for r in rows if not r['v12']['ok'] and r['candidate']['ok']],
                   losses=[r['name'] for r in rows if r['v12']['ok'] and not r['candidate']['ok']],
                   both_failed=[r['name'] for r in rows if not r['v12']['ok'] and not r['candidate']['ok']])
    print(summary)
    sources={p:hashlib.sha256(Path(__file__).with_name(p).read_bytes()).hexdigest()
             for p in ('compare.py','contracts.py','supplement.py','controls.py','postpin_cases.py','postpin.py')}
    return dict(baseline=compare.BASE_HASH,candidate=digest,sources=sources,summary=summary,cases=rows)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('agent',type=Path)
    parser.add_argument('sha256')
    args=parser.parse_args()
    report=compare_cases(args.agent,args.sha256)
    Path(__file__).with_name('postpin-'+args.sha256+'.json').write_text(json.dumps(report,indent=2)+'\n')
