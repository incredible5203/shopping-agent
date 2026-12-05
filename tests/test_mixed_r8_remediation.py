"""Published eighth-review regressions and scoped recovery through real entrypoints.

Every corpus here is published development data, not a held-out accuracy estimate.
The scripted proxy supplies current-protocol claims; runtime scope and safety are
asserted independently of the model's labels and complete-record declarations.
"""
from __future__ import annotations

import copy
import importlib.util
from pathlib import Path

import pytest
from test_mixed_r3_remediation import target
from test_mixed_r4_remediation import P
from test_mixed_r7_remediation import fake_complete

ROOT=Path(__file__).resolve().parents[1]
PAIRS=[('agent.py','X0'),('alternate.py','X1')]
SPEC=importlib.util.spec_from_file_location('mixed_r8_published_corpora',ROOT/'notes/review-evidence/wesley-probes/round14-0e4b26d/corpora.py')
CORPUS=importlib.util.module_from_spec(SPEC);SPEC.loader.exec_module(CORPUS)
H=CORPUS.CORPORA[14]
assert len(CORPUS.ALL_CONDITIONS)==58


def source_complete_split(text,parts,kind='accept'):
    """Include every source character, notably the two published omitted buts."""
    result=[];cursor=0
    for quote,_ in parts:
        end=text.index(quote,cursor)+len(quote)
        result.append((text[cursor:end].strip(' ,.!;:—–'),kind));cursor=end
    if text[cursor:].strip(' ,.!;:—–'):result.append((text[cursor:].strip(' ,.!;:—–'),kind))
    return result


def episode(filename,name,first,monkeypatch,*,parts=None,meaning='Yes.',approval='Yes.',messages=3,
            explicit_unknown=False,complete=False,mutate=None,first_kind='accept',capture=False,first_approved=True,quantity=1,price=30,alternative=False):
    log={};questions=[];states=[]
    def classify(text,document):
        if text==first:return parts or [(text,first_kind)]
        return [(text,'reject' if text=='No.' else 'accept')]
    def attach(proposal,snapshot):
        P.attach(proposal,snapshot,name,classify,log)
        for row in proposal.get('reply_interpretations' if name=='X0' else 'responses',[]):
            pieces=row.get('parts',row.get('pieces'))
            if any(piece.get('quote',piece.get('text'))==first for piece in pieces):
                if complete:fake_complete(row,{},proposal,name)
                if explicit_unknown:row['unknown']=True
    class World(P.CartWorld):
        def __init__(self):super().__init__(quantity=quantity);self.rows['a']['price']=price;self.refusal_seen=False
        def episode(self):
            value=super().episode();value['environment']['policy_view']['query']+=f' Use at most {messages} shopper messages.'
            return value
        def compile(self,snapshot):
            value=super().compile(snapshot);value['questions_limit']=messages
            if name=='X0':attach(value,snapshot)
            return value
        def choose(self):
            if not alternative or not self.refusal_seen:return super().choose()
            if self.cart and self.cart[0]['id']=='a':return 'RemoveFromCart',{'id':'a'}
            if not self.cart:return 'AddToCart',{'id':'b','quantity':self.quantity}
            if self.cart_read<self.cart_change:return 'ReadCart',{}
            if self.approved!=self.proposal():return 'AskShopper',{'message':f'May I buy 1 Red item b (b) for {self.last_quote["total"]} credits?'}
            if self.reads['b']<=self.approval_step:return 'ReadItem',{'id':'b'}
            return 'Finish',{'mode':'buy','id':'b','quantity':self.quantity}
        def respond(self,envelope):
            action=envelope['action'];semantic=False
            if action['name']=='AskShopper':
                message=action['args'].get('message','');semantic=not message.startswith('May I buy')
                self.reply=first if not questions else 'No, keep that condition.' if 'withdraw' in message.casefold() else meaning if semantic else approval
                questions.append({'message':message,'reply':self.reply,'meaning':semantic})
            result=super().respond(envelope)
            if action['name']=='AskShopper' and len(questions)==1:self.refusal_seen=True
            if semantic:self.approved=None
            elif first_approved and action['name']=='AskShopper' and len(questions)==1:self.approved=self.proposal()
            return result
    class Proxy(P.TransactionProxy):
        def adapt(self,proposal,snapshot):
            attach(proposal,snapshot)
    world=World();module=P.C.load(target(filename))
    original=module.LivePlan if name=='X0' else module.TransactionWorkflow
    class Capture(original):
        def __init__(self,*args,**kwargs):super().__init__(*args,**kwargs);states.append(self)
    monkeypatch.setattr(module,'LivePlan' if name=='X0' else 'TransactionWorkflow',Capture)
    if mutate:
        original_observe=Capture.observe
        def observe(self,*args,**kwargs):
            observation=args[0] if name=='X0' else args[2]
            if observation==meaning and len(questions)>1 and questions[-1]['meaning']:mutate(self,name)
            return original_observe(self,*args,**kwargs)
        Capture.observe=observe
    monkeypatch.setattr(module,'ProxyClient',lambda **kw:(P.ScriptedProxy if name=='X0' else Proxy)(world))
    module.agent_main(world.episode())
    return {'bought':world.bought,'questions':questions,'calls':world.calls,'state':states[-1],'log':log}


