import sys, time, copy
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
exec(open('s4_prompt_size.py').read().split("print('INSTRUCTIONS")[0])
t=time.perf_counter(); [copy.deepcopy(wf) for _ in range(10)]; d=(time.perf_counter()-t)/10
print('deepcopy(workflow) after 30 TF5 steps: %.1f ms; listings=%d documents=%d' % (d*1000, len(wf.listings), len(wf.documents)))
cands=[{'tool':'view','args':{'product_id':k[0]}} for k in list(wf.listings)[:4]]
prop={'next':{'tool':'inspect_cart','args':{}},'next_candidates':cands}
t=time.perf_counter(); wf2=copy.deepcopy(wf); wf2.install(prop); a=wf2.choose_action(prop); print('install+choose_action with 4 candidates: %.1f ms' % ((time.perf_counter()-t)*1000))
