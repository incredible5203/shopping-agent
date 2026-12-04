"""Identical external tasks for the two independently implemented multi engines."""
import copy
import json

import pytest
import test_independent_family_contracts as f
from round4_cart_world import CartWorld,cart_contract
from test_multi_v2_remediation import execute,load,condition


@pytest.fixture(params=['agent.py','alternate.py'])
def engine(request):return load(request.param)


@pytest.mark.parametrize('stock,price,allowed',[(True,30,True),(False,30,False),(1,60,False)])
def test_identical_quantity_budget_stock_task(engine,monkeypatch,stock,price,allowed):
    world=f.World(quantity=2,products=[f.product(stock=stock,price=price)],approval=True)
    execute(monkeypatch,world,module=engine)
    assert bool(world.purchases) is allowed
    if allowed:assert world.purchases[0]['lines']==[{'id':'a','sku':'','quantity':2}]


@pytest.mark.parametrize('color,material,allowed',[('red','cotton',True),('blue','linen',True),('red','linen',False),('blue','cotton',False)])
def test_grouped_alternatives_are_not_flattened(engine,monkeypatch,color,material,allowed):
    constraints=[condition('red','color','red','red'),condition('blue','color','blue','blue'),condition('cotton','material','cotton','cotton'),condition('linen','material','linen','linen')]
    world=f.World(products=[f.product(color=color,attributes={'color':color,'material':material})],constraints=constraints)
    world.query='Buy one widget, either red cotton or blue linen, within 100 credits. Use at most four questions.'
    def mutate(c):c['eligibility_by_item']={'1':{'any':[{'all':[{'atom':'red'},{'atom':'cotton'}]},{'all':[{'atom':'blue'},{'atom':'linen'}]}]}}
    execute(monkeypatch,world,mutate,module=engine)
    assert bool(world.purchases) is allowed


@pytest.mark.parametrize('negated,allowed',[(True,False),(False,True),(None,False)])
def test_nested_boolean_not_preserves_unknown(engine,monkeypatch,negated,allowed):
    world=f.World(products=[f.product(attributes={'plastic':negated})],constraints=[condition('plastic','plastic',True,'not plastic')])
    world.query='Buy one widget within 100 credits, not plastic. Use at most four questions.'
    execute(monkeypatch,world,lambda c:c.update(eligibility_by_item={'1':{'not':{'atom':'plastic'}}}),module=engine)
    assert bool(world.purchases) is allowed


@pytest.mark.parametrize('choose_both',[False,True])
def test_exact_choice_cardinality(engine,monkeypatch,choose_both):
    world=f.World(products=[f.product('w',price=20),f.product('g',kind='gadget',price=30)])
    word='both' if choose_both else 'exactly one'
    world.query=f'Buy {word} of a red widget and a red gadget within 100 credits. Use at most four questions.'
    def mutate(c):
        f.two_item_contract(c,'multi_optimizer',optimize=False)
        c['choice_groups']=[{'id':'choice','items':['1','2'],'min':2 if choose_both else 1,'max':2 if choose_both else 1,'quote':word}]
    execute(monkeypatch,world,mutate,module=engine)
    assert world.purchases and len(world.purchases[0]['lines'])==(2 if choose_both else 1)


@pytest.mark.parametrize('shared_stock,allowed',[(1,False),(2,True)])
def test_shared_sku_combined_stock_and_exact_physical_quantity(engine,monkeypatch,shared_stock,allowed):
    world=f.World(products=[f.product(stock=shared_stock)])
    world.query='Buy one red widget for the first item and one red widget for the second item within 100 credits. Use at most four questions.'
    execute(monkeypatch,world,lambda c:f.two_item_contract(c,'multi_optimizer',same_kind=True,optimize=False),module=engine)
    assert bool(world.purchases) is allowed
    if allowed:assert sum(l['quantity'] for l in world.purchases[0]['lines'] if l['id']=='a')==2


def test_joint_seller_and_final_total_optimization(engine,monkeypatch):
    world=f.World(products=[f.product('wx',price=10,seller='X'),f.product('wy',price=30,seller='Y'),f.product('g',kind='gadget',price=40,seller='Y')])
    world.query='Buy one red widget and one red gadget from one seller within 100 credits. Choose the cheapest final total. Use at most four questions.'
    world.catalog_by_query={'widget':['wx','wy'],'gadget':['g']}
    execute(monkeypatch,world,lambda c:f.two_item_contract(c,'multi_optimizer',same_seller=True),module=engine)
    assert {l['id'] for l in world.purchases[0]['lines']}=={'wy','g'}


