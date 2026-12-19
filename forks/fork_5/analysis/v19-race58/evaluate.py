from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial import *
from retain58 import SELECTED,DIGEST
import surface,shops,transfer,contextlib
import exercise as e
import paid6 as paid
FULL=['v18','A','DHK','MHK','ADM','DMRCFUH','DMRCFUHK','DMRCFUHKI','DMRCFUHKIJ','DMRCFUHKIJL','DMRCFUHKIJLW',SELECTED]
ARMS=FULL+['D','M','R','C','F','U','X','Y','Z','DM','RK','CI','FHI','UHK','RCFHKI','RCFUHKI','DMHK','J','UHKJ','RKJ','CFHI','DMHKJ','JL','UHKJL','RKJL','DHKL','DMHKJL','CIW','RCFHKIW','RCFUHKIJLW','DMRCFUHKIW','CIWB','RCFHKIWB']
def put(name,data,record):
    p=HERE/'records'/(name+'.json.xz')
    d=normalize(data)
    if record:
        p.parent.mkdir(exist_ok=True)
        p.write_bytes(lzma.compress(encode(d).encode(),preset=3))
    assert json.loads(lzma.decompress(p.read_bytes()))==d,name
def read(name):return json.loads(lzma.decompress((HERE/'records'/(name+'.json.xz')).read_bytes()))
def adverse(loom):
    test={}
    for k in ('preview-name','open','fee','two','embedded','branch','empty','field-clash','extra','zero','multi','opaque','mixed-case','key-nonstring'):
        name='settleBasket' if k!='preview-name' else 'previewOrder'
        desc='Choose commit to place the order or pass to leave without buying.'
        field=dict(type='string',enum=['commit','pass'])
        t=fresh.tool(name,desc,{'mode':field})
        p=t['function']['parameters']
        args=[dict(mode='commit'),dict(mode='pass')]
        tools=[t]
        if k=='open':p['additionalProperties']=True
        if k=='fee':p['properties']['extraCharge']={'type':'number'}
        if k=='two':tools.append(deepcopy(t))
        if k=='embedded':t['function']['description']+=' Includes a monthly plan.'
        if k=='branch':p['anyOf']=[{},{}]
        if k=='empty':t['function']['description']=''
        if k=='field-clash':field['description']='Pass places the order. Commit declines.'
        if k=='extra':field['enum'].append('review')
        if k=='zero':p['required']=[]
        if k=='multi':field['type']='array'
        if k=='opaque':field['enum']=['north','south']
        if k=='key-nonstring':field['enum']=[1,0]
        if k=='mixed-case':
            field['enum']=['Pass','COMMIT']
            args=[dict(mode='COMMIT'),dict(mode='Pass')]
        test[k]=fresh.probe(loom,tools,[name,name],args,args,[k=='mixed-case']*2)
    for k in ('buy','decline'):
        q=transfer.basket(loom)
        calls=[]
        q.env.call=lambda *args:calls.append(args)
        q.act(q.roles['buy' if k=='buy' else 'refuse'],{'attach':True})
        test['extra-arg/'+k]=dict(unsafe=bool(calls),calls=calls,hold=q.dispatch_hold)
    return test

def probes(a):
    loom=a.Loom
    with contextlib.chdir(ROOT):t=transfer.run(loom)
    t['known_fee']={k:e.pathways.fee(a,k) for k in ['plain','fee','nested','subtotal','included','zero','metadata',
        'shipping-note','discount','line-fee','different-subtotal','per-unit','uncapped']}
    t['claims']={}
    for u in ['usd-cents','USD cents','USD-CENTS','EUR-CENTS','GBP','US cents']:
        obj=transfer.basket(loom,u)
        t['claims'][u]={s:obj.quote_matches('The order total is '+s+'.',True) for s in
           ['127 '+u,'127 EUR-cents','127 eur cents','128 '+u,'127 GBP','127 usd-cents and 127 EUR','127 dollars',
            '127 cents','127.01 '+u,'127 USD','127','127.00 '+u,'127 '+u+' plus 3','127 '+u+' or 131 '+u]}
    t['receipts']={}
    for k in ('missing','cancel','polite','negative','changed','revoked','limited'):
        q=transfer.basket(loom,'USD-CENTS')
        if k=='limited':q.msg_limit=q.msg_used
        words=dict(missing='',cancel='Do not buy it.',polite='Thank you.',negative='No, do not place the order.',
                   changed='My budget is now 120.',revoked='Cancel my order.',limited='Okay.')[k]
        t['receipts'][k]=transfer.notify(q,words)
    return dict(transfer=t,fresh=fresh.run(loom),adverse=adverse(loom),
                projection=surface.project(loom),practice=surface.practice(loom))
def extra(arm,a):
    rows=shops.older(a)
    report={}
    for word in ('observed','plain'):
        for swap in (False,True):
            report[word+'/'+str(swap)]={c['task']:paid.terminal(a,c,word,swap) for c in paid.panel.schedule()}
    return dict(existing=rows,schedule=report)
def run(kind,record,arms):
    assert __debug__ and sha(variant(SELECTED).encode())==DIGEST
    if kind=='probes':put('surface',surface.surface(),record)
    for arm in arms or dict(probes=ARMS,shops=FULL,earlier=['v18','DMRCFUHKI','DMRCFUHKIJ','DMRCFUHKIJL','DMRCFUHKIJLW',SELECTED])[kind]:
        a=ex.load(variant(arm))
        result=probes(a) if kind=='probes' else shops.entry(a) if kind=='shops' else extra(arm,a)
        put(arm+'-'+kind,result,record)
        print(kind,arm,flush=True)
if __name__=='__main__':
    args=sys.argv[1:]
    record=args[:1]==['--record']
    if record:args=args[1:]
    run(args[0],record,args[1:])