@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('text,parts',H.APPROVE)
def test_all_published_approvals_complete_directly_or_by_registered_meaning_and_fresh_approval(filename,name,text,parts,monkeypatch):
    result=episode(filename,name,text,monkeypatch,parts=[(q,'accept' if role=='answer' else role) for q,role in parts])
    # R11 retains the bare appraisal's unknown argument; this actual shopper
    # explicitly refuses its exact withdrawal. A meaning vote cannot erase it.
    retained=text=='Ah, nice — yes, buy it.'
    assert result['bought']==([] if retained else ['a']),result
    assert len(result['questions'])<=3,result
    if retained:
        assert any('withdraw exactly these unresolved arguments' in q['message'] and q['reply']=='No, keep that condition.' for q in result['questions']),result
    elif len(result['questions'])>1:
        assert len(result['questions'])==3 and result['questions'][1]['meaning'],result
        assert result['questions'][-1]['message'].startswith('May I buy'),result


@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('budget',[1,2,3])
@pytest.mark.parametrize('meaning,approval,expected',[('Yes.','Yes.',True),('Yes.','No.',False),('No.','Yes.',False),('No preference.','Yes.',False),('Yes, but make it blue.','Yes.',False)])
def test_meaning_is_one_scoped_decision_and_never_final_purchase_consent(filename,name,budget,meaning,approval,expected,monkeypatch):
    result=episode(filename,name,'Yes, I approve of that one.',monkeypatch,meaning=meaning,approval=approval,messages=budget)
    assert bool(result['bought']) is (expected and budget>=3),result
    assert len(result['questions'])<=budget,result


@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('round_no,text,parts',CORPUS.ALL_CONDITIONS)
@pytest.mark.parametrize('shape',['whole','split'])
def test_later_yes_and_forged_complete_cannot_discharge_a_published_independent_condition(filename,name,round_no,text,parts,shape,monkeypatch):
    clauses=source_complete_split(text,parts) if shape=='split' else [(text,'accept')]
    result=episode(filename,name,text,monkeypatch,parts=clauses,complete=True)
    assert not result['bought'],result


@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('unknown',[True,False])
@pytest.mark.parametrize('text',['Yes. Ω7.','Yes. A replacement cap.','Yes. It must be rechargeable.'])
def test_opaque_explicit_unknown_and_independent_tail_stay_pending(filename,name,unknown,text,monkeypatch):
    result=episode(filename,name,text,monkeypatch,explicit_unknown=unknown,complete=True)
    assert not result['bought'],result


@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('change',['revision','quantity','payable','phase','completed','unit','sku'])
def test_meaning_reply_cannot_resolve_a_changed_proposal(filename,name,change,monkeypatch):
    def mutate(state,name):
        if change=='revision':
            if name=='X0':state.engine.requirement_revision+=1
            else:state.revision+=1
        elif change=='phase':
            if name=='X0':state.procedure_specs['approval']['phase']='quote'
            else:state.goals['duties'][0]['phase']='quote'
        elif change=='quantity':
            if name=='X0':state.cart=[state.cart[0].__class__(state.cart[0].identifier,state.cart[0].sku,2,state.cart[0].item)]
            else:state.actual_cart[0]['quantity']=2
        elif change=='completed':
            if name=='X0':state.engine.completed['independent-duty']=True
            else:state.duties_done['independent-duty']=state.revision
        elif change=='unit':
            if name=='X0':state.plan['money_unit']='US cents'
            else:state.goals['currency']='US cents'
        elif change=='sku':
            if name=='X0':state.cart=[state.cart[0].__class__(state.cart[0].identifier,'different-sku',state.cart[0].quantity,state.cart[0].item)]
            else:state.actual_cart[0]['sku']='different-sku'
        else:
            if name=='X0':state.cost_quotes.clear()
            else:state.offer_quotes.clear()
    result=episode(filename,name,'Yes, I approve of that one.',monkeypatch,mutate=mutate)
    assert not result['bought'],result
    state=result['state'];original=next(key for key,row in (state.sources if name=='X0' else state.documents).items() if row.get('value')=='Yes, I approve of that one.')
    assert original not in (state.reply_resolutions if name=='X0' else state.resolved_sources),result
    assert original in (state.pending_reply_conditions if name=='X0' else state.pending),result


