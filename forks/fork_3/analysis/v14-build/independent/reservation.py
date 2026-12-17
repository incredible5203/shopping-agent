"""Follow-up to 5e09cdf69000. Change only the location and wording of a no-reservation guarantee."""
import sys
import json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from successor import FreshShop, HERE, review
from scenarios import Case, YES

def variants():
    for location in ('cart','detail'):
        for label in ('singular','plural','explicit'):
            for reply in ('',YES):
                yield Case(location+'_'+label+'_'+str(int(bool(reply))),'tp','hold',count=3,reply=reply,steps=21,auto_close=False)

class ChangingStock(FreshShop):
    def __init__(self,c):
        super().__init__(c)
        where,label,_=c.name.split('_')
        self.event='shortage'
        self.tools[2]['function']['description']=self.tools[2]['function']['description'].removesuffix(' No reservation or backorders.')
        self.tools[2 if where=='cart' else 1]['function']['description']+=' '+dict(
            singular='No reservation or backorders.',plural='No cart reservations or backorders.',
            explicit='Adding this product to the cart does not reserve stock. Backorders are prohibited.')[label]

if __name__=='__main__':
    data=review(Path(sys.argv[1]),sys.argv[2],variants(),ChangingStock)
    (HERE/('reservation-'+sys.argv[2][:12]+'.json')).write_text(json.dumps(data,separators=(',',':'))+'\n')
