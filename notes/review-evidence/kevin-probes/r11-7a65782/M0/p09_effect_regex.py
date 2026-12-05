"""CandidateTable.effect() classifies tools by description regex; a misclassified read raises in call()."""
import sys, importlib.util
sys.path.insert(0,'/work/_tensor/oro/public/oro')
spec=importlib.util.spec_from_file_location('m0','/work/_tensor/oro/private/oro/miners/02_multi_optimizer/agent.py'); m=importlib.util.module_from_spec(spec); sys.modules['m0']=m; spec.loader.exec_module(m)
cases=[('search','read','Full-text search the catalog. Returns up to 10 products.'),
 ('search','read','Search products by keyword; each hit has an add-to-cart button id.'),
 ('view','read','View one product, raw product facts, and its variants. Check this before you place an order.'),
 ('inspect_stock','read','Check the CURRENT stock and price of a specific variant. Use this to verify before ordering.'),
 ('inspect_cart','read','Show what you have set aside in the cart.'),
 ('view_cart','read','View the cart. Items you update in the cart appear here.'),
 ('get_reviews','read','Read reviews that other customers wrote, so you can tell the shopper about quality.'),
 ('shipping_quote','read','Compute shipping to the user address and tell you the final total.'),
 ('policy','read','Read the store return policy that applies to the customer.'),
 ('checkout','terminal','Checkout the cart and end the episode.'),
 ('message','message','Send a short message to the shopper.'),
 ('ask','message','Message the shopper; the reply is the result.')]
t=m.CandidateTable.__new__(m.CandidateTable); t.actions=[]
for name,expected,desc in cases:
    t.tools={name:{'name':name,'description':desc,'parameters':{'type':'object','properties':{}}}}
    got=t.effect({'tool':name,'args':{}})
    print(f"{'OK ' if got==expected else 'BAD'} {name:15s} expected={expected:9s} got={got:14s} | {desc}")