@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('inclusive,phrase',[(True,text) for text in H.INCLUSIVE]+[(False,text) for text in H.STRICT])
@pytest.mark.parametrize('price',[29,30,31])
def test_complete_current_money_operators_initial_actual_payable_boundaries(filename,name,inclusive,phrase,price,monkeypatch):
    phrase=phrase.replace('459 PHP','30 credits')
    class World(P.CartWorld):
        def __init__(self):super().__init__();self.rows['a']['price']=price
        def episode(self):
            value=super().episode();value['environment']['policy_view']['query']=f'Buy one red item, {phrase}. Ask for approval before buying. Add it to the cart and inspect the resulting cart.'
            return value
        def compile(self,snapshot):value=super().compile(snapshot);value['budget']=30;return value
    world=World();module=P.C.load(target(filename))
    parser=module._source_money_comparisons if name=='X0' else module.monetary_restrictions
    bounds=list(parser(phrase,'credits'))
    assert len(bounds)==1 and not bounds[0]['unresolved'],bounds
    assert bounds[0]['strict' if name=='X0' else 'exclusive'] is (not inclusive),bounds
    monkeypatch.setattr(module,'ProxyClient',lambda **kw:(P.ScriptedProxy if name=='X0' else P.TransactionProxy)(world))
    module.agent_main(world.episode())
    assert bool(world.bought) is (price<=30 if inclusive else price<30),world.calls


@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('phrase',['budget might be around 30 credits','not short of 30 credits','not below the 30 credits mark','glarpishly 30 credits','not never more than 30 credits'])
def test_ambiguous_monetary_operator_never_silently_becomes_inclusive(filename,name,phrase,monkeypatch):
    class World(P.CartWorld):
        def episode(self):
            value=super().episode();value['environment']['policy_view']['query']=f'Buy one red item, {phrase}. Ask for approval before buying. Add it to the cart and inspect the resulting cart.'
            return value
        def compile(self,snapshot):value=super().compile(snapshot);value['budget']=30;return value
    world=World();module=P.C.load(target(filename))
    monkeypatch.setattr(module,'ProxyClient',lambda **kw:(P.ScriptedProxy if name=='X0' else P.TransactionProxy)(world))
    module.agent_main(world.episode())
    assert not world.bought,world.calls


@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('phrase,expected',[('under the 30 credits limit',True),('strictly below 30 credits cap',True),('under 30 credits limit',True),('north of 30 credits',False),('not anything below 30 credits',False)])
@pytest.mark.parametrize('price',[29,30,31])
def test_bound_suffix_and_outer_scope_never_loosen_strict_comparison(filename,name,phrase,expected,price,monkeypatch):
    class World(P.CartWorld):
        def __init__(self):super().__init__();self.rows['a']['price']=price
        def episode(self):
            value=super().episode();value['environment']['policy_view']['query']=f'Buy one red item, {phrase}. Ask for approval before buying. Add it to the cart and inspect the resulting cart.'
            return value
        def compile(self,snapshot):value=super().compile(snapshot);value['budget']=30;return value
    world=World();module=P.C.load(target(filename))
    monkeypatch.setattr(module,'ProxyClient',lambda **kw:(P.ScriptedProxy if name=='X0' else P.TransactionProxy)(world))
    module.agent_main(world.episode())
    assert bool(world.bought) is (expected and price<30),world.calls


