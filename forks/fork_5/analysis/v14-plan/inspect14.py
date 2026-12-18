from core14 import *
qs=read('../v13-plan/projection.json')
def run():
    data={}
    for c,t in base.inputs():
        k=c['task']
        if k not in qs:continue
        r=qs[k]
        for shop,i,act,obs in p.replay(c,t):
            if i!=r['turn']:continue
            menu=[dict(id=j,title=shop.by_id[j]['name'],qty=n,price=shop.by_id[j]['price']) for j,n in shop.cart.items()]
            data[k]=dict(message=r['message'],status=r['outcome'][prev.FINAL]['literal'],menu=menu)
            break
    return data
if __name__=='__main__':
    data=run()
    write('titles.json',data)
    for k,r in data.items():
        if len(r['menu'])==1 and r['status']=='held':
            v=r['menu'][0]
            if v['title'].casefold() in r['message'].casefold():print(v['qty'],v['title'][:45],'|',r['message'][:150])
