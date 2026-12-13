"""Independent loader for race-52 bodies. python3 -I -B vload.py RAW OUT.pkl [agent names comma | all]"""
import json,gzip,glob,sys,re,pickle,collections
PID=re.compile(r'p-[0-9a-f]{12}')
WR=[('busabe','mupi'),('fobudu','lozo'),('pito','fuba'),('observation','refusal')]
def unwrap(o):
    if isinstance(o,dict) and len(o)==2:
        for a,b in WR:
            if a in o and b in o: return o[a], list(o[b] or [])
    return o, []
def parse_rec(s):
    d={}
    for part in str(s).split(' | '):
        k,_,v=part.partition(': ')
        d[k.strip()]=v.strip()
    return d
def recs(o):
    out=[]
    if isinstance(o,dict):
        for k in ('page_items','records','search_rows'):
            for x in o.get(k) or []:
                out.append(x if isinstance(x,dict) else parse_rec(x))
        v=o.get('value')
        if isinstance(v,str) and ('item_product_id:' in v or 'item_id:' in v): out.append(parse_rec(v))
        if 'ref_ref' in o: out.append(o)
    return out
def rid(r):
    for k in ('item_product_id','item_id','ref_ref'):
        if k in r and PID.fullmatch(str(r[k])): return r[k]
def main():
    raw,out=sys.argv[1],sys.argv[2]
    sel=json.load(open(raw+'/race-selection.json'))['agents']
    runs=[]; info={}
    for a in sel:
        doc=json.load(gzip.open(f"{raw}/race/{a['race_id']}/{a['agent_version_id']}/problems.json.gz"))
        for g in doc['body']['generated_results']:
            for it in g['items']['items']:
                eid=it['episode_result_id']
                p=f"{raw}/feedback/{eid[:2]}/{eid}.json.gz"
                try: b=json.load(gzip.open(p))['body']
                except FileNotFoundError: continue
                fam=b['family']; cart={}; seq=[]; msgs=[]; srch=[]; opens=[]; ends=[]; notes=[]; views=[]
                for st in b.get('interaction') or []:
                    s=st.get('step_index')
                    for c in st.get('calls') or []:
                        t=c.get('tool_name'); args=c.get('args') or {}; o0=c.get('observation'); o,nt=unwrap(o0)
                        for n in nt: notes.append((s,t,str(n)))
                        for r in recs(o):
                            q=rid(r)
                            if q:
                                d=info.setdefault((fam,q),{})
                                for k,v in r.items():
                                    if k not in d and v not in (None,''): d[k]=v
                        if t=='hold_item':
                            if isinstance(o,dict) and isinstance(o.get('contents_lines'),list):
                                cart={l['item_product_id']:int(l.get('line_count') or 0) for l in o['contents_lines'] if int(l.get('line_count') or 0)>0}
                                seq.append((s,'w',dict(cart),args))
                            else: seq.append((s,'err',dict(cart),args))
                        elif t=='HoldToBasket':
                            if isinstance(o,dict) and o.get('was_fine') is True:
                                cart={}
                                for pk in args.get('FullPicks') or []:
                                    qn=int(pk.get('QtyWanted') or 0)
                                    if qn>0: cart[pk['ChosenListingId']]=cart.get(pk['ChosenListingId'],0)+qn
                                seq.append((s,'w',dict(cart),args))
                            else: seq.append((s,'err',dict(cart),args))
                        elif t=='stash_to_basket':
                            if isinstance(o,dict) and isinstance(o.get('selection'),list):
                                cart={l['ref_ref']:int(l.get('item_pieces') or 0) for l in o['selection'] if int(l.get('item_pieces') or 0)>0}
                                seq.append((s,'w',dict(cart),args))
                            else: seq.append((s,'err',dict(cart),args))
                        elif t=='SummaryMyItems' and isinstance(o,dict) and isinstance(o.get('your_trolley'),list):
                            v={l['item_id']:int(l.get('qty_total') or 0) for l in o['your_trolley'] if int(l.get('qty_total') or 0)>0}
                            views.append((s,v,dict(cart)))
                        elif t=='summary_my_items' and isinstance(o,dict) and isinstance(o.get('selection'),list):
                            v={l['ref_ref']:int(l.get('item_pieces') or 0) for l in o['selection'] if int(l.get('item_pieces') or 0)>0}
                            views.append((s,v,dict(cart)))
                        if t in ('ask_shopper','BuyerSay','message'):
                            m=args.get('message') or args.get('ReplyMsg') or args.get('line') or ''
                            rep=o.get('value') if isinstance(o,dict) else None
                            if isinstance(o,dict) and 'error' in o: rep='ERROR:'+str(o['error'])
                            msgs.append((s,str(m),str(rep),nt))
                        elif t in ('query_listings','sift_inventory','ItemsQuery','listings_query','shelf_narrow'):
                            srch.append((s,t,args,[rid(r) for r in recs(o) if rid(r)]))
                        elif t in ('match_up_items','show_item','DataFullSpecs','ItemDescribe','OptionsLineUp','item_examine'):
                            ids=[x for x in PID.findall(json.dumps(args))]
                            got=[rid(r) for r in recs(o) if rid(r)]
                            opens.append((s,t,ids,got))
                        elif t in ('order_item','pass_request','TaskWrapUp','order_end'):
                            ends.append((s,t,args,o0))
                runs.append(dict(agent=a['agent_name'],task=b['task_id'],family=fam,val=it['validator_hotkey'][:6],eid=eid,
                    passed=bool(b.get('passed')),cat=b.get('failure_category'),term=b.get('termination_code'),steps=b.get('step_count'),
                    seq=seq,views=views,msgs=msgs,srch=srch,opens=opens,ends=ends,notes=notes,final=dict(cart),query=b.get('query')))
    pickle.dump({'runs':runs,'info':info},open(out,'wb'))
    print(len(runs))
main()