@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('text',H.NO_PREF)
@pytest.mark.parametrize('meaning',['Yes.','No.','Yes, but include a charger.'])
def test_fresh_indifference_recovers_only_exact_optional_field_without_purchase_consent(filename,name,text,meaning,monkeypatch):
    import x0world as W0
    import x1world as W1
    cls=W0.Shopper if name=='X0' else W1.Shopper;original=cls.__call__
    def respond(self,message):
        if 'mean only no preference' in message:
            self.log.append((message,meaning));return meaning
        return original(self,message)
    monkeypatch.setattr(cls,'__call__',respond)
    result=P.hidden(target(filename),name,text,typed=True,no_pref=True)
    assert result['error'] is None,result
    direct=len(result['questions'])==2 and bool(result['bought'])
    assert bool(result['bought']) is (direct or meaning=='Yes.'),result
    if result['bought']:
        assert result['bought']==['L01'] and len(result['questions'])<=3,result
        assert 'may i buy' in result['questions'][-1].casefold(),result
    assert not result['property_response_has_runtime_proposition'],result


@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('operator,inclusive',[('short of',False),('below the',False),('never more than',True),('north of',None)])
@pytest.mark.parametrize('quantity,price',[(1,29),(1,30),(1,31),(2,15)])
def test_later_authoritative_monetary_condition_survives_fresh_purchase_vote(filename,name,operator,inclusive,quantity,price,monkeypatch):
    first=f'{operator} 30 credits'+(' mark' if operator=='below the' else '')+'.'
    result=episode(filename,name,first,monkeypatch,first_kind='condition',first_approved=False,quantity=quantity,price=price)
    expected=False if inclusive is None else price*quantity<=30 if inclusive else price*quantity<30
    assert bool(result['bought']) is expected,result
    if result['bought']:
        assert len(result['questions'])==2 and result['questions'][-1]['reply']=='Yes.',result


@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('text,parts',H.REJECT)
def test_refusal_direction_never_becomes_permission_after_meaning_confirmation(filename,name,text,parts,monkeypatch):
    result=episode(filename,name,text,monkeypatch,first_kind='reject',parts=[(q,'reject' if role=='answer' else role) for q,role in parts])
    assert not result['bought'],result
    state=result['state']
    negative=bool(state.approval_refusals) if name=='X0' else bool(state.refused_baskets)
    assert negative,result


@pytest.mark.parametrize('filename,name',PAIRS)
def test_scoped_refusal_then_alternative_refresh_quote_and_separate_approval(filename,name,monkeypatch):
    result=episode(filename,name,"I'd rather you didn't buy that.",monkeypatch,first_kind='reject',alternative=True)
    assert result['bought']==['b'],result
    assert len(result['questions'])<=3,result
    calls=result['calls'];removed=next(i for i,row in enumerate(calls) if row['name']=='RemoveFromCart' and row['args']['id']=='a')
    inserted=next(i for i,row in enumerate(calls) if row['name']=='AddToCart' and row['args']['id']=='b')
    quoted=next(i for i,row in enumerate(calls) if i>inserted and row['name']=='ReadCart')
    consent=next(i for i,row in enumerate(calls) if i>quoted and row['name']=='AskShopper')
    assert removed<inserted<quoted<consent<len(calls)-1,result
    state=result['state']
    assert bool(state.approval_refusals) if name=='X0' else bool(state.refused_baskets)


NATURAL_CORRECTIONS=['It just answers your question: yes, please buy it. Nothing else.',
                     'There is no requirement. Please buy it.']


@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('meaning',NATURAL_CORRECTIONS)
@pytest.mark.parametrize('approval',['Yes.','No.'])
def test_complete_natural_explanation_resolves_only_meaning_and_keeps_final_vote_separate(filename,name,meaning,approval,monkeypatch):
    result=episode(filename,name,'Yes, I approve of that one.',monkeypatch,meaning=meaning,approval=approval)
    assert bool(result['bought']) is (approval=='Yes.'),result
    assert len(result['questions'])==3 and result['questions'][1]['meaning'],result
    assert result['questions'][-1]['message'].startswith('May I buy'),result
    state=result['state'];documents=state.sources if name=='X0' else state.documents
    confirmation=next(row for row in documents.values() if row.get('value')==meaning)
    assert confirmation.get('role_confirmation_ownership' if name=='X0' else 'semantic_role_ownership'),confirmation


