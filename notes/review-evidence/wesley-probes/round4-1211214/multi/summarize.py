import sys,json
txt=sys.stdin.read()
for block in txt.split('='*100)[1:]:
    title,_,body=block.strip().partition('\n')
    try:
        d=json.loads(body)
    except Exception:
        print(title); print(body[:2000]); continue
    print(title); print('  finished',d['finished'],'purchases',d['purchases'],'declines',d['declines'],'steps',d['env_steps'],'model_calls',d['model_calls'],d['purposes'],d['models']); print('  actions',d['actions']); print('  messages',d['messages']); print('  stop',[ (e.get('event'),e.get('reason'),e.get('error_class'),e.get('reason_code')) for e in d['stop_events']], d['escaped_exception'])
    for k in d:
        if k not in ('finished','purchases','declines','env_steps','model_calls','purposes','models','actions','messages','stop_events','escaped_exception'):
            print('  ',k,json.dumps(d[k])[:600])
