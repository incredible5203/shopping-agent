import sys, copy
exec(open('t_tf6_rich_x1.py').read().split("print('##### X1 (agent_v1.py)')")[0])
m = hx1.load('new'); w = W1('stockout')
run1(m, w, M1(w, lambda q: x1_goals(q, True), only_bl=True))
wf = m._captured[-1]
print(summary(w, wf)); print('diags:', [d[:120] for d in wf.diagnostics[-8:]])
alt = [{'id': '4008658606009138692', 'sku': '4547174329-6', 'quantity': 1, 'item': '1'}]
print('feasible pink:', wf.feasible(alt), 'beige:', wf.feasible([{'id': '3704520688053462282', 'sku': '4547174329-3', 'quantity': 1, 'item': '1'}]))