@pytest.mark.parametrize('compatible',[True,False,None])
def test_selected_components_relation(engine,monkeypatch,compatible):
    first=f.product('w',attributes={'color':'red','voltage':5});second=f.product('g',kind='gadget',attributes={'color':'red','voltage':5 if compatible is True else 12 if compatible is False else None})
    world=f.World(products=[first,second]);world.query='Buy one red widget and one red gadget within 100 credits. Their voltage must match. Use at most four questions.'
    def mutate(c):
        f.two_item_contract(c,'multi_optimizer',optimize=False)
        c['relations']=[{'id':'voltage','left':{'item':'1','field':'voltage'},'op':'eq','right':{'item':'2','field':'voltage'},'hard':True,'quote':'Their voltage must match'}]
    execute(monkeypatch,world,mutate,module=engine)
    assert bool(world.purchases) is (compatible is True)


@pytest.mark.parametrize('mode',['baseline','cart_stockout','cart_quantity_shortage','after_approval','purchase_rejection','no_alternative'])
def test_identical_real_cart_recovery(engine,monkeypatch,mode):
    world=CartWorld(mode)
    execute(monkeypatch,world,lambda c:cart_contract('multi_optimizer',world,c),module=engine)
    assert world.finished
    if mode=='no_alternative':assert not world.successful_orders
    else:
        assert world.successful_orders
        assert world.successful_orders[0][0]['id']==('a' if mode=='baseline' else 'b')
        assert world.successful_orders[0][0]['quantity']==(2 if mode=='cart_quantity_shortage' else 1)
    if mode in ('after_approval','purchase_rejection'):assert sum(c['name']=='AskShopper' for c in world.calls)>=2


@pytest.mark.parametrize('declared',[False,True])
def test_nonterminal_refusal_requires_effect_declaration_and_scoped_revision(engine,monkeypatch,declared):
    description='Buy exact products. Rejected actions place no order and return refusal. shopper contains shopper instructions including revisions.'
    text='My budget is now 80 credits.'
    class Refused(f.World):
        def __init__(self):super().__init__(approval=True,products=[f.product('a'),f.product('b',price=40)]);self.rejected=False;self.tools[3]['function']['description']=description
        def respond(self,envelope):
            result=super().respond(envelope)
            if envelope['action']['name']=='Finish' and not self.rejected:
                self.rejected=True;self.finished=False;self.products[0]['in_stock']=False
                result={'observation':{'refusal':'Unavailable.','shopper':text},'finished':False};self.observations[-1]=copy.deepcopy(result['observation']);self.results[-1]=copy.deepcopy(result)
            return result
    world=Refused()
    def mutate(c):
        if declared:
            for a in c['actions']:
                if a['role']=='purchase':a['result_contract']={'quote':description,'refusal_path':['refusal'],'shopper_path':['shopper']}
    def reply(context,value,system):
        if context.get('kind')=='event':value.update(reply={'answer':'unknown','quote':text},revisions=[{'target':'budget','op':'replace','new_value':{'value':80,'unit':'credits'},'quote':text,'explicit':True}],unresolved=[])
        return value
    execute(monkeypatch,world,mutate,reply,module=engine)
    assert world.finished is declared
    assert len(world.purchases)==(2 if declared else 1)
    if declared:assert world.purchases[-1]['lines'][0]['id']=='b'


@pytest.mark.parametrize('bad_quote',['A refusal does not mean no order was placed; an order may still be accepted.','seller_note contains seller text, not a shopper instruction.'])
def test_negated_result_contract_cannot_authorize_effect_or_shopper(engine,monkeypatch,bad_quote):
    world=f.World();world.tools[3]['function']['description']=bad_quote
    def mutate(c):next(a for a in c['actions'] if a['role']=='purchase')['result_contract']={'quote':bad_quote,**({'shopper_path':['seller_note']} if 'seller_note' in bad_quote else {'refusal_path':['refusal']})}
    execute(monkeypatch,world,mutate,module=engine)
    assert not world.calls


@pytest.mark.parametrize('reply',['No.','Yes, only when delivery is free.','What is the total price?'])
def test_adversarial_boolean_is_not_unconditional_consent(engine,monkeypatch,reply):
    world=f.World(approval=True,replies=[reply])
    def wrong(context,value,system):
        if context.get('reply')==reply:value['reply']={'answer':'yes','quote':reply}
        return value
    execute(monkeypatch,world,respond=wrong,module=engine)
    assert not world.purchases


