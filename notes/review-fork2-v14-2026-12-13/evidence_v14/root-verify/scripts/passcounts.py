"""Independent pass counts per agent per race from problems.json.gz (verdict_status), by validator run."""
import sys, json, gzip, collections
for race, date in [(49,'2026-12-10'),(50,'2026-12-11'),(51,'2026-12-12')]:
    raw=f'/work/_tensor/oro/harvest/race{race}-{date}/raw'
    sel=json.load(open(raw+'/race-selection.json'))['agents']
    rows=[]
    for a in sel:
        doc=json.load(gzip.open(f"{raw}/race/{a['race_id']}/{a['agent_version_id']}/problems.json.gz"))['body']
        res=doc.get('generated_results') or doc.get('validator_results') or []
        per=[]
        for g in res:
            v=g['identity']['validator_hotkey'][:8]
            items=g['items']['items']
            vs=collections.Counter(it['verdict_status'] for it in items)
            per.append((v,len(items),vs))
        passed=sum(c.get('passed',0) for _,_,c in per)
        tot=sum(n for _,n,_ in per)
        rows.append((a['agent_name'],a.get('race_score'),a.get('race_rank'),passed,tot,[(v,n,dict(c)) for v,n,c in per]))
    rows.sort(key=lambda r:-r[3])
    print('race',race,'agents',len(rows))
    for r in rows:
        print('  %-14s score=%s rank=%s passed=%d/%d'%r[:5], [(v,c.get('passed',0)) for v,n,c in r[5]])
