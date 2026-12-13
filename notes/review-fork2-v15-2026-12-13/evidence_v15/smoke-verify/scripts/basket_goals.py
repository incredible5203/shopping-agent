import json, glob
E='/work/_tensor/oro/private/oro/forks/fork_2/eval/'
def rows(run):
    return {json.loads(l)['task']:json.loads(l) for l in open(glob.glob(E+run+'*')[0]+'/episodes.jsonl')}
def score(r):
    d=r['verdict']['details'][0]
    parts=d.get('parts') or []
    return sum(p['category']=='correct' for p in parts), sum(p['category']=='unjudged' for p in parts), bool(d.get('declined'))
sets=[('v9 run55',['run55'],None),('v8 run56',['run56'],None),('v10 run58',['run58'],None),('v10 run60',['run60'],None),('v11 run63',['run63'],None),('v12 run65',['run65'],None),('v13 run67',['run67'],None),('v14 run69+71',['run69'],'run71'),('v15 run73',['run73'],None)]
for name, base, rerun in sets:
    R=rows(base[0])
    if rerun:
        R.update(rows(rerun))
    tot=[0,0,0]; per={}
    for t,r in sorted(R.items()):
        c,u,d=score(r); tot[0]+=c; tot[1]+=u; tot[2]+=d; per[t[:12]]=(c,u,'D' if d else '')
    print(name, 'baskets', len(R), 'correct goals', tot[0], 'unjudged', tot[1], 'declined baskets', tot[2], per)
