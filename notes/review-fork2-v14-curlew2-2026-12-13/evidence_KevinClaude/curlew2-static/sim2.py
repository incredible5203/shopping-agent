import sys, json
sys.argv=[sys.argv[0]]+sys.argv[1:]
exec(open('sim.py').read().split("files = dict")[0])
pairs = [a.split("=",1) for a in sys.argv[1:]]
I = {}
for k,p in pairs:
    try: I[k]=info(p)
    except Exception as e: print("fail",k,e)
for ref in ("curlew2","sasu_v8"):
    print("==", ref)
    a=I[ref]
    for k,b in I.items():
        if k==ref: continue
        e=set(a['h'])&set(b['h'])
        print(f"  {k:14s} exact-fn {len(e):4d}  J8={jac(a['sh'],b['sh']):.3f}  Jstr={jac(a['st'],b['st']):.3f}")