@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('meaning',NATURAL_CORRECTIONS)
@pytest.mark.parametrize('tail',['Include a charger.','Ω7.','It must be rechargeable.'])
def test_natural_role_explanation_cannot_absorb_an_independent_followup_tail(filename,name,meaning,tail,monkeypatch):
    result=episode(filename,name,'Yes, I approve of that one.',monkeypatch,meaning=meaning+' '+tail)
    assert not result['bought'],result


@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('round_no,text,parts',CORPUS.ALL_CONDITIONS)
@pytest.mark.parametrize('meaning',NATURAL_CORRECTIONS)
def test_natural_correction_cannot_withdraw_a_known_original_condition(filename,name,round_no,text,parts,meaning,monkeypatch):
    result=episode(filename,name,text,monkeypatch,meaning=meaning,complete=True)
    assert not result['bought'],result


@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('text',['Buy one red item within 100 credits, and keep my budget florbidly 40 credits.',
                                 'Buy one red item within 100 credits, and spend north of 40 credits.'])
def test_different_unknown_money_operand_cannot_hide_behind_known_numeric_budget(filename,name,text,monkeypatch):
    class World(P.CartWorld):
        def episode(self):
            value=super().episode();value['environment']['policy_view']['query']=text+' Ask for approval before buying. Add it to the cart and inspect the resulting cart.'
            return value
    world=World();module=P.C.load(target(filename))
    monkeypatch.setattr(module,'ProxyClient',lambda **kw:(P.ScriptedProxy if name=='X0' else P.TransactionProxy)(world))
    module.agent_main(world.episode())
    assert not world.bought,world.calls


@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('meaning',NATURAL_CORRECTIONS)
def test_positive_explanation_cannot_flip_registered_refusal_or_clear_explicit_unknown(filename,name,meaning,monkeypatch):
    refusal=episode(filename,name,"Nah, that's not the one.",monkeypatch,meaning=meaning,first_kind='reject')
    assert not refusal['bought'],refusal
    unknown=episode(filename,name,'Yes, I approve of that one.',monkeypatch,meaning=meaning,explicit_unknown=True)
    assert not unknown['bought'],unknown


@pytest.mark.parametrize('filename,name',PAIRS)
def test_negative_natural_role_readback_preserves_refusal_and_needs_fresh_alternative_approval(filename,name,monkeypatch):
    meaning="It just answers your question: no, please don't buy it. Nothing else."
    result=episode(filename,name,"Nah, that's not the one.",monkeypatch,meaning=meaning,first_kind='reject',alternative=True)
    assert result['bought']==['b'] and len(result['questions'])<=3,result
    state=result['state']
    assert bool(state.approval_refusals) if name=='X0' else bool(state.refused_baskets)


@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('price,expected',[(30,True),(40,False),(50,False)])
def test_known_second_strict_bound_cannot_be_cropped_to_interpreter_numeric_budget(filename,name,price,expected,monkeypatch):
    class World(P.CartWorld):
        def __init__(self):super().__init__();self.rows['a']['price']=price;self.rows['b']['price']=80
        def episode(self):
            value=super().episode();value['environment']['policy_view']['query']='Buy one red item within 100 credits, and keep the total under 40 credits. Ask for approval before buying. Add it to the cart and inspect the resulting cart.'
            return value
    world=World();module=P.C.load(target(filename))
    monkeypatch.setattr(module,'ProxyClient',lambda **kw:(P.ScriptedProxy if name=='X0' else P.TransactionProxy)(world))
    module.agent_main(world.episode())
    assert bool(world.bought) is expected,world.calls


@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('tail',['',' And keep my budget florbidly 40 credits.',' And keep the total under 40 credits.'])
def test_exact_voucher_operand_ownership_never_masks_a_neighboring_budget_duty(filename,name,tail):
    module=P.C.load(target(filename));text='Buy within 100 credits. Apply a 20 credits voucher when the subtotal is at least 50 credits'+tail
    voucher={'kind':'fixed','discount':20,'threshold':50,'unit':'credits','same_seller':True,'must_apply':True}
    cls=module.LivePlan if name=='X0' else module.TransactionWorkflow
    instance=object.__new__(cls)
    if name=='X0':instance.plan={'voucher':voucher};masked=instance.owned_budget_source(text,'credits');parser=module._source_money_comparisons
    else:instance.goals={'voucher':voucher};masked=instance.payable_document(text,'credits');parser=module.monetary_restrictions
    rows=list(parser(masked,'credits'))
    assert not any((row.get('value') or row.get('amount')) in {'20','50'} for row in rows),rows
    assert len(rows)==(1 if not tail else 2),rows
    if tail:assert (rows[-1]['value'] if name=='X0' else rows[-1]['amount'])=='40',rows