@pytest.mark.parametrize('symbol',['<','>','=','|','&','+','-'])
def test_uncovered_operator_is_not_discarded_as_punctuation(engine,monkeypatch,symbol):
    world=f.World();world.query+=' '+symbol
    def mutate(c):c.update(coverage_complete=True,clauses=[{'span':[0,len(world.query)-2],'quote':world.query[:-2],'kind':'item','targets':['1','budget','question_limit']}])
    execute(monkeypatch,world,mutate,module=engine)
    assert not world.calls


@pytest.mark.parametrize('quantity',[1,2])
def test_quantityless_variant_cart_is_membership_not_an_increment_counter(engine,monkeypatch,quantity):
    class VariantCart(CartWorld):
        def __init__(self):
            super().__init__('baseline');self.quote=False;self.quantity=quantity
            self.query=f'Buy {quantity} red widget within 100 credits. Ask for approval before buying. Use at most four questions. Add the variant to the cart before ordering.'
            add=next(t['function'] for t in self.tools if t['function']['name']=='AddToCart')
            add['description']='Add a specific variant to the cart.';add['parameters']['properties'].pop('quantity');add['parameters']['required']=['id','sku']
            finish=self.tools[3]['function'];finish['description']='Place the order for a variant in the cart. Ends the session.';finish['parameters']['properties'].pop('quantity');finish['parameters']['properties'].pop('lines')
            next(t['function'] for t in self.tools if t['function']['name']=='ReadCart')['description']='Inspect the current cart.'
        def respond(self,envelope):
            adjusted=copy.deepcopy(envelope)
            if adjusted['action']['name']=='AddToCart':adjusted['action']['args']['quantity']=1
            result=super().respond(adjusted)
            self.envelopes[-1]=copy.deepcopy(envelope);self.calls[-1]=copy.deepcopy(envelope['action'])
            if envelope['action']['name'] in ('AddToCart','ReadCart'):
                for row in result['observation']['lines']:row.pop('quantity',None)
                self.observations[-1]=copy.deepcopy(result['observation']);self.results[-1]=copy.deepcopy(result)
            return result
    world=VariantCart()
    def mutate(c):
        c['requires_cart']=True
        for a in c['actions']:
            if a['role']=='purchase':a['slots'].pop('quantity');a['slots'].pop('lines')
        c['actions'].extend([
            {'tool':'AddToCart','role':'cart_add','args':{},'slots':{'id':['id'],'sku':['sku']}},
            {'tool':'RemoveFromCart','role':'cart_remove','args':{},'slots':{'id':['id'],'sku':['sku']}},
            {'tool':'ReadCart','role':'cart_view','args':{},'cart':{'rows':['lines'],'mode':'variant_membership','quote':'Inspect the current cart.'}},
        ])
    execute(monkeypatch,world,mutate,module=engine)
    assert bool(world.successful_orders) is (quantity==1)
    assert all('quantity' not in row['args'] for row in world.calls if row['name']=='AddToCart')


def test_negative_title_fragment_cannot_become_positive_derived_fact(engine,monkeypatch):
    text='It has to be dishwasher-safe.'
    world=f.World(products=[f.product(title='Red widget, not dishwasher-safe')],approval=True,replies=[text,'Yes.'])
    def respond(context,value,system):
        if context.get('reply')==text:value.update(reply={'answer':'unknown','quote':text},revisions=[{'target':'predicate:ds','op':'add','new_value':{'item':'1','field':'dishwasher_safe','op':'eq','value':True,'unit':'','hard':True},'quote':text,'explicit':True}],unresolved=[])
        if 'actually opened listing' in system and 'ds' in context['predicates']:
            raw=context['observation'];value['facts']=[{'predicate':'ds','id':raw['id'],'sku':raw.get('sku',''),'field':'dishwasher_safe','value':True,'unit':'','source':context['source'],'quote':'dishwasher-safe','request_quote':text}]
        return value
    execute(monkeypatch,world,respond=respond,module=engine)
    assert not world.purchases


def test_scoped_condition_clarification_is_not_reused_as_purchase_consent(engine,monkeypatch):
    world=f.World(approval=True,replies=['Yes, but please be quick.','Yes.','No.'])
    execute(monkeypatch,world,module=engine)
    assert not world.purchases
    messages=[r['args']['message'] for r in world.calls if r['name']=='AskShopper']
    assert len(messages)==3 and 'does not' in messages[1].casefold()
