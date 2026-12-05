"""M0 effect(): new principal-clause anchoring vs v14 on ordinary paraphrased tool descriptions."""
import sys, importlib.util
sys.path.insert(0,'/work/_tensor/oro/public/oro')
def load(path,name):
    spec=importlib.util.spec_from_file_location(name,path); m=importlib.util.module_from_spec(spec); sys.modules[name]=m; spec.loader.exec_module(m); return m
new=load('/work/_tensor/oro/private/oro/miners/02_multi_optimizer/agent.py','m0new')
old=load('/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r12-4ff492d/review-multi/own/old/agent_v14.py','m0old')
cases=[
 ('message','message','Send a short message to the shopper.'),
 ('message','message','Sends a message to the shopper.'),
 ('message','message','Use this tool to send a message to the shopper.'),
 ('message','message','Communicate with the shopper; returns their reply.'),
 ('message','message','Lets you ask the shopper a question.'),
 ('message','message','Post a message to the user and get their response.'),
 ('message','message','Write to the customer.'),
 ('message','message','Talk to the shopper.'),
 ('message','message','Asks the shopper a clarifying question.'),
 ('message','message','Shopper chat: send a message to the shopper.'),
 ('buy','terminal','Buy the specified product and quantity. Ends the session.'),
 ('order','terminal','Places the order for a variant in the cart. Ends the session.'),
 ('order','terminal','Submit the order and end the episode.'),
 ('order','terminal','Complete checkout for the cart. Ends the session.'),
 ('order','terminal','Confirm purchase of the cart contents; this ends the episode.'),
 ('add','cart_mutation','Adds a specific variant to the cart.'),
 ('add','cart_mutation','Put a variant into the cart.'),
 ('add','cart_mutation','Add a specific variant to the cart.'),
 ('rm','cart_mutation','Removes a variant from the cart.'),
 ('rm','cart_mutation','Delete a line from the cart.'),
]
t1=new.CandidateTable.__new__(new.CandidateTable); t1.actions=[]
t0=old.CandidateTable.__new__(old.CandidateTable); t0.actions=[]
for name,expected,desc in cases:
    tools={name:{'name':name,'description':desc,'parameters':{'type':'object','properties':{}}}}
    t1.tools=tools; t0.tools=tools
    a=t0.effect({'tool':name,'args':{}}); b=t1.effect({'tool':name,'args':{}})
    flag='REGRESSED' if a==expected and b!=expected else ('FIXED' if a!=expected and b==expected else ('both-bad' if b!=expected else 'ok'))
    print(f"{flag:9s} expected={expected:13s} v14={a:13s} v15={b:13s} | {desc}")