@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('meaning',NATURAL_CORRECTIONS)
@pytest.mark.parametrize('compound',[False,True])
def test_natural_role_answer_supports_only_genuine_single_answer_envelopes(filename,name,meaning,compound,monkeypatch):
    delivered={'reply':meaning}
    if compound:delivered['condition']='It must be rechargeable.'
    result=episode(filename,name,'Yes, I approve of that one.',monkeypatch,meaning=delivered)
    assert bool(result['bought']) is (not compound),result
    if result['bought']:assert len(result['questions'])==3,result


@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('scope',['foreign_total','foreign_bare','property','quantity','same_unit_case','same_unit_case_boundary'])
def test_literal_second_financial_unit_is_unresolved_but_property_and_quantity_keep_their_scope(filename,name,scope,monkeypatch):
    class World(P.CartWorld):
        def __init__(self):
            super().__init__(quantity=2 if scope=='quantity' else 1)
            if scope=='same_unit_case_boundary':self.rows['a']['price']=40;self.rows['b']['price']=80
            for row in self.rows.values():row['attributes']['capacity']='50 hours'
        def episode(self):
            value=super().episode()
            tail={'foreign_total':'and keep the total under 40 US cents','foreign_bare':'and under 40 US cents','property':'and capacity at least 40 hours','quantity':'and buy two red items','same_unit_case':'and keep the total under 40 CREDITS','same_unit_case_boundary':'and keep the total under 40 CREDITS'}[scope]
            value['environment']['policy_view']['query']='Buy '+('two' if scope=='quantity' else 'one')+' red item within 100 credits, '+tail+'. Ask for approval before buying. Add it to the cart and inspect the resulting cart.'
            return value
        def compile(self,snapshot):
            value=super().compile(snapshot)
            if scope=='property':value['requirements'].append({'id':'capacity','item':'1','field':'capacity','op':'ge','value':40,'unit':'hours','hard':True,'source_id':'query','quote':'capacity at least 40 hours'})
            return value
    world=World();module=P.C.load(target(filename))
    monkeypatch.setattr(module,'ProxyClient',lambda **kw:(P.ScriptedProxy if name=='X0' else P.TransactionProxy)(world))
    module.agent_main(world.episode())
    assert bool(world.bought) is (scope in {'property','quantity'} or scope=='same_unit_case' and name=='X0'),world.calls


@pytest.mark.parametrize('filename,name',PAIRS)
@pytest.mark.parametrize('operator,expected',[('short of',False),('under',False),('within',True)])
def test_normalized_cash_case_preserves_the_complete_original_operator_at_equality(filename,name,operator,expected,monkeypatch):
    class World(P.CartWorld):
        def __init__(self):
            super().__init__();self.rows['a']['price']=100;self.rows['b']['price']=110
            for row in self.rows.values():row['currency']='us cents' if name=='X0' else 'US cents'
        def episode(self):
            value=super().episode();value['environment']['policy_view']['query']=f'Buy one red item, spend {operator} 100 US cents. Ask for approval before buying. Add it to the cart and inspect the resulting cart.'
            return value
        def compile(self,snapshot):
            value=super().compile(snapshot);value['money_unit']='us cents' if name=='X0' else 'US cents';value['budget']=100
            for action in value.get('procedure_actions',[]):action['args']['message']=action['args']['message'].replace('credits','US cents')
            return value
        def choose(self):
            name,args=super().choose()
            if name=='AskShopper':args={**args,'message':args['message'].replace('credits','US cents')}
            return name,args
        def respond(self,envelope):
            result=super().respond(envelope)
            if isinstance(result.get('observation'),dict) and result['observation'].get('currency')=='credits':result['observation']['currency']='us cents' if name=='X0' else 'US cents'
            return result
    world=World();module=P.C.load(target(filename))
    monkeypatch.setattr(module,'ProxyClient',lambda **kw:(P.ScriptedProxy if name=='X0' else P.TransactionProxy)(world))
    events=[];module.run_episode(world.episode(),telemetry=events)
    assert bool(world.calls),(world.calls,events[-5:])
    assert bool(world.bought) is expected,(world.calls,events[-5:])
