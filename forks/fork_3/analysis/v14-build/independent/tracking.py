"""One-variable follow-up to the changed tracking identifiers in the 36 fresh probes."""
import sys
import json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from postpin import NewPair, HERE, review
from scenarios import Case, YES

def variants():
    for form in ('equal','distinct','outer','inner','neither','unsorted'):
        for payable in ('same','higher'):
            yield Case(form+'_'+payable,'tp','buy' if payable=='same' else 'hold',reply=YES,
                       steps=25,bill='same',auto_close=False)

class Tracking(NewPair):
    def quote(self):
        quote=super().quote()
        if not self.asks: return quote
        inner=quote['result']
        if self.event=='equal': quote['request_id']=inner['request_id']
        if self.event in ('inner','neither'): quote.pop('request_id')
        if self.event in ('outer','neither'): inner.pop('request_id')
        if self.event=='unsorted': inner['current_cart']['lines'].reverse()
        if self.c.name.endswith('_higher'): quote['handling_fee']=.1
        return quote

    def invoke(self,p):
        data=super().invoke(p)
        if self.terminal=='buy' and self.c.name.endswith('_higher'): self.total+=.1
        return data

if __name__=='__main__':
    data=review(Path(sys.argv[1]),sys.argv[2],variants(),Tracking)
    (HERE/('tracking-'+sys.argv[2][:12]+'.json')).write_text(json.dumps(data,separators=(',',':'))+'\n')
