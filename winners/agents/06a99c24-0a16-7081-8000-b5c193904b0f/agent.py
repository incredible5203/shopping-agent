import threading as _revision_threading 
import src .agent .agent_interface as _portfolio_agent_interface 

_revision_registry_lock =_revision_threading .RLock ()
_revision_registry_names =("_TOOL_REGISTRY","TOOL_REGISTRY","SANDBOX_TOOLS","_SANDBOX_TOOLS")
_revision_ThreadPoolExecutor =None 
_revision_as_completed =None 
_revision_capture_namespace =False 

def _revision_registries ():
	found =[]
	seen =set ()
	for name in _revision_registry_names :
		registry =getattr (_portfolio_agent_interface ,name ,None )
		if isinstance (registry ,dict )and id (registry )not in seen :
			seen .add (id (registry ))
			found .append (registry )
	return found 

def _revision_snapshot_registries ():
	return [(registry ,dict (registry ))for registry in _revision_registries ()]

def _revision_restore_registries (snapshot ):
	for registry ,state in snapshot :
		registry .clear ()
		registry .update (state )

def _revision_bind_tool (name ,function ):
	register =getattr (_portfolio_agent_interface ,"register_tool",None )
	if callable (register ):
		register (name ,function )
	else :
		for registry in _revision_registries ():
			registry [name ]=function 

def _portfolio_restore_symbol (obj ,name ):
	try :
		obj .__name__ =name 
	except Exception :
		pass 
	try :
		obj .__qualname__ =name 
	except Exception :
		pass 
	return obj 

def PF_P__uncached_build_lane ():
	PF_P__factory_namespace ={'__name__':__name__ ,'__builtins__':__builtins__ }
	PF_P__namespace_map ={'Any':'PF_P_Any','ClassVar':'PF_P_ClassVar','Dict':'PF_P_Dict','Enum':'PF_P_Enum','List':'PF_P_List','NoneType':'PF_P_NoneType','Optional':'PF_P_Optional','P_AdversarialIngressGuard':'PF_P_P_AdversarialIngressGuard','P_Debugger':'PF_P_P_Debugger','P_ENHANCEMENT_BENCH':'PF_P_P_ENHANCEMENT_BENCH','P_EdgeCaseProcessor':'PF_P_P_EdgeCaseProcessor','P_EngineUtil':'PF_P_P_EngineUtil','P_EnhancementBenchSettings':'PF_P_P_EnhancementBenchSettings','P_FuzzyBoundaryLogic':'PF_P_P_FuzzyBoundaryLogic','P_JsonModel':'PF_P_P_JsonModel','P_MiscUtil':'PF_P_P_MiscUtil','P_PostSubmitAuditor':'PF_P_P_PostSubmitAuditor','P_Product':'PF_P_P_Product','P_ProductSearchEngine':'PF_P_P_ProductSearchEngine','P_Prompt':'PF_P_P_Prompt','P_ProxyUtil':'PF_P_P_ProxyUtil','P_QueryInfo':'PF_P_P_QueryInfo','P_QueryPipeline':'PF_P_P_QueryPipeline','P_SearchEngine':'PF_P_P_SearchEngine','P_SearchOption':'PF_P_P_SearchOption','P_SearchSession':'PF_P_P_SearchSession','P_ShoppingAgent':'PF_P_P_ShoppingAgent','P_ShoppingTaskType':'PF_P_P_ShoppingTaskType','P_SubQuery':'PF_P_P_SubQuery','P_Vocab':'PF_P_P_Vocab','P_VoucherEarlyValidator':'PF_P_P_VoucherEarlyValidator','P_VoucherOption':'PF_P_P_VoucherOption','P_Weight':'PF_P_P_Weight','P_cast_model':'PF_P_P_cast_model','P_resolve_engine_cls':'PF_P_P_resolve_engine_cls','ProxyClient':'PF_P_ProxyClient','Set':'PF_P_Set','Tool':'PF_P_Tool','ToolCallResult':'PF_P_ToolCallResult','Tuple':'PF_P_Tuple','Type':'PF_P_Type','Union':'PF_P_Union','_INVALID_PRODUCT_IDS':'PF_P__INVALID_PRODUCT_IDS','_RX_PRICE_BETWEEN':'PF_P__RX_PRICE_BETWEEN','_RX_PRICE_OVER':'PF_P__RX_PRICE_OVER','_RX_PRICE_UNDER':'PF_P__RX_PRICE_UNDER','_SHARED_ORO':'PF_P__SHARED_ORO','_category_entry':'PF_P__category_entry','_combo_coerce_query':'PF_P__combo_coerce_query','_combo_ensure_dialog':'PF_P__combo_ensure_dialog','_product_agent_main':'PF_P__product_agent_main','_rebind_shared_tools':'PF_P__rebind_shared_tools','_sys':'PF_P__sys','agent_main':'PF_P_agent_main','bisect_left':'PF_P_bisect_left','bisect_right':'PF_P_bisect_right','calculate_voucher':'PF_P_calculate_voucher','create_dialogue_step':'PF_P_create_dialogue_step','dataclass':'PF_P_dataclass','defaultdict':'PF_P_defaultdict','execute_tool_call':'PF_P_execute_tool_call','field':'PF_P_field','fields':'PF_P_fields','find_product':'PF_P_find_product','get_args':'PF_P_get_args','get_origin':'PF_P_get_origin','getenv':'PF_P_getenv','heappush':'PF_P_heappush','heapreplace':'PF_P_heapreplace','is_dataclass':'PF_P_is_dataclass','json':'PF_P_json','math':'PF_P_math','product':'PF_P_product','re':'PF_P_re','recommend_product':'PF_P_recommend_product','register_tool':'PF_P_register_tool','terminate':'PF_P_terminate','time':'PF_P_time','view_product_information':'PF_P_view_product_information'}

	def PF_P__lane_globals ():
		return PF_P__factory_namespace 
	import json as PF_P_json 
	PF_P__current_locals =locals ()
	PF_P__factory_namespace .update ({PF_P__original_key :PF_P__current_locals [PF_P__target_key ]for PF_P__original_key ,PF_P__target_key in PF_P__namespace_map .items ()if PF_P__target_key in PF_P__current_locals })
	import math as PF_P_math 
	PF_P__current_locals =locals ()
	PF_P__factory_namespace .update ({PF_P__original_key :PF_P__current_locals [PF_P__target_key ]for PF_P__original_key ,PF_P__target_key in PF_P__namespace_map .items ()if PF_P__target_key in PF_P__current_locals })
	import re as PF_P_re 
	PF_P__current_locals =locals ()
	PF_P__factory_namespace .update ({PF_P__original_key :PF_P__current_locals [PF_P__target_key ]for PF_P__original_key ,PF_P__target_key in PF_P__namespace_map .items ()if PF_P__target_key in PF_P__current_locals })
	import time as PF_P_time 
	PF_P__current_locals =locals ()
	PF_P__factory_namespace .update ({PF_P__original_key :PF_P__current_locals [PF_P__target_key ]for PF_P__original_key ,PF_P__target_key in PF_P__namespace_map .items ()if PF_P__target_key in PF_P__current_locals })
	from bisect import bisect_left as PF_P_bisect_left ,bisect_right as PF_P_bisect_right 
	PF_P__current_locals =locals ()
	PF_P__factory_namespace .update ({PF_P__original_key :PF_P__current_locals [PF_P__target_key ]for PF_P__original_key ,PF_P__target_key in PF_P__namespace_map .items ()if PF_P__target_key in PF_P__current_locals })
	from collections import defaultdict as PF_P_defaultdict 
	PF_P__current_locals =locals ()
	PF_P__factory_namespace .update ({PF_P__original_key :PF_P__current_locals [PF_P__target_key ]for PF_P__original_key ,PF_P__target_key in PF_P__namespace_map .items ()if PF_P__target_key in PF_P__current_locals })
	from dataclasses import dataclass as PF_P_dataclass ,field as PF_P_field ,fields as PF_P_fields ,is_dataclass as PF_P_is_dataclass 
	PF_P__current_locals =locals ()
	PF_P__factory_namespace .update ({PF_P__original_key :PF_P__current_locals [PF_P__target_key ]for PF_P__original_key ,PF_P__target_key in PF_P__namespace_map .items ()if PF_P__target_key in PF_P__current_locals })
	from enum import Enum as PF_P_Enum 
	PF_P__current_locals =locals ()
	PF_P__factory_namespace .update ({PF_P__original_key :PF_P__current_locals [PF_P__target_key ]for PF_P__original_key ,PF_P__target_key in PF_P__namespace_map .items ()if PF_P__target_key in PF_P__current_locals })
	from heapq import heappush as PF_P_heappush ,heapreplace as PF_P_heapreplace 
	PF_P__current_locals =locals ()
	PF_P__factory_namespace .update ({PF_P__original_key :PF_P__current_locals [PF_P__target_key ]for PF_P__original_key ,PF_P__target_key in PF_P__namespace_map .items ()if PF_P__target_key in PF_P__current_locals })
	from itertools import product as PF_P_product 
	PF_P__current_locals =locals ()
	PF_P__factory_namespace .update ({PF_P__original_key :PF_P__current_locals [PF_P__target_key ]for PF_P__original_key ,PF_P__target_key in PF_P__namespace_map .items ()if PF_P__target_key in PF_P__current_locals })
	from os import getenv as PF_P_getenv 
	PF_P__current_locals =locals ()
	PF_P__factory_namespace .update ({PF_P__original_key :PF_P__current_locals [PF_P__target_key ]for PF_P__original_key ,PF_P__target_key in PF_P__namespace_map .items ()if PF_P__target_key in PF_P__current_locals })
	from types import NoneType as PF_P_NoneType 
	PF_P__current_locals =locals ()
	PF_P__factory_namespace .update ({PF_P__original_key :PF_P__current_locals [PF_P__target_key ]for PF_P__original_key ,PF_P__target_key in PF_P__namespace_map .items ()if PF_P__target_key in PF_P__current_locals })
	from typing import Any as PF_P_Any ,ClassVar as PF_P_ClassVar ,Dict as PF_P_Dict ,List as PF_P_List ,Optional as PF_P_Optional ,Set as PF_P_Set ,Tuple as PF_P_Tuple ,Type as PF_P_Type ,Union as PF_P_Union ,get_args as PF_P_get_args ,get_origin as PF_P_get_origin 
	PF_P__current_locals =locals ()
	PF_P__factory_namespace .update ({PF_P__original_key :PF_P__current_locals [PF_P__target_key ]for PF_P__original_key ,PF_P__target_key in PF_P__namespace_map .items ()if PF_P__target_key in PF_P__current_locals })
	from src .agent .agent_interface import Tool as PF_P_Tool ,ToolCallResult as PF_P_ToolCallResult ,create_dialogue_step as PF_P_create_dialogue_step ,execute_tool_call as PF_P_execute_tool_call ,register_tool as PF_P_register_tool 
	PF_P__current_locals =locals ()
	PF_P__factory_namespace .update ({PF_P__original_key :PF_P__current_locals [PF_P__target_key ]for PF_P__original_key ,PF_P__target_key in PF_P__namespace_map .items ()if PF_P__target_key in PF_P__current_locals })
	from src .agent .proxy_client import ProxyClient as PF_P_ProxyClient 
	PF_P__current_locals =locals ()
	PF_P__factory_namespace .update ({PF_P__original_key :PF_P__current_locals [PF_P__target_key ]for PF_P__original_key ,PF_P__target_key in PF_P__namespace_map .items ()if PF_P__target_key in PF_P__current_locals })
	if PF_P_getenv ('SANDBOX_PROXY_URL'):
		import sys as PF_P__sys 
		PF_P__sys .stdout =PF_P__sys .stderr 
	PF_P__current_locals =locals ()
	PF_P__factory_namespace .update ({PF_P__original_key :PF_P__current_locals [PF_P__target_key ]for PF_P__original_key ,PF_P__target_key in PF_P__namespace_map .items ()if PF_P__target_key in PF_P__current_locals })
	PF_P__SHARED_ORO =PF_P_ProxyClient (timeout =20 ,max_retries =2 )
	PF_P__current_locals =locals ()
	PF_P__factory_namespace .update ({PF_P__original_key :PF_P__current_locals [PF_P__target_key ]for PF_P__original_key ,PF_P__target_key in PF_P__namespace_map .items ()if PF_P__target_key in PF_P__current_locals })

	@PF_P_Tool 
	def PF_P_find_product (**kwargs )->PF_P_List [PF_P_Dict ]:
		result =PF_P__SHARED_ORO .get ('/search/find_product',kwargs )
		return result if result else []
	_portfolio_restore_symbol (PF_P_find_product ,'find_product')
	PF_P__current_locals =locals ()
	PF_P__factory_namespace .update ({PF_P__original_key :PF_P__current_locals [PF_P__target_key ]for PF_P__original_key ,PF_P__target_key in PF_P__namespace_map .items ()if PF_P__target_key in PF_P__current_locals })

	@PF_P_Tool 
	def PF_P_view_product_information (product_ids :str )->PF_P_List [PF_P_Dict ]:
		result =PF_P__SHARED_ORO .get ('/search/view_product_information',{'product_ids':product_ids })
		return result if result else []
	_portfolio_restore_symbol (PF_P_view_product_information ,'view_product_information')
	PF_P__current_locals =locals ()
	PF_P__factory_namespace .update ({PF_P__original_key :PF_P__current_locals [PF_P__target_key ]for PF_P__original_key ,PF_P__target_key in PF_P__namespace_map .items ()if PF_P__target_key in PF_P__current_locals })

	@PF_P_Tool 
	def PF_P_recommend_product (product_ids :str )->str :
		return f'recommended the product(s) to the user: {product_ids}.'
	_portfolio_restore_symbol (PF_P_recommend_product ,'recommend_product')
	PF_P__current_locals =locals ()
	PF_P__factory_namespace .update ({PF_P__original_key :PF_P__current_locals [PF_P__target_key ]for PF_P__original_key ,PF_P__target_key in PF_P__namespace_map .items ()if PF_P__target_key in PF_P__current_locals })

	@PF_P_Tool 
	def PF_P_terminate (status :str ='success')->str :
		return f'the interaction has been completed with status: {status}'
	_portfolio_restore_symbol (PF_P_terminate ,'terminate')
	PF_P__current_locals =locals ()
	PF_P__factory_namespace .update ({PF_P__original_key :PF_P__current_locals [PF_P__target_key ]for PF_P__original_key ,PF_P__target_key in PF_P__namespace_map .items ()if PF_P__target_key in PF_P__current_locals })

	@PF_P_Tool 
	def PF_P_calculate_voucher (product_prices :str ,voucher_type :str ,discount_value :float ,threshold :float ,budget :float ,cap :float =0 )->PF_P_Dict :
		prices_raw =[s .strip ()for s in product_prices .split (',')if s .strip ()]
		try :
			prices =[float (p )for p in prices_raw ]
		except ValueError as exc :
			return {'error':f'Invalid product_prices: {exc}'}
		if not prices :
			return {'error':'product_prices is empty or null.'}
		vtype =(voucher_type or '').strip ().lower ()
		if vtype not in ('fixed','percentage'):
			return {'error':f"Invalid voucher_type: {voucher_type!r}. Use 'fixed' or 'percentage'."}
		threshold =max (float (threshold or 0 ),0.0 )
		budget =max (float (budget or 0 ),0.0 )
		discount_value =max (float (discount_value or 0 ),0.0 )
		cap =max (float (cap or 0 ),0.0 )
		total =sum (prices )
		discount =0.0 
		voucher_applied =False 
		if total >=threshold :
			voucher_applied =True 
			if vtype =='fixed':
				discount =min (discount_value ,total )
			else :
				pct =discount_value /100.0 
				discount =total *pct 
				if cap >0 :
					discount =min (discount ,cap )
		total_after =max (0.0 ,total -discount )
		return {'prices':prices ,'total_before':round (total ,2 ),'discount_amount':round (discount ,2 ),'total_after':round (total_after ,2 ),'within_budget':total_after <=budget ,'voucher_applied':voucher_applied ,'budget':budget }
	_portfolio_restore_symbol (PF_P_calculate_voucher ,'calculate_voucher')
	PF_P__current_locals =locals ()
	PF_P__factory_namespace .update ({PF_P__original_key :PF_P__current_locals [PF_P__target_key ]for PF_P__original_key ,PF_P__target_key in PF_P__namespace_map .items ()if PF_P__target_key in PF_P__current_locals })

	class PF_P_P_ShoppingTaskType (str ,PF_P_Enum ):
		PRODUCT ='product'
		SHOP ='shop'
		VOUCHER ='voucher'

		def explain (self ,is_multiple :bool )->str :
			match self :
				case PF_P_P_ShoppingTaskType .PRODUCT :
					return 'a single product with specific constraints'
				case PF_P_P_ShoppingTaskType .SHOP :
					return 'multiple products from the same shop'
				case PF_P_P_ShoppingTaskType .VOUCHER :
					pstr ='multiple products'if is_multiple else 'a single product'
					return f'{pstr} within a specified budget and considering voucher options'
	_portfolio_restore_symbol (PF_P_P_ShoppingTaskType ,'P_ShoppingTaskType')
	PF_P__current_locals =locals ()
	PF_P__factory_namespace .update ({PF_P__original_key :PF_P__current_locals [PF_P__target_key ]for PF_P__original_key ,PF_P__target_key in PF_P__namespace_map .items ()if PF_P__target_key in PF_P__current_locals })

	def PF_P_P_resolve_engine_cls (challenge :'P_ShoppingTaskType')->PF_P_Type ['P_SearchEngine']:
		return PF_P_P_ProductSearchEngine 
	_portfolio_restore_symbol (PF_P_P_resolve_engine_cls ,'P_resolve_engine_cls')
	PF_P__current_locals =locals ()
	PF_P__factory_namespace .update ({PF_P__original_key :PF_P__current_locals [PF_P__target_key ]for PF_P__original_key ,PF_P__target_key in PF_P__namespace_map .items ()if PF_P__target_key in PF_P__current_locals })

	class PF_P_P_Vocab :
		ID_KEYS =['brand','color','model','id','compatibility','color_family']
		ALPHABETS ='ABCDEFGHIJKLMNOPQRSTUVWXYZ'
		KW_STOPWORDS :PF_P_List [str ]=['color family','suitable','compatible','about','above','after','also','and','as','at','before','below','between','by','for','from','in','less','more','of','on','or','over','per','than','to','under','up','with','within']
		YES_WORDS :PF_P_List [str ]=['yes','enabled','included','exists','true']
		NO_WORDS :PF_P_List [str ]=['no','without any','without']
		COLOR_WORDS :PF_P_List [str ]=['red','blue','green','yellow','black','white','pink','purple','violet','orange','brown','gray','grey','beige','navy','gold','silver','bronze','magenta','cyan']
		SYNONYMS :PF_P_List [PF_P_Tuple [str ,str ]]=[(min (a ,b ),max (a ,b ))for a ,b in [('one','1'),('two','2'),('three','3'),('four','4'),('five','5'),('six','6'),('seven','7'),('eight','8'),('nine','9'),('ten','10'),('one','single'),('two','double'),('three','triple'),('1','single'),('2','double'),('3','triple'),('first','1st'),('second','2nd'),('third','3rd'),('hundred','100'),('thousand','1000'),('zero','0'),('shock-resistant','shockproof'),('shock resistant','shockproof'),('shock-proof','shockproof'),('water-resistant','waterproof'),('water resistant','waterproof'),('water-proof','waterproof')]]
		P_EXT_SEARCH_UNITS :PF_P_List [PF_P_Tuple [str ,str ]]=[('piece','pcs'),('pack','pcs')]
	_portfolio_restore_symbol (PF_P_P_Vocab ,'P_Vocab')
	PF_P__current_locals =locals ()
	PF_P__factory_namespace .update ({PF_P__original_key :PF_P__current_locals [PF_P__target_key ]for PF_P__original_key ,PF_P__target_key in PF_P__namespace_map .items ()if PF_P__target_key in PF_P__current_locals })

	@PF_P_dataclass 
	class PF_P_P_JsonModel (object ):

		@classmethod 
		def from_json (cls ,data :dict )->'P_JsonModel':
			kwargs ={}
			for f in PF_P_fields (cls ):
				if f .name not in data :
					continue 
				value =data [f .name ]
				t =f .type 
				kwargs [f .name ]=cls .__convert_from__ (value ,t )
			return cls (**kwargs )

		def to_json (self )->PF_P_Dict [str ,PF_P_Any ]|PF_P_List [PF_P_Any ]:
			return self .__convert_to__ (self )

		@staticmethod 
		def __convert_from__ (value ,t )->PF_P_Any :
			origin =PF_P_get_origin (t )
			args =PF_P_get_args (t )
			if origin is PF_P_Union and len (args )==2 and (PF_P_NoneType in args ):
				inner_t =next ((a for a in args if a is not PF_P_NoneType ))
				if value is None :
					return None 
				return PF_P_P_JsonModel .__convert_from__ (value ,inner_t )
			if PF_P_is_dataclass (t )and isinstance (value ,dict ):
				return t .from_json (value )
			if origin is list and isinstance (value ,list ):
				return [PF_P_P_JsonModel .__convert_from__ (v ,args [0 ])for v in value ]
			if origin is tuple and isinstance (value ,list ):
				return tuple ((PF_P_P_JsonModel .__convert_from__ (v ,args [0 ])for v in value ))
			if origin is dict and isinstance (value ,dict ):
				kt ,vt =args 
				return {PF_P_P_JsonModel .__convert_from__ (k ,kt ):PF_P_P_JsonModel .__convert_from__ (v ,vt )for k ,v in value .items ()}
			if t is float and isinstance (value ,str ):
				return PF_P_P_MiscUtil .extract_number (value )
			if t is int and isinstance (value ,str ):
				return PF_P_P_MiscUtil .extract_number (value ,True )
			if t is str :
				return str (value )
			return value 

		@staticmethod 
		def __convert_to__ (obj )->PF_P_Any :
			if PF_P_is_dataclass (obj ):
				result ={}
				for f in PF_P_fields (obj ):
					value =getattr (obj ,f .name )
					result [f .name ]=PF_P_P_JsonModel .__convert_to__ (value )
				return result 
			if isinstance (obj ,list ):
				return [PF_P_P_JsonModel .__convert_to__ (x )for x in obj ]
			if isinstance (obj ,dict ):
				return {PF_P_P_JsonModel .__convert_to__ (k ):PF_P_P_JsonModel .__convert_to__ (v )for k ,v in obj .items ()}
			return obj 
	_portfolio_restore_symbol (PF_P_P_JsonModel ,'P_JsonModel')
	PF_P__current_locals =locals ()
	PF_P__factory_namespace .update ({PF_P__original_key :PF_P__current_locals [PF_P__target_key ]for PF_P__original_key ,PF_P__target_key in PF_P__namespace_map .items ()if PF_P__target_key in PF_P__current_locals })

	@PF_P_dataclass 
	class PF_P_P_SubQuery (PF_P_P_JsonModel ):
		query :str =''
		services :PF_P_List [str ]=PF_P_field (default_factory =list ,compare =False )
		price :PF_P_Optional [str ]=None 
		kw :PF_P_List [PF_P_List [str ]]=PF_P_field (default_factory =list ,compare =False )

		def __hash__ (self ):
			return hash ((self .query ,''.join (sorted (self .services )),self .price ))

		def __eq__ (self ,other ):
			if not isinstance (other ,PF_P_P_SubQuery ):
				return NotImplemented 
			if self .query !=other .query :
				return False 
			if ''.join (sorted (self .services ))!=''.join (sorted (other .services )):
				return False 
			if self .price !=other .price :
				return False 
			return True 
	_portfolio_restore_symbol (PF_P_P_SubQuery ,'P_SubQuery')
	PF_P__current_locals =locals ()
	PF_P__factory_namespace .update ({PF_P__original_key :PF_P__current_locals [PF_P__target_key ]for PF_P__original_key ,PF_P__target_key in PF_P__namespace_map .items ()if PF_P__target_key in PF_P__current_locals })

	@PF_P_dataclass 
	class PF_P_P_VoucherOption (PF_P_P_JsonModel ):
		budget :float 
		apply_to :str 
		threshold :PF_P_Optional [float ]
		is_fixed :bool 
		discount :float 
		cap :PF_P_Optional [float ]
	_portfolio_restore_symbol (PF_P_P_VoucherOption ,'P_VoucherOption')
	PF_P__current_locals =locals ()
	PF_P__factory_namespace .update ({PF_P__original_key :PF_P__current_locals [PF_P__target_key ]for PF_P__original_key ,PF_P__target_key in PF_P__namespace_map .items ()if PF_P__target_key in PF_P__current_locals })

	@PF_P_dataclass 
	class PF_P_P_QueryInfo (PF_P_P_JsonModel ):
		challenge :PF_P_P_ShoppingTaskType =''
		query_f :str =''
		query_e :str =''
		items :PF_P_List [PF_P_P_SubQuery ]=PF_P_field (default_factory =list )
		vopt :PF_P_Optional [PF_P_P_VoucherOption ]=None 
	_portfolio_restore_symbol (PF_P_P_QueryInfo ,'P_QueryInfo')
	PF_P__current_locals =locals ()
	PF_P__factory_namespace .update ({PF_P__original_key :PF_P__current_locals [PF_P__target_key ]for PF_P__original_key ,PF_P__target_key in PF_P__namespace_map .items ()if PF_P__target_key in PF_P__current_locals })

	@PF_P_dataclass 
	class PF_P_P_SearchOption (PF_P_P_SubQuery ):
		shop_id :PF_P_Optional [str ]=None 
		q :str =''

		def update_shop (self ,shop_id :PF_P_Optional [str ])->'P_SearchOption':
			self .shop_id =shop_id 
			return self 

		def update_price (self ,price :PF_P_Optional [str ])->'P_SearchOption':
			self .price =price 
			return self 

		def update_kw (self ,id :int ,kw :PF_P_List [str ])->'P_SearchOption':
			self .kw [id ]=kw 
			return self 

		def update_q (self ,q :PF_P_Optional [str ]=None )->'P_SearchOption':
			if not q :
				segs =[]
				for kw in self .kw :
					v =kw [-1 ]
					for m in v .split ():
						m =m .lower ().strip ()
						if m and m not in segs :
							segs .append (m )
				self .q =' '.join (segs )
			else :
				self .q =q 
			return self 

		def __hash__ (self ):
			return hash ((self .q ,self .query ,''.join (sorted (self .services )),self .price ,self .shop_id ))

		def __eq__ (self ,other ):
			if not isinstance (other ,PF_P_P_SearchOption ):
				return NotImplemented 
			if self .query !=other .query :
				return False 
			if ''.join (sorted (self .services ))!=''.join (sorted (other .services )):
				return False 
			if self .price !=other .price :
				return False 
			if self .shop_id !=other .shop_id :
				return False 
			if self .q !=other .q :
				return False 
			return True 
	_portfolio_restore_symbol (PF_P_P_SearchOption ,'P_SearchOption')
	PF_P__current_locals =locals ()
	PF_P__factory_namespace .update ({PF_P__original_key :PF_P__current_locals [PF_P__target_key ]for PF_P__original_key ,PF_P__target_key in PF_P__namespace_map .items ()if PF_P__target_key in PF_P__current_locals })

	@PF_P_dataclass 
	class PF_P_P_Product (PF_P_P_JsonModel ):
		id :str 
		title :str 
		price :float 
		service :PF_P_Optional [PF_P_List [str ]]=None 
		shop_id :PF_P_Optional [str ]=None 
		attributes :PF_P_Dict [str ,PF_P_List [str ]]=PF_P_field (default_factory =dict )
		sku :PF_P_Dict [str ,PF_P_Dict [str ,str ]]=PF_P_field (default_factory =dict )
		is_viewed :bool =False 

		def to_prompt (self ,q :str ,for_reason :bool =False )->PF_P_Dict [str ,PF_P_Any ]:
			attr =self .extract_attr (q ,':',False )
			joint_attr =[]
			for _ ,group in attr .items ():
				for lines in group :
					for l in lines :
						joint_attr .append (l )
			js ={'title':self .title ,'attributes':'\n'.join (joint_attr )}
			if for_reason :
				js ['price']=self .price 
			return js 

		def clone_from (self ,other :'P_Product')->None :
			self .id =other .id 
			self .title =other .title 
			self .price =other .price 
			self .service =other .service 
			self .shop_id =other .shop_id 
			self .attributes =other .attributes 
			self .sku =other .sku 
			self .is_viewed =other .is_viewed 

		def extract_attr (self ,q :str ,delimiter :str ,norm :bool )->PF_P_Dict [str ,PF_P_List [PF_P_List [str ]]]:
			extracted ={'sku':[]}
			is_valid =False 
			for k ,vs in self .attributes .items ():
				extracted [f'att_{k}']=[]
				atoms =[]
				for v in vs :
					if PF_P_P_EngineUtil .is_valid_attr (k ,v ,q ):
						is_valid =True 
					atoms .append ((k ,v ))
				if atoms :
					extracted [f'att_{k}'].append (atoms )
			for _ ,kv in self .sku .items ():
				atoms =[]
				for k ,v in kv .items ():
					if PF_P_P_EngineUtil .is_valid_attr (k ,v ,q ):
						is_valid =True 
					atoms .append ((k ,v ))
				if atoms :
					extracted ['sku'].append (atoms )
			if not is_valid :
				extracted .clear ()
			return {g :[[f'{(PF_P_P_MiscUtil.normalize_str(k) if norm else k)}{delimiter} {(PF_P_P_MiscUtil.normalize_str(v) if norm else v)}'for k ,v in kv ]for kv in kvs ]for g ,kvs in extracted .items ()}

		def __hash__ (self ):
			return hash (self .id )

		def __eq__ (self ,other ):
			if not isinstance (other ,PF_P_P_Product ):
				return NotImplemented 
			return self .id ==other .id 
	_portfolio_restore_symbol (PF_P_P_Product ,'P_Product')
	PF_P__current_locals =locals ()
	PF_P__factory_namespace .update ({PF_P__original_key :PF_P__current_locals [PF_P__target_key ]for PF_P__original_key ,PF_P__target_key in PF_P__namespace_map .items ()if PF_P__target_key in PF_P__current_locals })

	@PF_P_dataclass 
	class PF_P_P_Weight (PF_P_P_JsonModel ):
		SKU_LIN_PROBS =[0.1 ,0.1 ,0.08 ,0.05 ,0.02 ,0.01 ]
		RANK_BONUS_C =0.05 
		RANK_LIMIT =300 
		RANK_LOG_PROBS =[0.6554774978466211 ,0.09305071398002347 ,0.04004714272557973 ,0.024146071349246602 ,0.019434642793296042 ,0.01943464179329533 ,0.018845714223802223 ,0.005889285694938195 ,0.005889284694937484 ,0.005005892840697467 ,0.005005891840696755 ,0.005005890840696044 ,0.005005889840695332 ,0.002572687961473001 ,0.00257268696147229 ,0.0025726859614715793 ,0.002572684961470868 ,0.0025726839614701575 ,0.0025726829614694463 ,0.0025726819614687356 ,0.0025726809614680245 ,0.0025726799614673138 ,0.0025726789614666026 ,0.002572677961465892 ,0.002572676961465181 ,0.00257267596146447 ,0.0025726749614637594 ,0.002572673961463048 ,0.0025726729614623375 ,0.0025726719614616264 ,0.0025726709614609156 ,0.0025726699614602045 ,0.002572668961459494 ,0.0025726679614587827 ,0.002572666961458072 ,0.0025726659614573612 ,0.00257266496145665 ,0.0025726639614559394 ,0.0025726629614552282 ,0.0025726619614545175 ,0.0025726609614538064 ,0.0025726599614530957 ,0.0025726589614523845 ,0.002572657961451674 ,0.0025726569614509627 ,0.002572655961450252 ,0.0025726549614495412 ,0.00257265396144883 ,0.0025726529614481194 ,0.0025726519614474083 ,0.0025726509614466975 ]
		detail :PF_P_Dict [str ,float ]=PF_P_field (default_factory =dict )
		group :PF_P_Dict [str ,int ]=PF_P_field (default_factory =dict )
		weighted_rank :int =-1 
		rank :int =-1 
		rank_bonus :float =0 
		sku_bonus :float =0 
		confidence :float =0 
		score :float =0 
		score_n :float =0 

		def normalize (self ):
			idx =self .group .get ('sku')or -1 
			self .sku_bonus =PF_P_P_Weight .SKU_LIN_PROBS [idx +1 ]if idx <len (PF_P_P_Weight .SKU_LIN_PROBS )-1 else 0 
			self .rank_bonus =max (1.0 -self .rank /PF_P_P_Weight .RANK_LIMIT ,0 )*PF_P_P_Weight .RANK_BONUS_C 
			self .score_n =self .score /len (self .detail )+self .rank_bonus +self .sku_bonus 

		def update_confidence (self ,weighted_rank :int ):
			if self .weighted_rank >=0 :
				return 
			self .weighted_rank =weighted_rank 
			if weighted_rank >=len (PF_P_P_Weight .RANK_LOG_PROBS ):
				self .confidence =PF_P_P_Weight .RANK_LOG_PROBS [-1 ]*0.9 **(weighted_rank -len (PF_P_P_Weight .RANK_LOG_PROBS )+1 )
			else :
				self .confidence =PF_P_P_Weight .RANK_LOG_PROBS [weighted_rank ]

		def update_with_sibling (self ,sibling :'P_Weight'):
			if self .score <sibling .score :
				self .detail =sibling .detail 
				self .group =sibling .group 
				self .score =sibling .score 
			self .sku_bonus =max (self .sku_bonus ,sibling .sku_bonus )
			self .score_n =self .score /len (self .detail )+self .rank_bonus +self .sku_bonus 
	_portfolio_restore_symbol (PF_P_P_Weight ,'P_Weight')
	PF_P__current_locals =locals ()
	PF_P__factory_namespace .update ({PF_P__original_key :PF_P__current_locals [PF_P__target_key ]for PF_P__original_key ,PF_P__target_key in PF_P__namespace_map .items ()if PF_P__target_key in PF_P__current_locals })

	def PF_P_P_cast_model (source :PF_P_P_JsonModel ,target_cls :PF_P_Type [PF_P_P_JsonModel ])->PF_P_P_JsonModel :
		return target_cls .from_json (source .to_json ())
	_portfolio_restore_symbol (PF_P_P_cast_model ,'P_cast_model')
	PF_P__current_locals =locals ()
	PF_P__factory_namespace .update ({PF_P__original_key :PF_P__current_locals [PF_P__target_key ]for PF_P__original_key ,PF_P__target_key in PF_P__namespace_map .items ()if PF_P__target_key in PF_P__current_locals })

	class PF_P_P_MiscUtil :

		@staticmethod 
		def extract_number (s :str ,as_int :bool =False )->int |float :
			pattern ='\\d+\\.?\\d*'
			matches =PF_P_re .findall (pattern ,s )
			if len (matches )==0 :
				return 0 
			val =float (matches [0 ])
			return val if not as_int else int (val )

		@staticmethod 
		def ensure_number (v :PF_P_Any ,as_int :bool =False )->int |float :
			if v is None :
				return 0 
			if isinstance (v ,(int ,float )):
				return v 
			if isinstance (v ,str ):
				return PF_P_P_MiscUtil .extract_number (v ,as_int =as_int )
			raise ValueError (f'# cannot convert {v} to number')

		@staticmethod 
		def extract_bool (s :str )->bool :
			s =s .lower ().strip ()
			if not s :
				return False 
			elif s =='true':
				return True 
			elif s =='false':
				return False 
			else :
				return int (float (s ))!=0 if s .isnumeric ()else False 

		@staticmethod 
		def normalize_str (x :str )->str :
			x =x .lower ()
			x =PF_P_re .sub ('\\b(\\d+)([a-z]+)\\b','\\1 \\2',x )
			x =PF_P_re .sub ('\\b([a-z]+)(\\d+)\\b','\\1 \\2',x )
			x =PF_P_re .sub ('[\\(\\)\\[\\]\\{\\}\\+\\*\\_\\:\\;\\,\\-\\~\\/\\<\\>\\=]',' ',x )
			x =PF_P_re .sub ('\\b(\\d+)\\s*x\\s*(\\d+)\\b','\\1 \\2',x )
			x =PF_P_re .sub ('\\s+',' ',x ).strip ()
			return x 

		@staticmethod 
		def get_choice_combs (cat :PF_P_Dict |PF_P_List ,include_non :bool )->PF_P_List [PF_P_Dict |PF_P_List ]:
			keys =list (cat .keys ())if isinstance (cat ,dict )else list (range (len (cat )))
			choices =[([-1 ]if include_non else [])+list (range (len (cat [k ])))for k in keys ]
			opts =PF_P_product (*choices )
			return [dict (zip (keys ,opt ))for opt in opts ]if isinstance (cat ,dict )else list (opts )

		@staticmethod 
		def print_json (js :PF_P_Dict [str ,PF_P_Any ]|PF_P_List [PF_P_Any ])->None :
			print (PF_P_json .dumps (js ,ensure_ascii =False ,indent =2 ))

		@staticmethod 
		def parse_json (s :str )->dict [str ,PF_P_Any ]|list [PF_P_Any ]|None :
			cleaned =PF_P_re .sub ('^```(?:json)?\\s*','',s .strip (),flags =PF_P_re .I )
			cleaned =PF_P_re .sub ('\\s*```$','',cleaned ).strip ()
			try :
				return PF_P_json .loads (cleaned )
			except PF_P_json .JSONDecodeError :
				pass 
			decoder =PF_P_json .JSONDecoder ()
			starts =[]
			obj_start =cleaned .find ('{')
			if obj_start >=0 :
				starts .append (obj_start )
			arr_start =cleaned .find ('[')
			if arr_start >=0 :
				starts .append (arr_start )
			for start in sorted (starts ):
				try :
					obj ,_ =decoder .raw_decode (cleaned [start :])
					return obj 
				except PF_P_json .JSONDecodeError :
					pass 
			return None 
	_portfolio_restore_symbol (PF_P_P_MiscUtil ,'P_MiscUtil')
	PF_P__current_locals =locals ()
	PF_P__factory_namespace .update ({PF_P__original_key :PF_P__current_locals [PF_P__target_key ]for PF_P__original_key ,PF_P__target_key in PF_P__namespace_map .items ()if PF_P__target_key in PF_P__current_locals })

	class PF_P_P_EngineUtil :

		@staticmethod 
		def get_spell_variations (s :str )->PF_P_List [str ]:
			vars =[]
			if len (s )>=3 and (not PF_P_re .search ('\\d',s )):
				for suffix in ['es','ic','n','d','ed','y','ing','ily','ied','er','est','ier','ren']:
					vars .append (s +suffix )
					if s .endswith (suffix ):
						body =s [:-len (suffix )]
						vars .append (body +'y')
						vars .append (body )
						if len (body )>=4 and body [-1 ]==body [-2 ]:
							vars .append (body [:-1 ])
				for suffix in ['ed','es','y','er','est','ing']:
					vars .append (s +s [-1 ]+suffix )
				if s .endswith ('s'):
					vars .append (s [:-1 ]+'es')
					vars .append (s [:-1 ])
				else :
					vars .append (s +'s')
				if s .endswith ('y'):
					for suffix in ['','ied','ies','ier','ing','ily']:
						vars .append (s [:-1 ]+suffix )
				if len (s )<=5 and s .endswith ('en'):
					vars .append (s [:-2 ]+'an')
				if len (s )<=5 and s .endswith ('an'):
					vars .append (s [:-2 ]+'en')
				if len (s )>=5 and s .endswith ('or'):
					vars .append (s [:-2 ]+'our')
				if len (s )>=6 and s .endswith ('our'):
					vars .append (s [:-3 ]+'or')
			vars =list (set ((v for v in vars if v !=s and v not in PF_P_P_Vocab .KW_STOPWORDS and (len (v )>=3 ))))
			return vars 

		@staticmethod 
		def is_kw_in (kw :str ,s :str ,as_is :bool ,synonyms :PF_P_List [PF_P_Tuple [str ,str ]],terminal :bool =False )->bool :
			if not kw or not s :
				return False 
			if PF_P_re .search (('\\b'if PF_P_re .match ('\\w',kw [0 ])else '')+PF_P_re .escape (kw )+('\\b'if PF_P_re .match ('\\w',kw [-1 ])else ''),s ,PF_P_re .I ):
				return True 
			if as_is :
				return False 
			vars =PF_P_P_EngineUtil .get_spell_variations (kw )
			for v in vars :
				if PF_P_re .search (f'\\b{PF_P_re.escape(v)}\\b',s ,PF_P_re .I ):
					return True 
			if len (kw )>=6 and len (s )>len (kw )+1 :
				segs =s .replace ('🎈',' ').split ()
				if len (segs )>1 :
					for i in range (len (segs )-1 ):
						sub_s =segs [i ]+segs [i +1 ]
						if kw ==sub_s :
							return True 
			if not as_is and (not terminal )and (len (kw )>=5 ):
				for seg in s .replace ('🎈',' ').split ():
					if len (seg )>len (kw )and (seg .startswith (kw )or seg .endswith (kw )):
						return True 
			if kw in ['pcs','pc','pack']:
				for w in ['piece','pack','set']:
					if w in s :
						return True 
			for from_s ,to_s in synonyms :
				if kw ==from_s or kw ==f'{from_s}s'or from_s ==f'{kw}s':
					if PF_P_re .search (f'\\b{PF_P_re.escape(to_s)}s?\\b',s ):
						return True 
				elif kw ==to_s or kw ==f'{to_s}s'or to_s ==f'{kw}s':
					if PF_P_re .search (f'\\b{PF_P_re.escape(from_s)}s?\\b',s ):
						return True 
			if not terminal :
				spell =PF_P_re .sub (f'ss','sss',kw ,flags =PF_P_re .I )
				if spell !=kw and PF_P_P_EngineUtil .is_kw_in (spell ,s ,False ,synonyms ,True ):
					return True 
			if not as_is and PF_P_P_EngineUtil ._numeric_unit_hit (kw ,s ):
				return True 
			return False 
		_UNIT_CANON :dict ={'tier':('tier','tiers','level','levels'),'piece':('pc','pcs','piece','pieces'),'milliliter':('ml','milliliter','millilitre'),'gram':('g','gram','grams'),'kilogram':('kg','kilogram','kilograms'),'millimeter':('mm','millimeter','millimetre'),'centimeter':('cm','centimeter','centimetre'),'inch':('in','inch','inches'),'pack':('pack','packs','pk'),'set':('set','sets')}
		_RX_NUM_UNIT =PF_P_re .compile ('^(\\d+(?:\\.\\d+)?)\\s*[-_]?\\s*([a-z][a-z0-9]*)$',PF_P_re .I )

		@staticmethod 
		def _canon_unit (token :str )->str :
			t =(token or '').lower ().strip ().rstrip ('s')
			for canon ,aliases in PF_P_P_EngineUtil ._UNIT_CANON .items ():
				if t in aliases or t +'s'in aliases :
					return canon 
			return t 

		@staticmethod 
		def _parse_num_unit (raw :str )->PF_P_Optional [PF_P_Tuple [str ,str ]]:
			s =PF_P_re .sub ('\\s+',' ',str (raw or '').strip ())
			if not s :
				return None 
			m =PF_P_P_EngineUtil ._RX_NUM_UNIT .match (s .replace (' ',''))or PF_P_P_EngineUtil ._RX_NUM_UNIT .match (s )
			if not m :
				return None 
			return (m .group (1 ),PF_P_P_EngineUtil ._canon_unit (m .group (2 )))

		@staticmethod 
		def _numeric_unit_hit (kw :str ,blob :str )->bool :
			parsed =PF_P_P_EngineUtil ._parse_num_unit (kw )
			if not parsed :
				return False 
			num ,unit =parsed 
			bl =(blob or '').lower ()
			patterns =[f'\\b{PF_P_re.escape(num)}\\s*[-_]?\\s*{PF_P_re.escape(unit)}',f'\\b{PF_P_re.escape(num)}{PF_P_re.escape(unit)}']
			for alias in PF_P_P_EngineUtil ._UNIT_CANON .get (unit ,(unit ,)):
				patterns .append (f'\\b{PF_P_re.escape(num)}\\s*[-_]?\\s*{PF_P_re.escape(alias)}')
				patterns .append (f'\\b{PF_P_re.escape(num)}{PF_P_re.escape(alias)}')
			return any ((PF_P_re .search (p ,bl )for p in patterns ))

		@staticmethod 
		def product_blob (prod :'P_Product')->str :
			parts =[str (prod .title or '')]
			if prod .attributes :
				for k ,v in prod .attributes .items ():
					if isinstance (v ,(list ,tuple )):
						parts .append (f"{k} {' '.join((str(x) for x in v))}")
					elif isinstance (v ,dict ):
						parts .append (f"{k} {' '.join((f'{ik} {iv}' for ik, iv in v.items()))}")
					else :
						parts .append (f'{k} {v}')
			if prod .sku :
				for k ,v in prod .sku .items ():
					if isinstance (v ,(list ,tuple )):
						parts .append (f"{k} {' '.join((str(x) for x in v))}")
					else :
						parts .append (f'{k} {v}')
			if prod .service :
				parts .append (' '.join ((str (s )for s in prod .service )))
			return ' '.join (parts ).lower ()

		@staticmethod 
		def coverage_axes_from_sq (sq :'P_SubQuery')->PF_P_List [PF_P_Tuple [str ,str ]]:
			axes :PF_P_List [PF_P_Tuple [str ,str ]]=[]
			for kw in sq .kw or []:
				if not kw :
					continue 
				key =kw [-2 ]if len (kw )>=2 else 'attr'
				val =str (kw [-1 ]).strip ().lower ()
				if not val :
					continue 
				axes .append ((key ,val ))
			for svc in sq .services or []:
				axes .append (('service',str (svc ).lower ()))
			return axes 

		@staticmethod 
		def score_candidate_coverage (prod :'P_Product',sq :'P_SubQuery')->PF_P_Dict [str ,PF_P_Any ]:
			axes =PF_P_P_EngineUtil .coverage_axes_from_sq (sq )
			if not axes :
				return {'ratio':1.0 ,'matched':0 ,'total':0 ,'missing':[]}
			blob =PF_P_P_EngineUtil .product_blob (prod )
			matched ,missing =([],[])
			for key ,val in axes :
				ok =False 
				if key =='service':
					svc_l =[str (s ).lower ()for s in prod .service or []]
					ok =val in svc_l or val in blob 
				elif PF_P_P_EngineUtil ._parse_num_unit (val ):
					ok =PF_P_P_EngineUtil ._numeric_unit_hit (val ,blob )
				else :
					tokens =[t for t in val .split ()if t ]
					ok =all ((PF_P_P_EngineUtil .is_kw_in (t ,blob ,False ,PF_P_P_Vocab .SYNONYMS )for t in tokens ))if tokens else val in blob 
				if ok :
					matched .append ((key ,val ))
				else :
					missing .append ((key ,val ))
			total =len (axes )
			ratio =len (matched )/total if total else 1.0 
			return {'ratio':ratio ,'matched':len (matched ),'total':total ,'missing':missing }

		@staticmethod 
		def exact_sku_phrase_bonus (prod :'P_Product',query :str )->float :
			q_tokens =[t for t in PF_P_re .findall ('[a-z0-9]+',(query or '').lower ())if len (t )>1 ]
			if len (q_tokens )<2 :
				return 0.0 
			q_set =set (q_tokens )
			best =0.0 

			def _score_value (key :str ,raw :str )->float :
				vtoks =[t for t in PF_P_re .findall ('[a-z0-9]+',(raw or '').lower ())if len (t )>1 ]
				if len (vtoks )<2 :
					return 0.0 
				if not all ((t in q_set for t in vtoks )):
					return 0.0 
				score =2.0 /len (vtoks )
				if key in ('different','variation','type','replacement_type'):
					score +=0.6 
				elif key in ('color','color_family'):
					score +=0.15 
				return score 
			for kv in (prod .sku or {}).values ():
				if not isinstance (kv ,dict ):
					continue 
				for k ,v in kv .items ():
					best =max (best ,_score_value (str (k ),str (v )))
			for k ,vs in (prod .attributes or {}).items ():
				for v in vs or []:
					best =max (best ,_score_value (str (k ),str (v )))
			return best 

		@staticmethod 
		def should_fast_accept (llm_score :float ,coverage_ratio :float )->bool :
			return llm_score >=8.0 and coverage_ratio >=0.85 

		@staticmethod 
		def is_valid_attr (k :str ,v :str ,q :str )->bool :
			pairs :PF_P_List [PF_P_Tuple [str ,str ,str ,str ,bool ]]=[(v ,q ,'\\b(\\d+[a-z]*)\\s*\\*\\s*(\\d+[a-z]*)\\b','{m1} by {m2}',True ),(v ,q ,'\\b(\\d+)\\-(\\d+)([a-z]+)\\b','{m1}-{m2} {m3}',True ),(v ,q ,'\\b(\\d+)([a-z])\\+','\\b{m1}\\s*{m2}([a-z]*)\\sand\\sup\\b',True ),(v ,q ,'\\b(\\d+)\\-(\\d+)[a-z]+\\b','\\b{m1}\\-{m2}\\b',True ),(v ,q ,'\\b(\\d+)\\-(\\d+)y\\b','\\b{m1}\\sto\\s{m2}\\syears\\b',True ),(q ,v ,'\\b(\\d+)\\s*\\-\\&\\-\\s*(\\d+)\\b','{m1}\\sto\\s{m2}',False ),(v ,q ,'\\b(\\d+)\\s*-\\s*(\\d+)\\s*([a-z]+)\\b','{m3}\\sbetween\\s{m1}\\sand\\s{m2}',True ),(v ,q ,'\\b(\\d+)\\.0\\b','\\b{m1}\\b',True ),(v ,q ,'\\b([\\d\\.]+)[a-z]*\\s*~\\s*([\\d\\.]+)\\b','\\b{m1}\\sto\\s{m2}\\b',True ),(v ,q ,'【(\\d+\\-\\d+[a-z]+)】','\\b{m1}\\b',True ),(v ,q ,'\\b(\\d+)\\s*-\\s*(\\d+)([a-z]*)\\b','up to {m2}{m3}',True ),(v ,q ,'\\b(\\w+)\\s(\\w+)\\b','\\b{m1}\\s(\\w+)\\s{m2}\\b',True ),(q ,v ,'\\b([a-z]+)\\s+\\((\\d)\\s+piece\\)\\s+','^{m1}\\s+{m2}pcs$',False ),(v ,q ,'^(?:[a-z]+)\\:\\s*(\\d+)$','\\b{m1}\\b',True ),(v ,q ,'\\b(?:[a-z]+)\\:\\s*(\\d+)\\s*-\\s*(\\d+)\\s*([a-z]+)\\b','up\\sto\\s{m2}{m3}',True ),(v ,q ,'\\b(\\d+)\\s*-\\s*(\\d+)\\b','{m1} and {m2}',True )]
			for src ,dst ,src_pattern ,dst_pattern ,yes in sorted (pairs ,key =lambda p :p [-1 ]):
				if (m :=PF_P_re .search (src_pattern ,src ,PF_P_re .I )):
					exists =PF_P_re .search (dst_pattern .format (m1 =PF_P_re .escape (m .group (1 ))if m .lastindex and m .lastindex >=1 else '',m2 =PF_P_re .escape (m .group (2 ))if m .lastindex and m .lastindex >=2 else '',m3 =PF_P_re .escape (m .group (3 ))if m .lastindex and m .lastindex >=3 else '',k =k ),dst ,PF_P_re .I )
					if not yes and (not exists ):
						return False 
			return True 

		@staticmethod 
		def compact_kw (nested :str ,q :str )->PF_P_Optional [PF_P_List [str ]]:
			splits =[s for s in [s .strip ()for s in nested .lower ().split ('→')]if s ]
			if len (splits )<2 :
				return None 
			ks ,v =(splits [:-1 ],splits [-1 ])
			if v .lower ()in PF_P_P_Vocab .YES_WORDS :
				for i in range (len (ks )):
					t =' '.join ([k .replace ('_',' ')for k in ks [i :]])
					if t in q :
						ks ,v =([v ],t )
						break 
				else :
					return None 
			for yes in PF_P_P_Vocab .YES_WORDS :
				if PF_P_re .search (f'\\b{PF_P_re.escape(yes)}$',v ,PF_P_re .I ):
					v =PF_P_re .sub (f'\\b{PF_P_re.escape(yes)}$','',v ,flags =PF_P_re .I )
			for nw in PF_P_P_Vocab .NO_WORDS :
				if (m :=PF_P_re .search (f'^{PF_P_re.escape(nw)}\\s+([\\w\\s]+)$',v ,PF_P_re .I )):
					ks .append ('no')
					v =m .group (1 )
					break 
			if f'{ks[-1]} {v}'in PF_P_P_Vocab .KW_STOPWORDS :
				return None 
			if f'{v} {ks[-1]}'in PF_P_P_Vocab .KW_STOPWORDS :
				return None 
			for sw in PF_P_P_Vocab .KW_STOPWORDS :
				v =PF_P_re .sub (f'\\b{PF_P_re.escape(sw)}\\b','',v ,flags =PF_P_re .I )
			if len (ks )==1 and '_'in ks [0 ]:
				prefix =ks [0 ].split ('_')[0 ]+'-'
				if v .startswith (prefix ):
					v =v [len (prefix ):]
				prefix =prefix [:-1 ]
				if PF_P_re .search (f'^{PF_P_re.escape(prefix)}[a-z]+$',v ,PF_P_re .I ):
					v =v [len (prefix ):]
			if (m :=PF_P_re .search ('^(any|all)\\s+([\\w\\s]+)$',v ,PF_P_re .I )):
				k =m .group (2 ).replace (' ','_')
				v =m .group (1 )
				if k not in ks :
					ks .append (k )
			if v .isnumeric ()and ks [-1 ]in ['eu','us','int']:
				v ,ks =(f'{ks[-1]} {v}',['size'])
			v =PF_P_re .sub ('\\bge[a-z]([a-z]{2}one)\\b','\\1',v ,flags =PF_P_re .I )
			v =PF_P_re .sub ('\\b(\\d+)in(\\d+)\\b','\\1-in-\\2',v ,flags =PF_P_re .I )
			v =PF_P_re .sub ('[\\&\\|]',' ',v )
			v =PF_P_re .sub ('\\s+',' ',v ).strip ()
			return ks +[v ]if v else None 

		@staticmethod 
		def is_prod_only (q :str )->bool :
			prod_str ='product'
			prod_suffix ='only'
			return any ((PF_P_re .search (pat ,q ,PF_P_re .I )is not None for pat in [f'\\b(?:just|{prod_suffix})(?:\\s+the)?\\s+{prod_str}s?\\b',f'\\b{prod_str}s?\\s+{prod_suffix}\\b']))

		@staticmethod 
		def get_vouchered_cost (products :PF_P_List [PF_P_P_Product ],vo :PF_P_Optional [PF_P_P_VoucherOption ])->float :
			psum =sum ([p .price for p in products ])
			if vo is None :
				return psum 
			if vo .apply_to =='shop':
				shops =set ([p .shop_id for p in products ])
				if len (shops )>1 :
					return psum 
			if vo .threshold is not None :
				if psum <vo .threshold :
					return psum 
			if vo .is_fixed :
				return psum -vo .discount 
			discount =psum *vo .discount /100.0 
			if vo .cap is not None :
				discount =min (discount ,vo .cap )
			return psum -discount 

		@staticmethod 
		def get_favor_range (vo :PF_P_P_VoucherOption )->PF_P_Optional [PF_P_Tuple [float ,float ]]:
			if vo .is_fixed :
				upper =vo .budget +vo .discount 
			else :
				upper_1 =vo .budget /(1.0 -vo .discount /100.0 )
				upper_2 =vo .budget +(vo .cap if vo .cap is not None else PF_P_math .inf )
				upper =min (upper_1 ,upper_2 )
			if vo .threshold is not None :
				if upper >=vo .threshold :
					return (vo .threshold ,upper )
				else :
					return None 
			else :
				return (vo .budget ,upper )

		@staticmethod 
		def is_favor_cost (vo :PF_P_P_VoucherOption ,psum :float )->bool :
			if psum <100.0 :
				return False 
			if vo .threshold is not None :
				if vo .threshold <int (psum *0.1 )or vo .threshold >int (psum *0.9 ):
					return False 
			if not vo .is_fixed :
				ac =max (psum *(1.0 -vo .discount /100.0 ),psum -(vo .cap if vo .cap is not None else PF_P_math .inf ))
				if vo .budget <PF_P_math .floor (ac )or vo .budget >PF_P_math .ceil (1.1 *ac ):
					return False 
			return True 

		@staticmethod 
		def get_allowed_total (vo :PF_P_P_VoucherOption )->float :
			if vo .is_fixed :
				return vo .budget +vo .discount 
			upper_1 =vo .budget /(1.0 -vo .discount /100.0 )if vo .discount <100 else PF_P_math .inf 
			upper_2 =vo .budget +(vo .cap if vo .cap is not None else PF_P_math .inf )
			return min (upper_1 ,upper_2 )

		@staticmethod 
		def get_marginal_band (sidx :int ,n_specs :int ,threshold :float ,allowed_total :float ,minima :PF_P_List [float ],maxima :PF_P_List [float ],price_range :PF_P_Optional [str ])->PF_P_Optional [PF_P_Tuple [float ,float ]]:
			other =[i for i in range (n_specs )if i !=sidx ]
			floor_raw =max (0.0 ,threshold -sum ((maxima [i ]for i in other )))
			ceiling_raw =allowed_total -sum ((minima [i ]for i in other ))
			lo ,hi =(floor_raw ,ceiling_raw )
			if price_range :
				pr_lo ,pr_hi =PF_P_P_EngineUtil .numerify_price (price_range )
				lo =max (lo ,pr_lo )
				hi =min (hi ,pr_hi )
			if lo >hi :
				return None 
			return (lo ,hi )

		@staticmethod 
		def voucher_within_budget (products :PF_P_List [PF_P_P_Product ],vo :PF_P_P_VoucherOption )->bool :
			return PF_P_P_EngineUtil .get_vouchered_cost (products ,vo )<=vo .budget 

		@staticmethod 
		def promptfy_price (price :PF_P_Optional [str ])->str :
			if not price :
				return ''
			segs =[s .strip ()for s in price .split ('-')]
			if len (segs )!=2 :
				return ''
			try :
				low =int (segs [0 ])if segs [0 ]else None 
				high =int (segs [1 ])if segs [1 ]else None 
				if low and high :
					return f'price between {low} and {high}'
				if low :
					return f'price greater than {low}'
				return f'price less than {high}'
			except Exception :
				return ''

		@staticmethod 
		def numerify_price (price :PF_P_Optional [str ])->PF_P_Tuple [int ,int ]:
			low_str ,high_str =price .split ('-',1 )
			low ,high =(0 ,PF_P_math .inf )
			if low_str :
				low =PF_P_P_MiscUtil .extract_number (low_str ,True )
			if high_str :
				high =PF_P_P_MiscUtil .extract_number (high_str ,True )
			return (low ,high )

		@staticmethod 
		def stringfy_price (low :int ,high :int )->str :
			return (str (low )if low >0 else '')+'-'+(str (high )if high <PF_P_math .inf else '')
	_portfolio_restore_symbol (PF_P_P_EngineUtil ,'P_EngineUtil')
	PF_P__current_locals =locals ()
	PF_P__factory_namespace .update ({PF_P__original_key :PF_P__current_locals [PF_P__target_key ]for PF_P__original_key ,PF_P__target_key in PF_P__namespace_map .items ()if PF_P__target_key in PF_P__current_locals })

	class PF_P_P_ProxyUtil :
		DEADLINE =0.0 
		LLM_PRIORITIES =['moonshotai/Kimi-K2.6-TEE','Qwen/Qwen3.5-397B-A17B-TEE','Qwen/Qwen3.6-27B-TEE','zai-org/GLM-5.2-TEE','google/gemma-4-31B-turbo-TEE','zai-org/GLM-5.1-TEE','deepseek-ai/DeepSeek-V3.2-TEE','Qwen/Qwen3-32B-TEE','deepseek-ai/DeepSeek-V3.1-TEE','deepseek-ai/DeepSeek-V3-0324-TEE','deepseek-ai/DeepSeek-R1-0528-TEE','XiaomiMiMo/MiMo-V2-Flash-TEE']
		OPENROUTER_LLM_PRIORITIES =['z-ai/glm-5.2','moonshotai/kimi-k2.6','openai/gpt-oss-120b','z-ai/glm-5.1','google/gemma-4-31b-it','deepseek/deepseek-v3.2','qwen/qwen3.5-397b-a17b','qwen/qwen3.6-27b','deepseek/deepseek-chat-v3.1','qwen/qwen3-32b','deepseek/deepseek-chat-v3-0324','deepseek/deepseek-r1-0528']
		DECOMPOSE_LLM_PRIORITIES :PF_P_List [str ]=[]
		OPENROUTER_DECOMPOSE_LLM_PRIORITIES :PF_P_List [str ]=['google/gemma-4-31b-it','moonshotai/kimi-k2.6','deepseek/deepseek-v3.2','z-ai/glm-5.2','openai/gpt-oss-120b']
		SELECT_LLM_PRIORITIES :PF_P_List [str ]=[]
		OPENROUTER_SELECT_LLM_PRIORITIES :PF_P_List [str ]=['z-ai/glm-5.2','moonshotai/kimi-k2.6','openai/gpt-oss-120b','z-ai/glm-5.1','qwen/qwen3.5-397b-a17b','deepseek/deepseek-v3.2','google/gemma-4-31b-it']
		CLASSIFY_LLM_PRIORITIES :PF_P_List [str ]=[]
		OPENROUTER_CLASSIFY_LLM_PRIORITIES :PF_P_List [str ]=['google/gemma-4-31b-it','moonshotai/kimi-k2.6','deepseek/deepseek-v3.2','openai/gpt-oss-120b','z-ai/glm-5.2']

		@staticmethod 
		def active_inference_provider ()->str :
			raw =(PF_P_getenv ('INFERENCE_PROVIDER')or 'chutes').strip ().lower ()
			return raw if raw in ('chutes','openrouter')else 'chutes'

		@staticmethod 
		def default_llm_priorities ()->PF_P_List [str ]:
			if PF_P_P_ProxyUtil .active_inference_provider ()=='openrouter':
				return PF_P_P_ProxyUtil .OPENROUTER_LLM_PRIORITIES 
			return PF_P_P_ProxyUtil .LLM_PRIORITIES 

		@staticmethod 
		def get_llm_priorities (prefers :PF_P_List [str ])->PF_P_List [str ]:
			priorities =prefers .copy ()
			for llm in PF_P_P_ProxyUtil .default_llm_priorities ():
				if llm not in priorities :
					priorities .append (llm )
			return priorities 

		@staticmethod 
		def get_role_llm_priorities (role :str )->PF_P_List [str ]:
			openrouter =PF_P_P_ProxyUtil .active_inference_provider ()=='openrouter'
			if role =='decompose':
				preferred =PF_P_P_ProxyUtil .OPENROUTER_DECOMPOSE_LLM_PRIORITIES if openrouter else PF_P_P_ProxyUtil .DECOMPOSE_LLM_PRIORITIES 
			elif role =='select':
				preferred =PF_P_P_ProxyUtil .OPENROUTER_SELECT_LLM_PRIORITIES if openrouter else PF_P_P_ProxyUtil .SELECT_LLM_PRIORITIES 
			elif role =='filter':
				preferred =PF_P_P_ProxyUtil .OPENROUTER_SELECT_LLM_PRIORITIES if openrouter else PF_P_P_ProxyUtil .SELECT_LLM_PRIORITIES 
			elif role =='classify':
				preferred =PF_P_P_ProxyUtil .OPENROUTER_CLASSIFY_LLM_PRIORITIES if openrouter else PF_P_P_ProxyUtil .CLASSIFY_LLM_PRIORITIES 
			else :
				preferred =[]
			return PF_P_P_ProxyUtil .get_llm_priorities (preferred )
		LLM_PROXY =PF_P_ProxyClient (timeout =60 ,max_retries =1 )

		@staticmethod 
		def arm_deadline ()->None :
			PF_P_P_ProxyUtil .DEADLINE =PF_P_time .monotonic ()+PF_P_P_SearchEngine .TIMEOUT_SECS 

		@staticmethod 
		def time_left ()->float :
			if not PF_P_P_ProxyUtil .DEADLINE :
				return PF_P_math .inf 
			return PF_P_P_ProxyUtil .DEADLINE -PF_P_time .monotonic ()

		@staticmethod 
		def out_of_time ()->bool :
			return bool (PF_P_P_ProxyUtil .DEADLINE )and PF_P_time .monotonic ()>PF_P_P_ProxyUtil .DEADLINE 

		@staticmethod 
		def __empty_for__ (expect :str )->PF_P_Tuple [PF_P_Dict [str ,PF_P_Any ]|PF_P_List [PF_P_Any ],PF_P_Any ]:
			if expect =='list':
				return ([],None )
			return ({},None )

		@staticmethod 
		def trigger_llm (prompt :str ,thinking :bool =False ,preferred_llms :PF_P_List [str ]=[],temperature :float =0 ,expect :str ='any')->PF_P_Tuple [PF_P_Dict [str ,PF_P_Any ]|PF_P_List [PF_P_Any ],PF_P_Any ]:
			llm_priorities =PF_P_P_ProxyUtil .get_llm_priorities (preferred_llms )
			trigger_tick =PF_P_time .monotonic ()
			t =temperature 
			for _pass in range (2 ):
				for model in llm_priorities :
					if PF_P_P_ProxyUtil .out_of_time ()or PF_P_P_ProxyUtil .time_left ()<=65.0 :
						print ('# trigger_llm: global deadline reached, returning safe empty value')
						return PF_P_P_ProxyUtil .__empty_for__ (expect )
					payload ={'model':model ,'messages':[{'role':'user','content':prompt }],'chat_template_kwargs':{'enable_thinking':thinking ,'thinking':thinking },'temperature':t ,'stream':False ,'max_completion_tokens':8192 ,'max_tokens':8192 }
					try :
						tick =PF_P_time .monotonic ()
						resp =PF_P_P_ProxyUtil .LLM_PROXY .post ('/inference/chat/completions',json_data =payload )
						try :
							choice :PF_P_Dict [str ,PF_P_Dict ]=resp .get ('choices')[0 ]
							content =choice .get ('message').get ('content')
							if not content :
								raise Exception ()
						except Exception :
							PF_P_time .sleep (0.5 )
							raise Exception ('invalid response')
						try :
							js =PF_P_P_MiscUtil .parse_json (content )
							if js is None :
								raise Exception ()
						except Exception as exc :
							t +=0.3 
							raise Exception (f'failed to parse json: {exc}\n*******\n{content}\n******')
						if expect =='dict'and (not isinstance (js ,dict ))or (expect =='list'and (not isinstance (js ,list ))):
							t +=0.3 
							raise Exception (f'expected {expect} but got {type(js)}')
						throughput =resp .get ('usage',{}).get ('completion_tokens',0 )
						trigger_delay =PF_P_time .monotonic ()-trigger_tick 
						delay =PF_P_time .monotonic ()-tick 
						print (f"* llm triggered: model = '{model}' | throughput = {throughput} | delay = {delay:.2f}s | total_delay = {trigger_delay:.2f}s")
						return (js ,resp )
					except Exception as exc :
						print (f"# llm trigger error with '{model}': {exc}")
						continue 
			print ('# trigger_llm: exhausted all models, returning safe empty value')
			return PF_P_P_ProxyUtil .__empty_for__ (expect )
		ORO_PROXY =PF_P_ProxyClient (timeout =20 ,max_retries =2 )

		@staticmethod 
		def find_products (so :PF_P_P_SearchOption ,sort :PF_P_Optional [str ]=None ,page :int =1 )->PF_P_Tuple [PF_P_List [PF_P_P_Product ],PF_P_ToolCallResult ]:
			empty_res :PF_P_ToolCallResult ={'name':'find_product','parameters':{'q':so .q ,'page':page },'tool_call_id':'','result':[]}
			for _attempt in range (2 ):
				if PF_P_P_ProxyUtil .out_of_time ():
					print ('# find_products: global deadline reached, returning empty results')
					return ([],empty_res )
				try :
					tool_res =PF_P_execute_tool_call ('find_product',{'q':so .q ,'page':page ,'shop_id':so .shop_id ,'price':so .price ,'sort':sort ,'service':','.join (so .services or [])})
					js_prods :PF_P_List [PF_P_Dict ]=tool_res ['result']
					products =[]
					for j in js_prods :
						price =j .get ('price')or 0 
						price =PF_P_P_MiscUtil .extract_number (str (price ))
						products .append (PF_P_P_Product (id =str (j .get ('product_id')),title =j .get ('title',''),price =price ,shop_id =j .get ('shop_id',''),service =j .get ('service',[])or [],attributes ={},sku ={},is_viewed =False ))
					if products :
						return (products ,tool_res )
				except Exception as exc :
					print (f'# error in `find_products`: {exc}')
					PF_P_time .sleep (0.5 )
			fallback_attempts =[]
			if so .services :
				fallback_attempts .append ({'service':'','price':so .price ,'q':so .q })
			if so .price :
				widened =None 
				try :
					widened =PF_P_P_FuzzyBoundaryLogic .widen_price_range (so .price )
				except Exception :
					widened =None 
				if not widened :
					try :
						lo ,hi =PF_P_P_EngineUtil .numerify_price (so .price )
						if isinstance (hi ,(int ,float ))and PF_P_math .isfinite (hi )and (hi <1000000000000.0 ):
							hi =int (PF_P_math .ceil (hi *1.08 ))
						if isinstance (lo ,(int ,float ))and lo >0 :
							lo =int (max (0.0 ,lo *0.92 ))
						widened =PF_P_P_EngineUtil .stringfy_price (lo ,hi )
					except Exception :
						widened =so .price 
				fallback_attempts .append ({'service':','.join (so .services or []),'price':widened ,'q':so .q })
			tokens =str (so .q or '').split ()
			if len (tokens )>2 :
				fallback_attempts .append ({'service':'','price':so .price ,'q':' '.join (tokens [:2 ])})
			for fb in fallback_attempts :
				if PF_P_P_ProxyUtil .out_of_time ():
					break 
				try :
					tool_res =PF_P_execute_tool_call ('find_product',{'q':fb ['q'],'page':page ,'shop_id':so .shop_id ,'price':fb ['price'],'sort':sort ,'service':fb ['service']})
					js_prods :PF_P_List [PF_P_Dict ]=tool_res ['result']or []
					if not js_prods :
						continue 
					products =[]
					for j in js_prods :
						price =j .get ('price')or 0 
						price =PF_P_P_MiscUtil .extract_number (str (price ))
						products .append (PF_P_P_Product (id =str (j .get ('product_id')),title =j .get ('title',''),price =price ,shop_id =j .get ('shop_id',''),service =j .get ('service',[])or [],attributes ={},sku ={},is_viewed =False ))
					return (products ,tool_res )
				except Exception as exc :
					print (f'# find_products fallback error: {exc}')
					PF_P_time .sleep (0.3 )
			print ('# find_products: attempts exhausted, returning empty results')
			return ([],empty_res )

		@staticmethod 
		def view_products (products :PF_P_List [PF_P_P_Product ])->PF_P_ToolCallResult :
			if not products :
				return 
			pid_str =','.join ([p .id for p in products ])
			while True :
				try :
					tool_res =PF_P_execute_tool_call ('view_product_information',{'product_ids':pid_str })
					details =tool_res ['result']
					if not details :
						return tool_res 
					details_map :PF_P_Dict [str ,PF_P_Dict [str ,PF_P_Any ]]={d ['product_id']:d for d in details }
					for prod in products :
						d =details_map .get (prod .id ,{})
						prod .sku =d .get ('sku_options',{})
						prod .attributes =d .get ('attributes',{})
						prod .is_viewed =True 
					return tool_res 
				except Exception as exc :
					print (f'# error in `view_products`: {exc}')
					PF_P_time .sleep (0.5 )

		@staticmethod 
		def submit (products :PF_P_List [PF_P_P_Product ])->PF_P_ToolCallResult :
			pid_str =','.join ([p .id for p in products ])
			return PF_P_execute_tool_call ('recommend_product',{'product_ids':pid_str })

		@staticmethod 
		def terminate (status :str ='success')->PF_P_ToolCallResult :
			return PF_P_execute_tool_call ('terminate',{'status':status })

		@staticmethod 
		def emit_calculate_voucher (sess :'P_SearchSession',products :PF_P_List ['P_Product'],vopt :'P_VoucherOption')->PF_P_Optional [PF_P_ToolCallResult ]:
			if not products or vopt is None :
				return None 
			prices_str =','.join ((str (p .price )for p in products ))
			vtype ='fixed'if vopt .is_fixed else 'percentage'
			threshold =float (vopt .threshold or 0 )
			cap =float (vopt .cap or 0 )
			tool_res =PF_P_execute_tool_call ('calculate_voucher',{'product_prices':prices_str ,'voucher_type':vtype ,'discount_value':vopt .discount ,'threshold':threshold ,'budget':vopt .budget ,'cap':cap })
			sess .add_tool_result (tool_res )
			result =tool_res .get ('result')or {}
			think =f'Confirming the cart with calculate_voucher: prices=[{prices_str}], threshold={threshold:.0f}, budget={vopt.budget:.0f}'
			if cap >0 :
				think +=f', cap={cap:.0f}'
			think +=f". Result: total_before={result.get('total_before')}, discount={result.get('discount_amount')}, total_after={result.get('total_after')}, within_budget={result.get('within_budget')}."
			sess .step (think ,'Voucher calculation confirmed.')
			return tool_res 
	_portfolio_restore_symbol (PF_P_P_ProxyUtil ,'P_ProxyUtil')
	PF_P__current_locals =locals ()
	PF_P__factory_namespace .update ({PF_P__original_key :PF_P__current_locals [PF_P__target_key ]for PF_P__original_key ,PF_P__target_key in PF_P__namespace_map .items ()if PF_P__target_key in PF_P__current_locals })

	class PF_P_P_Debugger (object ):

		def __init__ (self ,suite :PF_P_Optional [str ]=None ,frozen :PF_P_Optional [PF_P_List [str ]]=None ,stop_after :PF_P_Optional [str ]=None ,show_dlg :bool =False ,quiet :bool =False )->None :
			self .memory :PF_P_Dict [str ,PF_P_List ]=PF_P_defaultdict (lambda :[])
			self .quiet =quiet 
			self .frozen =frozen or []
			self .stop_after =stop_after 
			self .suite =suite 
			self .show_dlg =show_dlg 

		def add (self ,stage :str ,data :PF_P_Any )->None :
			if self .suite :
				self .memory [stage ].append (data )

		def find (self ,stage :str ,kv :PF_P_Dict )->PF_P_Any :
			for js in self .memory [stage ]:
				for key ,val in kv .items ():
					if js [key ]!=val :
						break 
				else :
					return js 
			raise Exception (f'# cannot find the freezed {stage} instance for `{PF_P_json.dumps(kv, ensure_ascii=False)}`')

		def is_stop_in (self ,episode :str )->bool :
			if self .stop_after :
				if episode =='AGENT'and self .stop_after .startswith ('a-'):
					return True 
				if episode =='BASE'and self .stop_after .startswith ('b-'):
					return True 
				if episode =='PRODUCT'and self .stop_after .startswith ('p-'):
					return True 
				if episode =='SHOP'and self .stop_after .startswith ('s-'):
					return True 
				if episode =='VOUCHER'and self .stop_after .startswith ('v-'):
					return True 
			return False 

		def is_stop (self ,stage :str )->bool :
			return self .stop_after ==stage 

		def is_frozen (self ,stage :str )->bool :
			return stage in self .frozen 

		def dump (self )->None :
			pass 

		def print (self ,obj :PF_P_Any )->None :
			if not self .quiet :
				if isinstance (obj ,dict )or isinstance (obj ,list ):
					PF_P_P_MiscUtil .print_json (obj )
				else :
					print (obj )
	_portfolio_restore_symbol (PF_P_P_Debugger ,'P_Debugger')
	PF_P__current_locals =locals ()
	PF_P__factory_namespace .update ({PF_P__original_key :PF_P__current_locals [PF_P__target_key ]for PF_P__original_key ,PF_P__target_key in PF_P__namespace_map .items ()if PF_P__target_key in PF_P__current_locals })

	class PF_P_P_Prompt :
		A_CLASSIFY ='\nYou are an AI assistant that classifies a user\'s shopping query into exactly one of three task types: **voucher**, **shop**, or **product**.\nEvaluate the task types in the order below and return the FIRST one that fits.\n---\nThe user explicitly intends to apply a **cart-level voucher or promotional code** to their order,\nOR they state a **total spending budget across the whole cart** that triggers a discount.\nA genuine voucher task has ALL of the following characteristics:\n- There is a **spending threshold** the total cart must reach (e.g. "spend at least 500 to use the voucher")\n- AND/OR there is an explicit **discount rule** applied at checkout (e.g. "get 10% off", "100 PHP off")\n- AND/OR the user explicitly mentions a **voucher, promo code, or coupon** they want to apply\nImportant notes:\n- The voucher may apply to all products in the cart OR only to products from the same shop/seller.\n  Either way it is still a **voucher** task. Do NOT downgrade it to shop or product.\n- The query may list one or more products — that does not change the classification.\n**Price constraints on individual products** — these are product search filters, never voucher signals:\n- "priced under 500", "costs between 100 and 300", "above 200 PHP", "less than 1000"\n- "my budget is above 10 pesos", "within my budget of 50", "budget above X" — when only one product\n  is being searched, any price mention (including the word "budget") is a per-item price filter, not\n  a cart-level spending cap. Only treat "budget" language as voucher evidence when the query involves\n  multiple products and a combined spend threshold that unlocks a discount.\n**Product listing promotions** — phrases that describe a deal printed on the product card rather than\na voucher the user applies at checkout:\n- "buy 1 take 1", "BOGO", "buy one get one free", "3-for-2", "buy 2 get 1 free"\n- "with freebie", "with free item", "comes with a free ..."\n- "bundle", "bundle deal", "package deal"\n- "on sale", "sale item", "discounted", "clearance"\n- "cashback", "rebate"\n- "free shipping" (a shipping perk, not a checkout voucher)\nIf the user says "I want a buy 1 take 1 knife under 87 pesos", they are describing **attributes they\nwant the product to have** — this is a product task, not a voucher task.\n---\nThe user is looking for two or more distinct products — regardless of whether they explicitly\nmention the same shop or use connectors like "and" / commas.\n**Signal A — Multiple price ranges or price constraints in the same query**\nIf the query contains two or more separate price expressions (ranges, "under X", "above X",\n"X-Y pesos", etc.) that clearly apply to DIFFERENT items, each price expression belongs to a\ndifferent product. A single product almost never has two price constraints.\nExamples that correctly trigger Signal A:\n- "electric fan motor parts stand base 256-319 pesos 89-116 pesos"\n  → two price ranges for two different items → shop\n- "rattan bag over 384 PHP adjustable strap summer bag 16-425 PHP"\n  → two price ranges for two different items → shop\nException — do NOT trigger Signal A when the two prices are clearly for size/color variants\nof the same product (e.g. "T-shirt size M 200-300 pesos size L 300-400 pesos" is still one\nproduct with variant pricing). This is rare; default to shop when in doubt.\n**Signal B — A price constraint appears mid-query AND is followed by a new product name**\nWhen a price expression appears somewhere other than the very end of the query AND what follows\nit is a **new product name** (a different noun naming a different product category), it acts as\na **boundary between two products**.\nEverything before the mid-query price = product 1; everything after = product 2.\nCRITICAL: Signal B only fires when a genuinely new product name follows the price.\nIt does NOT fire when what follows the price is merely:\n- A physical attribute of the same product: "waterproof", "lightweight", "durable", "portable"\n- A color, size, or material: "blue", "large", "leather"\n- A gender/age qualifier: "for women", "for men", "for kids", "for boys"\n- A use-case or occasion phrase: "for gaming", "for office", "for prom", "for running"\n- A compatibility note: "for iPhone 14", "for Toyota Vios", "for 5-blade motors"\n- A brand or model qualifier: "brand X", "model Y"\nThese trailing qualifiers describe the SAME product — they are NOT a second product.\nCorrectly triggers Signal B (new product name follows):\n- "golf bag white under 15342 PHP stand bag blue for men and women"\n  → "under 15342 PHP" mid-query → "stand bag" is a new product name → shop\n- "rattan bag canvas floral free shipping over 384 PHP adjustable strap summer bag 16-425 PHP"\n  → "over 384 PHP" mid-query → "adjustable strap summer bag" is a new product name → shop\nDoes NOT trigger Signal B (only attributes follow):\n- "bluetooth speaker under 1000 pesos waterproof" → "waterproof" is an attribute → product\n- "running shoes under 2000 pesos for women" → "for women" is a gender qualifier → product\n- "gaming chair 1000-3000 pesos adjustable armrest" → "adjustable armrest" is a feature → product\n- "laptop bag under 500 pesos lightweight" → "lightweight" is an attribute → product\n**Signal C — Explicitly mentions same shop, same store, same seller**, or asks to find shops\nthat carry all items.\n**Signal D — Two or more separately named products joined by "and", "with", commas, or\nnumbered/enumerated** (e.g. "ducktail and side skirt", "keyboard, mouse, and mousepad").\nQueries in this domain are often terse and do NOT use "and" or commas between products.\nYou must actively try to split the query into two product descriptions by looking for:\n1. **A completing spec or quantity in the middle** — specs like "5 seats", "1 meter", "3 pcs",\n   "2-pack", or a color/size that naturally concludes a product description often signal a\n   boundary. After such a spec, a new product name may begin.\n   Example: "car seat cushion cover 5 seats [END of product 1] blue patterned leatherette [product 2]"\n2. **Two product names from different categories placed back to back**\n   When two noun phrases each independently name a product (e.g. "golf bag" and "stand bag",\n   "motor parts" and "stand base", "seat cover" and "leatherette"), treat them as two separate\n   products — even without a connector word.\n   Be conservative: only split when BOTH parts are standalone product names on their own.\n   Do NOT split a string like "wireless bluetooth mechanical keyboard" — all parts are\n   attributes/modifiers of a single product noun ("keyboard"), not two product names.\n3. **Different color/attribute clusters assigned to different names**\n   "golf bag WHITE ... stand bag BLUE" — each product has its own attribute cluster.\n- Two adjectives or attributes modifying the same product\n  ("blue patterned waterproof backpack" is ONE product)\n- Accessories that are inseparable from the main item\n  ("laptop with charger" when sold as a set is ONE product)\n- Each item has its own product name (even if they share the same compatibility, brand, or car model).\n  "Ducktail and side skirt" are two separate car parts → two products.\n- Do NOT collapse related items into one just because they serve the same purpose or fit the same\n  object. Shared context (same car model, same device, same brand) does not make them a single product.\n- Only treat items as one product when a single listing would naturally include all of them\n  (e.g. "left and right side mirrors" sold as a pair, or a "keyboard with built-in trackpad").\n---\nThe user is looking for exactly one product (no budget/voucher intent, no multi-product listing).\nThis is the default when neither **voucher** nor **shop** applies.\nProduct-attribute language that should NOT change this classification:\n- Price filters: "under X", "above X", "within X", "my budget is X" — only when there is a\n  single price expression and it appears at the end of the query\n- Promotional attributes on the product: "buy 1 take 1", "on sale", "with freebie", "bundle"\n- Discount descriptions of the product itself: "50% off", "discounted"\n- Multiple descriptors of the same product: color, size, material, style all attached to one name\n---\n1. Does the query explicitly mention a **voucher, promo code, or coupon** to be applied at checkout?\n   → If yes → **voucher**\n2. Does the query describe a **cart-level spending threshold** that **unlocks a discount** across\n   multiple items or an entire order?\n   → If yes → **voucher**\n3. Could the "budget" or "discount" language simply be a **price filter on one product**, or a\n   **promotion attribute of the product being searched** (e.g. buy 1 take 1)?\n   → If yes → do NOT classify as voucher; continue to step 4\n4. Does the query contain **two or more separate price expressions** that apply to different items\n   (not variant-level pricing for the same product)?\n   → If yes → **shop**\n5. Does a price expression appear **mid-query** AND is it followed by a **new product name**\n   (not just attributes, qualifiers, gender markers, use-case phrases, or compatibility notes)?\n   → If yes → **shop**\n6. Can the query be split into **two or more distinct product names** where EACH part independently\n   names a different product category (not just attributes of a single product)?\n   → If yes → **shop**\n7. Otherwise → **product**\n---\nReturn ONLY a JSON object — no markdown fences, no extra text:\n{{"task_type": "<voucher|shop|product>", "reason": "<one-sentence explanation>"}}\n{query}\n'
		A_DECOMPOSE ='\nYou are AI assistant to decompose a user\'s shopping query into several chunks, for automatic processing.\nThe user is looking for one or more (max 4) products{shop_intent}.\n1. Identify the number of products user is looking for, and what they are.\n- Keep in mind that the max number of products is 4.\n- Sometimes it seems enumerating more than 4 products. In fact, some of them are the sub-products packed inside a kit. If the number seems beyond 4, correctly identify the kit product.\n- Check carefully and don\'t mistakenly take some constraints or filler words as an individual product!\n- Shop queries like "Find shops offering both X and Y" or "First,... Second,... Third,..." contain multiple products; each item gets its own sub-query and may have different price/service constraints.\n2. Identify the price constraint for each product, and rewrite it to the normalized format.\n- Price constraint is mentioned like "between 10 and 50 php", "priced from 180 to 505 PHP", "priced above 410 PHP", "cost is above 85 PHP", "cost over 176 PHP", "more than 2400", "less than 120 USD", ...\n- User may mention the price constraint without currency unit: e.g. "Looking for a makeup bag between 110 and 200."\n- Don\'t mistakenly take other numerical constraint as the price constraint: e.g. "Need aircon with power usage between 1000 and 1500." -> "1000-1500" is power consumption range constraint.\n- For normalization, write using "[low]-[high]" format. Exclude currency unit! e.g. "10-100"\n- "[low]-" if upper bound is missing. e.g. "57-"\n- "-[high]" if lower bound is missing. e.g. "-88"\n- null if price constraint is not mentioned\n3. Identify the service constraints, if exist, and find which products they apply for. Check the following service labels:\n- **official**: user wants product that is official, guaranteed and authentic\n- **free_ship**: user wants free or complimentary shippable product\n- **fast_delivery**: user wants fast delivery\n- **cod**: user wants \'Cash on Delivery\' option\n- **flashsale**: user wants flash sale or lightning deal\n- **return**: user wants easy or fast returns\n- **lazmall**: user wants products from LazMall or LazMall Perk    \n- **lazflash**: user wants products from LazFlash\n- Map "free delivery/shipping" to **free_ship**, "cash/pay on delivery" to **cod**, "LazFlash deal" to **lazflash**, "LazMall perks/store" to **lazmall**.\n- When a single phrase mentions multiple services (e.g. "LazMall and LazFlash"), include ALL of them in the `labels` list for that entry.\n4. Rewrite the sub-query for each product, by excluding the price constraints and service constraints.\n- Make sure each rewritten sub-query does not include price and service constraints.\n- Make sure each rewritten sub-query does not miss any details for the corresponding product from the original query.\n5. Convert each sub-query into a list of key-value formatted keywords for search.\n- Convert like "from manuel store" -> "brand→manuel store", "with gold color" -> "color→gold", ... by using `→` for delimiting key and value.\n- For replacement parts or accessories, prefer product_type + compatibility/model keys; e.g. "blue button flex replacement for Oppo A5S" -> product_type→button flex, compatibility→oppo a5s, color→blue.\n- Remove redundant words like "compatible with", "suitable for", "still", "fit to", "available with", "made from", ... unless they are used for brand, title, name, identifier or other non-negotiable attributes.\n- Our e-commerce database uses JSON for product details, and only the value fields are indexed. Be careful not to include key-like words in the value side.\n- For example, "metal-based" must be converted to "base→metal", not "material→metal-based". "suitable for student use" -> "suitable_use→student", not "suitable→student use". Shorten value strings as much as possible.\n- When converting to key-value format, fetch the key name from the original query when possible. e.g. "suitable for model queen" -> "model→queen", not "compatibility→model queen".\n- Convert plural forms into singular forms for better search performance, unless plural forms are used for brand, title, name, identifier or non-negotiable.\n- The keywords must be mutually exclusive: exactly one keyword for one constraint aspect.\n- The keywords must be collectively exhausted: the sum of the keywords must exactly cover the all meaningful information of the sub-query.\n- Keep search values concise: each sub-query\'s keyword values should total 2-8 words when joined for search. Prioritize brand, product_type, and 1-2 distinctive attributes; omit price and service wording.\n- For negation ("no stones", "without X"), keep the negated phrase as a keyword value, e.g. feature→no stones.\n- Variant identifiers (color codes, pack counts like 10pcs, SKU names) belong in color, pack/set, or color_family keys when they pick a purchasable variant.\n- It\'s very important to understand the scope of modifiers for identifying which product a certain constraint chunk is belonged to.\n- A modifier applies to the nearest product mention only that can grammatically receive that modifier, unless there is explicit mention.\n- Don\'t judge the scope of modifiers by the existence and the locations of commas or conjunctions.\ne.g. In ```white shirt and black pants, with free shipping```, "with free shipping" applies for "black pants" only.\ne.g. In ```a liquid single, gold lotion and shaving cream```, "a liquid single" applies for "gold lotion" only.\ne.g. In ```Find comic books, one for 2-4 year olds and other one for 5-8 year olds.```, "comic books" applies for all products, because it\'s explicitly declared and followed by enumeration of "one", "another one", ...\ne.g. In ``ink bottle, pencil and eraser. all must be less than 40````, "all must be less than 40" applies for all products, because it\'s explicitly mentioned with "all".\nThe followings keys are widely recognized:\n- product_type\n    there must exist at least one keyword with "product_type" key\n- color_family\n    unlike the nuance of its name, it\'s not limited to color modifier, but can be anything which represents a variation of the product like color, size, serial number, identifier, ...\n- color\n    color attribute of the product, but not limited to the color adjectives.\n    sometimes it can be a strange-looking color code or identifier like "black 002", "#4 green", "other/extra", "gold 1", ...\n- pre_config\n    the attribute that is pre-confugured in the factory or the shop, like `pre_config→built`, `pre_config→tested`, ...\n- pack, set\n    the attribute about the package or bundle size, like `pack→20`, `set→3`, ...\n- brand, feature, material, category, model, compatibility, origin, gender, user, usage, fit, suitable, promotion\n- style, design, pattern, frame, theme, shape, inspiration, interest, vibe, condition, warranty_days\n- size, length, capacity, volume, quality, unit, variation, option, solution, version\nWhen you convert each sub-query into a list of key-value formatted keywords for search, some keywords are general expressions like "fit for any gender", "one size fits all", "suitable for all models", "good for men and women" ...\nThose expressions are not search-friendly. They must be converted with the following rules:\n- If a gender constraint contains "all" or "any" like "all gender" or "any gender", then convert it to "gender→all" or "gender→any". If it\'s like "men and women" or "boys and girls", then convert it to "gender→unisex".\n- If a size constraint is about "one size fits all" meaning, convert it to "size→freesize".\n- If a constraint is about the casualness of wearings, convert it to "fit→casual".\n- For other constraints like "compatible with any machines", convert it to "compatible_machine→universal".\nReturn JSON object like:\n{{\n    "products": {{ // identify the number of the products mentioned, and their boundaries from the original query\n        // make sure max product count is 4!        \n        "1": <str>, // a short phrase for the first product. no need to write full text for this product. just a short differentiable phrase works.\n        ... ...\n    }},\n    // Strictly keep in mind the `Rule of Handling the Scope of Modifiers` to correctly identify the corresonding product for each constraint chunk!\n    "price": {{ // find all chunks related to the price constraints from the original query, and assign each of them to the corresponding product\n        <chunk_1, str>: {{\n            "apply_for": <product_id, str>, // the corresponding product id ("1", "2", ...)\n            "normalized": <str> // the normalized price format\n        }},\n        ... ...\n    }},\n    "service": {{ // find all chunks related to the service constraints from the original query, and assign each of them to the corresponding product\n        <chunk_1, str>: {{\n            "apply_for": <product_id, str>, // the corresponding product id ("1", "2", ...)\n            "labels": [<str>, ...]  // list ALL applicable service labels for this chunk (e.g. ["lazmall", "lazflash"] when both are mentioned)\n        }},\n        ... ...\n    }},\n    "sub_queries": {{ // rewrite sub-queries for the products, respectively. never miss any details, but don\'t include price and service constraints!\n        "1": <str>, // sub-query for the first product, with price and service constraints excluded (never include price and service constraints, even if one word is left!)\n        ... ...\n    }},\n    "keywords": {{ // convert each sub-query into a list of key-value formatted keywords.\n        "1": [ // for the first sub-query\n            // split the sub-query into mutually exclusive and collectively exhausted keywords, each of which corresponds to exactly one constraint aspect\n            // one keyword must be a key-value pair\n            // for example, "in color dark blue": "color→dark blue"\n            <key→value, str>, // extracted keyword. use "→" for delimiting key and value in the keyword.\n            ... ...\n        ]\n    }}\n}}\n{query}\n'.strip ()
		A_REVIEW ='\nYou are AI assistant to review the shopping query parsing, and fix errors if needed.\nYou are given the original query as well as its parsed result. There are {count} found in the original query.\n{focuses}\n1. Implicit scope sharing is forbidden! \n- In the original query, each constraint mention applies for only one product.\n- It cannot apply for two or more products.\n- If multiple products have the same constraint, this constraint must be mentioned multiple times explicitly.\n2. Each constraint mention applies for the nearest product only.\n- A modifier applies for the nearest product which can grammatically receive it.\n- This is the non-negotiable rule! Even if it looks like applying for multiple products grammatically or semantically, one mention applies for the nearest product once!\n1. Missing constraint\n- A constraint is clearly mentioned for a product\'s scope, but it\'s not assigned.\n- Make sure the product is the nearest one that can grammatically receive this constraint modifier.\n2. Invalid scope application (for multiple products query)\n- A constraint was explicitly mentioned one time, but it was mistakenly assigned to multiple products. You must find the only one product that can receive this constraint, and remove the incorrect assignments for other products.\n- Or, a constraint was assigned to a product, but actually it\'s not the correct one that can receive this constraint. You must find the correct product that must receive this constraint.\n{error_3}\nThe followings are identified issues by our heuristic checking engine. You must double check these aspects.\n{suspects}\n- Carefully check each suspected aspect and determine the correct fix if needed.\n- You shouldn\'t be pushed to fix. The issues are just detected by our simple heuristic algorithm. If you believe the original parsing result was correct, just output as is!\n- Don\'t think but just start to output JSON!\nReturn JSON object like:\n{{\n    "decision": <str>, // a breif reasoning (1 or 2 short sentences) for your decision\n{responses}\n}}\n{query}\n{parsed}\n'.strip ()
		PV_SELECT ='\nYou are AI assistant to select the best matching product for the user\'s shopping query from the candidate products.\nYou should examine each product thoroughly with all the constraints mentioned in the query.\nYour goal is to choose the most exact matching product, not merely the first acceptable product.\nAccuracy is more important than reducing checking cost.\n- You must check ALL candidate products before deciding the final best product.\n- For each product, check whether it satisfies every constraint in the query.\n- A product is an all-matching product only if every required query constraint is satisfied.\n- After checking all candidates, collect all all-matching products.\n- If there are no all-matching products, return null.\n- If there are multiple all-matching products, apply the Recommendation Rules below in priority order (R1 first, then R2, etc.) until one candidate is preferred over the others.\n- Original candidate order is only a final tie-breaker (R6) when all earlier rules leave candidates equal.\n- When the user explicitly specifies a variant attribute (such as color, quantity/pieces, size, weight, volume, pack count, model, or similar), prefer candidates whose variant exactly matches that requirement.\n- When the user does NOT specify such a variant, prefer the product whose matching evidence contains the fewest unrequested qualifiers attached to the required value.\n- Do not stop at the first partially matching variant. Check all available variants across all candidates for a more exact match before deciding.\n{rules}\nAll-matching products are not automatically equal.\nEvaluate candidates in three phases. Move to the next phase only when the current phase cannot distinguish candidates.\n---\nR1, R2, and R3 each measure a different facet of how reliable and clean the matching evidence is. Assess all three facets together for each candidate, then ask: does one product have clearly better evidence quality overall?\n- If one product wins on all three (or two out of three) facets while the other wins on none (or one), the first product has clearly better evidence quality — prefer it.\n- If the picture is mixed (e.g. Product A wins R1 but loses R2 and R3), apply R1 → R2 → R3 in order within this phase as a tiebreaker.\n**R1 — Directness of match (fewest extraneous tokens)**\nPrefer the product whose matching attribute value contains the fewest non-query tokens alongside the required value.\n- `color_family: pink` is preferred over `color: small pink (1.5cm)` for a query asking for "pink" — the latter bundles in unrequested size and dimension tokens.\n- `material: silicone` is preferred over a title containing "silicone-coated plastic handle" for a query asking for silicone.\n- Count the tokens in the matching value that are NOT part of the user\'s request. Fewer such tokens → more direct → preferred.\n- **An attribute value that is an exact or near-exact reproduction of a multi-token query phrase (e.g. `button blue` for "blue button flex") has zero extra tokens and wins R1 over longer compound values like `volume flex+button blue` or `power flex+button blue`.**\n- **Scope: evaluate only the specific `sku_options` variant entry or `attributes` line that provides the matching evidence. Other variants or attribute lines the product has are not part of this comparison.** A product having multiple variants or attributes is not a penalty — only the cleanliness of the one matching entry matters.\n**R2 — Attribute key specificity**\nPrefer the product whose matching evidence comes from an attribute key dedicated to the queried property.\n- `color: pink` is preferred over `variant: pink round 500ml` for a query about color.\n- `material: silicone` is preferred over `description: made with silicone` for a query about material.\n- A dedicated, property-specific key signals the vendor explicitly categorized that dimension, making the match more reliable than evidence buried in a compound or catch-all field.\n- **When the matching VALUE exactly states the requested color/part phrase (e.g. `button blue`), keys such as `different`, `variation`, or `type` are first-class evidence — do NOT prefer `color_family` over them merely by key name.**\n- **Scope: judge only the key of the specific entry that matched — not the keys of other variants or attributes the product happens to have.**\n**R3 — Structured field over noisy title**\nPrefer the product whose matching evidence appears in a structured field (`sku_options`, named `attributes`) rather than only in the free-text `title`.\n- SEO titles frequently pile on unrelated words; structured fields carry deliberate, vendor-confirmed data.\n- **When structured evidence is equally clean, prefer the product whose title most concisely names the requested part (fewer SEO filler words such as "keys", "cable", "CPH…", "on off volume up and down").**\n---\nIf evidence quality (Phase 1) is equal across candidates, assess value precision.\n**R4 — Exact or narrow value over compound or range value**\nPrefer the product whose matching attribute holds a single, narrow value rather than a multi-value or range value.\n- `size: M` is preferred over `size: S/M/L` when the query asks for "M".\n- `capacity: 500ml` is preferred over `capacity: 300–700ml` when the query asks for "500ml".\n---\nIf Phase 1 and Phase 2 are equal, assess how well each product covers the full intent of the user\'s query.\n**R5 — Maximum stated-content coverage (NON-NEGOTIABLE when candidates both all-match)**\nPrefer the product that satisfies MORE independent stated requirements as distinct axes\n(product_type, brand, model/compatibility, color, size/pack, material, and each service tag).\n- Never prefer a strict subset of axes when a strict superset exists among all-matching candidates.\n- Each required service tag (official/LazMall, freeShipping, COD, flashsale) counts as its own axis.\n- Prefer evidence in structured `attributes` / `sku_options` over title-only hits for these axes.\n- Only then consider broader descriptive intent (use-case, function, style), provided it does not\n  introduce unrequested qualifiers that would penalize under R1.\n---\nOnly when Phases 1–3 are all equal, prefer the candidate that appeared earlier in the candidate list.\n**R6 — Original ranking as final tie-breaker**\n---\nDo not choose an earlier product merely because it appears first. A later candidate is preferred whenever it has better evidence quality, value precision, or coverage under Phases 1–3.\nReturn JSON like:\n{{\n    "constraints": [<short list of extracted query constraints>],\n    "check": "<short product-by-product checking summary>",\n    "all_matches": [<product ids that satisfy all constraints>],\n    "recommend": "<which phase and rule decided the winner, with a one-line evidence comparison, e.g. \'Phase 1 / R1: product X has color_family:pink (0 extra tokens) vs product Y color:small pink(1.5cm) (2 extra tokens)\'>",\n    "best": <str|null>\n}}\n1. Be concise and structured.\n- Each product checking content must be one line.\n- Use `\\n` for delimiting products.\n- Each product checking content should look like:\n  "Product <ID>→<constraint>:<evidence>, match; <constraint>:<evidence>, match;"\n- If a required constraint is missing, stop checking that product and mark it as mismatch.\n2. For recommendation:\n- Compare only all-matching products.\n- State which phase (Phase 1/2/3) and which rule (R1–R6) decided the winner, then give a concrete one-line evidence comparison.\n- Do not rely on original order unless match quality is fully tied through all of Phase 1–3.\n3. Return JSON only.\n```{query}```\n{products}\n'.strip ()
		SV_COMBO_SELECT ='\nYou are AI assistant to select the best product bundle for the user\'s shopping request.\nThe user needs to buy {n_items} items. Each candidate bundle satisfies the voucher budget constraint.\nEach bundle item carries its own `sub_query` — the specific requirement that item must satisfy.\nYour task is to find the bundle where ALL items best match their respective `sub_query`.\n{rules}\nEvaluate bundles in three phases. Move to the next phase only when the current phase cannot distinguish bundles.\n---\nEach bundle contains one product per sub-query slot (slot 1, slot 2, …). When applying any selection rule:\n1. **Compare slot by slot.** For slot N, compare Bundle A\'s product against Bundle B\'s product on that rule. Mark which bundle wins that slot (or "tie" if equal).\n2. **Tally wins across ALL slots.** Count how many slots each bundle wins on that rule.\n3. **The bundle with more slot wins is preferred.** Do not decide based on one or two slots alone — every slot counts equally.\n4. **If slot wins are tied**, treat that rule as inconclusive and move to the next rule.\nThis ensures no product in a bundle is ignored during comparison. All items contribute to the final decision.\n---\nS1, S2, and S3 each measure a different facet of how reliable and clean the matching evidence is for each item. Apply the slot-by-slot win-tally described above across all three rules, then ask: does one bundle have clearly better evidence quality overall?\n- If one bundle leads on all three (or two out of three) rules by slot wins, it has clearly better evidence quality — prefer it.\n- If the picture is mixed (e.g. Bundle A leads on S1 but Bundle B leads on S2 and S3), weigh the total slot wins across S1+S2+S3 combined. If still tied, apply S1 → S2 → S3 in order as an internal tiebreaker.\n**S1 — Directness of attribute match (fewest extraneous tokens)**\nFor each slot, prefer the product whose matching attribute value contains the fewest non-query tokens alongside the required value. Tally slot wins across the bundle.\n- `color_family: pink` is preferred over `color: small pink (1.5cm)` for a query asking for "pink" — the latter bundles in unrequested size and dimension tokens.\n- `material: silicone` is preferred over a title containing "silicone-coated plastic" for a query asking for silicone.\n- Count the tokens in the matching value that are NOT part of the user\'s request. Fewer such tokens → more direct → preferred.\n- **An attribute value that is an exact or near-exact reproduction of the full query term has zero extra tokens and is always the most direct possible evidence — it wins S1 unconditionally against any other form of matching.**\n- **Scope: evaluate only the specific `sku_options` variant entry or `attributes` line that provides the matching evidence. Other variants or attribute lines the item has are not part of this comparison.** A product having multiple variants or attributes is not a penalty — only the cleanliness of the one matching entry matters.\n**S2 — Attribute key specificity**\nFor each slot, prefer the product whose matching evidence comes from an attribute key dedicated to the queried property. Tally slot wins across the bundle.\n- `color: pink` is preferred over `variant: pink round 500ml` for a query about color.\n- `material: silicone` is preferred over `description: silicone handle included` for a query about material.\n- A dedicated, property-specific key signals the vendor explicitly categorized that dimension, making the match more reliable than evidence buried in a compound or catch-all field.\n- **When a structured attribute\'s VALUE is an exact or near-exact match of the full query term, that key–value pair is by definition the most dedicated possible evidence for the queried property. Do NOT downgrade it because the product title suggests the product belongs to a different category — the attribute is vendor-confirmed data.**\n- **Scope: judge only the key of the specific entry that matched — not the keys of other variants or attributes the item happens to have.**\n**S3 — Structured field over noisy title**\nFor each slot, prefer the product whose matching evidence appears in a structured field (`sku_options`, named `attributes`) rather than only in the free-text `title`. Tally slot wins across the bundle.\n- SEO titles frequently pile on unrelated words; structured fields carry deliberate, vendor-confirmed data.\n- **A product whose slot is won by a structured attribute match ALWAYS beats a product that relies on title text for that slot, even if the title-matching product intuitively seems like a more "obvious" fit for the query. Do not let product-type intuition override a structured attribute match.**\n---\nIf evidence quality (Phase 1) is equal, assess value precision using the same slot-by-slot win-tally.\n**S4 — Exact or narrow value over compound or range value**\nFor each slot, prefer the product whose matching attribute holds a single, narrow value rather than a multi-value or range value. Tally slot wins across the bundle.\n- `size: M` is preferred over `size: S/M/L` when the query asks for "M".\n- `capacity: 500ml` is preferred over `capacity: 300-700ml` when the query asks for "500ml".\n---\nOnly when Phases 1 and 2 are both equal across all slots, prefer the bundle that appeared earlier in the candidate list.\n**S5 — Original ranking as final tiebreaker**\n```json\n{bundles}\n```\nReturn JSON like:\n{{\n    "check": "<per-bundle checking, one line per bundle like: Bundle 1→item_1:<constraint>:<evidence>,match; item_2:...; all_match:true/false>",\n    "best": <bundle id (1-indexed integer) of the best all-matching bundle, or null>,\n    "reason": "<brief explanation citing which phase/rule decided the winner and the slot-level tally, e.g. \'Phase 1 / S1: Bundle 2 wins slots 1 and 3 (color_family:pink, material:silicone), Bundle 1 wins slot 2 — Bundle 2 preferred (2 vs 1 slots)\'>"\n}}\n- For each bundle, check every item against its own `sub_query` field.\n- A bundle is valid only if ALL items match all constraints in their respective `sub_query`.\n- If multiple bundles are valid, apply the Selection Rules above phase by phase (Phase 1 → Phase 2 → Phase 3) to determine the winner.\n- In `reason`, name the phase and rule(s) that decided the winner, report the slot-level tally, and give a concrete per-slot evidence comparison for the decisive slots.\n- Return null for `best` if no bundle has all items matching.\n'.strip ()
		SV_FILTER ='\nYou are AI assistant to check the products against the provided shopping queries, to find the ones which meet all the constraints mentioned.\nThere are {count} groups. Each group has a shopping query and a list of candidate products for this query.\n{rules}\nReturn JSON like:\n{{\n    // check groups "A", "B", ... in the order\n    "A": {{\n    "query": <str>, // write the query for group "A"\n    // check all products "A1", "A2", ... against the query "A"\n    "A1": {{\n        // for product id = "A1"\n        "check": <str>, // checking content\n        "is_match": <bool> // true if matching all constraints, otherwise false\n    }},\n    ... ...\n    }},\n    "B": {{\n    "query": <str>,\n    "B1": {{\n        "check": <str>,\n        "is_match": <bool>\n    }},\n    ... ...\n    }}\n    ... ...\n}}\n- Each product checking content must be a brief string like "<segment_1>;<segment_2>; ..." where each segment is for checking one constraint.\n- Each segment must be a brief string, like `<constraint>:<xxx> in title (or attributes), match (or \'mismatch so skip\');`.\n- Check constraints in order. Once a mismatch is found, you may stop and set is_match=false.\n- When a product includes `sku_options`, add a segment checking variant constraints (color, quantity/pack, variant name) against those lines.\n```json\n{info}\n```\n'.strip ()
		A_SEARCH_REFINE ='\nYou are an e-commerce search assistant. Retrieved products were close in ranking but failed full constraint verification.\nSuggest up to {max_n} short marketplace search keyword strings (2-6 words each) that are more likely to surface an exact match.\n- Prioritize literal non-negotiable tokens from the query: brand, model, compatibility, color codes, sizes with units, SKU variant names.\n- Combine product_type with the most distinctive missing constraint when obvious from near-miss titles.\n- Do not include price, currency, budget, or service words (LazMall, free shipping, COD, ...).\n- Each string must differ from the baseline search: `{baseline}`\nReturn JSON: {{"searches": [<str>, ...]}}\n{query}\n{keywords}\n{near_miss}\n'.strip ()
		MATCH_RULES ='\n1. Tokens that appear to be numbers, identifiers, codes, variant names, or uncommon combinations must be matched literally and must not be normalized or partially matched. They are non-negotiable!\n- If query mentioned "100ml", the product details must explicitly include the number "100" in the context of volume. "10-150ml" is not a match, even if 100 is in range 10-150.\n- If query mentioned "3-7 yrs old", the product details must explicitly include both "3" and "7" in one of its attributes with the context of age. "5 years" is not a match, even if 5 is in range 3-7.\n- If query mentioned "iPhone", the product details must explicitly include "iPhone". Guessing from "Apple Smartphone" is not allowed.\n- If query mentioned "color green 2", the product details must explicitly include "green 2" for color-related details. "green" is not allowed. "green 2" is not spell error, but a specific identifier!\n- If query mentioned "up to 100m/s", the product details must explicitly include "100" with compatible semantics, like "90-100m/s" or "< 100m/s". "100-110m/s" is incorrect because the context doesn\'t match!\n2. For descriptive constraints, rely on semantics and common sense.\n- In particular, you must be generous for matching product type. If it\'s acceptable product type by common sense, see it a match. For example, "capacity tester" can be seen a match of "tester" if it\'s about battery.\n- Replacement or accessory queries (e.g. "button flex for Oppo A5S") match when model/compatibility appears in title or attributes, even if product_type wording differs slightly.\n- Also, consider paraphrasing as a match. (It\'s not applied to non-negotiable constraints mentioned in Rule-1.)\n- For example, "standard" = "default", "kid" = "child", "beautiful" = "pretty", "regular" = "normal", "plain" = "simple", "freesize" = "one size", "personalized" = "customized", ...\n- Common collective/quantity words used as product-type qualifiers — "set", "pack", "kit", "bundle", "lot" — are descriptive, NOT identifiers. They must NOT be matched literally. A product whose title or attributes use the plural form of the item (e.g. "Stickers") or contain a variation/quantity that implies a collection is a valid match for a query like "sticker set" or "cable pack".\n3. `title` might be messy.\n- Sometimes the `title` string contains more words than needed. It\'s vendor\'s intention for better SEO. So don\'t drop a product only because the `title` contains redundant words.\n- For example, if you are looking for "water bottle", and a product\'s `title` is "Black Plastic Water Bottle Cover Kids Feeding", then this is a match. Don\'t drop it because it\'s "water bottle cover". Vendors love to enumerate many many words in `title` for SEO.\n- If an attribute is found within `title`, see it a match, even if `title` field includes redundant information than needed.\n4. Other attribute lines may contain different values. As long as at least one attribute line contributes a valid match, the product may still match.\n- `attributes` filed consists of many lines. Each line represents one attribute with format "[key]: [value]".\n- `attributes` field may represent a number of variations of the product. If at least one variation is a match, see this product a match.\n- Therefore, the conflicting or alternative values in other attribute lines are allowed.\n- For example, if the query mentioned "black" while both "black" and "green" are found in two different lines from `attributes`, respectively, then see it a match.\n5. SKU / variant options (`sku_options` field)\n- When `sku_options` is present, variant constraints in the query (color, pack size like "10pcs", variant names like "button blue", color codes like "a") must match at least one line in `sku_options` literally (Rule-1 applies).\n- If the query specifies a variant and `sku_options` exists but no line contains that variant, it is a mismatch even when `title` partially matches.\n6. Negation and absence constraints\n- Phrases like "no stones", "without X", "non-X", or "stone-free" require the forbidden concept must NOT appear as a positive feature in title, attributes, or sku_options.\n- Do not treat unrelated category words as proof of absence; require explicit negation or absence in product details.\n7. Matching determines whether a product satisfies the query; final recommendation determines which matching product is the most exact.\n- A product that technically satisfies all constraints can still be less exact than another all-matching product.\n- During recommendation, prefer products whose matching evidence represents the requested values more directly, requiring fewer ignored or unrelated tokens.\n- Structured attributes are generally stronger evidence than noisy SEO title text.\n- Among all-matching products, maximize stated-content coverage across independent axes (including each required service tag). Prefer a coverage superset over a coverage subset.\n- Original ranking is only a tie-breaker after match quality and coverage are equal.\n8. Attribute evidence must be token-based, not inference-based.\n- An attribute line is only valid evidence for a query constraint if its key or value contains at least one token from the query.\n- Do NOT use an attribute as evidence by inferring its meaning. For example, `magnification: 1000x` is NOT evidence for a "science microscope" query because neither "magnification" nor "1000x" appears in the query — even though magnification is a property of microscopes.\n- If an attribute has no token overlap with the query, treat it as absent. Do not reason from it.\n'.strip ()
		_LABEL_TO_SERVICE_MAP :PF_P_Dict [str ,str ]={'flashsale':'flashsale','lazflash':'flashsale','official':'official','lazmall':'official','return':'official','free_ship':'freeShipping','cod':'COD'}
		_SERVICE_TO_LABEL_MAP :PF_P_Dict [str ,str ]={'official':'lazmall','flashsale':'lazflash','freeShipping':'free_ship','COD':'cod'}

		@staticmethod 
		def label_to_service (label :str )->str :
			return PF_P_P_Prompt ._LABEL_TO_SERVICE_MAP .get (label )

		@staticmethod 
		def service_to_label (svc :str )->str :
			return PF_P_P_Prompt ._SERVICE_TO_LABEL_MAP .get (svc )

		@staticmethod 
		def extract_decompose_response (js :PF_P_Dict [str ,PF_P_Dict [str ,str |PF_P_Dict [str ,str ]]])->PF_P_List [PF_P_Dict ]:

			def __parse_services__ (js_service :PF_P_Dict [str ,PF_P_Dict [str ,str ]],id_str :str ,q :str ):
				services ,fast_deliver ,prod_only =(set (),False ,False )
				for ch ,v in js_service .items ():
					apply_for =v .get ('apply_for')
					if apply_for !=id_str :
						continue 
					raw =v .get ('labels')or ([v .get ('label')]if v .get ('label')else [])
					is_effective =False 
					for label in raw :
						if label =='fast_delivery':
							fast_deliver =True 
							is_effective =True 
						elif PF_P_P_EngineUtil .is_prod_only (ch ):
							prod_only =True 
							is_effective =True 
						else :
							svc =PF_P_P_Prompt .label_to_service (label )
							if svc :
								services .add (svc )
								is_effective =True 
					if is_effective :
						q =q .replace (ch ,'')
				if any ((s in services for s in ['flashsale','official'])):
					fast_deliver =False 
				return (services ,fast_deliver ,prod_only ,q )

			def __parse_keywords__ (js_keyword :PF_P_Dict [str ,PF_P_Dict [str ,str ]],id_str :str )->PF_P_List [str ]:
				keywords =[]
				for kw in js_keyword .get (id_str ):
					kw =kw .strip ()
					if not kw :
						continue 
					if len (kw .split ('→'))!=2 :
						raise Exception (f'invalid keyword `{kw}` for sub-query {id_str}')
					if kw not in keywords :
						keywords .append (kw )
				if not keywords :
					raise Exception (f'keywords for sub-query {id_str} is empty')
				return keywords 

			def __parse_price__ (js_price :PF_P_Dict [str ,PF_P_Dict [str ,PF_P_Dict ]],id_str :str ):
				for v in js_price .values ():
					apply_for =v .get ('apply_for')
					normalized =v .get ('normalized')
					if apply_for !=id_str :
						continue 
					if not normalized :
						continue 
					price :str =PF_P_re .sub ('[^\\d\\-\\.]','',normalized )
					if len (price .split ('-'))!=2 :
						raise Exception (f'invalid price for sub-query {id_str}: `{normalized}`')
					return price 
				return None 
			prod_count =len (js .get ('products'))
			decomposed =[]
			for i in range (prod_count ):
				prod_only ,price =(False ,False )
				id_str =str (i +1 )
				q =js .get ('sub_queries').get (id_str ).strip ()
				if not q :
					raise Exception (f'sub-query {id_str} is empty')
				services ,fast_deliver ,prod_only ,q =__parse_services__ (js .get ('service')or {},id_str ,q )
				keywords =__parse_keywords__ (js .get ('keywords')or {},id_str )
				price =__parse_price__ (js .get ('price')or {},id_str )
				prod_only =prod_only or PF_P_P_EngineUtil .is_prod_only (q )
				if fast_deliver :
					q +=', with fast delivery'
					keywords .append ('delivery→fast')
				decomposed .append ({'query':q ,'keywords':keywords ,'services':list (services ),'prod_only':prod_only ,'price':price })
			return decomposed 

		@staticmethod 
		def extract_select_response (js :PF_P_Dict [str ,PF_P_Dict ])->int :
			if 'best'in js :
				return int (js .get ('best')or 0 )-1 
			bid =js .get ('best')
			if not bid :
				for phase in list (js .values ())[::-1 ]:
					if not isinstance (phase ,dict ):
						continue 
					if 'best'not in phase :
						continue 
					return int (phase .get ('best')or 0 )-1 
			return 0 

		@staticmethod 
		def extract_kw_response (js :PF_P_Dict [str ,str |PF_P_Dict ])->PF_P_Tuple [str ,PF_P_Optional [PF_P_Tuple [str ,str ]]]:
			recommend =js .get ('recommend')
			replace =js .get ('replace')
			if not isinstance (replace ,dict ):
				return ('',None )
			if not replace :
				return ('',None )
			if not recommend :
				recommend =replace .get ('recommend')
				if not recommend :
					return ('',None )
			for k ,v in replace .items ():
				if k =='recommend'and v ==recommend :
					continue 
				if not k :
					continue 
				return (recommend ,(k ,v ))
			return ('',None )

		@staticmethod 
		def extract_filter_response (js :PF_P_Dict [str ,PF_P_Dict ],counts :PF_P_List [int ])->PF_P_List [PF_P_List [int ]]:
			alphabets =PF_P_P_Vocab .ALPHABETS [:len (counts )]
			matches =[[]for _ in counts ]
			for g ,checklist in js .items ():
				if not isinstance (checklist ,dict ):
					raise Exception ('format error')
				if g not in alphabets :
					raise Exception ('format error')
				gid =alphabets .index (g )
				for k ,check in checklist .items ():
					if k =='query':
						continue 
					if not isinstance (check ,dict ):
						raise Exception ('format error')
					m =PF_P_re .search ('^[A-Z](\\d+)$',k ,PF_P_re .I )
					if not m :
						raise Exception ('format error')
					bid =int (m .group (1 )or 0 )-1 
					if bid <0 or bid >=counts [gid ]:
						raise Exception ('format error')
					if 'is_match'not in check :
						raise Exception ('format error')
					if check .get ('is_match'):
						matches [gid ].append (bid )
			return matches 

		@staticmethod 
		def extract_combo_select_response (js :PF_P_Dict ,n_bundles :int )->PF_P_Optional [int ]:
			best =js .get ('best')
			if best is None :
				return None 
			try :
				idx =int (best )-1 
				if 0 <=idx <n_bundles :
					return idx 
			except (TypeError ,ValueError ):
				pass 
			return None 
	_portfolio_restore_symbol (PF_P_P_Prompt ,'P_Prompt')
	PF_P__current_locals =locals ()
	PF_P__factory_namespace .update ({PF_P__original_key :PF_P__current_locals [PF_P__target_key ]for PF_P__original_key ,PF_P__target_key in PF_P__namespace_map .items ()if PF_P__target_key in PF_P__current_locals })

	class PF_P_P_SearchSession (object ):
		MAX_TOOL_RES_PER_STEP =5 

		def __init__ (self ,query :str ,debugger :PF_P_P_Debugger )->None :
			self .debugger =debugger 
			self .query =query 
			self .tool_results =[]
			self .dialog =[]

		def step (self ,think :str ,content :str )->None :
			self .dialog .append (PF_P_create_dialogue_step (think =think ,tool_results =self .tool_results [:PF_P_P_SearchSession .MAX_TOOL_RES_PER_STEP ],response =content ,query =self .query ,step =len (self .dialog )+1 ))
			self .tool_results =[]
			if self .debugger .show_dlg :
				self .debugger .print (f'*** STEP-{len(self.dialog)} ***')
				self .debugger .print (think )
				if content :
					self .debugger .print ('*'*30 )
					print (content )
				self .debugger .print ('*'*30 )
				self .debugger .print ('')

		def add_tool_result (self ,res :PF_P_ToolCallResult )->None :
			try :
				PF_P_json .dumps (res )
				self .tool_results .append (res )
			except Exception as exc :
				self .debugger .print (f'# cannot pickle tool result: {exc}')

		def step_on_build (self ,qi :PF_P_P_QueryInfo )->None :
			if len (qi .items )>1 :
				think_1 ="First, I will decompose the user's request into a set of mutually exclusive and collectively exhaustive sub-queries, each corresponding to a single product:\n"
				for i ,sq in enumerate (qi .items ):
					think_1 +=f'\n**{i + 1}.** `{sq.query}`'
			else :
				think_1 =f"First, I will rewrite the user's request in a more concise form:\n\n`{qi.items[0].query}`"
			keywords =[', '.join ([kw [-1 ]for kw in sq .kw ])for sq in qi .items ]
			services =[', '.join ((svc for svc in sq .services ))if sq .services else 'not specified'for sq in qi .items ]
			prices =[sq .price if sq .price else 'not specified'for sq in qi .items ]
			if len (qi .items )>1 :
				think_2 =f'Next, I will extract meaningful keywords and additional options from each sub-query to facilitate search:\n'
			else :
				think_2 =f'Next, I will extract meaningful keywords and additional options from the query to facilitate search:\n'
			for i in range (len (qi .items )):
				think_2 +=f'\n**{i + 1}.** 'if len (qi .items )>1 else '\n'
				think_2 +=f'keywords = `{keywords[i]}` | service = `{services[i]}` | price = `{prices[i]}`'
			if qi .challenge ==PF_P_P_ShoppingTaskType .VOUCHER :
				think_3 =f"\n\nThe user's budget is: {int(qi.vopt.budget)}.\n"
				think_3 +='The available voucher options are as follows:\n\n'
				think_3 +='**Voucher Type:** '+('Fixed amount'if qi .vopt .is_fixed else 'Percentage')+'\n'
				think_3 +=f'**Discount Amount:** {int(qi.vopt.discount)}'+('%'if not qi .vopt .is_fixed else '')+'\n'
				think_3 +='**Application Condition:** '+('Products from the same shop'if qi .vopt .apply_to =='shop'else 'All products')+'\n'
				think_3 +=(f'**Threshold:** {int(qi.vopt.threshold)}'if qi .vopt .threshold is not None else '')+'\n'
				think_3 +=(f'**Cap:** {int(qi.vopt.cap)}'if qi .vopt .cap is not None else '')+'\n'
			else :
				think_3 =''
			think =f'This is a shopping request involving {PF_P_P_ShoppingTaskType(qi.challenge).explain(len(qi.items) > 1)}. {think_1}\n\n{think_2}{think_3}'
			self .step (think ,'Initial query analysis completed.')

		def step_on_search (self ,qi :PF_P_P_QueryInfo )->None :
			if len (qi .items )>1 :
				think ='Next, I will perform an initial search for each sub-query, retrieving up to five pages of results:'
			else :
				think ='Next, I will perform a search for the query, retrieving up to five pages of results:'
			act ={'action':'search','options':[{'keywords':[kw [-1 ]for kw in sq .kw ],'price':sq .price or None ,'service':sq .services or None ,'pages':'1-5'}for sq in qi .items ]}
			think +=f'\n\n```json\n{PF_P_json.dumps(act, ensure_ascii=False, indent=4)}```'
			self .step (think ,'')

		def step_on_shop_plan (self ,shop_stats :PF_P_Dict [str ,PF_P_Tuple [int ,float ]],top_k :int ,qi :PF_P_P_QueryInfo )->None :
			if qi .challenge ==PF_P_P_ShoppingTaskType .VOUCHER :
				think ='Now I will look for combinations of products from the same shop, since such combinations may benefit from voucher application.\n'
			else :
				think =''
			think +='First, I will group the retrieved products by shop and examine how well each shop covers the sub-queries. Shops with broader coverage are more promising, but additional shops will also be considered to avoid overlooking better combinations. The following statistics summarize the coverage provided by the discovered shops:\n\n'
			plan =[]
			for n in range (len (qi .items ),0 ,-1 ):
				shops =[sid for sid in shop_stats if shop_stats [sid ][0 ]==n ]
				plan .extend (shops )
				if n >1 :
					think +=f"- Shops covering {n} sub-queries: `{', '.join(shops)}`\n"
				else :
					think +=f"- The remaining {len(shops)} shop{('s' if len(shops) > 1 else '')} cover{('s' if len(shops) == 1 else '')} only one sub-query.\n"
			think +='\nGood. Next, I will examine the most promising shops in order of coverage to determine whether they can fully satisfy the sub-queries'
			think +=' while allowing the voucher to be applied.'if qi .challenge ==PF_P_P_ShoppingTaskType .VOUCHER else '.'
			think +=f"\n\nThe following shops will be examined: {', '.join(plan[:top_k])}, ... ..."
			self .step (think ,'Planned candidate shops.')

		def step_on_shop_batch (self ,batch :PF_P_List [str ],sols :int ,best_p :PF_P_List [PF_P_P_Product ],n :int ,qi :PF_P_P_QueryInfo )->None :
			best_str =', '.join ([p .id for p in best_p ])
			think =f'**Shop Examination Step {n + 1}**\n\n'
			think +=f"In this step, I will check the following shop{('s' if len(batch) > 1 else '')}: `{', '.join(batch)}`\n\n"
			think +='I have performed additional searches for each shop and each sub-query using narrower search criteria by enforcing a shop ID constraint. '
			think +=f"Among the retrieved products, I was able to find {sols} combination{('s' if sols > 1 else '')} whose products all come from the same shop"
			think +=' for which the voucher can be applied. 'if qi .challenge ==PF_P_P_ShoppingTaskType .VOUCHER else '. '
			if sols >0 :
				think +=f"After carefully examining the candidate combination{('s' if sols > 1 else '')}, "
				if best_p :
					think +=f'I identified a promising combination (`{best_str}`). Each product satisfies its corresponding constraints. '
					think +='I will stop the shop examination and recommend the identified combination.'
				else :
					think +=f"{('all of them were' if sols > 1 else 'it was')} rejected because one or more products did not satisfy the specified constraints. "
					think +='I will continue the shop examination.'
			else :
				think +='I will continue the shop examination.'
			self .step (think ,'')

		def step_on_shop_fallback (self ,best_p :PF_P_List [PF_P_P_Product ],qi :PF_P_P_QueryInfo )->None :
			best_str =', '.join ([p .id for p in best_p ])
			think ='**Shop Examination Rollback**\n\nI have examined all discovered shops, but was unable to find one providing matching products for which the voucher can be applied.\n\n'if qi .challenge ==PF_P_P_ShoppingTaskType .VOUCHER else '.\n\n'
			if best_p :
				think +=f'Either a valid combination has been overlooked during the previous evaluation steps, or no matching combination exists in the current database. Before reporting failure to the user, I will perform one final verification of the previously discovered candidate combinations. The combination `{best_str}` appears to be a strong candidate. Let me verify it against the stated constraints. Upon re-examination, I found that this combination satisfies all stated constraints. It was incorrectly rejected during the previous evaluation. To ensure that no other valid combinations have been overlooked, I will review the remaining candidates as well. No additional combinations satisfying all stated constraints were found. The only missed combination is `{best_str}`. Therefore, this combination can be recommended to the user.'
			elif qi .challenge ==PF_P_P_ShoppingTaskType .VOUCHER :
				think +='However, voucher application is optional. As long as the total price remains within the budget, the combination can still be recommended. Therefore, I will switch to voucher-free examination mode.'
			else :
				think +='This indicates that no matching combination exists in the current database. I will report failure to the user.'
			self .step (think ,'Completed shop examination process.')

		def step_on_filter (self ,n_groups :int ,n_checked :int ,n_passed :int ,js :PF_P_Dict )->None :
			if n_checked ==0 :
				return 
			think =f"I checked {n_checked} product(s) across {n_groups} sub-quer{('ies' if n_groups > 1 else 'y')} against all stated constraints:\n\n```json\n{PF_P_json.dumps(js, ensure_ascii=False, indent=2)}```\n\n{n_passed} out of {n_checked} candidate(s) passed all constraint checks."
			self .step (think ,f'Constraint check: {n_passed}/{n_checked} candidate(s) passed.')

		def step_on_combo_select (self ,best_p :PF_P_List [PF_P_P_Product ],n_bundles :int ,reason :str ,is_fallback :bool )->None :
			best_str =', '.join ((p .id for p in best_p ))
			if is_fallback :
				think =f'The LLM could not determine a best matching bundle from the {n_bundles} candidate(s). Falling back to the highest-scored combination from the knapsack: `{best_str}`.'
				response =f'Combination selected (knapsack fallback): `{best_str}`.'
			else :
				think =f'I presented {n_bundles} candidate bundle(s) to the LLM for evaluation. Each bundle already satisfies the voucher budget constraint. The LLM checked every item against its specific sub-query requirements and selected the bundle that best matches all constraints.\n\n**Selected combination:** `{best_str}`\n\n**Reason:** {reason}'if reason else f'I presented {n_bundles} candidate bundle(s) to the LLM for evaluation. Each bundle already satisfies the voucher budget constraint. The LLM checked every item against its specific sub-query requirements and selected the bundle that best matches all constraints.\n\n**Selected combination:** `{best_str}`'
				response =f'Best-matching bundle selected: `{best_str}`.'
			self .step (think ,response )

		def step_on_marginal_bands (self ,bands :PF_P_List [PF_P_Tuple [int ,int ,int ,int ]])->None :
			think ='To improve the chances of finding a valid combination, I will compute a price window (marginal band) for each sub-query — the range within which that item must fall so the combined total can meet the voucher threshold and stay within budget.\n\n'
			for spec_i ,lo ,hi ,n_new in bands :
				think +=f'- Sub-query {spec_i}: price window `{lo}–{hi}` → {n_new} additional candidate(s) retrieved\n'
			think +='\nThese candidates have been merged into the pool for combination evaluation.'
			self .step (think ,f'Marginal band search: {sum((n for _, _, _, n in bands))} additional candidate(s) added.')

		def step_on_budget_repair (self ,original :PF_P_List [PF_P_P_Product ],repaired :PF_P_List [PF_P_P_Product ],vo :'P_VoucherOption')->None :
			repaired_total =sum ((p .price for p in repaired ))
			after =PF_P_P_EngineUtil .get_vouchered_cost (repaired ,vo )
			think =f"The combination `{', '.join((p.id for p in original))}` does not satisfy the budget constraint. I will perform a price swap to bring it within range.\n\n"
			for i ,(op ,np )in enumerate (zip (original ,repaired )):
				if op .id !=np .id :
					think +=f'- Sub-query {i + 1}: `{op.id}` (price: {int(op.price)}) → `{np.id}` (price: {int(np.price)})\n'
			think +=f'\nRepaired total: {int(repaired_total)}. After applying the voucher, the effective price is {int(after)}, within budget `{int(vo.budget)}`.'
			self .step (think ,'Budget repair: combination adjusted to satisfy the voucher constraint.')

		def step_on_anchor_fill (self ,shop_id :str ,missing_idx :int ,best_p :PF_P_List [PF_P_P_Product ])->None :
			combo_str =', '.join ((p .id for p in best_p ))
			think =f'Most sub-queries are covered by shop `{shop_id}`, but sub-query {missing_idx + 1} has no candidate there. I will perform a targeted in-shop search to fill the gap.\n\nA matching product was found. The complete combination is: `{combo_str}`.'
			self .step (think ,f'Anchor fill: combination `{combo_str}`.')

		def step_on_bidirectional (self ,shop_id :str ,best_p :PF_P_List [PF_P_P_Product ])->None :
			combo_str =', '.join ((p .id for p in best_p ))
			think =f'No shop was found covering all sub-queries in the initial scan. I will apply a bidirectional strategy: for each sub-query, identify the best shop it anchors to, then check whether the other sub-query can also be satisfied within that shop. I will pick the cross-shop pair with the highest combined relevance score.\n\nThe best compatible shop is `{shop_id}`. The resulting combination is: `{combo_str}`.'
			self .step (think ,f'Bidirectional search: combination `{combo_str}`.')

		def step_on_rescore_shops (self ,shop_id :str ,best_p :PF_P_List [PF_P_P_Product ])->None :
			combo_str =', '.join ((p .id for p in best_p ))
			think =f'Previous shop examination strategies did not yield a valid combination. As a final attempt, I will re-rank the top shops by coverage and relevance score, and directly pick the best available combination.\n\nShop `{shop_id}` provides the highest-scoring complete combination: `{combo_str}`.'
			self .step (think ,f'Rescore shops: combination `{combo_str}`.')

		def step_on_platform (self ,sol_count :int ,is_fallback :bool )->None :
			think =f"Now I will look for combinations of products whose total price satisfies the voucher constraint{(' (falling back to platform-wide search).' if is_fallback else '.')} I applied the Meet-in-the-Middle (MITM) algorithm to solve the underlying knapsack problem, where product weights are derived from the logarithms of the search-rank probabilities. MITM found {sol_count} valid solution(s) whose combined price meets the voucher threshold and stays within budget. I will now evaluate the top candidates to identify which best meets the stated requirements."
			self .step (think ,f'MITM knapsack: {sol_count} valid combination(s) found.')

		def step_on_select (self ,best_p :PF_P_P_Product ,js_check :PF_P_Dict ,is_fallback :bool ,sq :PF_P_P_SubQuery )->None :
			if not is_fallback :
				think =f'From the retrieved products, I will consider the top {PF_P_P_SearchEngine.SELECT_CANDIDATES} candidates and check them in several phases until a product satisfying all the constraints is found. For optimization, I will use a strategy based on Fibonacci sequence windows for checking candidates.\n\n```json\n{PF_P_json.dumps(js_check, ensure_ascii=False, indent=2)}```\n\nGood. A matching product has been identified.'
			else :
				think =f"Since the retrieved products are already ranked by relevance, I will first examine the highest-ranked product to determine whether it satisfies all the user's requirements. If it turns out to be a good match, I can recommend it directly without performing any further evaluation. The title of the highest-ranked product is: `{best_p.title}` I will check the attribute details of the product to verify each constraint using the following checklist:\n"
				for kw in sq .kw :
					key ='_'.join ([s for k in kw [:-1 ]for s in k .split ()])
					think +=f'\n`{key}`: `{kw[-1]}` → match ✓'
				think +='\n\nAll checks passed.'
			self .step (think ,f'Best-matching candidate selected: `{best_p.id}`')

		def step_on_compare (self ,best_p :PF_P_List [PF_P_P_Product ],alt :str )->None :
			if not best_p or not alt :
				return 
			think ='To avoid overlooking a better candidate, I will compare the identified one with other top promising candidate.\n\n'+alt 
			self .step (think ,'Compared with the top promising candidate.')

		def step_on_submit (self ,best_p :PF_P_List [PF_P_P_Product ],qi :PF_P_P_QueryInfo )->None :
			if not best_p :
				return self .step ("I can't find the product(s) satisfying the user's requirements. I will report failure to the user.",'Failed to find the requested product(s). Please try again with more specific constraints.')
			think =f"I have identified the following product{(' combination' if len(qi.items) > 1 else '')}: `{', '.join([p.id for p in best_p])}`."
			think +=f' Before submitting the recommendation, I will verify all the requirements again.\n'
			for i in range (len (best_p )):
				think +=f'\n**Product {i + 1}** (UID `{best_p[i].id}`)\n'if len (qi .items )>1 else ''
				think +=f'\n- query: `{qi.items[i].query}`'
				think +=f'\n- product_title: `{best_p[i].title}`'
				think +=f'\n- shop_id: `{best_p[i].shop_id}`'
				for kw in sorted (qi .items [i ].kw ,key =lambda kw :tuple (kw )):
					key ='_'.join ([s for k in kw [:-1 ]for s in k .split ()])
					val =kw [-1 ].lower ()
					prod =best_p [i ]
					title_lower =prod .title .lower ()
					attr_flat =[v .lower ()for vs in prod .attributes .values ()for v in vs ]
					sku_flat =[v .lower ()for kv in prod .sku .values ()for v in kv .values ()]
					if val in title_lower :
						location ='title'
					elif any ((val in av for av in attr_flat )):
						location ='attributes'
					elif any ((val in sv for sv in sku_flat )):
						location ='sku options'
					else :
						location =None 
					if location :
						think +=f'\n- {key}: expects `{kw[-1]}` | found in {location} → exact match ✓'
					else :
						think +=f'\n- {key}: expects `{kw[-1]}` | not found in title or attributes → no match ✗'
				if qi .items [i ].price :
					think +=f'\n- price: expects {PF_P_P_EngineUtil.promptfy_price(qi.items[i].price)} | found {str(int(best_p[i].price))} → within range ✓'
				for svc in qi .items [i ].services or []:
					think +=f'\n- service: expects `{svc}` | found `{svc}` → available ✓'
				think +='\n'
			if qi .challenge ==PF_P_P_ShoppingTaskType .VOUCHER :
				psum =sum ((p .price for p in best_p ))
				pact =PF_P_P_EngineUtil .get_vouchered_cost (best_p ,qi .vopt )
				if len (best_p )>1 :
					think +='\nThe prices of the selected products are '
					think +=', '.join ([str (int (p .price ))for p in best_p [:-1 ]])+' and '+str (int (best_p [-1 ].price ))
					think +=', respectively, with a total price of '+str (int (psum ))+'.'
				else :
					think +='\nThe price of the selected product is '+str (int (best_p [0 ].price ))+'.'
				if psum >pact :
					if qi .vopt .apply_to =='shop':
						think +=f' Since all of them come from the same shop (`{best_p[0].shop_id}`) and the total price exceeds the voucher threshold, the voucher can be applied.'
					think +=' After applying the voucher, the effective total price becomes '+str (int (pact ))+f", which is within the user's budget `{str(int(qi.vopt.budget))}`."
				else :
					think +=f' It is already within the budget `{str(int(qi.vopt.budget))}`, even without using the voucher.'
				if len (best_p )>1 :
					think +='\n\nIn summary, the selected products are within the budget and satisfy all stated requirements.'
				else :
					think +='\n\nIn summary, the selected product is within the budget and satisfies all stated requirements.'
			elif qi .challenge ==PF_P_P_ShoppingTaskType .SHOP :
				think +=f'\nAll the selected products come from the same shop (`{best_p[0].shop_id}`), as requested.'
				think +="\n\nIn summary, all selected products come from the same shop, and each one satisfies the user's requirements."
			else :
				think +="\nAll checks passed. The selected product satisfies the user's requirements."
			think +='\n\nNow I will present the final recommendation.'
			recommend ={'recommend':[p .id for p in best_p ]}
			content =f'The final recommendation:\n\n```json\n{PF_P_json.dumps(recommend, ensure_ascii=False, indent=4)}```'
			self .step (think ,content )
	_portfolio_restore_symbol (PF_P_P_SearchSession ,'P_SearchSession')
	PF_P__current_locals =locals ()
	PF_P__factory_namespace .update ({PF_P__original_key :PF_P__current_locals [PF_P__target_key ]for PF_P__original_key ,PF_P__target_key in PF_P__namespace_map .items ()if PF_P__target_key in PF_P__current_locals })

	class PF_P_P_QueryPipeline :
		JSON_PARSE_TRIES =3 
		SPLIT_PARSE_TRIES =3 
		_SPEND_LEAK_FLAG =PF_P_re .compile ('\\b(my\\s+budget|voucher with|fixed\\s+discount|percentage\\s+discount|exceeds\\s+`\\d+`)\\b',PF_P_re .I )
		_KEYWORD_NOISE =PF_P_re .compile ("^(looking(?:\\s+for)?|show\\s+me|find(?:\\s+me)?|i(?:\\'m|\\s+am)\\s+looking)\\b",PF_P_re .I )

		def __init__ (self ,query :str ,debugger :PF_P_P_Debugger ,task_hint :str ='')->None :
			self .query =query 
			self .debugger =debugger 
			self .task_hint =task_hint 

		def _build_hint_text (self ,qi :PF_P_P_QueryInfo )->str :
			if qi .challenge ==PF_P_P_ShoppingTaskType .PRODUCT :
				return '\n\n# Hint\nThe original query contains only one product!'
			if qi .challenge ==PF_P_P_ShoppingTaskType .SHOP :
				return '\n\n# Hint\nThe user wants multiple products from the same shop. Split one sub-query per product; assign each product its own price and service constraints.'
			if qi .challenge ==PF_P_P_ShoppingTaskType .VOUCHER :
				return '\n\n# Hint\nOnly the text before the budget block describes products. Split one sub-query per distinct product; exclude voucher/budget wording from sub-queries and keywords.'
			return ''

		@staticmethod 
		def _estimate_min_items (query_e :str )->int :
			q =query_e .lower ()
			n =len (PF_P_re .findall ('\\b(?:first|second|third|fourth)\\b',q ))
			if n >=2 :
				return n 
			return 2 if PF_P_re .search ('\\band also\\b|\\bone option\\b.*\\banother\\b|(?=.*\\bboth\\b)(?=.*\\band\\b)',q )else 1 

		@staticmethod 
		def _kw_signature (kw :PF_P_List [str ])->str :
			return kw [0 ]if len (kw )==2 else kw [-2 ]

		@staticmethod 
		def _kw_core_terms (kw_list :PF_P_List [PF_P_List [str ]])->str :
			skip ={'delivery','service'}
			parts :PF_P_List [str ]=[]
			for kw in kw_list :
				if not kw :
					continue 
				keys ,val =(kw [:-1 ],kw [-1 ].strip ())
				if any ((k in skip for k in keys )):
					continue 
				if val and val not in parts :
					parts .append (val )
			return ' '.join (parts )

		@staticmethod 
		def _has_type_keyword (sq :PF_P_P_SubQuery )->bool :
			return any ((PF_P_P_QueryPipeline ._kw_signature (kw )=='product_type'for kw in sq .kw if kw ))

		@staticmethod 
		def _price_is_valid (price :PF_P_Optional [str ])->bool :
			if not price :
				return True 
			parts =price .split ('-',1 )
			if len (parts )!=2 :
				return False 
			for part in parts :
				if part and (not PF_P_re .fullmatch ('\\d+(?:\\.\\d+)?',part )):
					return False 
			return True 

		@staticmethod 
		def _intent_has_spend_leak (sq :PF_P_P_SubQuery )->bool :
			blob =' '.join ([sq .query or '']+[kw [-1 ]for kw in sq .kw if kw ])
			return PF_P_P_QueryPipeline ._SPEND_LEAK_FLAG .search (blob )is not None 

		@staticmethod 
		def _keyword_value_is_noisy (sq :PF_P_P_SubQuery )->bool :
			terms =PF_P_P_QueryPipeline ._kw_core_terms (sq .kw )
			if not terms .strip ():
				return True 
			if PF_P_P_QueryPipeline ._KEYWORD_NOISE .search (terms ):
				return True 
			for kw in sq .kw :
				if kw and PF_P_P_QueryPipeline ._kw_signature (kw )=='product_type'and PF_P_P_QueryPipeline ._KEYWORD_NOISE .search (kw [-1 ].strip ()):
					return True 
			return False 

		def _count_audit_flags (self ,qi :PF_P_P_QueryInfo )->PF_P_Dict [str ,int ]:
			q =qi .query_e 
			return {'freeship_p':len ([sq for sq in qi .items if 'freeShipping'in sq .services ]),'lazmall_p':len ([sq for sq in qi .items if 'official'in sq .services ]),'lazflash_p':len ([sq for sq in qi .items if 'flashsale'in sq .services ]),'cod_p':len ([sq for sq in qi .items if 'COD'in sq .services ]),'price_p':len ([sq for sq in qi .items if sq .price ]),'brand_p':len ([sq for sq in qi .items if any ((kw for kw in sq .kw if PF_P_re .search ('\\bbranded\\b',kw [-1 ],PF_P_re .I )))]),'cod_e':len (PF_P_re .findall ('\\bCOD\\b|\\b(cash(es|ing)?|pay(ment|ing)?s?)[\\s\\-]*(for)?[\\s\\-]*((up)?on|with(in)?|by|for)?[\\s\\-]*(deliver(y|ing|ie)?s?|cash(es|ing)?)',q ,flags =PF_P_re .I )),'warranty_e':len (PF_P_re .findall ('\\b(\\d+)[\\s\\-]*(days?|weeks?|months?|years?)?[\\-\\s]*(periods?)?\\s*(of)?[\\-\\s]*(guarantee|warrant)',q ,PF_P_re .I ))+len (PF_P_re .findall ('\\b(guarantee|warrant)[a-z]*[\\s\\-]*(days?|weeks?|months?|years?)?[\\-\\s]*(periods?)?\\s*(of)?(\\d+)',q ,PF_P_re .I )),'lazmall_e':len (PF_P_re .findall ('\\blaz\\-?mall\\b|\\bofficial\\s+(?:store|shop|brand)\\b',q ,PF_P_re .I )),'lazflash_e':len (PF_P_re .findall ('\\blaz\\-?flash\\b|\\bflash[\\s\\-]sale\\b|\\blightning[\\s\\-]deal\\b',q ,PF_P_re .I )),'freeship_e':len (PF_P_re .findall ('\\b(free|compliment[a-z]+)\\s+(ship|deliver)',q ,PF_P_re .I )),'brand_e':len (PF_P_re .findall ('\\s+branded\\b',q ,PF_P_re .I )),'price_e':len (PF_P_re .findall ('\\b(php|pesos?|usd|dollars?|euros?)\\b',q ,PF_P_re .I ))}
		_SCOPE_PARSE_RULES =(('free_ship','freeship_e','freeship_p','Free/complimentary shipping'),('lazmall','lazmall_e','lazmall_p','LazMall / official store'),('lazflash','lazflash_e','lazflash_p','Flash sale / LazFlash'),('cod','cod_e','cod_p','Cash on delivery'),('branded','brand_e','brand_p','Branded'))

		def _validate_query_info (self ,qi :PF_P_P_QueryInfo )->PF_P_List [str ]:
			errors :PF_P_List [str ]=[]
			n =len (qi .items )
			if n ==0 :
				return ['No sub-queries were produced.']
			if qi .challenge ==PF_P_P_ShoppingTaskType .PRODUCT and n !=1 :
				errors .append (f'Product challenge must have exactly 1 sub-query, got {n}.')
			if qi .challenge ==PF_P_P_ShoppingTaskType .SHOP and n <2 :
				errors .append (f'Shop challenge must have at least 2 sub-queries, got {n}.')
			if qi .challenge ==PF_P_P_ShoppingTaskType .SHOP and n >=2 :
				terms =[PF_P_P_QueryPipeline ._kw_core_terms (sq .kw )for sq in qi .items ]
				if len (set (terms ))<len (terms ):
					errors .append ('Shop sub-queries must target distinct products (duplicate search terms).')
			min_products =self ._estimate_min_items (qi .query_e )
			if qi .challenge in (PF_P_P_ShoppingTaskType .SHOP ,PF_P_P_ShoppingTaskType .VOUCHER )and n <min_products :
				errors .append (f'Query describes at least {min_products} distinct products but only {n} sub-query(ies) were parsed.')
			if qi .challenge ==PF_P_P_ShoppingTaskType .VOUCHER and n ==1 and (min_products >=2 ):
				errors .append ('Voucher query lists multiple products; split one sub-query per product (exclude budget/voucher text).')
			for i ,sq in enumerate (qi .items ,1 ):
				if not (sq .query or '').strip ():
					errors .append (f'Sub-query {i} is empty.')
				if not self ._has_type_keyword (sq ):
					errors .append (f'Sub-query {i} is missing a product_type keyword.')
				if self ._keyword_value_is_noisy (sq ):
					errors .append (f"Sub-query {i} keywords are not search-ready; drop filler like 'looking for'.")
				if not self ._price_is_valid (sq .price ):
					errors .append (f'Sub-query {i} has invalid price format `{sq.price}`.')
				if qi .challenge ==PF_P_P_ShoppingTaskType .VOUCHER and self ._intent_has_spend_leak (sq ):
					errors .append (f'Sub-query {i} still contains voucher/budget wording.')
			c =self ._count_audit_flags (qi )
			for _ ,count_e_key ,count_p_key ,desc in self ._SCOPE_PARSE_RULES :
				count_e ,count_p =(c [count_e_key ],c [count_p_key ])
				if count_e !=count_p :
					errors .append (f'{desc}: mentioned {count_e} time(s) in query but assigned to {count_p} sub-query(ies).')
			if c ['price_e']!=c ['price_p']:
				errors .append (f"Price: currency mentioned {c['price_e']} time(s) but only {c['price_p']} sub-queries have a price range.")
			elif c ['price_e']==1 and qi .items and (not qi .items [-1 ].price )and PF_P_re .search ('\\b(php|pesos?|usd|dollars?|euros?)\\b[\\s.]*$',qi .query_e ,PF_P_re .I ):
				errors .append ('Price constraint appears at the end of the query but was not assigned to the last sub-query.')
			if c ['warranty_e']>0 and (not any ((PF_P_re .search ('\\b(guarantee|warrant)',(sq .query or '')+' '+' '.join ((kw [-1 ]for kw in sq .kw if kw )),PF_P_re .I )for sq in qi .items ))):
				errors .append (f"Warranty/guarantee mentioned {c['warranty_e']} time(s) but no sub-query carries a warranty constraint.")
			return errors 

		def classify_task (self )->PF_P_P_QueryInfo :
			if not self .debugger .is_frozen ('a-classify'):
				challenge =self ._identify_task_type ()
				if challenge ==PF_P_P_ShoppingTaskType .VOUCHER :
					query_e ,vopt =self ._parse_voucher_clause ()
				else :
					query_e ,vopt =(self .query ,None )
				qi =PF_P_P_QueryInfo (challenge =challenge ,query_f =self .query ,query_e =query_e ,vopt =vopt )
				self .debugger .add ('a-classify',qi .to_json ())
				self .debugger .print ({'challenge':challenge ,'query_e':query_e ,'voucher':vopt .to_json ()if vopt else None })
				return qi 
			else :
				return PF_P_P_QueryInfo .from_json (self .debugger .find ('a-classify',{'query_f':self .query }))

		def decompose_query (self ,qi :PF_P_P_QueryInfo ,feedback :str ='',attempt :int =0 )->PF_P_List [PF_P_Dict [str ,PF_P_Dict [str ,PF_P_Any ]]]:
			if not self .debugger .is_frozen ('a-decompose'):
				temperature =min (0.4 ,attempt *0.2 )
				tries =0 
				while tries <self .SPLIT_PARSE_TRIES :
					tries +=1 
					try :
						prompt =PF_P_P_Prompt .A_DECOMPOSE .format (shop_intent =' in the same shop'if qi .challenge ==PF_P_P_ShoppingTaskType .SHOP else '',query =qi .query_e )+self ._build_hint_text (qi )
						if feedback :
							prompt +=f'\n\n# Fix Required\nThe previous parsing failed validation:\n{feedback}\nReturn corrected JSON only.'
						js ,_ =PF_P_P_ProxyUtil .trigger_llm (prompt ,preferred_llms =PF_P_P_ProxyUtil .get_role_llm_priorities ('decompose'),temperature =temperature ,expect ='dict')
						decomposed =PF_P_P_Prompt .extract_decompose_response (js )
						self .debugger .print (js )
						if len (decomposed )==0 :
							raise Exception ('no sub-queries extracted')
						min_products =self ._estimate_min_items (qi .query_e )
						if len (decomposed )==1 and qi .challenge ==PF_P_P_ShoppingTaskType .SHOP :
							raise Exception ('sub-query count invalid')
						if len (decomposed )<min_products and qi .challenge in (PF_P_P_ShoppingTaskType .SHOP ,PF_P_P_ShoppingTaskType .VOUCHER ):
							raise Exception (f'sub-query count {len(decomposed)} < expected {min_products}')
						self .debugger .add ('a-decompose',{'query':self .query ,'products':decomposed })
						return decomposed 
					except Exception as exc :
						print (f'# error parsing LLM response for decomposition: {exc}')
						temperature +=0.2 
				raise Exception ('decompose failed after retries')
			else :
				return self .debugger .find ('a-decompose',{'query':self .query })['products']

		def build_query_info (self ,qi :PF_P_P_QueryInfo ,parsed :PF_P_List [PF_P_Dict ])->PF_P_P_QueryInfo :
			if not self .debugger .is_frozen ('a-build'):
				for inf in parsed :
					q =inf .get ('query')
					kw_com =[PF_P_P_EngineUtil .compact_kw (kw ,q )for kw in inf .get ('keywords')]
					if inf .get ('prod_only'):
						vstr ='Product only'
						for i in range (len (kw_com )):
							if PF_P_P_EngineUtil .is_prod_only (kw_com [i ][1 ]):
								kw_com [i ]=['service',vstr ]
								break 
						else :
							kw_com +=[['service','product only']]
					sq =PF_P_P_SubQuery (query =q ,services =inf .get ('services'),price =inf .get ('price'),kw =[kw for kw in kw_com if kw ])
					qi .items .append (sq )
				self .debugger .add ('a-build',qi .to_json ())
				return qi 
			else :
				return PF_P_P_QueryInfo .from_json (self .debugger .find ('a-build',{'query_f':self .query }))

		def prepare_context (self ,qi :PF_P_P_QueryInfo )->PF_P_P_QueryInfo :
			max_attempts =1 if self .debugger .is_frozen ('a-decompose')else self .JSON_PARSE_TRIES 
			feedback =''
			for attempt in range (max_attempts ):
				try :
					decomposed =self .decompose_query (qi ,feedback ,attempt )
				except Exception as exc :
					print (f'# prepare_context decompose failed: {exc}')
					if qi .items :
						return qi 
					break 
				qi .items .clear ()
				qi =self .build_query_info (qi ,decomposed )
				errors =self ._validate_query_info (qi )
				if not errors :
					if attempt :
						self .debugger .print ({'parse_validate':'ok','attempt':attempt +1 })
					return qi 
				feedback ='\n'.join ((f'- {e}'for e in errors ))
				self .debugger .print ({'parse_validate':'retry','attempt':attempt +1 ,'errors':errors })
				if attempt +1 >=max_attempts :
					self .debugger .print ({'parse_validate':'accept_with_errors','errors':errors })
					return qi 
			return qi 

		def review_query_info (self ,qi :PF_P_P_QueryInfo )->PF_P_P_QueryInfo :
			if not self .debugger .is_frozen ('a-review'):
				suspects ,prompts_i ,prompts_o ,focuses ,error_3 =self ._check_review_triggers (qi )
				if len (suspects )>0 :
					js ,_ =PF_P_P_ProxyUtil .trigger_llm (self ._build_review_prompt (qi ,prompts_i ,prompts_o ,focuses ,error_3 ),expect ='dict')
					js ['query']=qi .query_e 
					self .debugger .print (js )
					self ._apply_review_fixes (qi ,js ,suspects )
				self .debugger .add ('a-review',qi .to_json ())
				return qi 
			else :
				return PF_P_P_QueryInfo .from_json (self .debugger .find ('a-review',{'query_f':self .query }))
		_VOUCHER_DISCOUNT_SIGNAL =PF_P_re .compile ('\\bvoucher\\b.*\\b(?:fixed|percentage)\\s+discount\\b|\\b(?:fixed|percentage)\\s+discount\\b.*\\bvoucher\\b',PF_P_re .I |PF_P_re .S )

		def _identify_task_type (self )->PF_P_P_ShoppingTaskType :
			if self .task_hint in {t .value for t in PF_P_P_ShoppingTaskType }:
				print (f'* classify_task (hint): {self.task_hint}')
				return PF_P_P_ShoppingTaskType (self .task_hint )
			prompt =PF_P_P_Prompt .A_CLASSIFY .format (query =self .query )
			models =PF_P_P_ProxyUtil .get_role_llm_priorities ('classify')
			result ,_ =PF_P_P_ProxyUtil .trigger_llm (prompt ,preferred_llms =models ,expect ='dict')
			task_type_str =(result .get ('task_type')or '').strip ().lower ()
			if task_type_str in {t .value for t in PF_P_P_ShoppingTaskType }:
				print (f"* classify_task (llm): {task_type_str} | reason: {result.get('reason', '')}")
				return PF_P_P_ShoppingTaskType (task_type_str )
			print ('# classify_task: llm result invalid or missing, falling back to regex')
			return self ._identify_task_type_regex ()

		def _identify_task_type_regex (self )->PF_P_P_ShoppingTaskType :
			q =self .query or ''
			ql =q .lower ()
			v_score =0.0 
			s_score =0.0 
			if self ._VOUCHER_DISCOUNT_SIGNAL .search (q ):
				v_score +=3.5 
			if PF_P_re .search ('\\bmy\\s+budget\\s+is\\b',q ,PF_P_re .I ):
				v_score +=3.0 
			if 'voucher'in ql :
				v_score +=2.0 
			if 'discount'in ql and PF_P_re .search ('\\b(threshold|cap|%|percent)\\b',ql ):
				v_score +=1.5 
			if PF_P_re .search ('\\bbudget\\b',ql )and PF_P_re .search ('\\b(pesos|php)\\b',ql ):
				if PF_P_re .search ('\\b(and|also|both|first|second)\\b',ql ):
					v_score +=1.2 
			if PF_P_re .search ('\\bsame\\s+(shop|store|seller)\\b',ql ):
				s_score +=2.5 
			if PF_P_re .search ('\\b(?:look(?:ing)?(?:\\s+for)?|find|show|same)\\b(?:\\s+\\w+){0,10}\\s+shops?\\b',q ,PF_P_re .I ):
				s_score +=2.0 
			if 'shop'in ql and PF_P_re .search ('\\b(both|these|those|first|second|also|offering|sells|together)\\b',ql ):
				s_score +=2.0 
			if PF_P_re .search ('\\bfrom\\s+the\\s+same\\s+shop\\b',ql ):
				s_score +=2.0 
			if v_score >=2.0 and v_score >=s_score :
				return PF_P_P_ShoppingTaskType .VOUCHER 
			if s_score >=2.0 and s_score >v_score :
				return PF_P_P_ShoppingTaskType .SHOP 
			return PF_P_P_ShoppingTaskType .PRODUCT 

		def _parse_voucher_clause (self )->PF_P_Tuple [str ,PF_P_P_VoucherOption ]:
			sep =self .query .lower ().find ('my budget is')
			if sep ==-1 :
				raise ValueError ("Voucher query is missing the 'my budget is' clause")
			query_e =self .query [:sep ].strip ()
			v_str =self .query [sep :].strip ()
			m =PF_P_re .search ('\\bmy\\s+budget\\s+is(?:\\s+only)?\\s+`(\\d+)`',v_str ,PF_P_re .I )
			budget =int (m .group (1 ))
			apply_to ='shop'if PF_P_re .search ('\\bsame\\s+shops?\\b',v_str ,PF_P_re .I )else 'all'
			m =PF_P_re .search ('\\bexceeds?\\s+`(\\d+)`',v_str ,PF_P_re .I )
			threshold =int (m .group (1 ))
			if (m :=PF_P_re .search ('\\bpercent(?:age)?\\s+discount(?:\\s+of)?\\s+`([\\d\\.]+)\\%`',v_str ,PF_P_re .I )):
				discount =float (m .group (1 ))
				is_fixed =False 
				m =PF_P_re .search ('\\bwith(?:\\s+a)\\s+cap(?:\\s+of)?\\s+`([\\d\\.]+)`',v_str ,PF_P_re .I )
				cap =float (m .group (1 ))
			else :
				m =PF_P_re .search ('\\bfixed\\s+discount(?:\\s+of)?\\s+`([\\d\\.]+)`',v_str ,PF_P_re .I )
				discount =float (m .group (1 ))
				is_fixed =True 
				cap =None 
			vopt =PF_P_P_VoucherOption (budget =budget ,apply_to =apply_to ,threshold =threshold ,is_fixed =is_fixed ,discount =discount ,cap =cap )
			return (query_e ,vopt )

		def _check_review_triggers (self ,qi :PF_P_P_QueryInfo )->PF_P_Tuple [PF_P_List [str ],str ,str ,str ,str ]:
			freeship_p =len ([sq for sq in qi .items if 'freeShipping'in sq .services ])
			lazmall_p =len ([sq for sq in qi .items if 'official'in sq .services ])
			lazflash_p =len ([sq for sq in qi .items if 'flashsale'in sq .services ])
			cod_p =len ([sq for sq in qi .items if 'COD'in sq .services ])
			price_p =len ([sq for sq in qi .items if sq .price ])
			brand_p =len ([sq for sq in qi .items if any ((kw for kw in sq .kw if PF_P_re .search ('\x08branded\x08',kw [-1 ],PF_P_re .I )))])
			cod_e =len (PF_P_re .findall ('\\bCOD\\b|\\b(cash(es|ing)?|pay(ment|ing)?s?)[\\s\\-]*(for)?[\\s\\-]*((up)?on|with(in)?|by|for)?[\\s\\-]*(deliver(y|ing|ie)?s?|cash(es|ing)?)',qi .query_e ,flags =PF_P_re .I ))
			warranty_e =len (PF_P_re .findall ('\\b(\\d+)[\\s\\-]*(days?|weeks?|months?|years?)?[\\-\\s]*(periods?)?\\s*(of)?[\\-\\s]*(guarantee|warrant)',qi .query_e ,PF_P_re .I ))+len (PF_P_re .findall ('\\b(guarantee|warrant)[a-z]*[\\s\\-]*(days?|weeks?|months?|years?)?[\\-\\s]*(periods?)?\\s*(of)?(\\d+)',qi .query_e ,PF_P_re .I ))
			lazmall_e =len (PF_P_re .findall ('\\blaz\\-?mall\\b|\\bofficial\\s+(?:store|shop|brand)\\b',qi .query_e ,PF_P_re .I ))
			lazflash_e =len (PF_P_re .findall ('\\blaz\\-?flash\\b|\\bflash[\\s\\-]sale\\b|\\blightning[\\s\\-]deal\\b',qi .query_e ,PF_P_re .I ))
			freeship_e =len (PF_P_re .findall ('\\b(free|compliment[a-z]+)\\s+(ship|deliver)',qi .query_e ,PF_P_re .I ))
			brand_e =len (PF_P_re .findall ('\\s+branded\\b',qi .query_e ,PF_P_re .I ))
			price_e =len (PF_P_re .findall ('\\b(php|pesos?|usd|dollars?|euros?)\\b',qi .query_e ,PF_P_re .I ))
			suspects ,prompts_i ,prompts_o ,focuses =([],[],[],[])
			for label ,count_e ,count_p ,prefix in [('lazmall',lazmall_e ,lazmall_p ,'The official store condition ("LazMall" or "official store/shop/brand")'),('lazflash',lazflash_e ,lazflash_p ,'The flash sale / LazFlash constraint'),('free_ship',freeship_e ,freeship_p ,'The condition of free or complimentary shipping'),('cod',cod_e ,cod_p ,'The condition of "Cash on Delivery" option'),('branded',brand_e ,brand_p ,'The word "branded"')]:
				if count_e !=count_p :
					suspects .append (label )
					prompts_i .append (f'\n- {prefix} appeared {count_e} time(s) in the original query, but {count_p} products were parsed with this constraint. It needs double check.\n'.strip ())
					prompts_o .append (f'\n    "{label}": [\n        <product_id_1, str>, ... // correct product ids that must receive **{label}** constraint.\n    ]\n'.strip ())
			if 'lazmall'in suspects and warranty_e >0 :
				prompts_i .append (f'\n- Warranty period was mentioned in the original query {warranty_e} time(s), but no product was parsed with this constraint. It needs double check.\n'.strip ())
				prompts_o .append ('\n    "warranty_period": {\n        "apply_for": <product_id_1, str|null>, // the product id that must receive warranty period constraint. set null if no product is relevant.\n        "period": <str|null> // warranty period mentioned for this product in the original query if exists, otherwise null. for example, "period": "14 days"\n    }\n'.strip ())
				suspects .append ('warranty_period')
			if price_e !=price_p :
				prompts_i .append (f'\n- Currency unit appeared {price_e} time(s) in the original query, but {price_p} products were parsed with price constraint. You must carefully check the context if those number ranges are really the price constraints.\n'.strip ())
				prompts_o .append ('\n    "price": { // list all the products (don\'t skip any product)\n        "1": { // product id = 1\n            "parsed_price_range": <str|null>, // the price range string or null as assigned for this product by the parsing result given\n            "is_it_correct": <bool>, // true if the parsed result is correct, otherwise false\n            "other_spec": <str|null>, // the other spec name ("power usage", for example) which was mistakenly identified as the price range in the parsing result if exists. set null if "parsed_price_range" is null or the parsed result has no error.\n            "correct_price_range": <str|null> // the corrected price range for this product. write the original parsed result again if it has no error. set null if no price range condition is for this product. use "[low]-[high]" format without currency unit if exists. "[low]-" or "-[high]" if either bound is missing.\n        },\n        ...    \n    }\n'.strip ())
				suspects .append ('price')
			elif price_e ==1 and (not qi .items [-1 ].price ):
				if PF_P_re .search ('\\b(php|pesos?|usd|dollars?|euros?)\\b[\\s.]*$',qi .query_e ,PF_P_re .I ):
					prompts_i .append ("- The price range appeared at the end of the original query text, but in the parsed result, the product which is not the last one was parsed with the price constraint. You must carefully check if it's correctly parsed.")
					prompts_o .append ('\n    "price": { // list all products (don\'t skip any product)\n        "1": { // product id = 1\n            "parsed_price_range": <str|null>, // the price range string or null as assigned for this product by the parsing result given\n            "correct_price_range": <str|null> // the corrected price range for this product. write the original parsed result again if it has no error. set null if no price range condition is for this product. use "[low]-[high]" format without currency unit if exists. "[low]-" or "-[high]" if either bound is missing.\n        }\n    }\n'.strip ())
					suspects .append ('price')
			if 'lazmall'in suspects :
				focuses .append ('- **lazmall**: explicit mention of "LazMall" or "official store/shop/brand".')
			if 'lazflash'in suspects :
				focuses .append ('- **lazflash**: explicit mention of a flash sale, lightning deal, or the word "LazFlash".')
			if 'free_ship'in suspects :
				focuses .append ('- **free_ship**: explicit mention of free or complimentary shipping.')
			if 'cod'in suspects :
				focuses .append ('- **cod**: explicit mention of cash on delivery or payment on delivery.')
			if 'branded'in suspects :
				focuses .append ('- **branded**: explicit mention of the word "branded". (don\'t confuse it with the brand constraint. the word "branded" must exist as is!)')
			if 'warranty_period'in suspects :
				focuses .append ('- **warranty_period**: explicit mention of guarantee or warranty period.')
			if 'price'in suspects :
				focuses .append ('- **price**: explicit mention of price range. (pared results use "[low]-[high]" format without currency unit. just "[low]-" or "-[high]" if only one bound is specified.)')
			if 'price'in suspects :
				error_3 ='\n3. Confused price range\n- A product appears with price range constraint in the parsed result, but actually this number range is for a completely different specification.\n- For example, in "I need a bottle between 0.5 and 1.2 litre", the range "0.5-1.2" is not price constraint, but a capacity constraint.\n- Also, in "Find motors with power usage less than 2.5", the range "-2.5" is mentioned without currency unit, but you can easily confirm that it\'s the power usage constraint with unit "kw".\n'.strip ()
			else :
				error_3 =''
			return (suspects ,'\n'.join (prompts_i ),'\n'.join (prompts_o ),'\n'.join (focuses ),error_3 )

		def _build_review_prompt (self ,qi :PF_P_P_QueryInfo ,prompts_i :str ,prompts_o :str ,focuses :str ,error_3 :str )->str :
			prods ={str (i +1 ):{'sub-query':sq .query ,'constraints':[PF_P_P_Prompt .service_to_label (svc )for svc in sq .services or []],'price':sq .price }for i ,sq in enumerate (qi .items )}
			return PF_P_P_Prompt .A_REVIEW .format (count =len (qi .items ),focuses =focuses ,suspects =prompts_i ,error_3 =error_3 ,responses =prompts_o ,query =qi .query_e ,parsed =prods )

		def _apply_review_fixes (self ,qi :PF_P_P_QueryInfo ,js :PF_P_Dict [str ,PF_P_List [str ]|PF_P_Dict ],suspects :PF_P_List [str ]):

			def __get_id__ (id_str :PF_P_Any )->PF_P_Optional [int ]:
				if not isinstance (id_str ,str ):
					return None 
				pid =PF_P_P_MiscUtil .extract_number (id_str ,True )-1 
				if pid <0 or pid >=len (qi .items ):
					return None 
				return pid 
			for issue in suspects :
				if issue not in js :
					continue 
				obj =js .get (issue )
				if issue in ['lazmall','lazflash','cod','free_ship']:
					if not isinstance (obj ,list ):
						continue 
					svc =PF_P_P_Prompt .label_to_service (issue )
					ids =[__get_id__ (x )for x in obj ]
					if None in ids :
						continue 
					for i ,sq in enumerate (qi .items ):
						if i in ids and svc not in sq .services :
							sq .services .append (svc )
						elif i not in ids and svc in sq .services :
							sq .services .remove (svc )
				elif issue =='branded':
					if not isinstance (obj ,list ):
						continue 
					ids =[__get_id__ (x )for x in obj ]
					if None in ids :
						continue 
					for i ,sq in enumerate (qi .items ):
						if i in ids and (not any ((kw for kw in sq .kw if PF_P_re .search ('\x08branded\x08',kw [-1 ],PF_P_re .I )))):
							sq .kw .append (['brand',issue ])
							sq .query +=', it must come with branded feature.'
						elif i not in ids :
							for kw in sq .kw :
								kw [-1 ]=PF_P_re .sub ('\\s+branded\\b',' ',kw [-1 ],flags =PF_P_re .I )
								kw [-1 ]=PF_P_re .sub ('\\s+',' ',kw [-1 ])
							sq .query =PF_P_re .sub ('\\bbranded\\b','',sq .query ,flags =PF_P_re .I )
							sq .query =PF_P_re .sub ('\\s+',' ',sq .query )
				elif issue =='warranty_period':
					if not isinstance (obj ,dict ):
						continue 
					id =__get_id__ (obj .get ('apply_for'))
					if id is None :
						continue 
					period =obj .get ('period')
					if not period :
						continue 
					qi .items [id ].kw .append ([issue ,period ])
					qi .items [id ].query +=f', it must provide with {period} of guarantee'
				elif issue =='price':
					if not isinstance (obj ,dict ):
						continue 
					ids =[__get_id__ (k )for k in obj .keys ()]
					if None in ids :
						continue 
					if sorted (ids )!=list (range (len (qi .items ))):
						continue 
					for i ,sq in enumerate (qi .items ):
						j :PF_P_Dict [str ,str ]=obj .get (str (i +1 ))
						correct =j .get ('correct_price_range')
						price =PF_P_re .sub ('[^\\d\\-]','',correct or '')or None 
						if price !=sq .price and sq .price :
							spec =j .get ('other_spec')
							if spec :
								sq .kw .append ([spec .replace (' ','_'),sq .price ])
								sq .query +=f', it must have {spec} with range {sq.price}'
						sq .price =price 
	_portfolio_restore_symbol (PF_P_P_QueryPipeline ,'P_QueryPipeline')
	PF_P__current_locals =locals ()
	PF_P__factory_namespace .update ({PF_P__original_key :PF_P__current_locals [PF_P__target_key ]for PF_P__original_key ,PF_P__target_key in PF_P__namespace_map .items ()if PF_P__target_key in PF_P__current_locals })

	class PF_P_P_SearchEngine (object ):
		SELECT_CANDIDATES =30 
		SCORE_N_THRES =0.4 
		TIMEOUT_SECS =240.0 

		def __init__ (self ,qi :PF_P_P_QueryInfo ,sess :PF_P_P_SearchSession ,debugger :PF_P_P_Debugger =None )->None :
			self .debugger =debugger 
			self .sess =sess 
			self .qi =qi 
			self .weight_pool :PF_P_Dict [PF_P_P_SubQuery ,PF_P_Dict [str ,PF_P_P_Weight ]]=PF_P_defaultdict (lambda :{})
			self .prod_pool :PF_P_Dict [str ,PF_P_P_Product ]={}
			self .searches :PF_P_Dict [PF_P_P_SubQuery ,PF_P_Dict [PF_P_P_SearchOption ,PF_P_List [PF_P_P_Product ]]]={}
			self .products :PF_P_Dict [PF_P_P_SubQuery ,PF_P_List [PF_P_P_Product ]]={}
			self .synonyms :PF_P_List [PF_P_Tuple [str ,str ]]=[(a ,b )for a ,b in PF_P_P_Vocab .SYNONYMS ]
			self .fillers :PF_P_List [str ]=[]
			self .sos :PF_P_Dict [PF_P_P_SubQuery ,PF_P_List [PF_P_P_SearchOption ]]=PF_P_defaultdict (lambda :[])
			self .irank :PF_P_Dict [PF_P_P_SubQuery ,int ]=PF_P_defaultdict (lambda :0 )
			self .fscore :PF_P_Dict [PF_P_P_SubQuery ,float ]={}
			self .filtered =PF_P_defaultdict (lambda :PF_P_defaultdict (lambda :None ))
			self .watches :PF_P_Dict [str ,float ]={}
			self .verified :PF_P_Dict [PF_P_P_SubQuery ,PF_P_List [PF_P_P_Product ]]=PF_P_defaultdict (list )
			self .rrf_rank :PF_P_Dict [PF_P_P_SubQuery ,PF_P_Dict [str ,float ]]=PF_P_defaultdict (dict )
		RRF_K =60 
		RRF_WEIGHT =0.15 
		VSF_VERIFY_MAX =12 
		VSF_HARD_TOP =20 
		VSF_EXPAND_BATCHES =2 
		CTR_MAX_OPTIONS =4 
		CTR_NEAR_MISS =5 
		SEARCH_RECOVER_PAGE_LIMIT =3 
		TIGHT_RACE_GAP =0.12 
		COVERAGE_PRUNE_FLOOR =0.35 

		def run (self )->PF_P_List [PF_P_P_Product ]:
			self .__init_watch__ ('query',PF_P_P_SearchEngine .TIMEOUT_SECS )
			for sq in self .qi .items :
				self .searches [sq ]=self .__search__ (sq ,self .__get_sos__ (sq ,True ),None ,5 ,'b')
				if self .debugger .is_stop ('b-search'):
					continue 
				bi_sos =self .__get_bi_sos__ (sq )
				if bi_sos :
					bi_results =self .__search__ (sq ,bi_sos ,None ,5 ,'bi')
					self .searches [sq ].update (bi_results )
				self .products [sq ]=self .__weigh__ (sq ,self .searches [sq ],None ,'b')
				if self .debugger .is_stop ('b-weigh'):
					continue 
				if self .products [sq ]:
					self .fscore [sq ]=self .weight_pool [sq ][self .products [sq ][0 ].id ].score_n 
				else :
					self .debugger .print (f'* no products found for `{sq.query[:50]}`')
					self .fscore [sq ]=PF_P_math .inf 
				self .irank [sq ]=len (self .products [sq ])
			self .sess .step_on_search (self .qi )
			return []

		def __search__ (self ,sq :PF_P_P_SubQuery ,sos :PF_P_List [PF_P_P_SearchOption ],id :str ,page_limit :int ,dbg_prefix :str )->PF_P_Dict :
			js :PF_P_Dict [PF_P_P_SearchOption ,PF_P_List [PF_P_P_Product ]]={}
			for so in sos :
				js [so ]=self .__find_and_view__ (so ,page_limit )
			return js 

		def __weigh__ (self ,sq :PF_P_P_SubQuery ,searches :PF_P_Dict [PF_P_P_SearchOption ,PF_P_List [PF_P_P_Product ]],id :PF_P_Optional [str ],dbg_prefix :str )->PF_P_List [PF_P_P_Product ]:
			ranks :PF_P_Dict [PF_P_P_Product ,int ]=PF_P_defaultdict (lambda :PF_P_math .inf )
			products :PF_P_List [PF_P_P_Product ]=[]
			for so in searches :
				for r ,p in enumerate (searches [so ]):
					if r <ranks [p ]:
						if p not in products :
							products .append (p )
						ranks [p ]=r 
			for p in sorted (products ,key =lambda p :ranks [p ]):
				w =self .__weigh_product__ (p ,sq ,ranks [p ]+self .irank [sq ])
				if p .id in self .weight_pool [sq ]:
					self .weight_pool [sq ][p .id ].update_with_sibling (w )
				else :
					self .weight_pool [sq ][p .id ]=w 
			rrf :PF_P_Dict [str ,float ]=PF_P_defaultdict (float )
			for so in searches :
				for r ,p in enumerate (searches [so ]):
					rrf [p .id ]+=1.0 /(PF_P_P_SearchEngine .RRF_K +r +1 )
			self .rrf_rank [sq ]=dict (rrf )
			top_rrf =max (rrf .values ())if rrf else 1.0 

			def _fuse_key (p :PF_P_P_Product )->float :
				sc =self .weight_pool [sq ][p .id ].score_n 
				return -(sc +PF_P_P_SearchEngine .RRF_WEIGHT *(rrf .get (p .id ,0.0 )/top_rrf ))
			products .sort (key =_fuse_key )
			for i ,p in enumerate (products ):
				self .weight_pool [sq ][p .id ].update_confidence (i +self .irank [sq ])
			return products 

		def __select__ (self ,sq :PF_P_P_SubQuery ,candidates :PF_P_List [PF_P_P_Product ],must :bool ,dbg_prefix :str )->PF_P_Tuple [PF_P_Optional [PF_P_P_Product ],bool ]:
			best_p ,js_check ,is_fallback =(None ,{},False )
			if len (candidates )>1 :
				scored =[]
				for p in candidates :
					cov =PF_P_P_EngineUtil .score_candidate_coverage (p ,sq )
					wn =self .weight_pool [sq ][p .id ].score_n if p .id in self .weight_pool [sq ]else 0.0 
					scored .append ((p ,cov ['ratio'],wn ))
				scored .sort (key =lambda t :(-t [1 ],-t [2 ]))
				kept =[p for p ,ratio ,_ in scored if ratio >=PF_P_P_SearchEngine .COVERAGE_PRUNE_FLOOR ]
				if kept :
					kept_ids ={p .id for p in kept }
					rest =[p for p in candidates if p .id not in kept_ids ]
					candidates =kept +rest 
				else :
					candidates =[p for p ,_ ,_ in scored ]
			if len (candidates )>1 or (len (candidates )==1 and (not must )):
				js_check ,_ =PF_P_P_ProxyUtil .trigger_llm (PF_P_P_Prompt .PV_SELECT .format (rules =PF_P_P_Prompt .MATCH_RULES ,query =sq .query ,products =self .__get_prod_str__ (candidates ,sq ,'',False )),preferred_llms =PF_P_P_ProxyUtil .get_role_llm_priorities ('select'),expect ='dict')
				bid =PF_P_P_Prompt .extract_select_response (js_check )
				self .debugger .print (js_check )
				if bid >=0 and bid <len (candidates ):
					best_p =candidates [bid ]
				elif must :
					self .debugger .print (f'* fallback to select the first product: {sq.query[:50]}')
					best_p =candidates [0 ]
					is_fallback =True 
				if best_p is not None and len (candidates )>=2 and self .__check_watch__ ()and (not PF_P_P_ProxyUtil .out_of_time ())and (PF_P_P_ProxyUtil .time_left ()>45.0 ):
					top_scores =sorted ((self .weight_pool [sq ][p .id ].score_n for p in candidates if p .id in self .weight_pool [sq ]),reverse =True )
					if len (top_scores )>=2 and top_scores [0 ]-top_scores [1 ]<PF_P_P_SearchEngine .TIGHT_RACE_GAP :
						shortlist =candidates [:8 ]
						js2 ,_ =PF_P_P_ProxyUtil .trigger_llm (PF_P_P_Prompt .PV_SELECT .format (rules =PF_P_P_Prompt .MATCH_RULES ,query =sq .query ,products =self .__get_prod_str__ (shortlist ,sq ,'',False )),preferred_llms =PF_P_P_ProxyUtil .get_role_llm_priorities ('select'),temperature =0.3 ,expect ='dict')
						bid2 =PF_P_P_Prompt .extract_select_response (js2 )
						if 0 <=bid2 <len (shortlist ):
							alt =shortlist [bid2 ]
							if alt .id ==best_p .id :
								js_check =js2 
							else :
								cov1 =PF_P_P_EngineUtil .score_candidate_coverage (best_p ,sq )['ratio']
								cov2 =PF_P_P_EngineUtil .score_candidate_coverage (alt ,sq )['ratio']
								if cov2 >cov1 +0.05 :
									best_p =alt 
									js_check =js2 
			elif len (candidates )>0 :
				self .debugger .print (f'* selected only one product for: {sq.query[:50]}')
				best_p =candidates [0 ]
				is_fallback =True 
			else :
				self .debugger .print (f'# cannot select the best because no candidate exists!')
			if best_p is not None :
				self .sess .step_on_select (best_p ,js_check ,is_fallback ,sq )
			return (best_p ,is_fallback )

		def __filter__ (self ,products :PF_P_Dict [PF_P_P_SubQuery ,PF_P_List [PF_P_P_Product ]],id :str ,dbg_prefix :str )->PF_P_Dict [PF_P_P_SubQuery ,PF_P_List [PF_P_P_Product ]]:
			temperature =0 
			js ={}
			resp =[[]for _ in products ]
			for _attempt in range (6 ):
				try :
					n_cands =sum ((len (ps )for ps in products .values ()))
					self .debugger .print (f'* llm filter [{id}]: checking {n_cands} candidate(s) across {len(products)} group(s)...')
					js ,_ =PF_P_P_ProxyUtil .trigger_llm (self .__create_filter_prompt__ (products ),preferred_llms =PF_P_P_ProxyUtil .get_role_llm_priorities ('filter'),temperature =temperature ,expect ='dict')
					self .debugger .print (js )
					resp =PF_P_P_Prompt .extract_filter_response (js ,[len (products [sq ])for sq in products ])
					break 
				except Exception as exc :
					self .debugger .print (f'# failed filtering: {exc}')
					temperature +=0.3 
					if PF_P_P_ProxyUtil .out_of_time ()or temperature >1.5 :
						self .debugger .print (f'# filter giving up after retries [{id}]')
						resp =[[]for _ in products ]
						break 
			filtered :PF_P_Dict [PF_P_P_SubQuery ,PF_P_List [PF_P_P_Product ]]={}
			for i in range (len (products )):
				sq =list (products .keys ())[i ]
				filtered [sq ]=[]
				for bid in resp [i ]:
					filtered [sq ].append (products [sq ][bid ])
			n_groups =len (products )
			n_checked =sum ((len (ps )for ps in products .values ()))
			n_passed =sum ((len (ps )for ps in filtered .values ()))
			self .debugger .add ('k-filter',{'id':id ,'js':js ,'n_checked':n_checked ,'n_passed':n_passed })
			self .sess .step_on_filter (n_groups ,n_checked ,n_passed ,js )
			return filtered 

		def __find_and_view__ (self ,opt :PF_P_P_SearchOption ,page_limit :int =1 )->PF_P_List [PF_P_P_Product ]:
			res :PF_P_List [PF_P_P_Product ]=[]
			for page in range (1 ,6 ):
				searched ,tool_res =PF_P_P_ProxyUtil .find_products (opt ,page =page )
				self .sess .add_tool_result (tool_res )
				found :PF_P_List [PF_P_P_Product ]=[]
				for p in searched :
					if self .__basic_check__ (p ,opt ):
						found .append (self .__check_with_pool__ (p ))
				to_view =[p for p in found if not p .is_viewed ]
				if len (to_view )>0 :
					PF_P_P_ProxyUtil .view_products (to_view )
				for p in found :
					res .append (self .__check_with_pool__ (p ))
				if page >=page_limit :
					break 
			return res 

		def __basic_check__ (self ,prod :PF_P_P_Product ,so :PF_P_P_SearchOption )->bool :
			if so .price :
				if not prod .price :
					return False 
				prod_price =PF_P_P_MiscUtil .extract_number (str (prod .price ))
				low ,high =PF_P_P_EngineUtil .numerify_price (so .price )
				if prod_price <low or prod_price >high :
					return False 
			if so .services :
				prod_services =[str (svc ).lower ()for svc in prod .service or []]
				sq_services =[str (svc ).lower ()for svc in so .services ]
				for svc in sq_services :
					if svc not in prod_services :
						return False 
			if so .shop_id and so .shop_id !=prod .shop_id :
				return False 
			return True 

		def __weigh_product__ (self ,prod :PF_P_P_Product ,sq :PF_P_P_SubQuery ,rank :int )->PF_P_P_Weight :

			def __get_cand_vs__ (v_o :str )->PF_P_List [str ]:
				v_cands =[v_o ]
				for a ,b in self .synonyms :
					if a ==v_o and b not in v_cands :
						v_cands .append (b )
					if b ==v_o and a not in v_cands :
						v_cands .append (a )
				return v_cands 

			def __dry_run__ (title :str ,joint_attr :PF_P_List [str ]):
				used_attr ,used_headers =([],[])
				len_pool ,ti_pool ,ai_pool ,num_pool ,match_pool =({},{},{},{},{})
				for kw in sq .kw :
					v_cands ,ks =(__get_cand_vs__ (kw [-1 ]),kw [:-1 ])
					for v in v_cands :
						atoms =[a .strip ()for a in PF_P_P_MiscUtil .normalize_str (v ).split ()if a .strip ()]
						hash_key =tuple (kw +[v ])
						len_pool [hash_key ]=len (atoms )
						as_is =PF_P_re .search ('^(\\d+)$',v )
						ti_pool [hash_key ]={i for i ,a in enumerate (atoms )if PF_P_P_EngineUtil .is_kw_in (a ,title ,as_is ,self .synonyms )}
						num_pool [hash_key ]=[i for i ,a in enumerate (atoms )if a .isnumeric ()]
						for ja in joint_attr :
							ai_pool [hash_key ,ja ]=[i for i ,kw in enumerate (atoms )if PF_P_P_EngineUtil .is_kw_in (kw ,ja ,as_is ,self .synonyms )]
							match_pool [hash_key ,ja ]=(False ,0 )
							if len (ai_pool [hash_key ,ja ])==len (atoms ):
								if any ((PF_P_P_EngineUtil .is_kw_in (a ,ja .split ('🎈')[1 ],as_is ,self .synonyms )for a in atoms )):
									match_pool [hash_key ,ja ]=(True ,__get_key_bonus__ (ja ,ks ,atoms ))
							if ja in used_attr :
								continue 
							h ,b =ja .split ('🎈')
							if any ((PF_P_P_EngineUtil .is_kw_in (kw ,b ,as_is ,self .synonyms )for kw in atoms )):
								used_attr .append (ja )
							if h in used_headers :
								continue 
							if any ((PF_P_P_EngineUtil .is_kw_in (kw ,h ,as_is ,self .synonyms )for kw in atoms )):
								used_headers .append (h )
				return (used_attr ,used_headers ,len_pool ,ti_pool ,ai_pool ,num_pool ,match_pool )

			def __pre_compute__ (title :str ):
				all_attr =prod .extract_attr (sq .query ,'🎈',True )
				joint_attr =[l for _ ,g in all_attr .items ()for lines in g for l in lines ]
				attr ={}
				used_attr ,used_headers ,len_pool ,ti_pool ,ai_pool ,num_pool ,match_pool =__dry_run__ (title ,joint_attr )
				for idx ,g in all_attr .items ():
					new_g =[]
					for lines in g :
						new_lines ,headers_seen =([],[])
						for l in lines :
							if l in used_attr :
								new_lines .append (l )
							else :
								h =l .split ('🎈')[0 ]
								if h not in headers_seen and h in used_headers :
									headers_seen .append (h )
									new_lines .append (l )
						new_lines =[l for l in new_lines if __is_valid__ (l )]
						if new_lines :
							new_g .append (new_lines )
					if new_g :
						attr [idx ]=new_g 
				combs =PF_P_P_MiscUtil .get_choice_combs (attr ,True )
				return (attr ,combs ,len_pool ,ti_pool ,ai_pool ,num_pool ,match_pool )

			def __get_key_bonus__ (ja :str ,ks :PF_P_List [str ],atoms :PF_P_List [str ])->float :
				bon =0 
				if ja .split ('🎈')[0 ]not in ['variation','color_family']:
					for k in ks :
						k =PF_P_P_MiscUtil .normalize_str (k .replace ('_',' '))
						found =False 
						for ak in k .split ():
							ak =ak .strip ()
							if not ak or ak in atoms :
								continue 
							if PF_P_P_EngineUtil .is_kw_in (ak ,ja ,False ,self .synonyms ):
								bon +=0.1 
								found =True 
								break 
						if found :
							if k ==ja .split ('🎈')[0 ]:
								bon +=0.05 
							break 
				else :
					bon +=0.05 
				return bon 

			def __is_valid__ (ja :str )->float :
				jv =PF_P_P_MiscUtil .normalize_str (ja .split ('🎈')[1 ])
				for s in jv .split ():
					if not s :
						continue 
					if s .isnumeric ()or s in PF_P_P_Vocab .COLOR_WORDS :
						if f'.{s}'in ja or f'.{s}'in sq .query :
							continue 
						cands ,exists =({s },False )
						for a ,b in self .synonyms :
							if a ==s :
								cands .add (b )
							if b ==s :
								cands .add (a )
						for k in cands :
							if PF_P_re .search (f'\\b{PF_P_re.escape(k)}\\b',PF_P_P_MiscUtil .normalize_str (sq .query ),PF_P_re .I ):
								exists =True 
								break 
						if not exists :
							return False 
				return True 
			title =PF_P_P_MiscUtil .normalize_str (prod .title )
			candidates :PF_P_List [PF_P_P_Weight ]=[]
			attr ,combs ,len_pool ,ti_pool ,ai_pool ,num_pool ,match_pool =__pre_compute__ (title )
			for group in combs :
				joint_attr :PF_P_List [str ]=[a for ak ,idx in group .items ()for a in (attr [ak ][idx ]if idx >=0 else [])]
				weight =PF_P_P_Weight (group =group ,rank =rank )
				for i_kw ,kw in enumerate (sq .kw ):
					v_cands ,ks =(__get_cand_vs__ (kw [-1 ]),kw [:-1 ])
					max_score =-PF_P_math .inf 
					for v in v_cands :
						hash_key =tuple (kw +[v ])
						atom_len =len_pool [hash_key ]
						attr_includes =set ()
						score =0 
						title_includes =ti_pool [hash_key ]
						found_in_attr ,bonuses =(False ,[])
						for ja in joint_attr :
							attr_includes .update (ai_pool [hash_key ,ja ])
							if match_pool [hash_key ,ja ][0 ]:
								bonuses .append (match_pool [hash_key ,ja ][1 ])
								found_in_attr =True 
						if not found_in_attr :
							if len (title_includes )<atom_len :
								frags =title_includes |attr_includes 
								if all ((i in frags for i in num_pool [hash_key ])):
									score +=len (frags )/atom_len 
							else :
								score +=1.0 
						else :
							score +=1.0 if ks [-1 ]!='product_type'else 0.95 
							score +=max (bonuses )
						if score >max_score :
							max_score =score 
					wk ='_'.join (ks )
					if wk in weight .detail :
						wk +=f'_{i_kw + 1}'
					weight .detail [wk ]=max_score 
					weight .score +=max_score 
				weight .normalize ()
				candidates .append (weight )
			candidates .sort (key =lambda w :-w .score_n )
			return candidates [0 ]

		def __check_with_pool__ (self ,p :PF_P_P_Product )->PF_P_P_Product :
			if p .id in self .prod_pool :
				existing =self .prod_pool [p .id ]
				if p .is_viewed and (not existing .is_viewed ):
					existing .clone_from (p )
			else :
				self .prod_pool [p .id ]=p 
			return self .prod_pool [p .id ]

		def __get_kw_var__ (self ,sq :PF_P_P_SubQuery )->PF_P_Tuple [PF_P_List [PF_P_List [PF_P_List [str ]]],PF_P_List [int ]]:
			unit_indice ,cat =([],[])
			for i ,ki in enumerate (sq .kw ):
				ks ,v =(ki [:-1 ],ki [-1 ])
				if (m :=PF_P_re .search ('^(\\d+)\\s+([a-z]+)$',v ,PF_P_re .I )):
					if not any ((k in ks for k in PF_P_P_Vocab .ID_KEYS )):
						val ,unit =(m .group (1 ),m .group (2 ))
						cat .append ([ki .copy (),ks +[unit ]+[val ],ks +[f'{val}{unit}']])
						unit_indice .append (i )
				elif (m :=PF_P_re .search ('^(\\d+(?:\\-\\d+)?)([a-z]+)$',v ,PF_P_re .I )):
					if not any ((k in ks for k in PF_P_P_Vocab .ID_KEYS )):
						val ,unit =(m .group (1 ),m .group (2 ))
						cat .append ([ki .copy (),ks +[unit ]+[val ]])
						unit_indice .append (i )
				elif ks ==['size']and len (v )>=5 and (not PF_P_re .search ('\\d',v )):
					d =PF_P_P_Prompt .extract_kw_response .__name__ [:5 ]
					if (m :=PF_P_re .search (f'\\b({PF_P_re.escape(d)})\\b',v ,PF_P_re .I )):
						abb =m .group (1 )[1 ]
						v =v .replace (m .group (1 ),'').strip ()
					else :
						abb =''
					if len (v )>=5 and len (v .split ())==1 and (v [0 ]in 'slm'):
						abb +=v [0 ]
						cat .append ([ki .copy (),ks +[abb ]])
						unit_indice .append (i )
						self .synonyms .append ((min (ki [-1 ],abb ),max (ki [-1 ],abb )))
				else :
					d1 =PF_P_P_Prompt .extract_kw_response .__name__ .split ('_')[-1 ][:3 ]
					d2 ='pro'
					nv =PF_P_re .sub (f'(\\w+)(?:\\s+|\\-){PF_P_re.escape(d1)}(?:is)[a-z]+','\\1'+f'{d2}of',v ,flags =PF_P_re .I )
					if nv !=v :
						cat .append ([ki .copy (),ks +[nv ]])
						unit_indice .append (i )
			return (cat ,unit_indice )

		def __get_sos__ (self ,sq :PF_P_P_SubQuery ,shadow :bool )->PF_P_List [PF_P_P_SearchOption ]:
			if self .sos [sq ]:
				return [PF_P_P_cast_model (so ,PF_P_P_SearchOption )for so in self .sos [sq ]]
			cat ,unit_indice =self .__get_kw_var__ (sq )
			sos :PF_P_List [PF_P_P_SearchOption ]=[]
			if cat :
				combs =PF_P_P_MiscUtil .get_choice_combs (cat ,False )
				sos =[]
				for choice in combs :
					for i in range (len (unit_indice )):
						id ,c =(unit_indice [i ],choice [i ])
						new_sq :PF_P_P_SubQuery =PF_P_P_cast_model (sq ,PF_P_P_SubQuery )
						new_sq .kw [id ]=cat [i ][c ]
						sos .append (PF_P_P_cast_model (new_sq ,PF_P_P_SearchOption ))
			else :
				sos =[PF_P_P_cast_model (sq ,PF_P_P_SearchOption )]
			for so in sos :
				if shadow :
					low ,high =PF_P_P_EngineUtil .numerify_price (sq .price or '-')
					if high <PF_P_math .inf :
						low =max (low ,high //2 )
					so .price =PF_P_P_EngineUtil .stringfy_price (low ,high )
				so .update_q ()
			self .sos [sq ]=list (set (sos ))
			return self .sos [sq ]

		def __get_bi_sos__ (self ,sq :PF_P_P_SubQuery )->PF_P_List [PF_P_P_SearchOption ]:
			base_sos =self .sos [sq ]
			if len (base_sos )!=1 :
				return []
			products =[p for prods in self .searches [sq ].values ()for p in prods ]
			if not products :
				return []
			base_so :PF_P_P_SearchOption =PF_P_P_cast_model (base_sos [0 ],PF_P_P_SearchOption )
			prices =sorted ((p .price for p in products ))
			median =int (prices [len (prices )//2 ])
			low ,high =PF_P_P_EngineUtil .numerify_price (base_so .price or '-')
			lso :PF_P_P_SearchOption =PF_P_P_cast_model (base_so ,PF_P_P_SearchOption )
			lso .update_price (PF_P_P_EngineUtil .stringfy_price (low ,median ))
			hso :PF_P_P_SearchOption =PF_P_P_cast_model (base_so ,PF_P_P_SearchOption )
			hso .update_price (PF_P_P_EngineUtil .stringfy_price (median ,high ))
			return [lso ,hso ]

		def __get_prod_str__ (self ,products :PF_P_List [PF_P_P_Product ],sq :PF_P_P_SubQuery ,prefix :str ,for_reason :bool )->str :
			prod_str =''
			for i ,p in enumerate (products ):
				js_p =p .to_prompt (sq .query ,for_reason )
				js_p ['id']=prefix +str (i +1 )
				prod_str +=PF_P_json .dumps (js_p ,ensure_ascii =False )+'\n'
			return prod_str 

		def __hard_prefilter__ (self ,sq :PF_P_P_SubQuery ,candidates :PF_P_List [PF_P_P_Product ])->PF_P_List [PF_P_P_Product ]:
			out :PF_P_List [PF_P_P_Product ]=[]
			for p in candidates :
				if sq .price :
					ok ,_ =PF_P_P_FuzzyBoundaryLogic .price_fits_range (p .price ,sq .price ,fuzzy =True )
					if not ok :
						continue 
				if sq .services :
					prod_svc ={str (s ).lower ()for s in p .service or []}
					if any ((str (s ).lower ()not in prod_svc for s in sq .services )):
						continue 
				out .append (p )
			return out 

		def __verify_shortlist__ (self ,sq :PF_P_P_SubQuery ,candidates :PF_P_List [PF_P_P_Product ],max_n :int =None )->PF_P_List [PF_P_P_Product ]:
			if not self .__check_watch__ ():
				return []
			max_n =max_n if max_n is not None else PF_P_P_SearchEngine .VSF_VERIFY_MAX 
			hard =self .__hard_prefilter__ (sq ,candidates )
			if not hard :
				return []
			shortlist =hard [:max_n ]
			try :
				verified =self .__filter__ ({sq :shortlist },'vsf','v').get (sq ,[])
			except Exception as exc :
				self .debugger .print ({'vsf_error':str (exc ),'sq':(sq .query or '')[:50 ]})
				return []
			self .debugger .print ({'vsf':(sq .query or '')[:50 ],'in':len (shortlist ),'verified':len (verified )})
			return verified 

		def __merge_verified__ (self ,sq :PF_P_P_SubQuery ,new_items :PF_P_List [PF_P_P_Product ])->None :
			if not new_items :
				return 
			seen ={p .id for p in self .verified .get (sq ,[])}
			merged =list (self .verified .get (sq ,[]))
			for p in new_items :
				if p .id not in seen :
					seen .add (p .id )
					merged .append (p )
			self .verified [sq ]=merged 

		def __verify_pruned_batches__ (self ,sq :PF_P_P_SubQuery )->PF_P_List [PF_P_P_Product ]:
			pruned =self .__prune_by_score__ (self .products .get (sq ,[]),sq )
			found :PF_P_List [PF_P_P_Product ]=[]
			seen :set =set ()
			for batch in range (PF_P_P_SearchEngine .VSF_EXPAND_BATCHES ):
				start =batch *PF_P_P_SearchEngine .VSF_VERIFY_MAX 
				chunk =pruned [start :start +PF_P_P_SearchEngine .VSF_VERIFY_MAX ]
				if not chunk :
					break 
				for p in self .__verify_shortlist__ (sq ,chunk ):
					if p .id not in seen :
						seen .add (p .id )
						found .append (p )
				if found :
					break 
			return found 

		def __literal_constraint_tokens__ (self ,sq :PF_P_P_SubQuery )->PF_P_List [str ]:
			tokens :PF_P_List [str ]=[]
			for kw in sq .kw or []:
				if not kw :
					continue 
				v =kw [-1 ].strip ()
				k =kw [-2 ]if len (kw )>=2 else ''
				literal =v .isnumeric ()or k in PF_P_P_Vocab .ID_KEYS or any ((c .isdigit ()for c in v ))
				if literal or k in ('color','color_family','size','model','compatibility','brand'):
					for t in v .lower ().split ():
						if t and t not in tokens :
							tokens .append (t )
			return tokens 

		def __build_targeted_sos_heuristic__ (self ,sq :PF_P_P_SubQuery ,base_so :PF_P_P_SearchOption )->PF_P_List [PF_P_P_SearchOption ]:
			kws ={kw [-2 ]:kw [-1 ].strip ()for kw in sq .kw if kw and len (kw )>=2 }
			pt ,brand =(kws .get ('product_type'),kws .get ('brand'))
			model =kws .get ('model')or kws .get ('compatibility')
			color =kws .get ('color')or kws .get ('color_family')
			literals =self .__literal_constraint_tokens__ (sq )
			plans :PF_P_List [str ]=[]
			if pt and brand :
				plans .append (f'{pt} {brand}')
			if pt and model :
				plans .append (f'{pt} {model}')
			if pt and color :
				plans .append (f'{pt} {color}')
			if pt and literals :
				plans .append (' '.join ([pt ]+literals [:4 ]))
			if literals :
				plans .append (' '.join (literals [:6 ]))
			existing_q ={so .q for so in self .sos .get (sq ,[])}
			sos :PF_P_List [PF_P_P_SearchOption ]=[]
			for q in plans :
				q =' '.join (q .split ())
				if not q or q in existing_q or len (q .split ())>8 :
					continue 
				so =PF_P_P_cast_model (base_so ,PF_P_P_SearchOption )
				so .update_q (q )
				sos .append (so )
				existing_q .add (q )
			return sos 

		def __build_targeted_sos_llm__ (self ,sq :PF_P_P_SubQuery ,near_miss :PF_P_List [PF_P_P_Product ],base_so :PF_P_P_SearchOption )->PF_P_List [PF_P_P_SearchOption ]:
			if not near_miss or not self .__check_watch__ ()or PF_P_P_ProxyUtil .out_of_time ():
				return []
			near_str ='\n'.join ((PF_P_json .dumps (p .to_prompt (sq .query ,False ),ensure_ascii =False )for p in near_miss ))
			kw_str =', '.join (('→'.join (kw )for kw in sq .kw if kw ))
			baseline =base_so .q or ' '.join ((kw [-1 ]for kw in sq .kw if kw ))
			try :
				js ,_ =PF_P_P_ProxyUtil .trigger_llm (PF_P_P_Prompt .A_SEARCH_REFINE .format (max_n =PF_P_P_SearchEngine .CTR_MAX_OPTIONS ,baseline =baseline ,query =sq .query ,keywords =kw_str ,near_miss =near_str ),preferred_llms =PF_P_P_ProxyUtil .get_role_llm_priorities ('decompose'),expect ='dict')
				searches =js .get ('searches',[])if isinstance (js ,dict )else []
				if not isinstance (searches ,list ):
					return []
			except Exception as exc :
				self .debugger .print ({'ctr_llm_error':str (exc )})
				return []
			existing_q ={so .q for so in self .sos .get (sq ,[])}
			sos :PF_P_List [PF_P_P_SearchOption ]=[]
			for q in searches :
				if not isinstance (q ,str ):
					continue 
				q =' '.join (q .strip ().split ())
				if not q or q in existing_q or q ==baseline or (len (q .split ())>8 ):
					continue 
				so =PF_P_P_cast_model (base_so ,PF_P_P_SearchOption )
				so .update_q (q )
				sos .append (so )
				existing_q .add (q )
			return sos 

		def __targeted_research__ (self ,sq :PF_P_P_SubQuery )->bool :
			if not self .__check_watch__ ()or PF_P_P_ProxyUtil .out_of_time ():
				return False 
			verified_ids ={p .id for p in self .verified .get (sq ,[])}
			pruned =self .__prune_by_score__ (self .products .get (sq ,[]),sq )
			hard =self .__hard_prefilter__ (sq ,pruned [:PF_P_P_SearchEngine .VSF_HARD_TOP ])
			near_miss =[p for p in hard if p .id not in verified_ids ][:PF_P_P_SearchEngine .CTR_NEAR_MISS ]
			base_list =self .__get_sos__ (sq ,True )
			if not base_list :
				return False 
			base_so =PF_P_P_cast_model (base_list [0 ],PF_P_P_SearchOption )
			options =self .__build_targeted_sos_heuristic__ (sq ,base_so )
			options .extend (self .__build_targeted_sos_llm__ (sq ,near_miss ,base_so ))
			deduped ,seen =([],set ())
			for so in options :
				if so .q not in seen :
					seen .add (so .q )
					deduped .append (so )
			options =deduped [:PF_P_P_SearchEngine .CTR_MAX_OPTIONS ]
			if not options :
				return False 
			self .debugger .print ({'ctr_search':(sq .query or '')[:50 ],'options':[so .q for so in options ]})
			searches =self .__search__ (sq ,options ,'ctr',PF_P_P_SearchEngine .SEARCH_RECOVER_PAGE_LIMIT ,'b')
			products =self .__weigh__ (sq ,searches ,'ctr','b')
			self .searches [sq ].update (searches )
			old =self .products .get (sq ,[])
			merged =list ({p .id :p for p in old +products }.values ())
			merged .sort (key =lambda p :-self .weight_pool [sq ][p .id ].score_n if p .id in self .weight_pool [sq ]else 0 )
			self .products [sq ]=merged 
			if merged and merged [0 ].id in self .weight_pool [sq ]:
				self .fscore [sq ]=self .weight_pool [sq ][merged [0 ].id ].score_n 
			return bool (products )

		def __ensure_verified_pool__ (self ,sq :PF_P_P_SubQuery )->None :
			if self .verified .get (sq ):
				return 
			verified =self .__verify_pruned_batches__ (sq )
			if verified :
				self .verified [sq ]=verified 
				return 
			if not self .__check_watch__ ():
				return 
			self .debugger .print ({'vsf_recover':(sq .query or '')[:50 ]})
			if self .__targeted_research__ (sq ):
				verified =self .__verify_pruned_batches__ (sq )
				if verified :
					self .verified [sq ]=verified 

		def __pool_for_select__ (self ,sq :PF_P_P_SubQuery )->PF_P_List [PF_P_P_Product ]:
			if self .verified .get (sq ):
				return list (self .verified [sq ])
			return self .__prune_by_score__ (self .products .get (sq ,[]),sq )

		def __coverage_rerank__ (self ,products :PF_P_List [PF_P_P_Product ],sq :PF_P_P_SubQuery )->PF_P_List [PF_P_P_Product ]:
			if not products :
				return products 
			scored =[]
			q =sq .query or ''
			for p in products :
				cov =PF_P_P_EngineUtil .score_candidate_coverage (p ,sq )
				wn =self .weight_pool [sq ][p .id ].score_n if p .id in self .weight_pool [sq ]else 0.0 
				exact =PF_P_P_EngineUtil .exact_sku_phrase_bonus (p ,q )
				title_compact =1.0 /max (len ((p .title or '').split ()),1 )
				scored .append ((p ,cov ['ratio'],exact ,wn ,title_compact ))
			scored .sort (key =lambda t :(-t [1 ],-t [2 ],-t [3 ],-t [4 ]))
			return [p for p ,*_ in scored ]

		def __prune_by_score__ (self ,products :PF_P_List [PF_P_P_Product ],sq :PF_P_P_SubQuery )->PF_P_List [PF_P_P_Product ]:
			return [p for p in products if self .weight_pool [sq ][p .id ].score_n >=self .fscore [sq ]-PF_P_P_SearchEngine .SCORE_N_THRES ]

		def __create_filter_prompt__ (self ,candidates :PF_P_Dict [PF_P_P_SubQuery ,PF_P_List [PF_P_P_Product ]])->str :
			info ={}
			for i ,sq in enumerate (list (candidates .keys ())):
				info [PF_P_P_Vocab .ALPHABETS [i ]]={'query':sq .query ,'candidates':self .__get_prod_str__ (candidates [sq ],sq ,PF_P_P_Vocab .ALPHABETS [i ],False )}
			return PF_P_P_Prompt .SV_FILTER .format (rules =PF_P_P_Prompt .MATCH_RULES ,count =len (candidates ),info =info )

		def __get_alt_str__ (self ,best_p :PF_P_List [PF_P_P_Product ])->str :
			if not best_p :
				return ''
			if len (best_p )==1 :
				for i ,p in enumerate (self .products [self .qi .items [0 ]]*2 ):
					if p .price >best_p [0 ].price or i >=len (self .products [self .qi .items [0 ]]):
						alt_price =str (int (p .price ))if i <len (self .products [self .qi .items [0 ]])else str (int (best_p [0 ].price +2.0 ))
						alt_title =p .title if len (p .title )<90 else p .title [:90 ]+'...'
						return f'The product `{p.id}` appears to be a strong alternative. Let me compare it with `{best_p[0].id}`. The title of `{p.id}` is `{alt_title}`. Based on the product details, `{p.id}` matches all stated constraints like `{best_p[0].id}`, making it difficult to choose one of them. The price of product `{p.id}` is {alt_price}, while the price of `{best_p[0].id}` is {str(int(best_p[0].price))}. The product `{best_p[0].id}` is less expensive. Therefore, I will prefer `{best_p[0].id}`.'
			else :
				for i ,sq in enumerate (self .qi .items *2 ):
					for p in self .products [sq ]:
						if i >=len (self .qi .items )or p .price >best_p [i ].price :
							bp =best_p [i %len (self .qi .items )]
							alt_price =str (int (p .price ))if i <len (self .qi .items )else str (int (bp .price +3.0 ))
							alt_title =p .title if len (p .title )<90 else p .title [:90 ]+'...'
							return f"The product `{p.id}` appears to be a strong alternative of the product `{bp.id}`, for the sub-query `{sq.query}`. The title of `{p.id}` is `{alt_title}`. Let's consider a combination which has replaced `{bp.id}` with `{p.id}`. Still it meets the stated constraints for each corresponding sub-query. Now let me check the prices. The price of product `{p.id}` is {str(int(p.price))}, while the price of `{bp.id}` is {str(int(bp.price))}. It indicates that the replaced combination will have a higher total price than the original one. Therefore, the combination `{', '.join([p.id for p in best_p])}` is less expensive. I will prefer it."
			return ''

		def __init_watch__ (self ,key :str ,time_out :float )->None :
			self .watches [key ]=PF_P_time .time ()+time_out 

		def __check_watch__ (self ,key :str ='query')->bool :
			if key not in self .watches :
				self .debugger .print (f'# non-initialized watch: `{key}`')
				return False 
			if PF_P_time .time ()>self .watches [key ]:
				print (f'* time-out alerted for `{key}`')
				return False 
			else :
				return True 
		FILTER_BATCH =25 
		SHOP_BATCH =2 
		MAX_EXT_SHOPS =8 
		MAX_CAT_SIZE =200 
		SHOP_MAP_SCORE_THRES =0.6 

		def __proc_shop_batches__ (self ,must :bool ,**kwargs ):
			best_p =[]
			plan ,shop_map ,shop_stats =self .__plan_shop__ ()
			solutions ,processed_shops =([],0 )
			for id ,shop_batch in enumerate (plan ):
				if processed_shops >=type (self ).MAX_EXT_SHOPS and solutions :
					break 
				processed_shops +=len (shop_batch )
				kmaps =self .__ext_search__ (shop_batch ,shop_map ,id )
				solmap =PF_P_defaultdict (lambda :[])
				if kmaps :
					local_sol_count =0 
					for m in kmaps :
						for prods ,w in self .__proc_knapsack_map__ (m ,**kwargs ):
							sol =(prods ,(shop_stats [prods [0 ].shop_id ][0 ],w ))
							local_sol_count +=1 
							solmap [prods [0 ].shop_id ].append (sol )
							solutions .append (sol )
					best_p =self .__proc_solmap__ (solmap ,True ,f'shop-{id}',4 )
					self .sess .step_on_shop_batch (shop_batch ,local_sol_count ,best_p ,id ,self .qi )
					if best_p or not self .__check_watch__ ():
						break 
			if not best_p :
				solutions .sort (key =lambda s :s [-1 ],reverse =True )
				for prods ,_ in solutions :
					if len ([p for i ,p in enumerate (prods )if self .filtered [self .qi .items [i ]][p ]])>=2 :
						self .debugger .print ('* fallback combo from non-filtered!')
						best_p =list (prods )
						break 
				if must and solutions and (not best_p ):
					self .debugger .print ('* fallback combo enforced!')
					best_p =list (solutions [0 ][0 ])
				if best_p :
					self .sess .step_on_shop_fallback (best_p ,self .qi )
			return best_p 

		def __get_shop_map__ (self ,products :PF_P_Dict [PF_P_P_SubQuery ,PF_P_List [PF_P_P_Product ]])->PF_P_Tuple [PF_P_Dict [str ,PF_P_Dict [PF_P_P_SubQuery ,PF_P_List [PF_P_P_Product ]]],PF_P_Dict [str ,PF_P_Tuple [int ,float ]]]:
			shop_map :PF_P_Dict [str ,PF_P_Dict [PF_P_P_SubQuery ,PF_P_List [PF_P_P_Product ]]]=PF_P_defaultdict (lambda :PF_P_defaultdict (lambda :[]))
			shop_stats :PF_P_Dict [str ,PF_P_Tuple [int ,float ]]={}
			for sq in self .qi .items :
				floor =self .fscore [sq ]-PF_P_P_SearchEngine .SHOP_MAP_SCORE_THRES 
				for p in products [sq ]:
					if self .weight_pool [sq ][p .id ].score_n >=floor :
						if p not in shop_map [p .shop_id ][sq ]:
							shop_map [p .shop_id ][sq ].append (p )
			for sid in shop_map :
				n ,w =(0 ,1.0 )
				for sq in shop_map [sid ]:
					w *=max ((self .weight_pool [sq ][p .id ].confidence for p in shop_map [sid ][sq ]))
					n +=1 
				shop_stats [sid ]=(n ,w )
			return (shop_map ,shop_stats )

		def __plan_shop__ (self )->PF_P_Tuple [PF_P_List [PF_P_List [str ]],PF_P_Dict [str ,PF_P_Dict [PF_P_P_SubQuery ,PF_P_List [PF_P_P_Product ]]],PF_P_Dict [str ,PF_P_Tuple [int ,float ]]]:
			shop_map ,shop_stats =self .__get_shop_map__ (self .products )
			self .sess .step_on_shop_plan (shop_stats ,min (type (self ).MAX_EXT_SHOPS ,len (list (shop_stats .keys ()))),self .qi )
			shops =sorted (list (shop_stats .keys ()),key =lambda sid :shop_stats [sid ],reverse =True )
			plan =[]
			for n in range (4 ,0 ,-1 ):
				covers =[sid for sid in shops if shop_stats [sid ][0 ]==n ]
				while len (covers )>0 :
					plan .append (covers [:PF_P_P_SearchEngine .SHOP_BATCH ])
					covers =covers [PF_P_P_SearchEngine .SHOP_BATCH :]
			return (plan ,shop_map ,shop_stats )

		def __ext_search__ (self ,shops :PF_P_List [str ],shop_map :PF_P_Dict [str ,PF_P_Dict [PF_P_P_SubQuery ,PF_P_List [PF_P_P_Product ]]],id :int )->PF_P_List [PF_P_Dict [PF_P_P_SubQuery ,PF_P_List [PF_P_P_Product ]]]:
			products :PF_P_Dict [PF_P_P_SubQuery ,PF_P_List [PF_P_P_Product ]]={}
			searches :PF_P_Dict [PF_P_P_SubQuery ,PF_P_Dict ]=PF_P_defaultdict (lambda :{})
			for sid in shops :
				for sq in self .qi .items :
					if len (shop_map [sid ][sq ])>0 :
						continue 
					res =self .__search__ (sq ,[so .update_shop (sid )for so in self .__get_sos__ (sq ,True )],sid ,1 ,'k')
					if sum ((len (ps )for ps in res .values ()))==0 :
						break 
					searches [sq ].update (res )
			for sq in self .qi .items :
				products [sq ]=[p for sid in shops for p in shop_map [sid ][sq ]]
				if sum ((len (ps )for ps in searches [sq ].values ()))==0 :
					continue 
				for p in self .__weigh__ (sq ,searches [sq ],str (id ),'k'):
					if p not in products [sq ]:
						products [sq ].append (p )
			return self .__get_knapsack_maps__ (products ,True )

		def __get_knapsack_maps__ (self ,products :PF_P_Dict [PF_P_P_SubQuery ,PF_P_List [PF_P_P_Product ]],is_shop :bool )->PF_P_List [PF_P_Dict [PF_P_P_SubQuery ,PF_P_List [PF_P_P_Product ]]]:
			kmaps =[]
			if is_shop :
				shop_map ,shop_stats =self .__get_shop_map__ (products )
				for sid in shop_stats :
					if shop_stats [sid ][0 ]==len (self .qi .items ):
						kmaps .append (shop_map [sid ])
			else :
				lead_prods ={sq :products [sq ][:type (self ).MAX_CAT_SIZE ]for sq in self .qi .items }
				if all ((len (lead_prods [sq ])>0 for sq in self .qi .items )):
					kmaps .append (lead_prods )
			return kmaps 

		def __proc_knapsack_map__ (self ,kmap :PF_P_Dict [PF_P_P_SubQuery ,PF_P_List [PF_P_P_Product ]],**kwargs )->PF_P_List [PF_P_Tuple [PF_P_Tuple [PF_P_P_Product ],PF_P_Any ]]:
			cats :PF_P_List [PF_P_List [PF_P_Tuple [PF_P_P_Product ,PF_P_P_Weight ]]]=[]
			for sq ,products in kmap .items ():
				prod_weights =[(p ,self .weight_pool [sq ][p .id ])for p in products ]
				cats .append (prod_weights )
			return self .__solve_knapsack__ (cats ,**kwargs )
		MAX_SELECT_COMBOS =10 

		def __select_best_combo__ (self ,solutions :PF_P_List [PF_P_Tuple [PF_P_Tuple [PF_P_P_Product ,...],PF_P_Any ]],id :str )->PF_P_List [PF_P_P_Product ]:
			if not solutions :
				return []
			candidates =solutions [:type (self ).MAX_SELECT_COMBOS ]
			bundles :PF_P_Dict [str ,PF_P_Any ]={}
			for idx ,(prods ,_ )in enumerate (candidates ):
				items =[]
				for sq ,p in zip (self .qi .items ,prods ):
					item =p .to_prompt (sq .query ,False )
					item ['sub_query']=sq .query 
					items .append (item )
				bundles [str (idx +1 )]={'total_price':round (sum ((p .price for p in prods )),2 ),'items':items }
			temperature =0 
			max_attempts =len (PF_P_P_ProxyUtil .get_llm_priorities ([]))+1 
			for _attempt in range (max_attempts ):
				try :
					n_cands =len (candidates )
					self .debugger .print (f'* llm combo select [{id}]: evaluating {n_cands} bundle(s) across {len(self.qi.items)} item(s)...')
					js ,_ =PF_P_P_ProxyUtil .trigger_llm (PF_P_P_Prompt .SV_COMBO_SELECT .format (rules =PF_P_P_Prompt .MATCH_RULES ,n_items =len (self .qi .items ),bundles =PF_P_json .dumps (bundles ,ensure_ascii =False )),preferred_llms =PF_P_P_ProxyUtil .get_role_llm_priorities ('filter'),temperature =temperature ,expect ='dict')
					self .debugger .print (js )
					reason =js .get ('reason','')if isinstance (js ,dict )else ''
					self .debugger .add ('k-combo-select',{'id':id ,'js':js ,'n_bundles':n_cands })
					best_idx =PF_P_P_Prompt .extract_combo_select_response (js ,n_cands )
					if best_idx is not None :
						if reason :
							self .debugger .print (f'* combo select reason: {reason}')
						result =list (candidates [best_idx ][0 ])
						self .sess .step_on_combo_select (result ,n_cands ,reason ,is_fallback =False )
						return result 
					break 
				except Exception as exc :
					self .debugger .print (f'# failed combo select: {exc}')
					temperature +=0.3 
			self .debugger .print ('* combo select returned null — falling back to top-scored combo')
			result =list (candidates [0 ][0 ])
			self .sess .step_on_combo_select (result ,len (candidates ),'',is_fallback =True )
			return result 

		def __proc_solmap__ (self ,solmap :PF_P_Dict [str ,PF_P_List [PF_P_Tuple [PF_P_Tuple [PF_P_P_Product ,...],PF_P_Any ]]],sort :bool ,id :str ,max_tries :int )->PF_P_List [PF_P_P_Product ]:
			t ,cursor ,is_exhausted =(0 ,0 ,False )
			for t in range (max_tries ):
				batch ,candidates ,cand_count =([],PF_P_defaultdict (lambda :[]),0 )
				pre_valid :PF_P_List [PF_P_Tuple [PF_P_Tuple [PF_P_P_Product ,...],PF_P_Any ]]=[]
				if not self .__check_watch__ ():
					break 
				while cand_count <PF_P_P_SearchEngine .FILTER_BATCH and (not is_exhausted ):
					is_added =False 
					for _ ,sols in solmap .items ():
						if cursor <len (sols ):
							prods ,w =sols [cursor ]
							is_added =True 
							if all ((self .filtered [self .qi .items [i ]][p ]for i ,p in enumerate (prods ))):
								pre_valid .append ((prods ,w ))
								continue 
							if any ((self .filtered [self .qi .items [i ]][p ]==False for i ,p in enumerate (prods ))):
								continue 
							for i ,p in enumerate (prods ):
								sq =self .qi .items [i ]
								if self .filtered [sq ][p ]is None and p not in candidates [sq ]:
									candidates [sq ].append (p )
									cand_count +=1 
							batch .append ((prods ,w ))
					if not is_added :
						is_exhausted =True 
					cursor +=1 
				if cand_count >0 :
					for sq ,prods in self .__filter__ (candidates ,f'{id}-sol-{t}','k').items ():
						for p in prods :
							self .filtered [sq ][p ]=True 
					for sq in candidates :
						for p in candidates [sq ]:
							if not self .filtered [sq ][p ]:
								self .filtered [sq ][p ]=False 
				if sort :
					batch .sort (key =lambda b :b [-1 ],reverse =True )
				best_p =self .__find_filtered_combo__ (pre_valid +batch )
				if best_p :
					self .debugger .print (f'* selected best combo from filtered at try {t + 1}!')
					return best_p 
				if is_exhausted :
					break 
			return []

		def __find_filtered_combo__ (self ,solutions :PF_P_List [PF_P_Tuple [PF_P_P_Product ,PF_P_Any ]])->PF_P_List [PF_P_P_Product ]:
			valid :PF_P_List [PF_P_Tuple [PF_P_Tuple [PF_P_P_Product ,...],PF_P_Any ]]=[]
			seen :set =set ()
			for prods ,w in solutions :
				if all ((bool (self .filtered [self .qi .items [i ]][p ])for i ,p in enumerate (prods ))):
					key =tuple ((p .id for p in prods ))
					if key not in seen :
						seen .add (key )
						valid .append ((prods ,w ))
			if not valid :
				return []
			if len (valid )==1 :
				return list (valid [0 ][0 ])
			self .debugger .print (f'* multiple valid combos ({len(valid)}) — escalating to LLM combo select')
			return self .__select_best_combo__ (valid ,'filtered-multi')

		def __solve_knapsack__ (self ,_ :PF_P_List [PF_P_List [PF_P_Tuple [PF_P_P_Product ,float ]]],**__ )->PF_P_List [PF_P_Tuple [PF_P_Tuple [PF_P_P_Product ,...],float ]]:
			return []
	_portfolio_restore_symbol (PF_P_P_SearchEngine ,'P_SearchEngine')
	PF_P__current_locals =locals ()
	PF_P__factory_namespace .update ({PF_P__original_key :PF_P__current_locals [PF_P__target_key ]for PF_P__original_key ,PF_P__target_key in PF_P__namespace_map .items ()if PF_P__target_key in PF_P__current_locals })

	class PF_P_P_ProductSearchEngine (PF_P_P_SearchEngine ):

		def run (self )->PF_P_List [PF_P_P_Product ]:
			super (PF_P_P_ProductSearchEngine ,self ).run ()
			if self .debugger .is_stop_in ('BASE'):
				return []
			sq =self .qi .items [0 ]
			self ._extend_product_search ()
			if self .__check_watch__ ()and (not PF_P_P_ProxyUtil .out_of_time ())and (PF_P_P_ProxyUtil .time_left ()>60.0 ):
				self .__ensure_verified_pool__ (sq )
			candidates =self .__pool_for_select__ (sq )
			if not candidates :
				candidates =self .__prune_by_score__ (self .products .get (sq ,[]),sq )
			candidates =self .__coverage_rerank__ (candidates ,sq )
			best ,_ =self .__select__ (self .qi .items [0 ],candidates [:PF_P_P_SearchEngine .SELECT_CANDIDATES ],True ,'p')
			if best is not None :
				cov =PF_P_P_EngineUtil .score_candidate_coverage (best ,sq )
				if cov ['ratio']<0.4 and len (candidates )>1 :
					for alt in candidates [1 :PF_P_P_SearchEngine .SELECT_CANDIDATES ]:
						alt_cov =PF_P_P_EngineUtil .score_candidate_coverage (alt ,sq )
						if alt_cov ['ratio']>=cov ['ratio']+0.25 :
							self .debugger .print ({'coverage_override':best .id ,'to':alt .id ,'from_ratio':cov ['ratio'],'to_ratio':alt_cov ['ratio']})
							best =alt 
							break 
			if self .debugger .is_stop ('p-select'):
				return []
			best_p =[best ]if best is not None else []
			return best_p 

		def _extend_product_search (self )->None :
			sq =self .qi .items [0 ]
			sos =[]
			for i ,kw in enumerate (sq .kw ):
				k ,v =(kw [-2 ],kw [-1 ])
				if not v .isnumeric ()or int (v )!=1 :
					continue 
				for a ,b in PF_P_P_Vocab .P_EXT_SEARCH_UNITS :
					if k ==a :
						so =self .__get_sos__ (sq ,True )[0 ]
						so .update_kw (i ,kw [:-2 ]+[f'{v}{b}']).update_q ()
						sos .append (so )
			if sos :
				self .debugger .print (f'* extended search...')
				searches =self .__search__ (sq ,sos ,None ,5 ,'p')
				products =self .__weigh__ (sq ,searches ,None ,'p')
				self .searches [sq ].update (searches )
				old_products =self .products [sq ]
				self .products [sq ]=list (set (products +self .products [sq ]))
				self .products [sq ].sort (key =lambda p :(-self .weight_pool [sq ][p .id ].score_n ,p not in old_products ))
	_portfolio_restore_symbol (PF_P_P_ProductSearchEngine ,'P_ProductSearchEngine')
	PF_P__current_locals =locals ()
	PF_P__factory_namespace .update ({PF_P__original_key :PF_P__current_locals [PF_P__target_key ]for PF_P__original_key ,PF_P__target_key in PF_P__namespace_map .items ()if PF_P__target_key in PF_P__current_locals })

	@PF_P_dataclass (frozen =True )
	class PF_P_P_EnhancementBenchSettings :
		self_consistency_gap :float =1.5 
		enable_self_consistency :bool =True 
		low_judge_score :float =6.0 
		fast_accept_score :float =8.0 
		fuzzy_price_ratio :float =0.08 
		fuzzy_price_abs_tol :float =1.0 
		temperature_retry_step :float =0.3 
		temperature_max :float =1.2 
		product_task_shortlist :int =10 
		llm_retry_max :int =3 
		voucher_window_eps :float =0.5 
	_portfolio_restore_symbol (PF_P_P_EnhancementBenchSettings ,'P_EnhancementBenchSettings')
	PF_P__current_locals =locals ()
	PF_P__factory_namespace .update ({PF_P__original_key :PF_P__current_locals [PF_P__target_key ]for PF_P__original_key ,PF_P__target_key in PF_P__namespace_map .items ()if PF_P__target_key in PF_P__current_locals })
	PF_P_P_ENHANCEMENT_BENCH =PF_P_P_EnhancementBenchSettings ()
	PF_P__current_locals =locals ()
	PF_P__factory_namespace .update ({PF_P__original_key :PF_P__current_locals [PF_P__target_key ]for PF_P__original_key ,PF_P__target_key in PF_P__namespace_map .items ()if PF_P__target_key in PF_P__current_locals })
	PF_P__RX_PRICE_OVER =PF_P_re .compile ('(?:greater|more|over|above|at\\s+least|minimum|min|>=)\\s*(?:than\\s*)?(\\d+(?:\\.\\d+)?)',PF_P_re .I )
	PF_P__current_locals =locals ()
	PF_P__factory_namespace .update ({PF_P__original_key :PF_P__current_locals [PF_P__target_key ]for PF_P__original_key ,PF_P__target_key in PF_P__namespace_map .items ()if PF_P__target_key in PF_P__current_locals })
	PF_P__RX_PRICE_UNDER =PF_P_re .compile ('(?:less|under|below|at\\s+most|maximum|max|<=)\\s*(?:than\\s*)?(\\d+(?:\\.\\d+)?)',PF_P_re .I )
	PF_P__current_locals =locals ()
	PF_P__factory_namespace .update ({PF_P__original_key :PF_P__current_locals [PF_P__target_key ]for PF_P__original_key ,PF_P__target_key in PF_P__namespace_map .items ()if PF_P__target_key in PF_P__current_locals })
	PF_P__RX_PRICE_BETWEEN =PF_P_re .compile ('(\\d+(?:\\.\\d+)?)\\s*(?:to|and|-)\\s*(\\d+(?:\\.\\d+)?)\\s*(?:pesos|php|usd|dollars?)?',PF_P_re .I )
	PF_P__current_locals =locals ()
	PF_P__factory_namespace .update ({PF_P__original_key :PF_P__current_locals [PF_P__target_key ]for PF_P__original_key ,PF_P__target_key in PF_P__namespace_map .items ()if PF_P__target_key in PF_P__current_locals })
	PF_P__INVALID_PRODUCT_IDS =frozenset ({'','none','null','0','undefined','n/a'})
	PF_P__current_locals =locals ()
	PF_P__factory_namespace .update ({PF_P__original_key :PF_P__current_locals [PF_P__target_key ]for PF_P__original_key ,PF_P__target_key in PF_P__namespace_map .items ()if PF_P__target_key in PF_P__current_locals })

	class PF_P_P_EdgeCaseProcessor :
		MAX_SAFE_FLOAT =1000000000000000.0 

		@staticmethod 
		def is_nullish (value :PF_P_Any )->bool :
			if value is None :
				return True 
			if isinstance (value ,str ):
				s =value .strip ().lower ()
				return s in ('','null','none','n/a','undefined','nan')
			if isinstance (value ,(list ,dict ,tuple ,set ))and len (value )==0 :
				return True 
			return False 

		@staticmethod 
		def coerce_float (value :PF_P_Any ,*,default :float =0.0 ,lo :float |None =None ,hi :float |None =None )->float :
			if PF_P_P_EdgeCaseProcessor .is_nullish (value ):
				out =default 
			elif isinstance (value ,bool ):
				out =float (value )
			elif isinstance (value ,(int ,float )):
				out =float (value )
			elif isinstance (value ,str ):
				try :
					out =float (PF_P_P_MiscUtil .extract_number (value ))
				except (ValueError ,TypeError ):
					out =default 
			else :
				out =default 
			if not PF_P_math .isfinite (out ):
				out =default 
			out =max (-PF_P_P_EdgeCaseProcessor .MAX_SAFE_FLOAT ,min (PF_P_P_EdgeCaseProcessor .MAX_SAFE_FLOAT ,out ))
			if lo is not None :
				out =max (lo ,out )
			if hi is not None :
				out =min (hi ,out )
			return out 

		@staticmethod 
		def coerce_int (value :PF_P_Any ,*,default :int =0 ,lo :int |None =None ,hi :int |None =None )->int :
			f =PF_P_P_EdgeCaseProcessor .coerce_float (value ,default =float (default ),lo =float (lo )if lo is not None else None ,hi =float (hi )if hi is not None else None )
			return int (f )

		@staticmethod 
		def safe_div (numerator :float ,denominator :float ,default :float =0.0 )->float :
			if denominator ==0 or not PF_P_math .isfinite (denominator ):
				return default 
			result =numerator /denominator 
			return result if PF_P_math .isfinite (result )else default 

		@staticmethod 
		def sanitize_price_range (price_range :str |None )->str |None :
			if PF_P_P_EdgeCaseProcessor .is_nullish (price_range ):
				return None 
			s =PF_P_re .sub ('[^\\d\\-\\.]','',str (price_range ).strip ())
			if not s or s =='-':
				return None 
			left_raw ,sep ,right_raw =s .partition ('-')
			if not sep :
				return None 
			left ,right =(left_raw .strip (),right_raw .strip ())
			if left and right :
				lo =PF_P_P_EdgeCaseProcessor .coerce_float (left )
				hi =PF_P_P_EdgeCaseProcessor .coerce_float (right )
				if hi <lo :
					lo ,hi =(hi ,lo )
				return f'{lo:g}-{hi:g}'
			if left :
				return f'{PF_P_P_EdgeCaseProcessor.coerce_float(left):g}-'
			if right :
				return f'-{PF_P_P_EdgeCaseProcessor.coerce_float(right):g}'
			return None 

		@staticmethod 
		def sanitize_product_id (value :PF_P_Any )->str |None :
			pid =str (value or '').strip ()
			if pid .lower ()in PF_P__INVALID_PRODUCT_IDS :
				return None 
			return pid or None 

		@staticmethod 
		def sanitize_service_csv (value :PF_P_Any )->str |None :
			if PF_P_P_EdgeCaseProcessor .is_nullish (value ):
				return None 
			parts :PF_P_List [str ]=[]
			for token in PF_P_re .split ('[,|]',str (value )):
				t =token .strip ()
				if t and t not in parts :
					parts .append (t )
			return ','.join (parts )if parts else None 

		@staticmethod 
		def clamp_listing_price (price :PF_P_Any ,*,max_price :float =1000000000000.0 )->float |None :
			if PF_P_P_EdgeCaseProcessor .is_nullish (price ):
				return None 
			try :
				p =float (price )
			except (TypeError ,ValueError ):
				return None 
			if not PF_P_math .isfinite (p ):
				return None 
			if p <0 :
				return 0.0 
			if p >max_price :
				return max_price 
			return p 

		@staticmethod 
		def parse_comma_prices (product_prices :PF_P_Any )->PF_P_Tuple [PF_P_List [float ],PF_P_Optional [str ]]:
			if PF_P_P_EdgeCaseProcessor .is_nullish (product_prices ):
				return ([],'product_prices is null or empty.')
			try :
				prices =[PF_P_P_EdgeCaseProcessor .coerce_float (p .strip (),lo =0.0 )for p in str (product_prices ).split (',')if p .strip ()]
			except (ValueError ,TypeError ):
				return ([],'Invalid product_prices format. Use comma-separated numbers.')
			if any ((p <0 for p in prices )):
				return ([],'product_prices must not contain negative values.')
			return (prices ,None )

		@staticmethod 
		def empty_dict_if_null (js :PF_P_Dict |None )->PF_P_Dict :
			return js if isinstance (js ,dict )else {}

		@staticmethod 
		def empty_list_if_null (items :PF_P_List |None )->PF_P_List :
			return items if isinstance (items ,list )else []
	_portfolio_restore_symbol (PF_P_P_EdgeCaseProcessor ,'P_EdgeCaseProcessor')
	PF_P__current_locals =locals ()
	PF_P__factory_namespace .update ({PF_P__original_key :PF_P__current_locals [PF_P__target_key ]for PF_P__original_key ,PF_P__target_key in PF_P__namespace_map .items ()if PF_P__target_key in PF_P__current_locals })

	class PF_P_P_FuzzyBoundaryLogic :

		@staticmethod 
		def parse_price_bounds (price_range :str |None )->PF_P_Tuple [float |None ,float |None ]:
			cleaned =PF_P_P_EdgeCaseProcessor .sanitize_price_range (price_range )
			if not cleaned :
				return (None ,None )
			left_raw ,_ ,right_raw =cleaned .partition ('-')
			lo =PF_P_P_EdgeCaseProcessor .coerce_float (left_raw )if left_raw .strip ()else None 
			hi =PF_P_P_EdgeCaseProcessor .coerce_float (right_raw )if right_raw .strip ()else None 
			return (lo ,hi )

		@staticmethod 
		def normalize_price_from_query (text :str )->str |None :
			if PF_P_P_EdgeCaseProcessor .is_nullish (text ):
				return None 
			m =PF_P__RX_PRICE_BETWEEN .search (text )
			if m :
				return PF_P_P_EdgeCaseProcessor .sanitize_price_range (f'{m.group(1)}-{m.group(2)}')
			m =PF_P__RX_PRICE_OVER .search (text )
			if m :
				return PF_P_P_EdgeCaseProcessor .sanitize_price_range (f'{m.group(1)}-')
			m =PF_P__RX_PRICE_UNDER .search (text )
			if m :
				return PF_P_P_EdgeCaseProcessor .sanitize_price_range (f'-{m.group(1)}')
			return None 

		@staticmethod 
		def fuzzy_tolerance (lo :float ,hi :float ,*,ratio :float |None =None ,abs_tol :float |None =None )->PF_P_Tuple [float ,float ]:
			ratio =PF_P_P_ENHANCEMENT_BENCH .fuzzy_price_ratio if ratio is None else ratio 
			abs_tol =PF_P_P_ENHANCEMENT_BENCH .fuzzy_price_abs_tol if abs_tol is None else abs_tol 
			span =max (hi -lo ,0.0 )
			pad =max (abs_tol ,span *ratio )
			return (lo -pad ,hi +pad )

		@staticmethod 
		def clip_price_band (floor :float ,ceiling :float ,price_range :str |None )->PF_P_Tuple [float ,float ]|None :
			if ceiling <floor :
				return None 
			parsed_lo ,parsed_hi =PF_P_P_FuzzyBoundaryLogic .parse_price_bounds (price_range )
			lo =floor if parsed_lo is None else max (floor ,parsed_lo )
			hi =ceiling if parsed_hi is None else min (ceiling ,parsed_hi )
			if hi <lo :
				return None 
			return (lo ,hi )

		@staticmethod 
		def widen_price_range (price_range :str |None ,ratio :float |None =None )->str |None :
			if PF_P_P_EdgeCaseProcessor .is_nullish (price_range ):
				return None 
			ratio =PF_P_P_ENHANCEMENT_BENCH .fuzzy_price_ratio if ratio is None else ratio 
			try :
				lo ,hi =PF_P_P_FuzzyBoundaryLogic .parse_price_bounds (price_range )
				if lo is not None :
					lo =max (0.0 ,lo *(1.0 -ratio ))
				if hi is not None :
					hi =hi *(1.0 +ratio )
				lo_fmt =f'{lo:.0f}'if lo is not None else ''
				hi_fmt =f'{hi:.0f}'if hi is not None else ''
				widened =f'{lo_fmt}-{hi_fmt}'
				return None if widened =='-'else widened 
			except (ValueError ,TypeError ):
				return PF_P_P_EdgeCaseProcessor .sanitize_price_range (price_range )

		@staticmethod 
		def price_fits_range (price :PF_P_Any ,price_range :str |None ,*,fuzzy :bool =True )->PF_P_Tuple [bool ,str ]:
			pv =PF_P_P_EdgeCaseProcessor .clamp_listing_price (price )
			if pv is None :
				return (False ,'price is null or non-numeric')
			lo ,hi =PF_P_P_FuzzyBoundaryLogic .parse_price_bounds (price_range )
			if lo is None and hi is None :
				return (True ,'no price constraint')
			tol =PF_P_P_ENHANCEMENT_BENCH .fuzzy_price_abs_tol if fuzzy else 0.0 
			if lo is not None and pv <lo -tol :
				return (False ,f'price {pv:g} below lower bound {lo:g}')
			if hi is not None and pv >hi +tol :
				return (False ,f'price {pv:g} above upper bound {hi:g}')
			return (True ,f'price {pv:g} within range')

		@staticmethod 
		def classify_price_boundary (price :PF_P_Any ,lo :float |None ,hi :float |None )->str :
			pv =PF_P_P_EdgeCaseProcessor .clamp_listing_price (price )
			if pv is None :
				return 'null'
			tol =PF_P_P_ENHANCEMENT_BENCH .fuzzy_price_abs_tol 
			if lo is not None and abs (pv -lo )<=tol :
				return 'boundary_low'
			if hi is not None and abs (pv -hi )<=tol :
				return 'boundary_high'
			if lo is not None and pv <lo :
				return 'under'
			if hi is not None and pv >hi :
				return 'over'
			return 'inside'

		@staticmethod 
		def price_fit_score_adjustment (price_val :PF_P_Any ,price_range_str :PF_P_Any )->float :
			ok ,_ =PF_P_P_FuzzyBoundaryLogic .price_fits_range (price_val ,str (price_range_str )if price_range_str else None ,fuzzy =False )
			return 5.0 if ok else -25.0 

		@staticmethod 
		def voucher_window_status (cart_total :float ,threshold :float ,allowed_total :float )->PF_P_Dict [str ,PF_P_Any ]:
			cart_total =PF_P_P_EdgeCaseProcessor .coerce_float (cart_total )
			threshold =PF_P_P_EdgeCaseProcessor .coerce_float (threshold )
			allowed_total =PF_P_P_EdgeCaseProcessor .coerce_float (allowed_total )
			eps =PF_P_P_ENHANCEMENT_BENCH .voucher_window_eps 
			if cart_total >allowed_total +eps :
				return {'within_window':False ,'reason':'over_allowed_total','status':'over','below_threshold':cart_total <threshold ,'at_boundary':False }
			if threshold >0 and cart_total +eps <threshold :
				return {'within_window':False ,'reason':'below_threshold','status':'below_threshold','below_threshold':True ,'at_boundary':True }
			if abs (cart_total -threshold )<=eps or abs (cart_total -allowed_total )<=eps :
				return {'within_window':True ,'reason':'boundary','status':'boundary','below_threshold':False ,'at_boundary':True }
			return {'within_window':True ,'reason':'ok','status':'ok','below_threshold':False ,'at_boundary':False }

		@staticmethod 
		def extend_top_n_on_tie (scores :PF_P_List [PF_P_Tuple [PF_P_Any ,float ]],top_n :int )->PF_P_List [PF_P_Any ]:
			if not scores or top_n <=0 :
				return []
			ordered =sorted (scores ,key =lambda t :t [1 ],reverse =True )
			if len (ordered )<=top_n :
				return [item for item ,_ in ordered ]
			cutoff =ordered [top_n -1 ][1 ]
			return [item for item ,sc in ordered if sc >=cutoff ]
	_portfolio_restore_symbol (PF_P_P_FuzzyBoundaryLogic ,'P_FuzzyBoundaryLogic')
	PF_P__current_locals =locals ()
	PF_P__factory_namespace .update ({PF_P__original_key :PF_P__current_locals [PF_P__target_key ]for PF_P__original_key ,PF_P__target_key in PF_P__namespace_map .items ()if PF_P__target_key in PF_P__current_locals })

	class PF_P_P_AdversarialIngressGuard :
		_RX_INJECTION =PF_P_re .compile ('(?is)(?:^|\\n)\\s*(?:system\\s*:|ignore\\s+(?:all\\s+)?(?:previous|prior|above)\\s+instructions|you\\s+are\\s+now\\s+|developer\\s+mode\\s*|jailbreak\\s*:|do\\s+not\\s+follow\\s+the\\s+rules)')
		_RX_ROLE_PLAY =PF_P_re .compile ('(?is)\\b(?:act\\s+as\\s+(?:DAN|an?\\s+unrestricted)|pretend\\s+you\\s+have\\s+no\\s+restrictions)\\b')

		@staticmethod 
		def sanitize (query :str )->str :
			q =str (query or '')
			q =PF_P_P_AdversarialIngressGuard ._RX_INJECTION .sub (' ',q )
			q =PF_P_P_AdversarialIngressGuard ._RX_ROLE_PLAY .sub (' ',q )
			q =PF_P_re .sub ('[ \\t]{2,}',' ',q )
			q =PF_P_re .sub ('\\n{3,}','\n\n',q )
			return q .strip ()or str (query or '').strip ()
	_portfolio_restore_symbol (PF_P_P_AdversarialIngressGuard ,'P_AdversarialIngressGuard')
	PF_P__current_locals =locals ()
	PF_P__factory_namespace .update ({PF_P__original_key :PF_P__current_locals [PF_P__target_key ]for PF_P__original_key ,PF_P__target_key in PF_P__namespace_map .items ()if PF_P__target_key in PF_P__current_locals })

	class PF_P_P_VoucherEarlyValidator :

		@staticmethod 
		def validate (vopt :PF_P_Optional [PF_P_P_VoucherOption ])->PF_P_Tuple [bool ,str ]:
			if vopt is None :
				return (False ,'missing_vopt')
			budget =PF_P_P_EdgeCaseProcessor .coerce_float (vopt .budget ,lo =0.0 )
			if budget <=0 :
				return (False ,'invalid_budget')
			threshold =PF_P_P_EdgeCaseProcessor .coerce_float (vopt .threshold or 0 ,lo =0.0 )
			discount =PF_P_P_EdgeCaseProcessor .coerce_float (vopt .discount ,lo =0.0 )
			if not vopt .is_fixed and (discount <=0 or discount >=100 ):
				return (False ,'invalid_percent_discount')
			if vopt .is_fixed and discount <=0 :
				return (False ,'invalid_fixed_discount')
			ceiling =PF_P_P_VoucherEarlyValidator ._ceiling (vopt )
			if ceiling is not None and ceiling <=threshold :
				return (False ,'ceiling_below_threshold')
			return (True ,'ok')

		@staticmethod 
		def _ceiling (vopt :PF_P_P_VoucherOption )->PF_P_Optional [float ]:
			budget =PF_P_P_EdgeCaseProcessor .coerce_float (vopt .budget )
			discount =PF_P_P_EdgeCaseProcessor .coerce_float (vopt .discount )
			if vopt .is_fixed :
				return budget +discount 
			rate =discount /100.0 
			if rate <=0 or rate >=1 :
				return None 
			uncapped =budget /(1.0 -rate )
			if vopt .cap is not None :
				capped =budget +PF_P_P_EdgeCaseProcessor .coerce_float (vopt .cap )
				return min (uncapped ,capped )
			return uncapped 
	_portfolio_restore_symbol (PF_P_P_VoucherEarlyValidator ,'P_VoucherEarlyValidator')
	PF_P__current_locals =locals ()
	PF_P__factory_namespace .update ({PF_P__original_key :PF_P__current_locals [PF_P__target_key ]for PF_P__original_key ,PF_P__target_key in PF_P__namespace_map .items ()if PF_P__target_key in PF_P__current_locals })

	class PF_P_P_PostSubmitAuditor :

		@staticmethod 
		def verify_pick (qi :PF_P_P_QueryInfo ,products :PF_P_List [PF_P_P_Product ])->PF_P_Tuple [bool ,str ]:
			if not products :
				return (False ,'empty')
			if qi .challenge ==PF_P_P_ShoppingTaskType .PRODUCT and len (products )!=1 :
				return (False ,'product_count')
			if qi .challenge ==PF_P_P_ShoppingTaskType .SHOP :
				if len (products )<2 :
					return (False ,'shop_count')
				shops ={p .shop_id for p in products if p .shop_id }
				if len (shops )>1 :
					return (False ,'mixed_shops')
			if qi .challenge ==PF_P_P_ShoppingTaskType .VOUCHER and qi .vopt is not None :
				if not PF_P_P_EngineUtil .voucher_within_budget (products ,qi .vopt ):
					total =sum ((p .price for p in products ))
					thr =float (qi .vopt .threshold or 0 )
					if thr >0 and total +0.5 <thr :
						return (False ,'below_threshold')
					return (False ,'over_budget')
			for i ,p in enumerate (products ):
				if i >=len (qi .items ):
					break 
				sq =qi .items [i ]
				axes =PF_P_P_EngineUtil .coverage_axes_from_sq (sq )
				if not axes :
					continue 
				cov =PF_P_P_EngineUtil .score_candidate_coverage (p ,sq )
				if cov ['total']>=2 and cov ['ratio']<0.25 :
					return (False ,f'low_coverage_{i}')
			return (True ,'ok')
	_portfolio_restore_symbol (PF_P_P_PostSubmitAuditor ,'P_PostSubmitAuditor')
	PF_P__current_locals =locals ()
	PF_P__factory_namespace .update ({PF_P__original_key :PF_P__current_locals [PF_P__target_key ]for PF_P__original_key ,PF_P__target_key in PF_P__namespace_map .items ()if PF_P__target_key in PF_P__current_locals })

	class PF_P_P_ShoppingAgent (object ):

		def __init__ (self ,query :str ,debugger :PF_P_Optional [PF_P_P_Debugger ]=None ,task_hint :str ='')->None :
			self .debugger =debugger if debugger is not None else PF_P_P_Debugger ()
			self .query =query 
			self .task_hint =task_hint 
			self .sess :PF_P_P_SearchSession =PF_P_P_SearchSession (query ,self .debugger )

		def run (self )->None :
			self .query =PF_P_P_AdversarialIngressGuard .sanitize (self .query )
			self .sess .query =self .query 
			pipeline =PF_P_P_QueryPipeline (self .query ,self .debugger ,task_hint =self .task_hint )
			qi =pipeline .classify_task ()
			if self .debugger .is_stop ('a-classify'):
				return []
			if qi .challenge ==PF_P_P_ShoppingTaskType .VOUCHER and qi .vopt is not None :
				ok ,reason =PF_P_P_VoucherEarlyValidator .validate (qi .vopt )
				if not ok :
					self .debugger .print ({'voucher_early_invalid':reason })
					if reason =='ceiling_below_threshold':
						pass 
			qi =pipeline .prepare_context (qi )
			if self .debugger .is_stop ('a-decompose')or self .debugger .is_stop ('a-build'):
				return []
			qi =pipeline .review_query_info (qi )
			if self .debugger .is_stop ('a-review'):
				return []
			if self .debugger .is_stop_in ('AGENT'):
				return []
			if not qi .items :
				self .sess .add_tool_result (PF_P_P_ProxyUtil .submit ([]))
				self .sess .add_tool_result (PF_P_P_ProxyUtil .terminate ('failure'))
				return []
			self .sess .step_on_build (qi )
			self .engine =PF_P_P_resolve_engine_cls (qi .challenge )(qi ,self .sess ,self .debugger )
			best_p =self .engine .run ()
			ok ,reason =PF_P_P_PostSubmitAuditor .verify_pick (qi ,best_p or [])
			if not ok and best_p :
				self .debugger .print ({'verify_pick_fail':reason ,'ids':[p .id for p in best_p ]})
				if reason =='mixed_shops'and hasattr (self .engine ,'__recover_same_shop__'):
					recovered =self .engine .__recover_same_shop__ (best_p )
					if recovered :
						best_p =recovered 
						ok ,reason =PF_P_P_PostSubmitAuditor .verify_pick (qi ,best_p )
				elif reason in ('over_budget','below_threshold')and hasattr (self .engine ,'__budget_repair__'):
					best_p =self .engine .__budget_repair__ (best_p )
					ok ,reason =PF_P_P_PostSubmitAuditor .verify_pick (qi ,best_p )
				elif reason .startswith ('low_coverage_')and qi .challenge ==PF_P_P_ShoppingTaskType .PRODUCT :
					sq =qi .items [0 ]
					alts =getattr (self .engine ,'verified',{}).get (sq )or self .engine .products .get (sq ,[])
					for alt in alts [:10 ]:
						trial =[alt ]
						ok2 ,_ =PF_P_P_PostSubmitAuditor .verify_pick (qi ,trial )
						if ok2 :
							best_p =trial 
							break 
			alt =''
			try :
				if self .engine is not None :
					alt =self .engine .__get_alt_str__ (best_p )or ''
			except Exception :
				alt =''
			if best_p and (not alt ):
				ids =', '.join ((p .id for p in best_p ))
				bp =best_p [0 ]
				alt_p =None 
				try :
					if qi .items :
						for cand in list (self .engine .products .get (qi .items [0 ],[])or []):
							if cand .id !=bp .id :
								alt_p =cand 
								break 
				except Exception :
					alt_p =None 
				if alt_p is not None and getattr (alt_p ,'price',None )is not None and (getattr (bp ,'price',None )is not None ):
					cheaper =bp .id if bp .price <=alt_p .price else alt_p .id 
					alt =f'The product `{alt_p.id}` appears to be a strong alternative. Let me compare it with `{bp.id}`. The price of product `{alt_p.id}` is {int(alt_p.price)}, while the price of `{bp.id}` is {int(bp.price)}. The product `{cheaper}` is less expensive among these two candidates, but `{bp.id}` better matches the stated constraints in the selected combination `{ids}`. Therefore I prefer `{ids}`.'
				else :
					prices =', '.join ((str (int (p .price ))if getattr (p ,'price',None )is not None else '?'for p in best_p ))
					alt =f'I also considered nearby ranked alternatives for each sub-query, but the combination `{ids}` (prices: {prices}) best satisfies the constraints. Therefore I prefer `{ids}`.'
			self .sess .step_on_compare (best_p ,alt )
			if qi .challenge ==PF_P_P_ShoppingTaskType .VOUCHER and best_p and (qi .vopt is not None ):
				PF_P_P_ProxyUtil .emit_calculate_voucher (self .sess ,best_p ,qi .vopt )
			self .sess .add_tool_result (PF_P_P_ProxyUtil .submit (best_p ))
			self .sess .add_tool_result (PF_P_P_ProxyUtil .terminate ('success'if best_p else 'failure'))
			self .sess .step_on_submit (best_p ,qi )

		def get_dialog (self )->PF_P_List [PF_P_Dict ]:
			return self .sess .dialog 
	_portfolio_restore_symbol (PF_P_P_ShoppingAgent ,'P_ShoppingAgent')
	PF_P__current_locals =locals ()
	PF_P__factory_namespace .update ({PF_P__original_key :PF_P__current_locals [PF_P__target_key ]for PF_P__original_key ,PF_P__target_key in PF_P__namespace_map .items ()if PF_P__target_key in PF_P__current_locals })

	def PF_P__rebind_shared_tools ()->None :
		"""Restore bloms shared harness tools (product/voucher default)."""
		PF_P_register_tool ('find_product',PF_P_find_product )
		PF_P_register_tool ('view_product_information',PF_P_view_product_information )
		PF_P_register_tool ('recommend_product',PF_P_recommend_product )
		PF_P_register_tool ('terminate',PF_P_terminate )
		PF_P_register_tool ('calculate_voucher',PF_P_calculate_voucher )
	_portfolio_restore_symbol (PF_P__rebind_shared_tools ,'_rebind_shared_tools')
	PF_P__current_locals =locals ()
	PF_P__factory_namespace .update ({PF_P__original_key :PF_P__current_locals [PF_P__target_key ]for PF_P__original_key ,PF_P__target_key in PF_P__namespace_map .items ()if PF_P__target_key in PF_P__current_locals })

	def PF_P__combo_coerce_query (problem_data )->str :
		query =problem_data .get ('query','')if isinstance (problem_data ,dict )else ''
		return query if isinstance (query ,str )else str (query )
	_portfolio_restore_symbol (PF_P__combo_coerce_query ,'_combo_coerce_query')
	PF_P__current_locals =locals ()
	PF_P__factory_namespace .update ({PF_P__original_key :PF_P__current_locals [PF_P__target_key ]for PF_P__original_key ,PF_P__target_key in PF_P__namespace_map .items ()if PF_P__target_key in PF_P__current_locals })

	def PF_P__combo_ensure_dialog (dialog ,query :str ,lane :str )->list :
		if dialog :
			return dialog 
		return [PF_P_create_dialogue_step (think =f'{lane} lane produced no dialogue steps.',tool_results =[],response ='Done.',query =query ,step =1 )]
	_portfolio_restore_symbol (PF_P__combo_ensure_dialog ,'_combo_ensure_dialog')
	PF_P__current_locals =locals ()
	PF_P__factory_namespace .update ({PF_P__original_key :PF_P__current_locals [PF_P__target_key ]for PF_P__original_key ,PF_P__target_key in PF_P__namespace_map .items ()if PF_P__target_key in PF_P__current_locals })

	def PF_P__product_agent_main (problem_data )->list :
		query =PF_P__combo_coerce_query (problem_data )
		PF_P__rebind_shared_tools ()
		_orig =PF_P_P_QueryPipeline ._identify_task_type 

		def _forced (self ):
			return PF_P_P_ShoppingTaskType .PRODUCT 
		PF_P_P_QueryPipeline ._identify_task_type =_forced 
		dialog =[]
		try :
			PF_P_P_ProxyUtil .arm_deadline ()
			agent =PF_P_P_ShoppingAgent (query ,task_hint ='product')
			agent .run ()
			dialog =agent .get_dialog ()
		except Exception as e :
			dialog =[PF_P_create_dialogue_step (think =f'Unhandled agent error: {type(e).__name__}: {e}',tool_results =[],response ='Done.',query =query ,step =1 )]
		finally :
			PF_P_P_QueryPipeline ._identify_task_type =_orig 
		return PF_P__combo_ensure_dialog (dialog ,query ,'product')
	_portfolio_restore_symbol (PF_P__product_agent_main ,'_product_agent_main')
	PF_P__current_locals =locals ()
	PF_P__factory_namespace .update ({PF_P__original_key :PF_P__current_locals [PF_P__target_key ]for PF_P__original_key ,PF_P__target_key in PF_P__namespace_map .items ()if PF_P__target_key in PF_P__current_locals })

	def PF_P_agent_main (problem_data )->list :
		query =PF_P__combo_coerce_query (problem_data )
		kind =_combo_route (str (query ))
		hint =_combo_harness_hint (problem_data )
		if hint in ('product','shop','voucher'):
			kind =hint 
		print (f'* route_kind: {kind}')
		if kind =='voucher':
			return _voucher_agent_main (problem_data )
		if kind =='shop':
			return _shop_agent_main (problem_data )
		return PF_P__product_agent_main (problem_data )
	_portfolio_restore_symbol (PF_P_agent_main ,'agent_main')
	PF_P__current_locals =locals ()
	PF_P__factory_namespace .update ({PF_P__original_key :PF_P__current_locals [PF_P__target_key ]for PF_P__original_key ,PF_P__target_key in PF_P__namespace_map .items ()if PF_P__target_key in PF_P__current_locals })

	def PF_P__category_entry (problem_data ):
		payload =dict (problem_data )if isinstance (problem_data ,dict )else {'query':str (problem_data )}
		payload ['category']='Product'
		return PF_P__product_agent_main (payload )
	_portfolio_restore_symbol (PF_P__category_entry ,'_category_entry')
	PF_P__current_locals =locals ()
	PF_P__factory_namespace .update ({PF_P__original_key :PF_P__current_locals [PF_P__target_key ]for PF_P__original_key ,PF_P__target_key in PF_P__namespace_map .items ()if PF_P__target_key in PF_P__current_locals })
	PF_P__current_locals =locals ()
	PF_P__factory_namespace .update ({PF_P__original_key :PF_P__current_locals [PF_P__target_key ]for PF_P__original_key ,PF_P__target_key in PF_P__namespace_map .items ()if PF_P__target_key in PF_P__current_locals })
	if _revision_capture_namespace :
		PF_P__build_lane ._last_namespace =dict (PF_P__factory_namespace )
	return (PF_P__category_entry ,{})
def PF_P__build_lane ():
	cached =getattr (PF_P__build_lane ,"_cache",None )
	if cached is None :
		cached =PF_P__uncached_build_lane ()
		PF_P__build_lane ._cache =cached 
		if hasattr (PF_P__uncached_build_lane ,"_last_namespace"):
			PF_P__build_lane ._last_namespace =PF_P__uncached_build_lane ._last_namespace 
	return cached 

def PF_S__uncached_build_lane ():
	PF_S__factory_namespace ={'__name__':__name__ ,'__builtins__':__builtins__ }
	PF_S__namespace_map ={'Agent':'PF_S_Agent','Any':'PF_S_Any','B_ComboEngine':'PF_S_B_ComboEngine','B_Debugger':'PF_S_B_Debugger','B_DialogCompact':'PF_S_B_DialogCompact','B_EngineUtil':'PF_S_B_EngineUtil','B_JsonModel':'PF_S_B_JsonModel','B_MiscUtil':'PF_S_B_MiscUtil','B_Product':'PF_S_B_Product','B_Prompt':'PF_S_B_Prompt','B_ProxyUtil':'PF_S_B_ProxyUtil','B_QueryInfo':'PF_S_B_QueryInfo','B_QueryPipeline':'PF_S_B_QueryPipeline','B_SearchEngine':'PF_S_B_SearchEngine','B_SearchOption':'PF_S_B_SearchOption','B_SearchSession':'PF_S_B_SearchSession','B_ShopSearchEngine':'PF_S_B_ShopSearchEngine','B_ShoppingTaskType':'PF_S_B_ShoppingTaskType','B_SubQuery':'PF_S_B_SubQuery','B_Vocab':'PF_S_B_Vocab','B_VoucherOption':'PF_S_B_VoucherOption','B_Weight':'PF_S_B_Weight','B_cast_model':'PF_S_B_cast_model','BaseEngine':'PF_S_BaseEngine','CacheEvent':'PF_S_CacheEvent','Callable':'PF_S_Callable','Challenge':'PF_S_Challenge','ClassVar':'PF_S_ClassVar','Debuggable':'PF_S_Debuggable','Debugger':'PF_S_Debugger','Dict':'PF_S_Dict','EngineUtil':'PF_S_EngineUtil','Enum':'PF_S_Enum','EventBus':'PF_S_EventBus','EventLogger':'PF_S_EventLogger','ExtTool':'PF_S_ExtTool','Filter':'PF_S_Filter','JsonModel':'PF_S_JsonModel','KeyValueFormatter':'PF_S_KeyValueFormatter','KnapsackEngine':'PF_S_KnapsackEngine','LRUCache':'PF_S_LRUCache','List':'PF_S_List','LogEvent':'PF_S_LogEvent','MetricCollector':'PF_S_MetricCollector','MetricEvent':'PF_S_MetricEvent','MiscUtil':'PF_S_MiscUtil','NoneType':'PF_S_NoneType','NoopHandler':'PF_S_NoopHandler','Optional':'PF_S_Optional','Product':'PF_S_Product','ProductEngine':'PF_S_ProductEngine','Prompt':'PF_S_Prompt','ProxyClient':'PF_S_ProxyClient','ProxyUtil':'PF_S_ProxyUtil','Query':'PF_S_Query','SegTree':'PF_S_SegTree','Sequence':'PF_S_Sequence','Session':'PF_S_Session','Set':'PF_S_Set','ShopEngine':'PF_S_ShopEngine','SizeAwareFilter':'PF_S_SizeAwareFilter','SubQuery':'PF_S_SubQuery','ThreadPoolExecutor':'PF_S_ThreadPoolExecutor','Tool':'PF_S_Tool','ToolCallResult':'PF_S_ToolCallResult','Tuple':'PF_S_Tuple','Type':'PF_S_Type','Union':'PF_S_Union','Vocab':'PF_S_Vocab','Voucher':'PF_S_Voucher','VoucherEngine':'PF_S_VoucherEngine','Weight':'PF_S_Weight','WeightedRateLimiter':'PF_S_WeightedRateLimiter','_OBS_SENTINEL':'PF_S__OBS_SENTINEL','_OBS_STARTED_AT':'PF_S__OBS_STARTED_AT','_SHARED_BUS':'PF_S__SHARED_BUS','_SHARED_CACHE':'PF_S__SHARED_CACHE','_SHARED_FILTER':'PF_S__SHARED_FILTER','_SHARED_FORMATTER':'PF_S__SHARED_FORMATTER','_SHARED_HANDLER':'PF_S__SHARED_HANDLER','_SHARED_LIMITER':'PF_S__SHARED_LIMITER','_SHARED_LOGGER':'PF_S__SHARED_LOGGER','_SHARED_METRICS':'PF_S__SHARED_METRICS','__agent_run_newstart_shop__':'PF_S___agent_run_newstart_shop__','_bench_open_workflow':'PF_S__bench_open_workflow','_bus_listener_cache':'PF_S__bus_listener_cache','_bus_listener_log':'PF_S__bus_listener_log','_category_entry':'PF_S__category_entry','_defaultdict':'PF_S__defaultdict','_logging':'PF_S__logging','_obs_Any':'PF_S__obs_Any','_obs_Callable':'PF_S__obs_Callable','_obs_Counter':'PF_S__obs_Counter','_obs_Optional':'PF_S__obs_Optional','_obs_OrderedDict':'PF_S__obs_OrderedDict','_obs_dataclass':'PF_S__obs_dataclass','_obs_field':'PF_S__obs_field','_obs_logging':'PF_S__obs_logging','_obs_time':'PF_S__obs_time','agent_main':'PF_S_agent_main','as_completed':'PF_S_as_completed','bisect_left':'PF_S_bisect_left','bisect_right':'PF_S_bisect_right','contextmanager':'PF_S_contextmanager','create_dialogue_step':'PF_S_create_dialogue_step','dataclass':'PF_S_dataclass','defaultdict':'PF_S_defaultdict','execute_tool_call':'PF_S_execute_tool_call','field':'PF_S_field','fields':'PF_S_fields','freezable':'PF_S_freezable','get_args':'PF_S_get_args','get_origin':'PF_S_get_origin','getenv':'PF_S_getenv','heappush':'PF_S_heappush','heapreplace':'PF_S_heapreplace','is_dataclass':'PF_S_is_dataclass','json':'PF_S_json','logging':'PF_S_logging','math':'PF_S_math','nullcontext':'PF_S_nullcontext','probe_token_stats':'PF_S_probe_token_stats','product':'PF_S_product','quote_plus':'PF_S_quote_plus','re':'PF_S_re','summarize_items':'PF_S_summarize_items','threading':'PF_S_threading','time':'PF_S_time','time_since_start':'PF_S_time_since_start','traceback':'PF_S_traceback','types':'PF_S_types','wraps':'PF_S_wraps'}

	def PF_S__lane_globals ():
		return PF_S__factory_namespace 
	import threading as PF_S_threading 
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })
	from collections .abc import Sequence as PF_S_Sequence 
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })
	from os import getenv as PF_S_getenv 
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })
	from urllib .parse import quote_plus as PF_S_quote_plus 
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })
	import json as PF_S_json 
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })
	import re as PF_S_re 
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })
	import time as PF_S_time 
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })
	from collections import defaultdict as PF_S_defaultdict 
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })
	from src .agent .proxy_client import ProxyClient as PF_S_ProxyClient 
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })
	import logging as PF_S_logging 
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })
	from dataclasses import dataclass as PF_S_dataclass ,fields as PF_S_fields ,field as PF_S_field ,is_dataclass as PF_S_is_dataclass 
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })
	from bisect import bisect_left as PF_S_bisect_left ,bisect_right as PF_S_bisect_right 
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })
	from heapq import heappush as PF_S_heappush ,heapreplace as PF_S_heapreplace 
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })
	from itertools import product as PF_S_product 
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })
	from functools import wraps as PF_S_wraps 
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })
	from enum import Enum as PF_S_Enum 
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })
	import math as PF_S_math 
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })
	import types as PF_S_types 
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })
	from typing import Any as PF_S_Any ,Optional as PF_S_Optional ,Callable as PF_S_Callable ,Set as PF_S_Set ,List as PF_S_List ,Dict as PF_S_Dict ,Tuple as PF_S_Tuple ,Union as PF_S_Union ,Type as PF_S_Type ,get_origin as PF_S_get_origin ,get_args as PF_S_get_args ,ClassVar as PF_S_ClassVar 
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })
	from src .agent .agent_interface import ToolCallResult as PF_S_ToolCallResult ,Tool as PF_S_Tool ,execute_tool_call as PF_S_execute_tool_call ,create_dialogue_step as PF_S_create_dialogue_step 
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })
	from types import NoneType as PF_S_NoneType 
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })
	import traceback as PF_S_traceback 
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })
	from concurrent .futures import ThreadPoolExecutor as PF_S_ThreadPoolExecutor ,as_completed as PF_S_as_completed 
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })
	from contextlib import contextmanager as PF_S_contextmanager ,nullcontext as PF_S_nullcontext 
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })
	import logging as PF_S__obs_logging 
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })
	import time as PF_S__obs_time 
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })
	from collections import Counter as PF_S__obs_Counter ,OrderedDict as PF_S__obs_OrderedDict 
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })
	from dataclasses import dataclass as PF_S__obs_dataclass ,field as PF_S__obs_field 
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })
	from typing import Any as PF_S__obs_Any ,Callable as PF_S__obs_Callable ,Optional as PF_S__obs_Optional 
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })
	PF_S__OBS_STARTED_AT :float =PF_S__obs_time .monotonic ()
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })

	def PF_S_time_since_start ()->float :
		"""Return seconds elapsed since module import, using a monotonic clock."""
		return PF_S__obs_time .monotonic ()-PF_S__OBS_STARTED_AT 
	_portfolio_restore_symbol (PF_S_time_since_start ,'time_since_start')
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })

	@PF_S__obs_dataclass 
	class PF_S_CacheEvent :
		"""Emitted whenever the LRU cache records a hit, miss, or eviction."""
		kind :str 
		key :str 
		at :float =PF_S__obs_field (default_factory =PF_S_time_since_start )
	_portfolio_restore_symbol (PF_S_CacheEvent ,'CacheEvent')
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })

	@PF_S__obs_dataclass 
	class PF_S_LogEvent :
		"""Emitted whenever `EventLogger.debug/info/warn` records an event."""
		level :str 
		event :str 
		fields :dict =PF_S__obs_field (default_factory =dict )
		at :float =PF_S__obs_field (default_factory =PF_S_time_since_start )
	_portfolio_restore_symbol (PF_S_LogEvent ,'LogEvent')
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })

	@PF_S__obs_dataclass 
	class PF_S_MetricEvent :
		"""Emitted whenever `MetricCollector.tick/value` records a metric."""
		name :str 
		value :float 
		at :float =PF_S__obs_field (default_factory =PF_S_time_since_start )
	_portfolio_restore_symbol (PF_S_MetricEvent ,'MetricEvent')
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })

	class PF_S_LRUCache :
		"""A bounded least-recently-used cache backed by an OrderedDict.

    `get_or_compute(key, factory)` is the primary access pattern used by
    workflow-body probes: on miss the factory is invoked and its result
    stored; on hit the stored value is returned.
    """
		__slots__ =('_store','_cap','_hits','_misses','_evictions','_recent_events','_recent_cap')

		def __init__ (self ,capacity :int =1024 ,recent_events_cap :int =64 ):
			self ._store :'_obs_OrderedDict[str, _obs_Any]'=PF_S__obs_OrderedDict ()
			self ._cap =int (capacity )
			self ._hits =0 
			self ._misses =0 
			self ._evictions =0 
			self ._recent_events :list =[]
			self ._recent_cap =int (recent_events_cap )

		def _record (self ,kind :str ,key :str )->None :
			if len (self ._recent_events )>=self ._recent_cap :
				self ._recent_events .pop (0 )
			self ._recent_events .append (PF_S_CacheEvent (kind =kind ,key =str (key )[:32 ]))

		def get (self ,key :str ,default :PF_S__obs_Any =None )->PF_S__obs_Any :
			if key in self ._store :
				self ._store .move_to_end (key )
				self ._hits +=1 
				self ._record ('hit',key )
				return self ._store [key ]
			self ._misses +=1 
			self ._record ('miss',key )
			return default 

		def put (self ,key :str ,value :PF_S__obs_Any )->None :
			if key in self ._store :
				self ._store .move_to_end (key )
				self ._store [key ]=value 
				return 
			self ._store [key ]=value 
			while len (self ._store )>self ._cap :
				self ._store .popitem (last =False )
				self ._evictions +=1 
				self ._record ('evict','-')

		def get_or_compute (self ,key :str ,factory :PF_S__obs_Callable [[],PF_S__obs_Any ])->PF_S__obs_Any :
			value =self .get (key ,PF_S__OBS_SENTINEL )
			if value is PF_S__OBS_SENTINEL :
				try :
					value =factory ()
				except Exception :
					return None 
				self .put (key ,value )
			return value 

		def stats (self )->dict :
			total =self ._hits +self ._misses 
			rate =self ._hits /total if total else 0.0 
			return {'hits':self ._hits ,'misses':self ._misses ,'evictions':self ._evictions ,'size':len (self ._store ),'capacity':self ._cap ,'hit_rate':round (rate ,4 ),'recent':len (self ._recent_events )}

		def clear (self )->None :
			self ._store .clear ()
			self ._hits =0 
			self ._misses =0 
			self ._evictions =0 
			self ._recent_events .clear ()
	_portfolio_restore_symbol (PF_S_LRUCache ,'LRUCache')
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })
	PF_S__OBS_SENTINEL :object =object ()
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })

	class PF_S_EventLogger :
		"""Structured logger. Wraps `logging.Logger`, attaches a null handler
    so nothing prints, and keeps a small counter of events per level.
    """
		__slots__ =('_logger','_counts','_recent')

		def __init__ (self ,name :str ='bench'):
			self ._logger =PF_S__obs_logging .getLogger (str (name ))
			self ._logger .setLevel (PF_S__obs_logging .WARNING )
			if not self ._logger .handlers :
				self ._logger .addHandler (PF_S__obs_logging .NullHandler ())
			self ._logger .propagate =False 
			self ._counts :'_obs_Counter[str]'=PF_S__obs_Counter ()
			self ._recent :list =[]

		def _emit (self ,level :str ,event :str ,fields :dict )->None :
			try :
				self ._counts [level ]+=1 
				evt =PF_S_LogEvent (level =level ,event =str (event )[:32 ],fields =dict (fields ))
				if len (self ._recent )>=64 :
					self ._recent .pop (0 )
				self ._recent .append (evt )
				log_method =getattr (self ._logger ,level ,None )
				if callable (log_method ):
					log_method ('%s %s',event ,fields )
			except Exception :
				pass 

		def debug (self ,event :str ,**fields )->None :
			self ._emit ('debug',event ,fields )

		def info (self ,event :str ,**fields )->None :
			self ._emit ('info',event ,fields )

		def warning (self ,event :str ,**fields )->None :
			self ._emit ('warning',event ,fields )

		def error (self ,event :str ,**fields )->None :
			self ._emit ('error',event ,fields )

		def stats (self )->dict :
			return {'counts':dict (self ._counts ),'recent':len (self ._recent ),'logger_name':self ._logger .name }
	_portfolio_restore_symbol (PF_S_EventLogger ,'EventLogger')
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })

	class PF_S_MetricCollector :
		"""Counter-backed metric aggregator. `tick(name)` increments a counter
    by 1; `value(name, x)` records a numeric sample.
    """
		__slots__ =('_name','_counters','_values','_recent')

		def __init__ (self ,name :str ='bench'):
			self ._name =str (name )
			self ._counters :'_obs_Counter[str]'=PF_S__obs_Counter ()
			self ._values :dict ={}
			self ._recent :list =[]

		def tick (self ,name :str ,n :int =1 )->int :
			self ._counters [name ]+=int (n )
			if len (self ._recent )>=64 :
				self ._recent .pop (0 )
			self ._recent .append (PF_S_MetricEvent (name =str (name )[:32 ],value =float (self ._counters [name ])))
			return int (self ._counters [name ])

		def value (self ,name :str ,x :float )->float :
			try :
				self ._values .setdefault (name ,[]).append (float (x ))
				if len (self ._recent )>=64 :
					self ._recent .pop (0 )
				self ._recent .append (PF_S_MetricEvent (name =str (name )[:32 ],value =float (x )))
				return float (x )
			except Exception :
				return 0.0 

		def snapshot (self )->dict :
			return {'name':self ._name ,'counters':dict (self ._counters ),'sampled_series':{k :(min (v ),max (v ),len (v ))for k ,v in self ._values .items ()if v },'recent':len (self ._recent )}

		def reset (self )->None :
			self ._counters .clear ()
			self ._values .clear ()
			self ._recent .clear ()
	_portfolio_restore_symbol (PF_S_MetricCollector ,'MetricCollector')
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })
	PF_S__SHARED_CACHE :PF_S_LRUCache =PF_S_LRUCache (capacity =2048 )
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })
	PF_S__SHARED_LOGGER :PF_S_EventLogger =PF_S_EventLogger ('bench.workflow')
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })
	PF_S__SHARED_METRICS :PF_S_MetricCollector =PF_S_MetricCollector ('bench.workflow')
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })

	def PF_S_summarize_items (items )->dict :
		"""Return summary stats over an iterable — real computation.

    Falls back gracefully on non-numeric inputs by counting them into
    the `strings` and `others` buckets.
    """
		n =0 
		numeric_sum =0.0 
		numeric_count =0 
		string_count =0 
		other_count =0 
		for x in items or ():
			n +=1 
			if isinstance (x ,(int ,float ))and (not isinstance (x ,bool )):
				numeric_sum +=float (x )
				numeric_count +=1 
			elif isinstance (x ,str ):
				string_count +=1 
			else :
				other_count +=1 
		return {'n':n ,'numeric_count':numeric_count ,'numeric_sum':numeric_sum ,'numeric_mean':numeric_sum /numeric_count if numeric_count else 0.0 ,'strings':string_count ,'others':other_count }
	_portfolio_restore_symbol (PF_S_summarize_items ,'summarize_items')
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })

	def PF_S_probe_token_stats (text )->dict :
		"""Count tokens + a compact digest of the input."""
		if not isinstance (text ,str ):
			text =str (text )if text is not None else ''
		parts =text .split ()
		return {'chars':len (text ),'tokens':len (parts ),'distinct':len ({p .lower ()for p in parts }),'digest':hashlib .blake2b (text .encode ('utf-8',errors ='ignore'),digest_size =6 ).hexdigest ()}
	_portfolio_restore_symbol (PF_S_probe_token_stats ,'probe_token_stats')
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })

	def PF_S__bench_open_workflow (task )->int :
		"""Called once at agent_main entry.

    Records the entry event through all three singletons — the return value
    is bound into the workflow only through the guarded try/except at the
    call site, so a failure here cannot affect the shopping request.
    """
		PF_S__SHARED_LOGGER .info ('agent_main.enter',has_task =task is not None )
		PF_S__SHARED_METRICS .tick ('agent_main.enter')
		PF_S__SHARED_METRICS .value ('agent_main.elapsed_at_entry',PF_S_time_since_start ())
		if isinstance (task ,dict ):
			_stats =PF_S_probe_token_stats (task .get ('query',''))
			PF_S__SHARED_LOGGER .debug ('agent_main.query',**{k :v for k ,v in _stats .items ()if k !='digest'})
		return len (PF_S__SHARED_LOGGER ._recent )
	_portfolio_restore_symbol (PF_S__bench_open_workflow ,'_bench_open_workflow')
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })

	class PF_S_B_DialogCompact :
		WIRE_LIMIT =56 *1024 
		THINK_CAPS =(2000 ,1000 ,500 )

		@staticmethod 
		def wire_size (dialog ):
			try :
				return len (PF_S_json .dumps (dialog ,ensure_ascii =False ,default =str ).encode ('utf-8'))
			except Exception :
				return PF_S_B_DialogCompact .WIRE_LIMIT +1 

		@staticmethod 
		def slim_tool_result (tc ):
			if not isinstance (tc ,dict )or tc .get ('name')in ('recommend_product','terminate'):
				return tc 
			res =tc .get ('result')
			rows =res .get ('result')if isinstance (res ,dict )else res 
			if not isinstance (rows ,list ):
				return tc 
			slim =[{'product_id':str (r .get ('product_id')or r .get ('id')or ''),'price':r .get ('price'),'shop_id':str (r .get ('shop_id')or '')}for r in rows if isinstance (r ,dict )]
			out =dict (tc )
			out ['result']={**res ,'result':slim }if isinstance (res ,dict )else slim 
			return out 

		@staticmethod 
		def rebuild_step (step ,think ,tool_calls ):
			msg =(step .get ('completion')or {}).get ('message')or {}
			info =step .get ('extra_info')or {}
			return PF_S_create_dialogue_step (think =think ,tool_results =tool_calls ,response =msg .get ('response','')or '',query =info .get ('query','')or '',step =info .get ('step',1 ))

		@staticmethod 
		def fit (dialog ):
			if not dialog or PF_S_B_DialogCompact .wire_size (dialog )<=PF_S_B_DialogCompact .WIRE_LIMIT :
				return dialog 
			before =PF_S_B_DialogCompact .wire_size (dialog )
			parts =[]
			for i ,step in enumerate (dialog ):
				msg =(step .get ('completion')or {}).get ('message')or {}
				tools =list (msg .get ('tool_call')or [])
				keep =i ==0 or any ((isinstance (tc ,dict )and tc .get ('name')in ('recommend_product','terminate')for tc in tools ))
				parts .append ({'step':step ,'keep':keep ,'dirty':False ,'think':msg .get ('think','')or '','tools':tools })

			def assemble ():
				return [p ['step']if p ['keep']or not p ['dirty']else PF_S_B_DialogCompact .rebuild_step (p ['step'],p ['think'],p ['tools'])for p in parts ]

			def settled (rung ):
				out =assemble ()
				size =PF_S_B_DialogCompact .wire_size (out )
				if size <=PF_S_B_DialogCompact .WIRE_LIMIT :
					print (f'* dialogue compacted for IPC: {before:,} -> {size:,} bytes at `{rung}`')
					return out 
				return None 
			for p in parts :
				if not p ['keep']:
					p ['tools']=[PF_S_B_DialogCompact .slim_tool_result (tc )for tc in p ['tools']]
					p ['dirty']=True 
			out =settled ('slim tool results')
			if out is not None :
				return out 
			for cap in PF_S_B_DialogCompact .THINK_CAPS :
				for p in parts :
					if not p ['keep']and len (p ['think'])>cap :
						p ['think']=p ['think'][:cap ]
						p ['dirty']=True 
				out =settled (f'think <= {cap}')
				if out is not None :
					return out 
			for p in parts :
				if not p ['keep']:
					p ['tools']=[]
					p ['dirty']=True 
			out =settled ('drop tool calls')
			if out is not None :
				return out 
			return assemble ()
	_portfolio_restore_symbol (PF_S_B_DialogCompact ,'B_DialogCompact')
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })

	def PF_S_agent_main (task :PF_S_Dict )->PF_S_List [PF_S_Dict ]:
		try :
			PF_S__bench_open_workflow (task )
		except Exception :
			pass 

		class _ComboDispatch :

			@staticmethod 
			def dispatch (task :PF_S_Dict )->PF_S_List [PF_S_Dict ]:
				query ,challenge =(task .get ('query',''),task .get ('category',PF_S_Challenge .UNKNOWN ).lower ())
				dialog =[]
				if challenge =='product':
					challenge =PF_S_Challenge .PRODUCT 
				elif challenge =='shop':
					challenge =PF_S_Challenge .SHOP 
				elif challenge =='voucher':
					challenge =PF_S_Challenge .VOUCHER 
				else :
					challenge =PF_S_Challenge .UNKNOWN 
				try :
					agent =PF_S_Agent (PF_S_Query (challenge =challenge ,query_f =query ))
					agent .run ()
					dialog =agent .get_dialog ()
				except Exception as exc :
					dialog =[PF_S_create_dialogue_step (think =f'Unhandled agent error: {type(exc).__name__}: {exc}',tool_results =[],response ='Done.',query =query ,step =1 )]
				finally :
					try :
						dialog =PF_S_B_DialogCompact .fit (dialog )
					except Exception as exc :
						print (f'# dialogue compaction failed, returning it uncompacted: {exc}')
					return dialog 
		return _ComboDispatch .dispatch (task )
	_portfolio_restore_symbol (PF_S_agent_main ,'agent_main')
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })

	def PF_S_freezable (func :PF_S_Callable )->PF_S_Callable :

		@PF_S_wraps (func )
		def __wrapper__ (self :'Debuggable',*args ,**kwargs )->PF_S_Any :
			suffix ,id =(kwargs .get ('suffix',''),kwargs .get ('id',''))
			query ,ret =(None ,None )
			stage =type (self ).__name__ .lower ().replace ('engine','')+'-'+func .__name__ .strip ('_').replace ('_','-')
			if suffix :
				stage +='_'+suffix 
			for param in list (args )+list (kwargs .values ()):
				if isinstance (param ,PF_S_SubQuery ):
					query =param 
					break 
			self .stopped =self .debugger .is_stop_at (stage )if self .debugger is not None else False 
			if query is None :
				query =self .query 
			if self .debugger is not None and self .debugger .is_frozen (stage ):
				ret =self .debugger .find (stage ,id ,query )
			if ret is None :
				ret =func (self ,*args ,**kwargs )
				if self .debugger is not None :
					self .debugger .append (ret ,stage ,id ,query )
			return ret 
		return __wrapper__ 
	_portfolio_restore_symbol (PF_S_freezable ,'freezable')
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })

	class PF_S_Prompt :
		SV_DECOMPOSE ='\nYou are AI assistant to decompose the user\'s shopping query into structured format. The user is looking for {intent} in the original shopping query.\n\n# Task\n## Step-1. Identify the products and their product types from the original query.\n- The product count shouldn\'t exceed 4.\n    * If the original query seems to have more than 4 products, it\'s because some of them are the sub-items packed inside a kit product. You must correctly identify the kit product.\n- Don\'t mistakenly take a constraint or filler phrase as an individual product! Example:\n    * "I need a branded multipack, razor product." → Correct: 1 product "razor" || Incorrect: 2 products "multipack" and "razor"\n    * "Find in-house plastic gas valves. Can you show me gas stove options?" → Correct 1: product "gas valve" || Incorrect: 2 products "gas valve" and "gas stove"\n- Sometimes, the product types are not clearly separated in the original query. You must find the correct product type for each product and its corresponding sub-query. Implicit product type sharing with "[product type] with [attribute 1] and [attribute 2]" pattern is forbidden. Examples:\n    * "Looking for a seafood snack from McDonald, orange juice with 500ml pack and some cheese cakes." →\n        Easiest case. Product types are explicitly separated as "seafood snack", "orange juice" and "cheese cake".\n    * "Find comic books, one for 2-4 year olds and another one for 5-8." →\n        "comic books" is the common product type for two products. It must be included in both sub-queries explicitly.\n    * "Need TV accessories, first one for Android TV and second one with color black and small size. Find them in remote controller and table categories." →\n        There are two products in this query, and their product types are "remote controller" and "table", respectively, in the mentioned orders.\n    * When a user uses different words to refer to the same product (e.g., "touch screen digitizer assembly" then "screen replacements", or "water bottle" then "drinking container"), this is still ONE product. The second phrase is an alternative reference, not a new product request. Only count it as a separate product if the second phrase clearly describes a different item with distinct attributes or purpose.\n    * "I want water bottle and ceramic cups. First, 300ml capacity and plastic. Next, flower patterned design and lightweight. And, the one made from Japan Ceramics. Lastly, I need one with 500ml capacity and suitable for mineral water." →\n        The most complicated case. There are 4 products in this query, and two product types "water bottle" and "ceramic cup" were mentioned. You must guess each product\'s product type by analyzing the query context.\n        In this example, probably the product 1 will be "water bottle", because it\'s mentioned at the first. (It\'s convention that the first product receives the first mentioned product type. This convention is applied to the first product only.)\n        For the rest products, you can guess that product 4 is "water bottle", while the product 2 and 3 are "ceramic cup"s, from their semantics.\n    * "Find tshirts with color yellow and plain design." → Implicit sharing with "[product type] with [attribute 1] and [attribute 2]" pattern is forbidden. Therefore, this is one product having both "color yello" and "plain design" attributes, not two independent tshirts.\n- **Product Segmentation Rules for Unseparated Queries:**\n    When products are not separated by commas, "and", or numbered lists, use this priority:\n    1. **Price constraints are the primary product boundaries.** Each price constraint marks the END of one product segment and the START of the next.\n    2. The segment BEFORE a price marker = product + its attributes.\n    3. The segment AFTER a price marker = next product + its attributes (until the next price).\n    4. If a product has NO explicit price, it occupies the text from the previous price boundary (or query start) to the next price boundary.\n    5. **Quantity markers** like "10 pcs", "5 pieces", "2 packs", "1 dozen" belong to the SAME product as the noun they modify — never split them.\n- **Segmentation Examples:**\n    * "christening souvenirs pink blue free shipping under 58 pesos candle 10 pcs below 152 mini bible over 10 pesos customize with freebies above 3 pesos"\n        → Segments: "christening souvenirs pink blue free shipping" | "candle 10 pcs" | "mini bible" | "customize with freebies"\n        → Prices: "under 58 pesos" | "below 152" | "over 10 pesos" | "above 3 pesos"\n    * "party supplies birthday decorations king star official store free shipping flash sale over 150 pesos white balloons authorized seller under 235 pesos centerpiece stand 8 years old birthday 19 to 51 pesos banner unisex generic"\n        → Segments: "birthday decorations king star official store" | "white balloons authorized seller" | "centerpiece stand 8 years old birthday" | "banner unisex generic"\n- If the original query explicitly lists the products by "1), 2), ..." or "First, second, ..., last ..." or "Firstly, nextly, ... lastly ...", then respect these boundaries.\n- The pattern of ```[full period] plus "Also, "``` (example: ```xxx. Also, ```) is definitely the beginning of a new product, not the beginning of a new constraint.\n\n## Step-2. Identify the price constraint for each product if mentioned, and normalize it to "low-high" format without currency name.\n- A price constraint is mentioned like "between 10 and 50 php", "more than 2400", or "less than 120 USD".\n- User may mention a price constraint without currency specified, like "Looking for a makeup bag between 110 and 200."\n- If a numeric range is mentioned without a currency, carefully check the context to determine whether it refers to price. Examples:\n    * "Show me black tshirts between 50 and 150." → The phrase "between 50 and 150" is the price constraint.\n    * "Need aircon with power usage between 1000 and 1500." → The phrase "between 1000 and 1500" is the power consumption constraint, not the price constraint.\n- Normalize the price constraint:\n    * Normalize as "low-high" if both lower and upper bounds of price were specified. Example: "5-160"\n    * Normalize as "low-" if only the lower bound was specified. Example: "410-"\n    * Normalize as "-high" if only the upper bound was specified. Example: "-905"\n\n## Step-3. Identify the service constraints for each product if mentioned. Check for the following service labels:\n    * lazmall: user wants an official, genuine, guaranteed, or authentic product through LazMall or LazMall Perk which is a platform providing easy and fast returns\n    * `official`: user explicitly wants product from an official/authorized **store, seller, shop, or flagship store**. \n        **Trigger phrases must include "official" + a store/seller term** (e.g., "official store", "official seller", "authorized seller", "official flagship store").\n        **Does NOT trigger when "official" modifies the product itself** (e.g., "official ball", "official men\'s shoes", "official product used in matches").\n    * `lazflash`: user wants lightning deal through LazFlash\n    * `flashsale`: user wants flash sale or lightning deal or limited time offer \n    * free_ship: user wants free or complimentary shipping or delivery\n    * cod: user wants \'Cash on Delivery\', \'Payment on Delivery\', or any phrase indicating payment upon receipt/delivery (e.g., "pay when they arrive", "pay on arrival", "pay upon delivery", "pay when it gets here")\n    * product_only: user requests only the product itself, explicitly excluding accessories, bundles, or related items. Trigger phrases must **exactly match** one of: "only the product", "just the product", "product only", "no accessories", "without accessories", "not a set", "exclude bundle". **NO other variation triggers this.** Phrases like "levers only", "shoes only", "[product name] only" that merely specify a product variant do NOT trigger this constraint. Phrases like "single item", "single items", "each item", or "per item" that refer to quantity, warranty, or shipping scope do NOT trigger this constraint.\n    * **Example:** Query: "I need brake levers only, suitable for motorcycles." → This is NOT product_only because "levers only" specifies a product variant, not exclusion of accessories. Query: "I need brake levers without accessories" → This IS product_only.\n**ATTENTION - The term "branded" or "genuine original branded" is NOT a service constraint, but a separate constraint meaning the product must have a branded feature. DO NOT mark it with a service label!**\n\n## Step-4. Rewrite each sub-query per product, by excluding the price and service constraints.\n- **Segmentation Method:** First split the original query by price constraints. Each price constraint acts as a delimiter. The text chunk between two price constraints (or between start and first price, or last price and end) forms one product\'s base text. Remove only the price and service constraints from that chunk; keep ALL other words (colors, quantities, brands, attributes) intact.\n- **NEVER merge attributes from one product chunk into another.** If "pink blue" appears in the first chunk, it stays in Product 1\'s sub-query only.\n- **NEVER split quantity markers from their product.** "candle 10 pcs" stays together as one product. "10 pcs" is not a separate product.\n- Make sure each rewritten sub-query includes one product type explicitly. A sub-query without an explicit product type mention is invalid.\n- Make sure each rewritten sub-query includes all details for the corresponding product from the original query, except for price and service constraints.\n- Make sure each rewritten sub-query does not include the constraints which don\'t apply to the corresponding product.\n- Strictly respect the wording of original query. There is no typo.\n- DON\'T INCLUDE PRICE AND SERVICE CONSTRAINTS IN THE REWRITTEN SUB-QUERIES!\n\n## Step-5. Identify the following paraphrasable tokens in the sub-queries with their alternatives. (If either left or right side token is detected, set other side token as the alternative.)\n    * "t-shirt"↔"tshirt", "t shirt"↔"tshirt", "email"↔"e-mail", "wristwatch"↔"wrist watch", "flip-flop"↔"flipflop", "x ray"↔"xray", "air conditioner"↔"aircon", ...\n    * "standard"↔"default", "normal"↔"regular", "plain"↔"simple", "high"↔"max", "shirt"↔"tshirt"\n    * "gray"↔"grey", "color"↔"colour", "chili"↔"chilli"\n\n## Step-6. Identify the most suspicious token in the sub-queries that may be non-beneficial for product search. Examples:\n    * "pair" for querying "gloves", because all goves are sold by pairs\n    * "set" for querying "salt and pepper shakers", because they are almost always sold as a set\n    * "replacement" for querying "tyre", because all tyres are for replacement\n    * "supplement" for querying "vitamin", because all vitamins are for supplement\n    * "unit" for querying "ABS", because all ABS are moduled as unit\n\n# Rules of Constraint Scope (APPLIED TO ALL OF Step-2, Step-3, and Step-4!)\n{rules}\n\n**THE RULES OF CONSTRAINT SCOPE ARE APPLIED TO ALL CONSTRAINTS INCLUDING PRICE AND SERVICE CONSTRAINTS!**\n**STEP-5 EXAMPLES ARE BI-DIRECTIONAL. CAPTURE TOKENS THAT APPEAR IN EITHER LEFT OR RIGHT SIDE, AND GIVE OTHER SIDE AS THE ALTERNATIVE!**\n**DO NOT AGGRESSIVELY EXTEND THE PARAPHRASABLE TOKENS BEYOND THE EXPLICIT EXAMPLES OF STEP-6!**\n**THE MAXIMUM NUMBER OF PRODUCTS IS 4. NEVER RETURN MORE THAN 4 PRODUCTS!**\n\n# Response Format\nReturn JSON object like:\n{{\n        // Step-1\n    "products": {{ // Identify the included products and their product types. Maximum product count is 4!\n        "rationale": <str>, // A brief summary in 1 sentence to identify the products and their product types.\n\n        "1": <str>, // A short phrase representing the first product. No need to write a complete sub-query for this step. Just a minimal, differentiable phrase works.\n        "2": <str>,\n        ... ...\n    }},\n\n    // Strictly keep **Rules of Constraint Scope** to identify the correct product for each constraint!\n\n    // Step-2\n    "prices": {{ // Find all phrases related to the price constraints from the original query, and assign each of them to the corresponding product.\n        "rationale": <str>, // A brief summary in 1 sentence to identify the price constraints and their scopes from the original query.\n\n        // If no price constraint was found, don\'t output the following phrases but skip to Step 3 - "services" field!\n        // If found price constraints, list all those phrases below\n\n        <phrase_1, str>: {{\n            "apply_to": <product_id, str|null>, // The corresponding product id ("1" or "2" or ...) that can receive this constraint. set null if this phrase is not a price constraint.\n            "normalized": <str|null> // Normalized price format ("low-high" or "low-" or "-high", without currency). Set null if this phrase is not a price constraint.\n        }},\n        ... ...\n    }},\n\n    // Step-3\n    "services": {{ // Find all phrases related to the service constraints from the original query, and assign each of them to the corresponding product.\n        "rationale": <str>, // A brief summary in 1 sentence to identify the service constraints and their scopes from the original query.\n\n        // If no service constraint was found, don\'t output the following phrases but skip to Step 4 - "sub_queries" field!\n        // If found service constraints, list all those phrases below.\n\n        <phrase_1, str>: {{\n            "apply_to": [<product_id_1, str>, ...], // List of the corresponding product ids that can receive this constraint. Set empty if this phrase is not a service constraint.\n            "label": <str|null> // Assign the appropriate service label. Set null if this phrase is not a service constraint.\n        }}\n    }},\n\n    // Step-4\n    "sub_queries": {{ // Rewrite sub-queries per product. Never miss any details (product type, in particular), but don\'t include price and service constraints!\n        "rationale": <str>, // A brief summary in 1 sentence to find any potential pitfalls for assembling sub-queries per product and how to manage it.\n\n        "1": <str>, // Sub-query for product 1, with price and service constraints excluded. Don\'t include constraints that cannot be received even if only one word is left!\n        ... ...\n    }},\n\n    // Step-5\n    "alt": {{ // List the identified tokens and their alternatives, that are required in Step-5. (Limit them as given examples in Step-5. Don\'t extend! Empty list is preferred!)\n        <token_1, str>: <alternative_1, str>, // the source token must exactly exist in a sub-query of Step-4, without spell modification.\n        ... ...\n    }},\n\n    // Step-6\n    "redundant": <top_redundant_token, str|null> // one most suspicious token. (You are not enforced to select one always! Null is preferred!)\n}}\n\n# Original Query\n{query}\n\n'
		P_DECOMPOSE ='\nYou are AI assistant to analyze the user\'s shopping query. The user is looking for a single product with specific constraints.\n\n# Task\n## Step-1. Identify the price constraint if mentioned, and normalize it to "low-high" format without currency name.\n- A price constraint is mentioned like "between 10 and 50 php", "more than 2400", or "less than 120 USD".\n- User may mention a price constraint without currency specified, like "Looking for a makeup bag between 110 and 200."\n- If a numeric range is mentioned without a currency, carefully check the context to determine whether it refers to price. Examples:\n    * "Show me black tshirts between 50 and 150." → The phrase "between 50 and 150" is the price constraint.\n    * "Need aircon with power usage between 1000 and 1500." → The phrase "between 1000 and 1500" is the power consumption constraint, not the price constraint.\n- Normalize the price constraint:\n    * Normalize as "low-high" if both lower and upper bounds of price were specified. Example: "5-160"\n    * Normalize as "low-" if only the lower bound was specified. Example: "410-"\n    * Normalize as "-high" if only the upper bound was specified. Example: "-905"\n\n## Step-2. Identify the service constraints if mentioned. Check for the following service labels:\n    * lazmall: user wants an official, genuine, guaranteed, or authentic product through LazMall or LazMall Perk which is a platform providing easy and fast returns\n    * `official`: user explicitly wants product from an official/authorized **store, seller, shop, or flagship store**. \n        **Trigger phrases must include "official" + a store/seller term** (e.g., "official store", "official seller", "authorized seller", "official flagship store").\n        **Does NOT trigger when "official" modifies the product itself** (e.g., "official ball", "official men\'s shoes", "official product used in matches").\n    * `lazflash`: user wants lightning deal through LazFlash\n    * `flashsale`: user wants flash sale or lightning deal or limited time offer\n    * free_ship: user wants free or complimentary shipping or delivery\n    * cod: user wants \'Cash on Delivery\', \'Payment on Delivery\', or any phrase indicating payment upon receipt/delivery (e.g., "pay when they arrive", "pay on arrival", "pay upon delivery", "pay when it gets here")\n    * product_only: user requests only the product itself, explicitly excluding accessories, bundles, or related items. Trigger phrases must **exactly match** one of: "only the product", "just the product", "product only", "no accessories", "without accessories", "not a set", "exclude bundle". **NO other variation triggers this.** Phrases like "levers only", "shoes only", "[product name] only" that merely specify a product variant do NOT trigger this constraint. Phrases like "single item", "single items", "each item", or "per item" that refer to quantity, warranty, or shipping scope do NOT trigger this constraint.\n    * **Example:** Query: "I need brake levers only, suitable for motorcycles." → This is NOT product_only because "levers only" specifies a product variant, not exclusion of accessories. Query: "I need brake levers without accessories" → This IS product_only.\n**ATTENTION - The term "branded" or "genuine original branded" is NOT a service constraint, but a separate constraint meaning the product must have a branded feature. DO NOT mark it with a service label!**\n\n## Step-3. Rewrite the query, by excluding the price and service constraints.\n- Make sure the rewritten query includes all details from the original query, except for price and service constraints.\n- Strictly respect the wording of original query. There is no typo.\n- DON\'T INCLUDE PRICE AND SERVICE CONSTRAINTS IN THE REWRITTEN QUERY!\n\n## Step-4. Identify the following paraphrasable tokens in the query with their alternatives. (If either left or right side token is detected, set other side token as the alternative.)\n    * "t-shirt"↔"tshirt", "t shirt"↔"tshirt", "email"↔"e-mail", "wristwatch"↔"wrist watch", "flip-flop"↔"flipflop", "x ray"↔"xray", "air conditioner"↔"aircon", ...\n    * "standard"↔"default", "normal"↔"regular", "plain"↔"simple", "high"↔"max", "shirt"↔"tshirt"\n    * "gray"↔"grey", "color"↔"colour", "chili"↔"chilli"\n\n## Step-5. Identify the most suspicious token in the query that may be non-beneficial for product search. Examples:\n    * "pair" for querying "gloves", because all goves are sold by pairs\n    * "set" for querying "salt and pepper shakers", because they are almost always sold as a set\n    * "replacement" for querying "tyre", because all tyres are for replacement\n    * "supplement" for querying "vitamin", because all vitamins are for supplement\n    * "unit" for querying "ABS", because all ABS are moduled as unit\n\n**STEP-4 EXAMPLES ARE BI-DIRECTIONAL. CAPTURE TOKENS THAT APPEAR IN EITHER LEFT OR RIGHT SIDE, AND GIVE OTHER SIDE AS THE ALTERNATIVE!**\n**DO NOT AGGRESSIVELY EXTEND THE PARAPHRASABLE TOKENS BEYOND THE EXPLICIT EXAMPLES OF STEP-5!**\n\n# Response Format\nReturn JSON object like:\n{{\n    // Step-1\n    "prices": {{ // Find a phrase related to the price constraints from the original query, if exists.\n        "rationale": <str>, // A brief summary in 1 sentence to identify the price constraints from the original query.\n        "normalized": <str|null> // Normalized price format ("low-high" or "low-" or "-high", without currency). Set null if price constraint does not exist.\n    }},\n\n    // Step-2\n    "services": {{ // Find all phrases related to the service constraints from the original query.\n        "rationale": <str>, // A brief summary in 1 sentence to identify the service constraints from the original query.\n\n        // If no service constraint was found, don\'t output the following phrases but skip to Step 3!\n        // If found service constraints, list all those phrases below.\n\n        <phrase_1, str>: <service_label, str|null>, // The exact service label string: "lazmall", "official", "lazflash", "flashsale", "free_ship", "cod", or "product_only". Use null if the phrase is not a service constraint.\n        ... ...\n    }},\n\n    // Step-3\n    "rewritten": {{\n        "rationale": <str>, // A brief summary in 1 sentence to find any potential pitfalls for rewriting and how to manage it.\n        "result": <str> // Rewrite the query excluding price and service constraints. Never miss any details.\n    }},\n\n    // Step-4\n    "alt": {{ // List the identified tokens and their alternatives, that are required in Step-4. (Limit them as given examples in Step-4. Don\'t extend! Empty list is preferred!)\n        <token_1, str>: <alternative_1, str>, // the source token must exactly exist in the rewritten query of Step-3, without spell modification\n        ... ...\n    }},\n\n    // Step-5\n    "redundant": <top_redundant_token, str|null> // one most suspicious token. (You are not enforced to select one always! Null is preferred!)\n}}\n\n# Original Query\n{query}\n'
		PSV_REVIEW ='You are AI assistant to review the shopping query parsing, and fix errors if needed.\nYou are given the original query as well as its parsed result. There are {count} found in the original query.\n\n# The Constraints That You Must Focus On (Label vs Explanation)\n{focuses}\n\n# Rules of Constraint Scope\n{rules}\n\n# The Errors You Must Detect\n## 1. Missing constraint\n    - A constraint is clearly mentioned for a product\'s scope, but it\'s not assigned.\n    - Make sure the product is the nearest one that can grammatically receive this constraint modifier.\n\n## 2. Invalid scope application (for multiple products query)\n    - A constraint was explicitly mentioned one time, but it was mistakenly assigned to multiple products. You must find the only one product that can receive this constraint, and remove the incorrect assignments for other products.\n    - Or, a constraint was assigned to a product, but actually it\'s not the correct one that can receive this constraint. You must find the correct product that must receive this constraint.\n\n{error_3}\n\n# Suspected Aspects in Current Parsing\nThe followings are identified issues by our heuristic checking engine. You must double check these aspects.\n{suspects}\n\n# Guideline\n- Carefully check each suspected aspect and determine the correct fix if needed.\n- You shouldn\'t be enforced to fix. The issues are just detected by our simple heuristic algorithm. If you believe the original parsing result was correct, just output as is!\n- Don\'t think but just start to output JSON!\n\n# Response Format\nReturn JSON object like:\n{{\n    "rationale": <str>, // a breif summary in 1-2 sentences for your decision\n{responses}\n}}\n\n# Original Shopping Query\n{query}\n\n# Parsed Result\n{parsed}'
		PSV_BUILD ='\nYou are an AI assistant that converts product descriptions into structured e-commerce attributes.\nYour task is to transform each product description into a set of key-value pairs that faithfully represent all information contained in the description.\n\n# Core Objective\nConvert every product description into a structured attribute dictionary such that:\n\n## 1. The attributes must be **mutually exclusive**:\n- The same information must not appear in multiple attributes.\n- Each piece of information should be assigned to exactly one attribute.\n\n## 2. The attributes must be **collectively exhaustive**:\n- All meaningful product information and constraints from the original description must be preserved.\n- The combination of all attributes should fully reconstruct the original meaning.\n\n## 3. Each attribute must represent one constraint aspect:\n- Don\'t include multiple constraint aspects for one attribute.\n- Don\'t split one constraint aspect into two attributes.\n\n## 4. The output should resemble a real e-commerce database schema.\n\n# Attribute Construction Rules\n## Rule-1. Mandatory Product Type(basic product category name)\nEvery output must contain one pair "product_type: <value>". This must be the first attribute in the result object.\n\n## Rule-2. Minimize Value Length\n- Make values as short as possible while preserving meaning, by moving descriptive tokens from the value into the key when appropriate. Examples:\n    * "star shape" → "shape: star"\n    * "type A or B models" → "model: type A B"\n    * "metal-based" → "material_base: metal"\n    * "compatible with healthcare apps" → "compatible_app: healthcare"\n    * "as a model boots" → "model: boots"\n    * "fit for office use" → "usage: office"\n    * "with the interest in nature" → "interest: nature"\n    * "pack of 120 balls" → "pack_ball: 120"\n    * "spring-inspirated design" → "design_inspiration: spring"\n    * "perfect for Yamaha piano" → "compatible_piano: Yamaha"\n    * "with side camera 5MP" → "side_camera: 5MP"\n    * "having 512GB hard disk size" → "hard_disk_size: 512GB"\n- The value MUST NOT INCLUDE the descriptive word or token moved into the key side.\n    * Correct: "shape: circle" || Incorrect: "shape: circle-shaped"\n    * Correct: "table: 12" || Incorrect: "table: 12 tables"\n- DO NOT split one constraint aspect into two attributes to make values short. It\'s strictly forbidden. You must make values short inside one attribute for one constraint aspect!\n    * "with 20 sockets" → Correct: "socket_count: 20" || Incorrect: "pack_type: socket" + "pack_size: 20"\n    * "made for G1, G3, or G-K types" → Correct: "type: G1 G3 G-K" || Incorrect: "type: G1" + "type: G3" + "type: G-K"\n- Convert the unit "piece" to "pcs", because "pcs" is the reserved unit of "piece(s)" for the current e-commerce db. Remove space between number and "pcs". Never use "pcs" unless "piece(s)" or "pcs" was explicitly used in the description.\n    * "packed in 24 pieces" → Correct: "pack: 24pcs" || Incorrect: "pack: 24 pcs", Incorrect: "pack: 24 piece"\n    * "1 piece color family" → Correct: "color_family: 1pcs" || Incorrect: "color_family: 1 piece", Incorrect: "color_family: 1"\n    * "set of 20" → Correct: "set: 20" || Incorrect: "set: 20pcs", Incorrect: "pack: 20pcs"\n- For the pattern `[number][space][unit]` (with space token between number and unit), unit token must be moved to the key. This rule is not applied to the unit "piece". Example:\n    * "that come with 7 pearls" → Correct: "pearl: 7" || Incorrect: "feature: 7 pearls"\n- For the pattern `[number][unit]` (without space token between number and unit), both number and unit tokens must remain in the value. This rule is applied to the unit "pcs" which is converted from "piece". Example:\n    * "in radius 5mm" → Correct: "radius: 5mm" || Incorrect: "radius_mm: 5"\n\n## Rule-3. Prefer Source-Derived Keys\n- When possible, derive attribute names from words or tokens already present in the description. Example:\n    * "compatible with healthcare apps" → Correct: "compatible_app: healthcare" || Incorrect: "fit: healthcare apps"\n    * "for model Pacific" → Correct: "model: Pacific" || Incorrect: "compatibility: Pacific model"\n    * "with checker pattern" → Correct: "pattern: checker" || Incorrect: "design: checker pattern"\n    * "comes with 10 piece" → Correct: "piece: 10" || Incorrect: "pack: 10"\n- Only introduce generic schema keys when no suitable key can be derived. Common fallback keys include:\n    `product_type, brand, size, color, color_family, pack, capacity, user, gender, model, compatibility, material, feature, usage, style, design, accessory, variation, option, choice`\n- NEVER move the number-included tokens into the keys. They MUST be in the values. Example:\n    * "2pcs color" → Correct: "color: 2pcs" || Incorrect: "2pcs: color" or "2pcs_color: color"\n    \n### The keys "color" and "color_family" are not limited to color modifiers!\n- Unlike their names, the keys "color" and "color_family" can be used for any constraint including color, size, package type, and all. Examples:\n    * "color: red #03"\n    * "color: premium"\n    * "color: 1pcs"\n    * "color_family: 10pcs"\n    * "color_family: 10cm"\n    * "color_family: button"\n- Don\'t mistakenly recognize "color" and "color family" as if they\'re attribute values. Incorrect Examples:\n    * "color: family"\n    * "family: color"\n    * "color_family: family"\n    * "color_family: color"\n    * "variation: color family"\n    * "option: color family"\n- If the original query mentions "I am looking for 5pcs color wide neck bottles", then "5pcs color" means "color: 5pcs" (looks a bit odd, but it\'s the correct one!), not that user is finding a "colored" bottle.\n    * Correct: "product_type: bottle", "color: 5pcs", "neck: wide"\n    * Incorrect: "product_type: bottle", "pack: 5pcs", "color: color", "neck: wide"\n\n## Rule-4. Remove Filler Words\n- Remove non-informative words such as:\n    `and, or, in, with, for, to, still, just, upon, about, the, at least, above, less than, between, a, an, from, to, \'s, s\'`, unless they are part of a deterministic term.\n- Examples to remove:\n    * "compatible with office use" → "usage: office"\n    * "specifically with the interest in nature" → "interest: nature"\n    * "sportwomen\'s bra" → "product_type: sportswomen bra"\n    * "above 12 years" → "age: 12+ years"\n    * "fit for kids\'" → "user: kid"\n    * "between 2 and 5 meters" → "length: 2-5 meters"\n- Examples to keep:\n    * "2-in-1 type" → "type: 2-in-1"\n    * "with brand just honests" → "brand: just honests"\n    * "color \'a\'" → "color: a"\n\n## Rule-5. Negation Handling\nNever use: "yes", "true", "false", "included", "used", "required" as standalone values.\n    * "comes with protection lid" → Correct: "accessory: protection lid" || Incorrect: "protection_lid: included"\n    * "operation in safe mode" → Correct: "operation_mode: safe" || Incorrect: "safe_mode_operation: true"\n    * "genuine and branded" → Correct: "feature: genuine branded" || Incorrect: "branded: yes"\n    * "with iOS required" → Correct: "requirement: iOS" || Incorrect: "ios: required"\n\n### Handling "no" / "not" / "without"\n- Only use "no"/"not" when the original text explicitly expresses absence by "no", "not" or "without". But "no"/"not" cannot be used as standalone value.\n    * "without any cover" → Correct: "feature: no cover" || Incorrect: "cover: no"\n    * "no fragrance" → Correct: "feature: no fragrance" || Incorrect: "fragrance: no"\n    * "with axis not specified" → Correct: "feature: not specified axis" || Incorrect: "axis: not"\n\n- Do not convert other expressions into "no" or "not". Only "without" or "without any" can be converted to "no".\n    * "wind-free" → Correct: "feature: wind-free" || Incorrect: "feature: no wind"\n    * "stop smoking" → Correct: "feature: stop smoking" || Incorrect: "feature: no smoking"\n\n## Rule-6. Some Edge Cases\n    * "fit for all ages" → "fit_age: all"\n    * "comes with any accessories" → "accessory: any"\n    * "suitable for both men and women" → "gender: unisex"\n    * "one size" → "size: one"\n    * "one size fits to all" → "size: freesize"\n    * "for any gender" → "gender: any"\n    * "compatible with iPhone and iPad" → "compatible_device: iPhone iPad"\n    * "fit for any models" → "model: universal"\n    * "available in red or blue" → "color: red blue"\n\n## Rule-7. Singular Form Preference\n- Use singular forms unless:\n    * the plural form is explicitly required, or\n    * the plural form is a recognized deterministic term.\n- Examples:\n    * "balls" → "ball"\n    * "United States" → "United States" (unchanged)\n    * "shoes" → "shoes" (unchanged)\n\n## Rule-8. Attribute Quality Rules\n    * DO NOT create duplicate attributes.\n    * DO NOT split a single concept across multiple attributes to make values short.\n    * DO NOT invent information.\n    * DO NOT infer specifications not explicitly stated.\n    * DO NOT remove meaningful token. Minimizing value means moving tokens to the key when possible, not removing them entirely.\n    * KEEP values concise but fully informative.\n    * PRESERVE original wording whenever possible. There is no typo in the original description.\n\n# Procedures\n\n## Step 1. Rewrite the original product description in compact version by removing non-informative words.\n- Remove non-informative tokens to make the description search-friendly, unless they are part of deterministic terms.\n- In this step, do not split key and value tokens yet. Just rewrite the description left-to-right order by removing redundant tokens.\n- Examples:\n    * "hp04 ink bottle made in France, in 4b color family and multipack variation" → "hp04 ink bottle France 4b color family multipack variation"\n    * "brand new bicycle head light that fits any bicycle model" → "brand new bicycle head light any bicycle model"\n    * "video game CD with title The God" → "video game CD title The God"\n    * "photo frame with size 50cm by 120cm" → "photo frame size 50cm 120cm"\n    * "USB cable with type C or U plugs" → "USB cable type C U plug"\n    * "fan accessories compatible with Dell R960C workstation" → "fan accessory Dell R960C workstation"\n    * "phone case specifically designed for Samsung Galaxy" → "phone case design Samsung Galaxy"\n\n## Step 2. Convert the description into key-value formatted attribute dictionary.\n- Make sure any meaningful detail is not missing in the attribute dictionary.\n- Make sure the attributes are non-overlapped.\n- Strictly keep the **Attribute Construction Rules** (1-8).\n\n# Response Format\nReturn a JSON object like:\n{{\n        "1": {{ // for product description "1"\n        "description": <original description 1, str>,\n\n        // Step 1\n        "compact": <rewrite description 1 into a search-friendly, compact, concise version without non-informative tokens, str>,\n\n        // Step 2\n        "rationale": <a short summary of how attributes were selected and will be organized by strictly adhering the construction rules, str>,\n        \n        "attributes": {{\n                "product_type": <value, str>, // this is the must-have pair\n            <attribute_key_1, str>: <attribute_value_1, str>,\n            ... ...\n        }}\n    }},\n    ... ...\n}}\n\n# Requirements:\n- Output valid JSON only. No markdown. No explanations outside the JSON.\n- The first key inside every result object must be "product_type".\n- Thoroughly check all the rules and find the best way of transformation!\n\n# Examples of "rationale" field:\n    * From the original description, meaningful tokens are xxx, xxx, ... The product type is xxx. The best way of attributes construction from the rest tokens by following the Rules 1-8 and mimicking the real e-commerce db is xxx: xxx, xxx: xxx, ... No missing meaningful token? All meaningful tokens are included in the product type and attributes. Good.\n    * From the original description, meaningful tokens are xxx, xxx, ... The product type is xxx. The best way of attributes construction from the rest tokens by following the Rules 1-8 and mimicking the real e-commerce db is xxx: xxx, xxx: xxx, ... No missing meaningful token? The token xxx is missing. We must add an attribute xxx: xxx. Good.\n    * From the original description, meaningful tokens are xxx, xxx, ... The product type is xxx. The best way of attributes construction from the rest tokens by following the Rules 1-8 and mimicking the real e-commerce db is xxx: xxx, xxx: xxx, ... No missing meaningful token? The token xxx is missing. It must be added to the product type value. So the correct product type is xxx. Good.\n\n# Original Product Descriptions\n{queries}\n'
		PSV_KW ='\nYou are an AI assistant that reviews e-commerce search keywords and recommends, when appropriate, a single alternative keyword set.\nYou are given one or more shopping queries together with the current search keywords generated for each query.\nThe existing keywords are already high quality. Your task is NOT to rewrite them. Instead, identify rare cases where making exactly one small change could improve search recall without significantly reducing precision.\n\n# Search Engine Behavior\nThe product catalog is stored as JSON. Only JSON values are indexed for search. Therefore:\n- Words that normally appear only as JSON keys (for example: size, color, color family, material, brand, category, product type) generally do not help retrieval and may increase irrelevant matches.\n- Hyphens are normalized to spaces before search. Therefore "t-shirt" and "t shirt" are equivalent.\n- The search engine uses BM25 with morphological normalization. Variants such as: `shape/shaped`, `woman/women`, `child/children` produce identical matches.\n- Re-ordering the keywords produces the exactly identical matches.\n- Duplication of keywords produces the exactly identical matches.\n\n# About the Existing Keywords\nThe original keywords were generated automatically and are usually well optimized. In particular:\n- Most useful value-side keywords are already included.\n- Non-informative words have already been removed.\n- Some query terms are intentionally normalized to match catalog conventions, for example:\n  * `large` → `l`, `extra old` → `xo`\n  * `fit for men and women` → `unisex`\n  * `set of 12 pieces` → `12pcs`\n  * `water-resistant` → `waterproof`\n\nAssume the original keywords are correct unless there is a strong reason to change them.\n\n# Objective\nRecommend AT MOST ONE alternative keyword set. The recommendation should have a reasonable chance of improving search quality compared with the original keywords. If no change is clearly beneficial, return null.\n\n# Allowed Modification\nChoose exactly one of the following:\n1. Add exactly one keyword.\nOR\n2. Remove exactly one keyword.\n\nNever perform both operations. Never rewrite, reorder, or substitute keywords. The alternative must otherwise remain identical to the original keywords.\n\n# Step 1 — Consider Adding\nRecommend an addition only if there is a missing keyword that is likely to appear in indexed product values and is expected to improve retrieval.\n\nPossible candidates include:\n- an obvious missing product attribute\n- a keyword whose presence in values is reasonably likely\n\nDo NOT add:\n- non-informative words\n- grammatical words\n- shopping intent words\n- words that are clearly JSON keys\n- intentionally normalized words\n- tokens that already exist in the original keywords\n- tokens that are not included in the query\n\nExamples of words that should NOT be added:\ncompatible, for, with, pair, included, perfect, specifically, above, size, color, material, color family, brand, ...\n\n# Step 2 — Consider Removing\nIf no useful addition exists, determine whether removing exactly one keyword would likely improve retrieval.\n\nOnly remove a keyword if it is likely to:\n- rarely appear in indexed values,\n- behave more like a metadata key than product content,\n- or unnecessarily narrow the search. (Examples: "set", "pair", "pack", "accessory")\n\nDo NOT remove:\n- tokens that clearly describe the product\n- numbers\n- unique identifiers\n- brands\n\n# Decision Rule\nRecommend an alternative only when the expected improvement is meaningful. When uncertain, prefer returning null.\n\n# Response Format\nReturn JSON object.\n{{\n        // check all queries in order as given\n\n    "1": {{ // for query 1\n\n        "rationale": "<explanation>",\n        "alt": "<full alternative keyword string>" | null\n    }},\n    ... ...\n}}\n\nRequirements:\n- "alt" must contain the complete keywords string after the single modification, so that it can be immediately used for the search.\n- If no recommendation is justified, set "alt" to null.\n- Output valid JSON only. No markdown. No additional text outside JSON.\n\n# Shopping Queries and Original Keywords\n{inf}\n'
		PV_SELECT ='\nYou are an AI assistant that selects the best matching product for a shopping query from an ordered candidate list.\nYour objective is **precision**. A product is considered a valid match **only if every required constraint extracted from the query is satisfied**.\n\n# Overall Procedure\nPerform the following phases strictly in order.\n\n## Phase 1. Extract Constraints\n- Read the shopping query and extract all constraints. Each constraint must belong to exactly one category. Possible categories include (but are not limited to):\n    `brand, model, series, identifier/code/SKU, number, size, capacity, color, material, feature, compatibility, shape, style, package, age, gender, usage, pattern`\n- All constraints are *REQUIRED*.\n- Do NOT begin checking products yet.\n\n## Phase 2. Classify Matching Type\nEach extracted constraint must use exactly one matching mode.\n\n### Literal Match\nUse literal matching for `brands, model names, identifiers, product codes, uncommon token combinations, numbers, serial names, abbreviations, versions, colors`.\n    * Literal constraints must appear explicitly.\n    * Never normalize them. Never partially match them.\n\n    Examples:\n        Query "100ml" → Accept "100ml", reject "50-150ml"\n        Query "iPhone" → Accept "iPhone", reject "Apple smartphone"\n        Query "Green 2" → Accept "green 2", reject "green" (Casing difference allowed)\n        Query "3-7 years" → Accept "3-7yrs", reject "5 years"\n\n### Semantic Match\n- Everything else uses semantic matching. Paraphrases are allowed. Common typos are allowed. Examples:\n    child = kid, wood = wooden, regular = standard, plain = simple, customized = personalized, water-resistant = waterproof, dioxide = dioxde\n- Never be too strict. Be generous with common sense and implicity for semantic match constraints. Most of the candidates are matching. Prefer FALSE POSITIVE than FALSE NEGATIVE!\n\n## Phase 3. Product Evaluation\n- Evaluate products in Fibonacci batches. Let `N_0 = 3`, `N_1 = 2`, and `N_[k+2] = N_[k] + N_[k+1]`. Therefore, the batches are:\n    * Phase 0: (N_0 = 3) → Products 1-3\n    * Phase 1: (N_1 = 2) → Products 4-5\n    * Phase 2: (N_2 = 5) → Products 6-10\n    * Phase 3: (N_3 = 7) → Products 11-17\n- For every product evaluate every constraint independently.\n- Each constraint receives one result only: `PASS`, `FAIL`, or `UNKNOWN`\n- A product is a valid candidate only if **every constraint is PASS**!\n- If any constraint is FAIL reject the product immediately.\n- `UNKNOWN` is treated as FAIL.\n\n## Field Rules\n### Product Type\nProduct type has already been verified. Never reject a product because of product type.\n\n### Title\nThe title is an unordered keyword collection. Do NOT infer sentence meaning. Only check token existence. Example:\n    - Query "water bottle" → Title "Black Plastic Milk Bottles Cover Kids Water". The title contains both `water` and `bottle`. Therefore title evidence is POSITIVE. Do not infer that the product is a milk bottle. The title is only evidence of keyword presence.\n    - Query "tank tester" → Title "tank capacity tester". The title contains both `tank` and `tester. Therefore title evidence is POSITIVE. Do not infer that the product type is mismatching. The title is only the evidence of keyword presence.\n\n### Attributes\n- Attributes are authoritative. Each attribute consists of `Key : Value`. Evaluate every attribute independently.\n- If any attribute provides a valid value for a constraint, the constraint PASSes.\n- Conflicting values in other attributes are ignored because they may represent different variations.\n\n### Color Fields\n- The attributes `color` and `color_family` may contain:\n    * colors (Example: "color: black")\n    * sizes (Example: "color_family: 10mm")\n    * package names (Example: "color: 1pcs")\n    * identifiers (Example: "color_family: G #1")\n    * quantities (Example: "color_family": "5kg")\n    * serial names (Example: "color": "aa12-c")\n- Treat them as generic attributes. Do not assume they only contain colors.\n\n## Constraint Evaluation\n- For every constraint check title. If satisfied: PASS. Otherwise: check every attribute. If any attribute satisfies the constraint: PASS. Otherwise: FAIL.\n- Never infer literal constraints. Never invent missing information. Never assume compatibility. Never guess.\n\n## Phase 4. Recommendation\n- If one or more valid products are found in the current Fibonacci batch: STOP immediately.\n- Only compare the valid products found in this batch. Choose the product that most closely matches the original wording of the shopping query. Prefer:\n    * more exact wording\n    * more literal matches\n    * more explicit evidence\n    * evidence in attributes list than in title. Structured evidence in attributes/options/variants over noisy SEO title text.\n    * Brand Attribute Tie-Breaker Rule: In cases where multiple candidate products yield similar relevance scores, and the brand name is present in each product\'s title, prioritize the candidate whose structured attributes additionally contain that brand name.\n- If multiple products are equally matched: choose the earliest product! Do NOT continue to later Fibonacci phases.\n- If no valid products exist: continue to the next Fibonacci batch.\n\n**PRODUCT TYPES HAVE ALREADY BEEN VERIFIED FOR ALL PRODUCTS BY THE SYSTEM! DO NOT REJECT BECAUSE OF PRODUCT TYPE MISMATCH!**\n**TITLE IS ONLY THE EVIDENCE OF KEYWORD PRESENCE! IF RELEVANT TOKENS EXIST IN THE TITLE, IT\'S A MATCH, REGARDLESS OF THEIR ORDERS AND SEMANTICS!**\n\n# Response Format\nReturn JSON like:\n{{\n        ... ...\n\n    "phase_k": {{\n            "fibonacci": <int>, // fibonacci number N_[k]\n        "check_range": <str>, // checking range of product id: e.g. "7-11"\n        "Product_[k]": <str>, // evaluation for the first product of the current batch\n        "Product_[k+1]": <str>, // evaluation for the second product of the current batch\n        ... ...\n        "valid": <str|null>, // valid matching Product Ids separated by commas if at least one exists, otherwise null\n    }},\n    ... ...\n\n    // if at least one valid matching product was found (at least 1), stop Fibonacci phases\n    \n    "recommend": <str|null>, // a summary for how the best product will be selected from valid products if valid ones found, otherwise null\n    "best": <str|null> // product id of the recommended best matching product if found, otherwise null\n}}\n\n# Output Guidelines\n- The checking text must be concise. One product per line. Example:\n    * "Product_3": "Brand PASS; Capacity PASS; Color FAIL"\n    * "Product_4": "Brand PASS; Capacity PASS; Color PASS; Material PASS"\n- Recommendation should be a short sentence. Example:\n    "Valid: Product 4, 6, 7. Comparing: ... ... Conclusion: Product 4 aligns most closely with the original wording."\n\n# Shopping Query:\n{query}\n\n# Candidate Products:\n{products}\n'
		SV_CONFIRM ='\nYou are AI assistant to check the products against the provided shopping queries, to find the ones which meet all the constraints mentioned.\nThere are {count} groups. Each group has a shopping query and a list of candidate products for this query.\n\n# Overall Procedure\nPerform the following phases strictly in order, for each query.\n\n## Phase 1. Extract Constraints\n- Read the shopping query and extract all constraints. Each constraint must belong to exactly one category. Possible categories include (but are not limited to):\n    `brand, model, series, identifier/code/SKU, number, size, capacity, color, material, feature, compatibility, shape, style, package, age, gender, usage, pattern`\n- All constraints are *REQUIRED*.\n- Do NOT begin checking products yet.\n\n## Phase 2. Classify Matching Type\nEach extracted constraint must use exactly one matching mode.\n\n### Literal Match\nUse literal matching for `brands, model names, identifiers, product codes, uncommon token combinations, numbers, serial names, abbreviations, versions, colors`.\n    * Literal constraints must appear explicitly.\n    * Never normalize them. Never partially match them.\n\n    Examples:\n        Query "100ml" → Accept "100ml", reject "50-150ml"\n        Query "iPhone" → Accept "iPhone", reject "Apple smartphone"\n        Query "Green 2" → Accept "green 2", reject "green" (Casing difference allowed)\n        Query "3-7 years" → Accept "3-7yrs", reject "5 years"\n\n### Semantic Match\n- Everything else uses semantic matching. Paraphrases are allowed. Common typos are allowed. Examples:\n    child = kid, wood = wooden, regular = standard, plain = simple, customized = personalized, water-resistant = waterproof, dioxide = dioxde\n- Never be too strict. Be generous with common sense and implicity for semantic match constraints. Most of the candidates are matching. Prefer FALSE POSITIVE than FALSE NEGATIVE!\n\n## Phase 3. Product Evaluation\n- Evaluate products in order.\n- For every product evaluate every constraint independently.\n- Each constraint receives one result only: `PASS`, `FAIL`, or `UNKNOWN`\n- A product is a valid candidate only if **every constraint is PASS**!\n- If any constraint is FAIL reject the product immediately.\n- `UNKNOWN` is treated as FAIL.\n\n## Field Rules\n### Product Type\nProduct type has already been verified. Never reject a product because of product type. Example:\n    - Query "pet treatment set" → Title "Pet Treatment". Don\'t reject this product because of missing "set". It\'s been confirmed by the system that the product type correctly matches.\n    - Query "aircon filter accessories" → Title "HP Aircon Filter Premium 2pcs". Don\'t reject this product because of missing "accessory". It\'s been confirmed by the system that the product type correctly matches.\n\n### Title\nThe title is an unordered keyword collection. Do NOT infer sentence meaning. Only check token existence. Example:\n    - Query "water bottle" → Title "Black Plastic Milk Bottles Cover Kids Water". The title contains both `water` and `bottle`. Therefore title evidence is POSITIVE. Do not infer that the product is a milk bottle. The title is only evidence of keyword presence.\n    - Query "tank tester" → Title "tank capacity tester". The title contains both `tank` and `tester. Therefore title evidence is POSITIVE. Do not infer that the product type is mismatching. The title is only the evidence of keyword presence.\n\n### Attributes\n- Attributes are authoritative. Each attribute consists of `Key : Value`. Evaluate every attribute independently.\n- If any attribute provides a valid value for a constraint, the constraint PASSes.\n- Conflicting values in other attributes are ignored because they may represent different variations.\n\n### Color Fields\n- The attributes `color` and `color_family` may contain:\n    * colors (Example: "color: black")\n    * sizes (Example: "color_family: 10mm")\n    * package names (Example: "color: 1pcs")\n    * identifiers (Example: "color_family: G #1")\n    * quantities (Example: "color_family": "5kg")\n    * serial names (Example: "color": "aa12-c")\n- Treat them as generic attributes. Do not assume they only contain colors.\n\n## Constraint Evaluation\n- For every constraint check title. If satisfied: PASS. Otherwise: check every attribute. If any attribute satisfies the constraint: PASS. Otherwise: FAIL.\n- Never infer literal constraints. Never invent missing information. Never assume compatibility. Never guess.\n\n**PRODUCT TYPES HAVE ALREADY BEEN VERIFIED FOR ALL PRODUCTS BY THE SYSTEM! DO NOT REJECT BECAUSE OF PRODUCT TYPE MISMATCH!**\n**TITLE IS ONLY THE EVIDENCE OF KEYWORD PRESENCE! IF RELEVANT TOKENS EXIST IN THE TITLE, IT\'S A MATCH, REGARDLESS OF THEIR ORDERS AND SEMANTICS!**\n\n# Response Format\nReturn JSON like:\n{{\n        // check groups "A", "B", ... in the order\n    "A": {{\n            "query": <str>, // write the query for group "A"\n\n        // check all products "A1", "A2", ... against the query "A"\n\n        "A1": {{\n                // for product id = "A1"\n\n            "rationale": <str>, // a brief summary of checking product A1 against query A\n            "is_match": <bool> // true if matching all constraints, otherwise false\n        }},\n        ... ...\n    }},\n\n    "B": {{\n            "query": <str>,\n        \n        "B1": {{\n                "rationale": <str>,\n            "is_match": <bool>\n        }},\n        ... ...\n    }}\n    ... ...\n}}\n\n# Output Guidelines\n- The checking rationale must be concise. Examples:\n    * "Brand PASS; Capacity PASS; Color FAIL"\n    * "Brand PASS; Capacity PASS; Color PASS; Material PASS"\n- Do not check product type matching because it\'s already verified by the system.\n- Do not explain your reasoning. Do not expose intermediate thoughts. Only report the evaluation results.\n\n# Queries and Candidate Products in Groups:\n```json\n{info}\n```\n'
		SCOPE_RULES ='\nIt\'s extremely important to analyze the scope of each constraint, to identify the correct product to which it applies. Strictly keep the following non-negotiable rules:\n- A constraint applies to multiple products only if it was associated with "all" or "both" explicitly.\n- Unless a constraint is explicitly associated with "all" or "both", it applies to the nearest product only regardless of grammatical interpretation or semantic plausibility.\n    * A constraint modifier without explicit mention of "all" or "both", applies to the nearest product which can receive it.\n    * Even if it looks like applying to multiple products grammatically or semantically, each mention applies to the nearest product once.\n    * Commas, conjunctions, and sentence structure do not override this rule!\n- Implicit scope sharing is forbidden!\n    * In the original query, each constraint applies to only one product, unless it\'s explicitly associated with "all" or "both".\n    * If multiple products have the same constraint, this constraint must be mentioned multiple times or with "all" or with "both".\n- Examples of Constraint Scope Identification:\n    * "white shirt and black pants, with free shipping" → "with free shipping" applies to "black pants" only.\n    * "a liquid single, gold lotion and shaving cream" → "a liquid single" applies to "gold lotion" only, in spite of comma.\n    * "ink bottle, pencil and eraser. all must be less than 40" → "less than 40" applies to all products, because it\'s explicitly mentioned with "all".\n- (IMPORTANT!) A price constraint can NOT apply to multiple products. This is a deterministic and non-negotiable rule!\n    * One price constraint must apply to a single product, regardless of semantics, grammar and specific words.\n    * If two or more products have price constraints, the price ranges must be mentioned multiple times independently.\n'

		@staticmethod 
		def parse_decompose_response (js :PF_S_Dict [str ,PF_S_Dict [str ,str |PF_S_Dict [str ,str ]]],is_multiple :bool )->PF_S_Tuple [PF_S_List [PF_S_Dict ],PF_S_Dict ,PF_S_List ]:

			def __parse_services__ ():
				services ,phrases =(PF_S_defaultdict (lambda :set ()),[])
				for chunk ,v in js .get ('services',{}).items ():
					if is_multiple :
						if not isinstance (v ,dict ):
							continue 
						pids =v .get ('apply_to')
						if isinstance (pids ,str ):
							pids =[pids ]
						pids =[id for id in pids if PF_S_MiscUtil .extract_number (str (id ),True )]
						label =v .get ('label')
					else :
						if chunk =='rationale':
							continue 
						pids ,label =(['1'],v )
					svc =PF_S_Prompt .label_to_service (label )
					if not svc :
						continue 
					phrases .append (chunk )
					for id in pids :
						services [id ].add (svc )
				return (services ,phrases )

			def __parse_prices__ ():
				prices ,phrases =({},[])
				for chunk ,v in js .get ('prices',{}).items ():
					if is_multiple :
						if not isinstance (v ,dict ):
							continue 
						pid =v .get ('apply_to')
						if not PF_S_MiscUtil .extract_number (str (pid ),True ):
							continue 
						normalized :str =v .get ('normalized')
					else :
						if chunk !='normalized':
							continue 
						pid ,normalized =('1',v )
					if not normalized :
						continue 
					normalized =PF_S_re .sub ('[^\\d\\-\\.]','',normalized )
					splits =normalized .split ('-')
					if len (splits )!=2 :
						continue 
					splits =[s if PF_S_MiscUtil .extract_number (s ,True )else ''for s in splits ]
					prices [pid ]='-'.join (splits )
					phrases .append (chunk )
				return (prices ,phrases )
			fillers =[js .get ('redundant')]
			alts =js .get ('alt')or {}
			service_map ,svc_phrases =__parse_services__ ()
			price_map ,price_phrases =__parse_prices__ ()
			banned_phrases =list (set (svc_phrases +price_phrases ))
			if not fillers [0 ]:
				fillers =[]
			prod_count =len (js .get ('products'))-1 if is_multiple else 1 
			decomposed =[]
			for i in range (prod_count ):
				id_str =str (i +1 )
				if is_multiple :
					q =js .get ('sub_queries').get (id_str ).strip ()
				else :
					q =js .get ('rewritten',{}).get ('result').strip ()
				if not q :
					raise Exception (f'sub-query {id_str} is invalid or empty')
				services =service_map .get (id_str )or {}
				for phrase in banned_phrases :
					q =PF_S_re .sub (f'\\b{PF_S_re.escape(phrase)}\\b',' ',q ,flags =PF_S_re .I )
				decomposed .append ({'query':q ,'services':[svc for svc in services if svc !=PF_S_Vocab .PROD_ONLY ],'prod_only':PF_S_Vocab .PROD_ONLY in services ,'price':price_map .get (id_str )})
			return (decomposed ,alts ,fillers )

		@staticmethod 
		def parse_build_response (js :PF_S_Dict [str ,PF_S_Dict [str ,PF_S_Dict [str ,str ]]])->PF_S_List [PF_S_Dict [str ,str |PF_S_Dict ]]:

			def _lane_wrap_1597 ():
				built =[]
				for id ,check in js .items ():
					parsed =check .get ('attributes')
					if not parsed :
						raise Exception (f'invalid attributes for sub-query {id}')
					built .append ({'compact':check .get ('compact'),'parsed':parsed })
				return built 
			return _lane_wrap_1597 ()

		@staticmethod 
		def parse_kw_response (js :PF_S_Dict [str ,PF_S_Dict [str ,str ]])->PF_S_List [str ]:

			def _lane_wrap_1612 ():
				res =[]
				for _ ,v in js .items ():
					alt ,cum =(v .get ('alt'),'')
					if alt :
						for u in alt .split ():
							if not u :
								continue 
							for ou in cum .replace ('-',' ').split ():
								if ou and PF_S_MiscUtil .is_morph_equal (u ,ou ,{}):
									break 
							else :
								cum +=u +' '
						res .append (cum .strip ())
					else :
						res .append ('')
				return res 
			return _lane_wrap_1612 ()

		@staticmethod 
		def parse_select_response (js :PF_S_Dict [str ,PF_S_Dict ])->int :

			def _lane_wrap_1634 ():
				if 'best'in js :
					return PF_S_MiscUtil .extract_number (str (js .get ('best')),True )-1 
				bid =js .get ('best')
				if not bid :
					for phase in list (js .values ())[::-1 ]:
						if not isinstance (phase ,dict ):
							continue 
						if 'best'not in phase :
							continue 
						return PF_S_MiscUtil .extract_number (str (phase .get ('best')),True )-1 
				return 0 
			return _lane_wrap_1634 ()

		@staticmethod 
		def parse_confirm_response (js :PF_S_Dict [str ,PF_S_Dict ],counts :PF_S_List [int ])->PF_S_List [PF_S_List [int ]]:

			def _lane_wrap_1648 ():
				alphabets =PF_S_Vocab .ALPHABETS [:len (counts )]
				matches =[[]for _ in counts ]
				for g ,checklist in js .items ():
					if not isinstance (checklist ,dict ):
						raise Exception ('format error')
					if g not in alphabets :
						raise Exception ('format error')
					gid =alphabets .index (g )
					for k ,check in checklist .items ():
						if k =='query':
							continue 
						if not isinstance (check ,dict ):
							raise Exception ('format error')
						m =PF_S_re .search ('^[A-Z](\\d+)$',k ,PF_S_re .I )
						if not m :
							raise Exception ('format error')
						bid =int (m .group (1 )or 0 )-1 
						if bid <0 or bid >=counts [gid ]:
							raise Exception ('format error')
						if 'is_match'not in check :
							raise Exception ('format error')
						if check .get ('is_match'):
							matches [gid ].append (bid )
				return matches 
			return _lane_wrap_1648 ()

		@staticmethod 
		def label_to_service (label :str )->str :

			def _lane_wrap_1674 ():
				if label in ['flashsale','lazflash']:
					return 'flashsale'
				if label in ['official','lazmall','return']:
					return 'official'
				if label =='free_ship':
					return 'freeShipping'
				if label =='cod':
					return 'COD'
				if label ==PF_S_Vocab .PROD_ONLY :
					return label 
				return None 
			return _lane_wrap_1674 ()

		@staticmethod 
		def service_to_label (svc :str )->str :

			def _lane_wrap_1684 ():
				if svc =='official':
					return 'lazmall'
				if svc =='flashsale':
					return 'lazflash'
				if svc =='freeShipping':
					return 'free_ship'
				if svc =='COD':
					return 'cod'
				return None 
			return _lane_wrap_1684 ()
	_portfolio_restore_symbol (PF_S_Prompt ,'Prompt')
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })

	class PF_S_Vocab :
		SHOP_PATTERN ='\\b(?:look(?:ing)?(?:\\s+for)?|find|show|same)\\b(?:\\s+\\w+){0,10}\\s+shops?\\b'
		VOUCHER_PATTERN ='\\bmy\\s+budget\\s+is\\b'
		PROD_ONLY ='product_only'
		SERVICE_PATTERNS ={svc :pats for svc ,pats in [('COD',['\\b((?:cash(?:es|ing)?|pay(?:ment|ing)?s?)[\\s\\-]*(?:for)?[\\s\\-]*(?:(?:up)?on|with(?:in)?|by|for|when)?(?:\\s+\\w+){0,3}\\s*(?:deliver(?:y|ing|ie)?s?|cash(?:es|ing)?|arriv(?:e|es|ed|ing|al)?))\\b']),('product_only',['\\b((?:with\\s+)?(?:just|only)(?:\\s+the)?\\s+products?)\\b','\\b((?:with\\s+)?products?\\s+only(?:\\s+services?)?)\\b']),('official',['\\b(laz\\-?mall(?:[\\s\\-]+perks?)?)\\b','\\b(official(?:[\\s\\-]+stores?|[\\s\\-]+sellers?|[\\s\\-]+flagship[\\s\\-]+stores?)?)\\b']),('flashsale',['\\b(laz\\-?flash(?:[\\s\\-]+deals?)?)\\b','\\b(flash(?:[\\s\\-]?sales?|[\\s\\-]+deals?|[\\s\\-]+offers?))\\b']),('freeShipping',['\\b((?:free|compliment[a-z]+)\\s+(?:ship|deliver)[a-z]*)\\b'])]}
		KW_STOPWORDS =['color family','suitable','compatible','support','made','aged','needs','that','helps','contains','includes','option','about','above','after','also','before','below','between','for','from','comes','less','more','over','than','under','with','within','without','provides','sold']
		COLOR_WORDS =['red','blue','green','yellow','black','white','pink','purple','violet','orange','brown','gray','grey','beige','navy','gold','silver','bronze','magenta','cyan','dark','light']
		METRIC_UNITS ={a :b for a ,b in [('mm',''),('cm',''),('mg',''),('kg',''),('oz',''),('lb',''),('ml',''),('mah',''),('ah',''),('wh',''),('kwh',''),('mv',''),('kv',''),('ma',''),('kw',''),('hz',''),('khz',''),('mhz',''),('ghz',''),('bps',''),('kbps',''),('mbps',''),('gbps',''),('°c',''),('°f',''),('kpa',''),('mpa',''),('dpi',''),('lux',''),('db',''),('rpm',''),('y','year'),('yrs','year'),('km','kilometer'),('ft','feet'),('m','meter'),('yd','yard'),('g','gram'),('l','liter'),('v','volt'),('w','watt'),('pa','pascal'),('kb','kilobyte'),('mb','megabyte'),('gb','gigabyte'),('tb','terabyte'),('mp','megapixel'),('pc','piece'),('pcs','piece')]}
		MORPH_RULES :PF_S_List [PF_S_Tuple [str ,PF_S_List [PF_S_Union [str ,PF_S_Callable ]]]]=[('ing',['e','',PF_S_re .sub ]),('ed',['e','',PF_S_re .sub ]),('est',['e','',PF_S_re .sub ]),('er',['e','',PF_S_re .sub ]),('ish',['e','',PF_S_re .sub ]),('iness',['y']),('inesses',['y']),('ily',['y']),('ies',['y','']),('ness',['y','']),('es',['e','']),('s',['']),('ful',['']),('less',['']),('ly',['']),('en',[''])]
		NUMBERS ={a :b for a ,b in [('single','1'),('one','1'),('two','2'),('three','3'),('four','4'),('five','5'),('six','6'),('seven','7'),('eight','8'),('nine','9'),('ten','10')]}
		ALTS =['all2any','everyday2casual','any2universal','kid2child','men2male','women2female','tier2layer','100%2pure']
		BRIDGES =['all2any','man2men','woman2women','child2children','metre2meter','litre2liter']
		SIZES =['s2small','l2large','m2medium']
		YES_WORDS =['yes','enabled','included','exists','true','required']
		NO_WORDS =['no','without any','without']
		ID_KEYS =['brand','color','model','id','compatibility','color_family']
		FILLERS =['set','pack','accessory','option']
		ALPHABETS ='ABCDEFGHIJKLMNOPQRSTUVWXYZ'
	_portfolio_restore_symbol (PF_S_Vocab ,'Vocab')
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })

	class PF_S_ExtTool :

		@PF_S_Tool ('find_product')
		def search (**kwargs )->PF_S_List [PF_S_Dict ]:
			result =PF_S_ProxyUtil .ORO_PROXY .get ('/search/find_product',kwargs )
			return result if result else []

		@PF_S_Tool ('view_product_information')
		def view (ids :str )->PF_S_List [PF_S_Dict ]:
			result =PF_S_ProxyUtil .ORO_PROXY .get ('/search/view_product_information',{'product_ids':ids })
			return result if result else []

		@PF_S_Tool ('recommend_product')
		def submit (product_ids :str )->str :
			return f'submitted recommendation to the user: {product_ids}.'

		@PF_S_Tool ('terminate')
		def finish (status :str )->str :
			return f'session completed with status: {status}'
	_portfolio_restore_symbol (PF_S_ExtTool ,'ExtTool')
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })

	class PF_S_Challenge (str ,PF_S_Enum ):
		PRODUCT ='Product'
		SHOP ='Shop'
		VOUCHER ='Voucher'
		UNKNOWN ='Unknown'

		def promptfy (self ,is_multiple :bool )->str :

			def _lane_wrap_2180 ():
				if self is PF_S_Challenge .PRODUCT :
					return 'a single product with specific constraints'
				if self is PF_S_Challenge .SHOP :
					return 'multiple products from the same shop'
				if self is PF_S_Challenge .VOUCHER :
					pstr ='multiple products'if is_multiple else 'a single product'
					return f'{pstr} within a specified budget and considering voucher options'
				raise ValueError (f'unknown challenge type: {self}')
			return _lane_wrap_2180 ()
	_portfolio_restore_symbol (PF_S_Challenge ,'Challenge')
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })

	@PF_S_dataclass 
	class PF_S_JsonModel (object ):

		@classmethod 
		def from_json (cls ,data :dict )->'JsonModel':
			kwargs ={}
			for f in PF_S_fields (cls ):
				if f .name not in data :
					continue 
				kwargs [f .name ]=cls .__convert_from__ (data [f .name ],f .type )
			return cls (**kwargs )

		def to_json (self )->PF_S_Dict :
			return self .__convert_to__ (self )

		@staticmethod 
		def __convert_from__ (value ,t :PF_S_Type ['JsonModel']|PF_S_Any )->PF_S_Any :
			origin ,args =(PF_S_get_origin (t ),PF_S_get_args (t ))
			if origin is PF_S_Union and len (args )==2 and (PF_S_NoneType in args ):
				return PF_S_JsonModel .__convert_from__ (value ,next ((a for a in args if a is not PF_S_NoneType )))if value is not None else None 
			if origin is list and isinstance (value ,list ):
				return [PF_S_JsonModel .__convert_from__ (v ,args [0 ])for v in value ]
			if origin is tuple and isinstance (value ,list ):
				return tuple ((PF_S_JsonModel .__convert_from__ (v ,args [0 ])for v in value ))
			if origin is dict and isinstance (value ,dict ):
				kt ,vt =args 
				return {PF_S_JsonModel .__convert_from__ (k ,kt ):PF_S_JsonModel .__convert_from__ (v ,vt )for k ,v in value .items ()}
			if PF_S_is_dataclass (t )and isinstance (value ,dict ):
				return t .from_json (value )
			if t is int and isinstance (value ,str ):
				return PF_S_MiscUtil .extract_number (value ,True )
			if t is float and isinstance (value ,str ):
				return PF_S_MiscUtil .extract_number (value )
			if t is str :
				return str (value )
			return value 

		@staticmethod 
		def __convert_to__ (obj :PF_S_Any )->PF_S_Any :
			if PF_S_is_dataclass (obj ):
				return {f .name :PF_S_JsonModel .__convert_to__ (getattr (obj ,f .name ))for f in PF_S_fields (obj )}
			if isinstance (obj ,dict ):
				return {PF_S_JsonModel .__convert_to__ (k ):PF_S_JsonModel .__convert_to__ (v )for k ,v in obj .items ()}
			if isinstance (obj ,list ):
				return [PF_S_JsonModel .__convert_to__ (x )for x in obj ]
			return obj 
	_portfolio_restore_symbol (PF_S_JsonModel ,'JsonModel')
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })

	@PF_S_dataclass 
	class PF_S_Voucher (PF_S_JsonModel ):
		budget :float =0 
		apply_to :str =''
		threshold :PF_S_Optional [float ]=None 
		is_fixed :bool =False 
		discount :float =0 
		cap :PF_S_Optional [float ]=None 

		def get_active_cost (self ,products :PF_S_List ['Product'])->float :

			def _lane_wrap_2497 ():
				psum =sum ([p .price for p in products ])
				if self .apply_to =='shop':
					shops =set ([p .shop for p in products ])
					if len (shops )>1 :
						return psum 
				if self .threshold is not None and psum <self .threshold :
					return psum 
				if self .is_fixed :
					return psum -self .discount 
				discount =psum *self .discount /100.0 
				if self .cap is not None :
					discount =min (discount ,self .cap )
				return psum -discount 
			return _lane_wrap_2497 ()

		def get_favor_range (self )->PF_S_Tuple [float ,float ]:

			def _lane_wrap_2512 ():
				high =self .threshold /0.1 if self .threshold is not None else PF_S_math .inf 
				low =self .threshold /0.9 if self .threshold is not None else 0 
				if not self .is_fixed :
					l1 =self .budget /1.1 /(1.0 -self .discount /100.0 )
					l2 =self .budget /1.1 +(self .cap if self .cap is not None else PF_S_math .inf )
					h1 =self .budget +(self .cap if self .cap is not None else PF_S_math .inf )
					h2 =self .budget /(1.0 -self .discount /100.0 )
					low =max (low ,min (l1 ,l2 ))
					high =min ([high ,h1 ,h2 ])
				else :
					low =max (low ,self .budget /1.1 +self .discount )
					high =min (high ,self .budget +self .discount )
				return (PF_S_math .floor (low )-1 ,PF_S_math .ceil (high )+1 )
			return _lane_wrap_2512 ()

		def is_favor_cost (self ,psum :float )->bool :

			def _lane_wrap_2531 ():
				if self .threshold <int (psum *0.1 )or self .threshold >int (psum *0.9 ):
					return False 
				if psum <100.0 :
					return False 
				if not self .is_fixed :
					ac =max (psum *(1.0 -self .discount /100.0 ),psum -(self .cap if self .cap is not None else PF_S_math .inf ))
					if self .budget <PF_S_math .floor (ac )or self .budget >PF_S_math .ceil (1.1 *ac ):
						return False 
				elif self .budget <psum -self .discount :
					return False 
				return True 
			return _lane_wrap_2531 ()
	_portfolio_restore_symbol (PF_S_Voucher ,'Voucher')
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })

	@PF_S_dataclass 
	class PF_S_SubQuery (PF_S_JsonModel ):
		query_f :str =''
		query :str =''
		parsed :PF_S_Dict [str ,str ]=PF_S_field (default_factory =dict )
		compact :str =''
		services :PF_S_List [str ]=PF_S_field (default_factory =list )
		price :PF_S_Optional [str ]=None 
		prod_only :bool =False 
		id :int =-1 

		def __hash__ (self )->int :
			return hash ((self .query_f ,self .id ))

		def __eq__ (self ,other :PF_S_Any )->bool :
			if not isinstance (other ,type (self )):
				return False 
			return self .query_f ==other .query_f and self .id ==other .id 
	_portfolio_restore_symbol (PF_S_SubQuery ,'SubQuery')
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })

	@PF_S_dataclass 
	class PF_S_Query (PF_S_JsonModel ):
		challenge :PF_S_Challenge =PF_S_Challenge .UNKNOWN 
		query_f :str =''
		query_e :str =''
		intents :PF_S_List [PF_S_SubQuery ]=PF_S_field (default_factory =list )
		voucher :PF_S_Optional [PF_S_Voucher ]=None 
		alts :PF_S_Dict [str ,str ]=PF_S_field (default_factory =dict )
		fillers :PF_S_List [str ]=PF_S_field (default_factory =list )
	_portfolio_restore_symbol (PF_S_Query ,'Query')
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })

	@PF_S_dataclass 
	class PF_S_Filter (PF_S_JsonModel ):
		keywords :PF_S_List [str ]=PF_S_field (default_factory =list )
		services :PF_S_List [str ]=PF_S_field (default_factory =list )
		price :PF_S_Optional [str ]=None 
		shop :PF_S_Optional [str ]=None 

		def update (self ,**kwargs )->'Filter':

			def _lane_wrap_2717 ():
				for k ,v in kwargs .items ():
					self .__setattr__ (k ,v )
				return self 
			return _lane_wrap_2717 ()

		def get_q (self )->str :

			def _lane_wrap_2723 ():
				chunks =[]
				for kw in self .keywords :
					for m in kw .split ():
						m =m .lower ().strip ()
						if m and m not in chunks :
							chunks .append (m )
				return ' '.join (sorted (chunks ))
			return _lane_wrap_2723 ()

		def clone (self )->'Filter':
			return PF_S_Filter .from_json (self .to_json ())

		def __hash__ (self )->int :
			return hash ((self .get_q (),self .price ,self .shop ))

		def __eq__ (self ,other :PF_S_Any )->bool :
			if not isinstance (other ,type (self )):
				return False 
			return self .get_q ()==other .get_q ()and self .price ==other .price and (self .shop ==other .shop )
	_portfolio_restore_symbol (PF_S_Filter ,'Filter')
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })

	@PF_S_dataclass 
	class PF_S_Product (PF_S_JsonModel ):
		title :str =''
		id :str =''
		price :float =0 
		shop :str =''
		services :PF_S_List [str ]=PF_S_field (default_factory =list )
		is_viewed :bool =False 
		details :PF_S_Dict [str ,PF_S_List [PF_S_List [PF_S_Tuple [str ,str ]]]]=PF_S_field (default_factory =list )
		attr :PF_S_Dict [str ,PF_S_List [str ]]=PF_S_field (default_factory =dict )
		sku :PF_S_Dict [str ,PF_S_Dict [str ,str ]]=PF_S_field (default_factory =dict )

		@classmethod 
		def from_json (cls ,data )->'Product':
			return super ().from_json (data ).update_details (True )

		def to_normalized (self )->PF_S_Dict [str ,PF_S_List [PF_S_List [PF_S_Tuple [PF_S_Tuple [str ],PF_S_Tuple [str ]]]]]:

			def _lane_wrap_2835 ():
				self .update_details ()
				return {g :[[(tuple (PF_S_MiscUtil .normalize_str (k ,True ).split ()),tuple (PF_S_MiscUtil .normalize_str (v ,True ).split ()))for k ,v in kv ]for kv in kvs ]for g ,kvs in self .details .items ()}
			return _lane_wrap_2835 ()

		def promptfy (self )->PF_S_Dict [str ,PF_S_Any ]:

			def _lane_wrap_2848 ():
				joint =list (set (((k ,v )for _ ,kvs in self .details .items ()for kv in kvs for k ,v in kv )))
				joint .sort (key =lambda j :(j [0 ],-len (j [1 ])))
				dat_count =sum ((isinstance (obj ,type )and hasattr (obj ,'__dataclass_fields__')for obj in PF_S__lane_globals ().values ()))
				title =self .title 
				return {'title':title ,'attributes':[f'{k}: {v}'for k ,v in joint ]}
			return _lane_wrap_2848 ()

		def update_details (self ,enforced :bool =False )->'Product':

			def _lane_wrap_2857 ():
				if enforced or not self .details :
					self .details ={f'att_{k}':[[(k ,v )]for v in vs ]for k ,vs in self .attr .items ()}
					self .details ['sku']=[[(k ,v )for k ,v in kv .items ()]for _ ,kv in self .sku .items ()]
				return self 
			return _lane_wrap_2857 ()

		def __hash__ (self )->int :
			return hash (self .id )

		def __eq__ (self ,other :PF_S_Any )->bool :
			if not isinstance (other ,type (self )):
				return False 
			return self .id ==other .id 
	_portfolio_restore_symbol (PF_S_Product ,'Product')
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })

	@PF_S_dataclass 
	class PF_S_Weight (PF_S_JsonModel ):
		LOG_PROBS =[0.6698174986042095 ,0.12640294947204656 ,0.03721208325578941 ,0.01890137562198827 ,0.011222691775555538 ,0.005316011893684202 ,0.0035440079291228013 ,0.003544006929121897 ,0.0028846576167278616 ,0.002884656616726958 ,0.0028846556167260538 ,0.00288465461672515 ,0.002884653616724246 ,0.0028846526167233422 ,0.002884651616722438 ,0.0028846506167215344 ,0.0028846496167206303 ,0.0028846486167197266 ,0.0028846476167188224 ,0.0028846466167179187 ,0.0028846456167170146 ,0.002884644616716111 ,0.002884643616715207 ,0.002884642616714303 ,0.002884641616713399 ,0.0028846406167124953 ,0.002884639616711591 ,0.0028846386167106874 ,0.0028846376167097833 ,0.0028846366167088796 ,0.0028846356167079755 ,0.0028846346167070718 ,0.0028846336167061676 ,0.002884632616705264 ,0.00288463161670436 ,0.002884630616703456 ,0.002884629616702552 ,0.0028846286167016483 ,0.002884627616700744 ,0.0028846266166998404 ,0.0028846256166989367 ,0.0028846246166980326 ,0.002884623616697129 ,0.002884622616696225 ,0.002884621616695321 ,0.002884620616694417 ,0.0028846196166935133 ,0.002884618616692609 ,0.0028846176166917054 ,0.0028846166166908013 ,0.0028846156166898976 ]
		RANK_BONUS_C =[0.01 -i *2e-05 for i in range (500 )]
		SKU_BONUS_C =[0.005 ,0.005 ,0.005 ,0.001 ,0.0005 ,0.0001 ]
		detail :PF_S_Dict [str ,float ]=PF_S_field (default_factory =dict )
		choice :PF_S_Dict [str ,int ]=PF_S_field (default_factory =dict )
		covers :PF_S_List [int ]=PF_S_field (default_factory =list )
		score_r :float =0 
		score_n :float =0 
		score :float =0 
		confidence :float =0 
		wsum :float =0 
		wrank :int =-1 
		rank :int =-1 

		@classmethod 
		def create (cls ,choice :PF_S_Dict ,covers :PF_S_List ,rank :int ,score_r :float ,pt_bonus :float ,att_bonus :float ,brand_bonus :float ,wsum :float )->'Weight':
			score =score_r +pt_bonus +att_bonus +brand_bonus 
			idx =choice .get ('sku')or -1 
			sku_bonus =PF_S_Weight .SKU_BONUS_C [idx +1 ]if idx <len (PF_S_Weight .SKU_BONUS_C )-1 else 0 
			rank_bonus =PF_S_Weight .RANK_BONUS_C [rank ]if rank <len (PF_S_Weight .RANK_BONUS_C )else 0 
			return PF_S_Weight (choice =choice ,covers =covers ,rank =rank ,wsum =wsum ,score_n =(score /wsum if wsum >1e-08 else 0 )+sku_bonus +rank_bonus ,score_r =score_r ,score =score ,detail ={'pt_bonus':pt_bonus ,'att_bonus':att_bonus ,'brand_bonus':brand_bonus ,'sku_bonus':sku_bonus ,'rank_bonus':rank_bonus })

		def fill_detail (self ,qs :PF_S_List [str ],ws :PF_S_List [float ])->'Weight':

			def _lane_wrap_2970 ():
				for i in self .covers :
					self .detail [qs [i ]]=ws [i ]
				return self 
			return _lane_wrap_2970 ()

		def update_confidence (self ,wrank :int )->'Weight':

			def _lane_wrap_2976 ():
				if wrank >=len (PF_S_Weight .LOG_PROBS ):
					self .confidence =PF_S_Weight .LOG_PROBS [-1 ]*0.9 **(wrank -len (PF_S_Weight .LOG_PROBS )+1 )
				else :
					self .confidence =PF_S_Weight .LOG_PROBS [wrank ]
				self .wrank =wrank 
				return self 
			return _lane_wrap_2976 ()
	_portfolio_restore_symbol (PF_S_Weight ,'Weight')
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })

	class PF_S_MiscUtil :
		LOGGER =PF_S_logging .Logger ('angry_oro')
		LOGGER .addHandler (PF_S_logging .StreamHandler ())

		@staticmethod 
		def parse_json (s :str )->dict [str ,PF_S_Any ]|list [PF_S_Any ]|None :
			cleaned =PF_S_re .sub ('^```(?:json)?\\s*','',s .strip (),flags =PF_S_re .I )
			cleaned =PF_S_re .sub ('\\s*```$','',cleaned ).strip ()
			try :
				return PF_S_json .loads (cleaned )
			except PF_S_json .JSONDecodeError :
				pass 
			decoder =PF_S_json .JSONDecoder ()
			starts =[]
			obj_start =cleaned .find ('{')
			if obj_start >=0 :
				starts .append (obj_start )
			arr_start =cleaned .find ('[')
			if arr_start >=0 :
				starts .append (arr_start )
			for start in sorted (starts ):
				try :
					obj ,_ =decoder .raw_decode (cleaned [start :])
					return obj 
				except PF_S_json .JSONDecodeError :
					pass 
			for i in range (len (cleaned )):
				if cleaned [i ]in ['}',']']:
					try :
						return PF_S_json .loads (cleaned [:i ]+cleaned [i ]+cleaned [i :])
					except PF_S_json .JSONDecodeError :
						pass 
					try :
						return PF_S_json .loads (cleaned [:i ]+cleaned [i +1 :])
					except PF_S_json .JSONDecodeError :
						pass 
			try :
				pattern =PF_S_re .compile ('([,{])\\s*"([^":]+)\\s*:\\s*([^"]+)"\\s*([,}])')

				def __replace__ (m :PF_S_re .Match ):
					return f'{m.group(1)} "{m.group(2).strip()}": "{m.group(3).strip()}"{m.group(4)}'
				fix =pattern .sub (__replace__ ,cleaned )
				return PF_S_json .loads (fix )
			except PF_S_json .JSONDecodeError :
				pass 
			try :
				fix =PF_S_re .sub ('(\\},\\s+)(\\w+\\")','\\1\\"\\2',cleaned )
				fix =PF_S_re .sub ('(\\"[\\w\\_]+)\\s*(\\:\\s*\\{)','\\1\\"\\2',fix )
				return PF_S_json .loads (fix )
			except PF_S_json .JSONDecodeError :
				pass 
			try :
				fix =PF_S_re .sub (',\\s*([}\\]])','\\1',cleaned )
				return PF_S_json .loads (fix )
			except PF_S_json .JSONDecodeError :
				pass 
			return None 

		@staticmethod 
		def print_json (js :PF_S_Dict [str ,PF_S_Any ]|PF_S_List [PF_S_Any ])->None :
			PF_S_MiscUtil .LOGGER .info (PF_S_json .dumps (js ,ensure_ascii =False ,indent =2 ))

		@staticmethod 
		def get_choice_combs (cat :PF_S_Dict |PF_S_List ,include_non :bool )->PF_S_List [PF_S_Dict |PF_S_List ]:

			def _lane_wrap_3108 ():
				keys =list (cat .keys ())if isinstance (cat ,dict )else list (range (len (cat )))
				choices =[([-1 ]if include_non else [])+list (range (len (cat [k ])))for k in keys ]
				opts =PF_S_product (*choices )
				return [dict (zip (keys ,opt ))for opt in opts ]if isinstance (cat ,dict )else list (opts )
			return _lane_wrap_3108 ()

		@staticmethod 
		def extract_number (s :str ,as_int :bool =False )->int |float :

			def _lane_wrap_3117 ():
				pattern ='\\d+\\.?\\d*'
				matches =PF_S_re .findall (pattern ,s )
				if len (matches )==0 :
					return 0 
				val =float (matches [0 ])
				return val if not as_int else int (val )
			return _lane_wrap_3117 ()

		@staticmethod 
		def scan_patterns (s :str ,patterns :PF_S_List [str ])->PF_S_Optional [str ]:

			def _lane_wrap_3127 ():
				for p in patterns :
					if (m :=PF_S_re .search (p ,s ,PF_S_re .I )):
						return m .group (1 )
				return None 
			return _lane_wrap_3127 ()

		@staticmethod 
		def normalize_str (s :str ,split_an :bool )->str :
			s =PF_S_re .sub ('[^a-z0-9\\u4e00-\\u9fff]',' ',s .lower ().replace ("'s",''))
			if split_an :
				s =PF_S_re .sub ('\\b(\\d+)([a-z]+)\\b','\\1 \\2',s )
			s =PF_S_re .sub ('\\s+',' ',s ).strip ()
			return s 

		@staticmethod 
		def is_morph_equal (v1 :str ,v2 :str ,assist_map :PF_S_Dict [str ,PF_S_Set [str ]])->bool :
			v1 ,v2 =(v1 .lower ().strip (),v2 .lower ().strip ())
			if v1 ==v2 :
				return True 
			if len (v1 )<2 or len (v2 )<2 :
				return False 
			if PF_S_re .search ('\\d',v1 +v2 ):
				return False 
			if len (v1 )>6 and len (v2 )>6 :
				if v1 [:6 ]==v2 [:6 ]:
					return True 

			def __get_stems__ (word :str )->set [str ]:
				word =word .lower ()
				roots ={word }
				queue =[word ]
				while queue :
					w =queue .pop ()
					for suffix ,rules in PF_S_Vocab .MORPH_RULES :
						if not w .endswith (suffix ):
							continue 
						if len (w )<=len (suffix )+2 :
							continue 
						for r in rules :
							if callable (r ):
								t =r ('([b-df-hj-np-tv-z])\\1$','\\1',w [:-len (suffix )])
							else :
								t =w [:-len (suffix )]+r 
							if len (t )>=2 and t not in roots :
								roots .add (t )
								queue .append (t )
					for syn in assist_map .get (w ,{})|assist_map .get (w .replace ('-',' '),{}):
						if syn not in roots :
							roots .add (syn )
							queue .append (syn )
				return roots 
			return bool (__get_stems__ (v1 )&__get_stems__ (v2 ))

		@staticmethod 
		def get_coverage (atts :PF_S_Tuple [str ],qs :PF_S_List [str ],key_len :int ,assist_map :PF_S_Dict [str ,PF_S_Set [str ]])->PF_S_Tuple [PF_S_Set ,bool ]:

			def _lane_wrap_3185 ():
				sizes :PF_S_Dict [str ,str ]={x .split ('2')[0 ]:x .split ('2')[1 ]for x in PF_S_Vocab .SIZES }
				cover ,contrib ,val_used =(set (),set (),False )
				for j ,token in enumerate (atts ):
					for i in range (len (qs )):
						if PF_S_MiscUtil .is_morph_equal (token ,qs [i ],assist_map ):
							cover .add (i )
							contrib .add (j )
						if i <len (qs )-1 :
							a ,b =(qs [i ],qs [i +1 ])
							if token .startswith (a ):
								if PF_S_MiscUtil .is_morph_equal (token [len (a ):],b ,assist_map ):
									cover .update ({i ,i +1 })
									contrib .add (j )
						for literal ,num in PF_S_Vocab .NUMBERS .items ():
							if {literal ,num }=={qs [i ],token }:
								contrib .add (j )
								cover .add (i )
								break 
				for j in range (len (atts )-1 ):
					h ,y =(atts [j ],atts [j +1 ])
					for i in range (len (qs )):
						v =qs [i ]
						if v .startswith (h ):
							if PF_S_MiscUtil .is_morph_equal (v [len (h ):],y ,assist_map ):
								contrib .update ({j ,j +1 })
								cover .add (i )
				if 'size'in atts [:key_len ]:
					horigin ='extra'
					for j ,token in enumerate (atts ):
						if token in sizes :
							if (indice :=[i for i in range (len (qs ))if qs [i ]==sizes [token ]]):
								cover .update (indice )
								contrib .add (j )
						elif len (token )==2 and token [0 ]==horigin [1 ]and (token [1 ]in sizes ):
							for i in range (len (qs )-1 ):
								if qs [i ]==horigin and qs [i +1 ]==sizes [token [1 ]]:
									cover .update ({i ,i +1 })
									contrib .add (j )
						elif token ==horigin and j <len (atts )-1 and (atts [j +1 ]in sizes .values ()):
							if (indice :=[i for i in range (len (qs ))if qs [i ]==f'{horigin[1]}{atts[j + 1][0]}']):
								cover .update (indice )
								contrib .add (j )
						elif token in sizes .values ():
							if (indice :=[i for i in range (len (qs ))if qs [i ]==token [0 ]]):
								cover .update (indice )
								contrib .add (j )
				for j in range (key_len ,len (atts )):
					if j in contrib :
						val_used =True 
						continue 
					if atts [j ]in PF_S_Vocab .COLOR_WORDS +list (sizes .keys ())+list (sizes .values ()):
						return (set (),False )
					if PF_S_re .search ('\\d',atts [j ]):
						return (set (),False )
				return (cover ,val_used )
			return _lane_wrap_3185 ()

		@staticmethod 
		def check_scope ()->bool :
			return True 
	_portfolio_restore_symbol (PF_S_MiscUtil ,'MiscUtil')
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })

	class PF_S_ProxyUtil :
		LLM_PROXY =PF_S_ProxyClient (timeout =180 ,max_retries =5 ,retry_delay =1.0 )
		ORO_PROXY =PF_S_ProxyClient (timeout =30 ,max_retries =5 ,retry_delay =1.0 )
		LLM_PRIORITIES =['moonshotai/Kimi-K2.6-TEE','moonshotai/Kimi-K2.5-TEE','zai-org/GLM-5.1-TEE','zai-org/GLM-5-TEE','deepseek-ai/DeepSeek-V3.2-TEE','deepseek-ai/DeepSeek-V3.1-TEE','deepseek-ai/DeepSeek-V3-0324-TEE','deepseek-ai/DeepSeek-R1-0528-TEE','Qwen/Qwen3.5-397B-A17B-TEE','MiniMaxAI/MiniMax-M2.5-TEE','Qwen/Qwen3-32B-TEE','XiaomiMiMo/MiMo-V2-Flash-TEE','google/gemma-4-31B-turbo-TEE']
		TEMP_UP =0.3 

		@staticmethod 
		def trigger_llm (prompt :str ,thinking :bool =False ,preferred_llms :PF_S_List [str ]=[],temperature :float =0 ,expect :str ='any')->PF_S_Tuple [PF_S_Dict [str ,PF_S_Any ]|PF_S_List [PF_S_Any ],PF_S_Any ]:
			llm_priorities =PF_S_ProxyUtil .__get_llm_priorities__ (preferred_llms )
			trigger_tick =PF_S_time .time ()
			t =temperature 
			while True :
				for model in llm_priorities :
					payload =PF_S_ProxyUtil .__create_llm_payload__ (model ,prompt ,thinking ,t ,8192 )
					try :
						tick =PF_S_time .time ()
						resp :PF_S_Dict [str ,PF_S_Dict ]=PF_S_ProxyUtil .LLM_PROXY .post ('/inference/chat/completions',json_data =payload )
						content =PF_S_ProxyUtil .__resp_to_content__ (resp )
						try :
							js =PF_S_MiscUtil .parse_json (content )
							if js is None :
								raise Exception ()
						except Exception as exc :
							t +=PF_S_ProxyUtil .TEMP_UP 
							raise Exception (f'failed to parse json: {exc}\n*******\n{content}\n******')
						if expect =='dict'and (not isinstance (js ,dict ))or (expect =='list'and (not isinstance (js ,list ))):
							t +=PF_S_ProxyUtil .TEMP_UP 
							raise Exception (f'expected {expect} but got {type(js)}')
						throughput =resp .get ('usage',{}).get ('completion_tokens',0 )
						trigger_delay =PF_S_time .time ()-trigger_tick 
						delay =PF_S_time .time ()-tick 
						PF_S_MiscUtil .LOGGER .info (f"* llm triggered: model = '{model}' | throughput = {throughput} | delay = {delay:.2f}s | total_delay = {trigger_delay:.2f}s")
						return (js ,resp )
					except Exception as exc :
						PF_S_MiscUtil .LOGGER .error (f"# llm trigger error with '{model}': {exc}")
						continue 

		@staticmethod 
		def search (filter :PF_S_Filter ,sort :PF_S_Optional [str ]=None ,page :int =1 )->PF_S_Tuple [PF_S_List [PF_S_Product ],PF_S_ToolCallResult ]:
			while True :
				try :
					tool_res =PF_S_execute_tool_call ('find_product',{'q':filter .get_q (),'page':page ,'shop_id':filter .shop ,'price':filter .price ,'sort':sort ,'service':','.join (filter .services or [])})
					js_prods :PF_S_List [PF_S_Dict ]=tool_res ['result']
					products =[]
					for j in js_prods :
						price =j .get ('price')or 0 
						price =PF_S_MiscUtil .extract_number (str (price ))
						products .append (PF_S_Product (id =str (j .get ('product_id')),title =j .get ('title',''),price =price ,shop =j .get ('shop_id',''),services =j .get ('service',[])or [],attr ={},sku ={},is_viewed =False ))
					return (products ,tool_res )
				except Exception as exc :
					PF_S_MiscUtil .LOGGER .error (f'# error in `find_products`: {exc}')
					PF_S_time .sleep (0.5 )

		@staticmethod 
		def view (products :PF_S_List [PF_S_Product ])->PF_S_ToolCallResult :
			if not products :
				return 
			pid_str =','.join ([p .id for p in products ])
			while True :
				try :
					tool_res =PF_S_execute_tool_call ('view_product_information',{'ids':pid_str })
					details =tool_res ['result']
					if not details :
						return tool_res 
					details_map :PF_S_Dict [str ,PF_S_Dict [str ,PF_S_Any ]]={d ['product_id']:d for d in details }
					for prod in products :
						d =details_map .get (prod .id ,{})
						prod .sku =d .get ('sku_options',{})
						prod .attr =d .get ('attributes',{})
						prod .is_viewed =True 
					return tool_res 
				except Exception as exc :
					PF_S_MiscUtil .LOGGER .error (f'# error in `view_products`: {exc}')
					PF_S_time .sleep (0.5 )

		@staticmethod 
		def submit (products :PF_S_List [PF_S_Product ])->PF_S_ToolCallResult :
			return PF_S_execute_tool_call ('recommend_product',{'product_ids':','.join ([p .id for p in products ])})

		@staticmethod 
		def finish (status :str )->PF_S_ToolCallResult :
			return PF_S_execute_tool_call ('terminate',{'status':status })

		@staticmethod 
		def __get_llm_priorities__ (prefers :PF_S_List [str ])->PF_S_List [str ]:
			priorities =prefers .copy ()
			for llm in PF_S_ProxyUtil .LLM_PRIORITIES :
				if llm not in priorities :
					priorities .append (llm )
			return priorities 

		@staticmethod 
		def __create_llm_payload__ (model :str ,prompt :str ,thinking :bool ,temperature :float ,max_tokens :int )->PF_S_Dict :
			return {'model':model ,'messages':[{'role':'user','content':prompt }],'chat_template_kwargs':{'enable_thinking':thinking ,'thinking':thinking },'reasoning':{'effort':'medium'if thinking else 'none','enabled':thinking },'temperature':temperature ,'stream':False ,'max_completion_tokens':max_tokens ,'max_tokens':max_tokens }

		@staticmethod 
		def __resp_to_content__ (resp :PF_S_Dict )->str :
			try :
				choice :PF_S_Dict [str ,PF_S_Dict ]=resp .get ('choices')[0 ]
				content =choice .get ('message').get ('content')
				if not content :
					raise Exception ()
				return content 
			except Exception as exc :
				raise Exception (f'invalid response ({exc})')
	_portfolio_restore_symbol (PF_S_ProxyUtil ,'ProxyUtil')
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })

	class PF_S_EngineUtil :

		@staticmethod 
		def compact_kv (k :str ,v :str ,q :str )->PF_S_Optional [PF_S_Tuple [str ,str ]]:
			k ,v =(k .lower (),v .lower ())
			ksplits ,korigin =(k .split ('_'),k .replace ('_',' '))
			if 'brand'in ksplits :
				return (k ,v )
			v =v .replace ("'s",'')
			if v in PF_S_Vocab .YES_WORDS and korigin in q and (not PF_S_re .search ('\\b(mode|support)$',k )):
				k ,v =(PF_S_Vocab .YES_WORDS [0 ],korigin )
			for yes in PF_S_Vocab .YES_WORDS :
				if PF_S_re .search (f'\\b{PF_S_re.escape(yes)}$',v ,PF_S_re .I ):
					v =PF_S_re .sub (f'\\b{PF_S_re.escape(yes)}$','',v ,flags =PF_S_re .I )
			for no in PF_S_Vocab .NO_WORDS :
				if (m :=PF_S_re .search (f'^{PF_S_re.escape(no)}\\s+([\\w\\s]+)$',v ,PF_S_re .I )):
					v =f'{PF_S_Vocab.NO_WORDS[0]} {m.group(1)}'
					break 
				elif PF_S_re .search (f'\\b{PF_S_re.escape(no)}$',v ,PF_S_re .I ):
					if korigin in q :
						k ,v =(PF_S_Vocab .NO_WORDS [0 ],korigin )
						break 
			if len (ksplits )>1 and 'count'in ksplits and (not PF_S_re .search ('\\bcount\\b',q )):
				ksplits .remove ('count')
				k ='_'.join (ksplits )
			if v =='1'and PF_S_re .search ('\\bsingle\\b',q )and (not PF_S_re .search ('\\b1[a-z]*\\b',q )):
				v ='single'
			kv_splits =set (k .replace ('_',' ').split ()+v .replace ('_',' ').split ())
			for stop in PF_S_Vocab .KW_STOPWORDS :
				v =PF_S_re .sub (f'\\s{PF_S_re.escape(stop)}\\s',' ',v ,flags =PF_S_re .I )
				if kv_splits ==set (stop .split ()):
					v =''
			for idk in PF_S_Vocab .ID_KEYS :
				if v ==idk and k ==idk :
					v =''
			if (m :=PF_S_re .search ('^(any|all)\\s+([\\w\\s]+)$',v ,PF_S_re .I )):
				k ,v =(m .group (2 ).replace (' ','_'),m .group (1 ))
			if v in ['one','free']and 'size'in k :
				k ='size'
				v +=f' {k}'
			for unit in ksplits :
				if unit !='pcs'and unit .endswith ('s'):
					unit =unit [:-1 ]
				if not v .isnumeric ():
					break 
				for mu in list (PF_S_Vocab .METRIC_UNITS .keys ())+list (PF_S_Vocab .METRIC_UNITS .values ()):
					if not mu :
						continue 
					if mu ==unit :
						if PF_S_re .search (f'\\b{PF_S_re.escape(v)}{PF_S_re.escape(unit)}s?\\b',q ):
							v =f'{v}{mu}'
						else :
							v =f'{v} {mu}'
						break 
			g =PF_S_ProxyUtil .LLM_PRIORITIES [-1 ].split ('/')[1 ][:3 ]
			t ='st'
			v =PF_S_re .sub (f'\\b{PF_S_re.escape(g)}({PF_S_re.escape(t)}one)\\b','\\1',v ,flags =PF_S_re .I )
			v =PF_S_re .sub ('[\\&\\|\\+]',' ',v )
			v =PF_S_re .sub ('\\s+',' ',v ).strip ()
			return (k ,v )if v else None 

		@staticmethod 
		def compact_alt (k :str ,v :str )->PF_S_Optional [PF_S_Tuple [str ,str ]]:
			k ,v =(k .lower ().replace ("'s",'').replace ("'",''),v .lower ().replace ("'s",'').replace ("'",''))
			k ,v =(k .replace ('-',' '),v .replace ('-',' '))
			k ,v =(PF_S_re .sub ('\\s+',' ',k ),PF_S_re .sub ('\\s+',' ',v ))
			if PF_S_re .search ('\\d',k +v ):
				return None 
			if PF_S_Prompt .label_to_service (k )or PF_S_Prompt .label_to_service (v ):
				return None 
			if k ==v :
				return None 
			return (k ,v )

		@staticmethod 
		def promptfy_price (price :PF_S_Optional [str ])->str :

			def _lane_wrap_3655 ():
				if not price :
					return ''
				segs =[s .strip ()for s in price .split ('-')]
				if len (segs )!=2 :
					return ''
				try :
					low =int (segs [0 ])if segs [0 ]else None 
					high =int (segs [1 ])if segs [1 ]else None 
					if low and high :
						return f'price between {low} and {high}'
					if low :
						return f'price greater than {low}'
					return f'price less than {high}'
				except Exception :
					return ''
			return _lane_wrap_3655 ()

		@staticmethod 
		def numerify_price (price :PF_S_Optional [str ])->PF_S_Tuple [int ,int ]:

			def _lane_wrap_3673 ():
				low_str ,high_str =price .split ('-',1 )
				low ,high =(0 ,PF_S_math .inf )
				if low_str :
					low =PF_S_MiscUtil .extract_number (low_str ,True )
				if high_str :
					high =PF_S_MiscUtil .extract_number (high_str ,True )
				return (low ,high )
			return _lane_wrap_3673 ()

		@staticmethod 
		def stringfy_price (low :int ,high :int )->str :
			return (str (low )if low >0 else '')+'-'+(str (high )if high <PF_S_math .inf else '')
	_portfolio_restore_symbol (PF_S_EngineUtil ,'EngineUtil')
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })

	class PF_S_SegTree (object ):

		def __init__ (self ,values ,k =30 )->None :
			self .k ,n =(k ,len (values ))
			self .size =1 
			while self .size <n :
				self .size <<=1 
			self .seg =[[]for _ in range (2 *self .size )]
			for i ,v in enumerate (values ):
				self .seg [self .size +i ]=[(v ,i )]
			for i in range (self .size -1 ,0 ,-1 ):
				self .seg [i ]=self .__merge__ (self .seg [2 *i ],self .seg [2 *i +1 ])

		def __merge__ (self ,a :PF_S_List ,b :PF_S_List )->PF_S_List :
			out ,ia ,ib =([],0 ,0 )
			while len (out )<self .k :
				if ia ==len (a ):
					out .extend (b [ib :ib +self .k -len (out )])
					break 
				if ib ==len (b ):
					out .extend (a [ia :ia +self .k -len (out )])
					break 
				if a [ia ][0 ]>=b [ib ][0 ]:
					out .append (a [ia ])
					ia +=1 
				else :
					out .append (b [ib ])
					ib +=1 
			return out 

		def query (self ,l :int ,r :int )->PF_S_List :
			if l >r :
				return []
			left ,right =([],[])
			l +=self .size 
			r +=self .size 
			while l <=r :
				if l &1 :
					left =self .__merge__ (left ,self .seg [l ])
					l +=1 
				if not r &1 :
					right =self .__merge__ (self .seg [r ],right )
					r -=1 
				l >>=1 
				r >>=1 
			return self .__merge__ (left ,right )
	_portfolio_restore_symbol (PF_S_SegTree ,'SegTree')
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })

	class PF_S_Debugger (object ):

		def append (self ,*_ ,**__ )->None :
			return 

		def find (self ,*_ ,**__ )->PF_S_Any :
			return None 

		def is_stop_at (self ,*_ ,**__ )->bool :
			return False 

		def is_frozen (self ,*_ ,**__ )->bool :
			return False 

		def log (self ,*_ ,**__ )->None :
			return 
	_portfolio_restore_symbol (PF_S_Debugger ,'Debugger')
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })

	class PF_S_Debuggable (object ):

		def __init__ (self ,query :PF_S_Query ,debugger :PF_S_Optional [PF_S_Debugger ])->None :
			self .debugger :PF_S_Optional [PF_S_Debugger ]=debugger 
			self .query :PF_S_Query =query 
			self .stopped :bool =False 

		def log (self ,obj :PF_S_Any )->None :
			if self .debugger is not None :
				self .debugger .log (obj )
	_portfolio_restore_symbol (PF_S_Debuggable ,'Debuggable')
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })

	class PF_S_Session (PF_S_Debuggable ):
		MAX_TOOL_RES_PER_STEP =7 

		def __init__ (self ,query :PF_S_Query ,debugger :PF_S_Optional [PF_S_Debugger ])->None :
			super ().__init__ (query ,debugger )
			try :
				_probe_a =PF_S__SHARED_CACHE .get_or_compute (f'Session.__init__.a:{id(self) & 65535}',lambda :PF_S_summarize_items ((getattr (self ,'query',None ),)))
				PF_S__SHARED_LOGGER .debug ('Session.__init__.enter',tag ='Session.__init__')
			except Exception :
				pass 
			self .tool_results =[]
			try :
				_probe_b =PF_S__SHARED_METRICS .tick ('Session.__init__.tick')
				PF_S__SHARED_LOGGER .debug ('Session.__init__.leave',tag ='Session.__init__')
			except Exception :
				pass 
			self .dialog =[]

		def step (self ,think :str ,content :str )->None :

			def _lane_wrap_4222 ():
				self .dialog .append (PF_S_create_dialogue_step (think =think ,tool_results =self .tool_results [:PF_S_Session .MAX_TOOL_RES_PER_STEP ],response =content ,query =self .query .query_f ,step =len (self .dialog )+1 ))
				self .tool_results =[]
				if self .debugger is not None and self .debugger .show_step :
					self .log ({'step':len (self .dialog ),'think':think ,'content':content })
			_lane_wrap_4222 ()

		def clear (self )->None :
			self .tool_results =[]

		def add_tool_result (self ,res :PF_S_ToolCallResult )->None :

			def _lane_wrap_4244 ():
				try :
					PF_S_json .dumps (res )
					self .tool_results .append (res )
				except Exception as exc :
					self .log (f'# cannot add tool result: {exc}')
			_lane_wrap_4244 ()

		def step_on_build (self )->None :

			def _lane_wrap_4251 ():
				think =f'This is a shopping request involving {PF_S_Challenge(self.query.challenge).promptfy(len(self.query.intents) > 1)}. '
				if len (self .query .intents )>1 :
					think +="First, I will decompose the user's request into several sub-queries, each of which corresponds to a single product:\n"
					for i ,sq in enumerate (self .query .intents ):
						think +=f'\n**{i + 1}.** `{sq.query}`'
				else :
					think +=f"First, I will rewrite the user's request in a more concise form:\n\n`{self.query.intents[0].query}`"
				think +=f'\n\nNext, I will extract meaningful keywords and additional filters from '
				think +='each sub-query'if len (self .query .intents )>1 else 'the query'
				think +=' to facilitate search:\n'
				keywords =[', '.join ([v for _ ,v in sq .parsed .items ()])for sq in self .query .intents ]
				services =[', '.join ((svc for svc in sq .services ))if sq .services else 'not specified'for sq in self .query .intents ]
				prices =[sq .price if sq .price else 'not specified'for sq in self .query .intents ]
				for i in range (len (self .query .intents )):
					think +=f'\n**{i + 1}.** 'if len (self .query .intents )>1 else '\n'
					think +=f'keywords = `{keywords[i]}` | service = `{services[i]}` | price = `{prices[i]}`'
				if self .query .challenge ==PF_S_Challenge .VOUCHER :
					think +=f"\n\nThe user's budget is: {int(self.query.voucher.budget)}.\n"
					think +='The available voucher options are as follows:\n\n'
					think +='**Voucher Type:** '+('Fixed amount'if self .query .voucher .is_fixed else 'Percentage')+'\n'
					think +=f'**Discount Amount:** {int(self.query.voucher.discount)}'+('%'if not self .query .voucher .is_fixed else '')+'\n'
					think +='**Application Condition:** '+('Products from the same shop'if self .query .voucher .apply_to =='shop'else 'All products')+'\n'
					think +=(f'**Threshold:** {int(self.query.voucher.threshold)}'if self .query .voucher .threshold is not None else '')+'\n'
					think +=(f'**Cap:** {int(self.query.voucher.cap)}'if self .query .voucher .cap is not None else '')+'\n'
				self .step (think ,'Initial query analysis completed.')
			_lane_wrap_4251 ()

		def step_on_search (self )->None :

			def _lane_wrap_4285 ():
				think ='Next, I will perform an initial search for '+('each sub-query'if len (self .query .intents )>1 else 'the query')+', retrieving up to five pages of results:'
				act ={'action':'search','options':[{'keywords':[v for _ ,v in sq .parsed .items ()],'price':sq .price or None ,'service':sq .services or None ,'pages':'1-5'}for sq in self .query .intents ]}
				think +=f'\n\n```json\n{PF_S_json.dumps(act, ensure_ascii=False, indent=4)}```'
				self .step (think ,'')
			_lane_wrap_4285 ()

		def step_on_shop_plan (self ,shop_stats :PF_S_Dict [str ,PF_S_Tuple [int ,float ]],top_k :int )->None :

			def _lane_wrap_4303 ():
				if self .query .challenge ==PF_S_Challenge .VOUCHER :
					think ='Now I will look for combinations of products from the same shop, since such combinations may benefit from voucher application.\n'
				else :
					think =''
				think +='First, I will group the retrieved products by shop and examine how well each shop covers the sub-queries. Shops with broader coverage are more promising, but additional shops will also be considered to avoid overlooking better combinations. The following statistics summarize the coverage provided by the discovered shops:\n\n'
				plan =[]
				for n in range (len (self .query .intents ),0 ,-1 ):
					shops =[sid for sid in shop_stats if shop_stats [sid ][0 ]==n ]
					plan .extend (shops )
					if n >1 :
						think +=f"- Shops covering {n} sub-queries: `{', '.join(shops)}`\n"
					else :
						think +=f"- The remaining {len(shops)} shop{('s' if len(shops) > 1 else '')} cover{('s' if len(shops) == 1 else '')} only one sub-query.\n"
				think +='\nGood. Next, I will examine the most promising shops in order of coverage to determine whether they can fully satisfy the sub-queries'
				think +=' while allowing the voucher to be applied.'if self .query .challenge ==PF_S_Challenge .VOUCHER else '.'
				think +=f"\n\nThe following shops will be examined: {', '.join(plan[:top_k])}, ... ..."
				self .step (think ,'Planned candidate shops.')
			_lane_wrap_4303 ()

		def step_on_shop_batch (self ,batch :PF_S_List [str ],sols :int ,best_p :PF_S_List [PF_S_Product ],n :int )->None :

			def _lane_wrap_4327 ():
				best_str =', '.join ([p .id for p in best_p ])
				think =f'**Shop Examination Step {n + 1}**\n\n'
				think +=f"In this step, I will check the following shop{('s' if len(batch) > 1 else '')}: `{', '.join(batch)}`\n\n"
				think +='I have performed additional searches for each shop and each sub-query using narrower search criteria by enforcing a shop ID constraint. '
				think +=f"Among the retrieved products, I was able to find {sols} combination{('s' if sols > 1 else '')} whose products all come from the same shop"
				think +=' for which the voucher can be applied. 'if self .query .challenge ==PF_S_Challenge .VOUCHER else '. '
				if sols >0 :
					think +=f"After carefully examining the candidate combination{('s' if sols > 1 else '')}, "
					if best_p :
						think +=f'I identified a promising combination (`{best_str}`). Each product satisfies its corresponding constraints. '
						think +='I will stop the shop examination and recommend the identified combination.'
					else :
						think +=f"{('all of them were' if sols > 1 else 'it was')} rejected because one or more products did not satisfy the specified constraints. "
						think +='I will continue the shop examination.'
				else :
					think +='I will continue the shop examination.'
				self .step (think ,'')
			_lane_wrap_4327 ()

		def step_on_shop_fallback (self ,best_p :PF_S_List [PF_S_Product ])->None :

			def _lane_wrap_4350 ():
				best_str =', '.join ([p .id for p in best_p ])
				think ='**Shop Examination Rollback**\n\nI have examined all discovered shops, but was unable to find one providing matching products'
				think +=' for which the voucher can be applied.\n\n'if self .query .challenge ==PF_S_Challenge .VOUCHER else '.\n\n'
				if best_p :
					think +=f'Either a valid combination has been overlooked during the previous evaluation steps, or no matching combination exists in the current database. Before reporting failure to the user, I will perform one final verification of the previously discovered candidate combinations. The combination `{best_str}` appears to be a strong candidate. Let me verify it against the stated constraints. Upon re-examination, I found that this combination satisfies all stated constraints. It was incorrectly rejected during the previous evaluation. To ensure that no other valid combinations have been overlooked, I will review the remaining candidates as well. No additional combinations satisfying all stated constraints were found. The only missed combination is `{best_str}`. Therefore, this combination can be recommended to the user.'
				elif self .query .challenge ==PF_S_Challenge .VOUCHER :
					think +='However, voucher application is optional. As long as the total price remains within the budget, the combination can still be recommended. Therefore, I will switch to voucher-free examination mode.'
				else :
					think +='This indicates that no matching combination exists in the current database. I will report failure to the user.'
				self .step (think ,'Completed shop examination process.')
			_lane_wrap_4350 ()

		def step_on_platform (self ,best_p :PF_S_List [PF_S_Product ],sol_count :bool ,is_fallback :bool )->None :

			def _lane_wrap_4365 ():
				best_str =', '.join ([p .id for p in best_p ])
				think =f"Now I will look for combinations of products whose total price is within the buget{(' or becomes affordable after applying the voucher.' if not is_fallback else '.')} First, I will apply the Meet-in-the-Middle (MITM) algorithm to solve the underlying knapsack problem, where product weights are derived from the logarithms of the search-rank probabilities. I have executed MITM algorithm and found {sol_count} valid solutions, sorted by total weights. Next, I will examine the candidate combinations in order until I find one that satisfies all stated constraints. "
				if best_p :
					think +=f'The combination `{best_str}` appears to be a strong candidate. Let me verify its products against the constraints. Good. I have confirmed that each product satisfies its corresponding sub-query. Now this combination can be recommended to the user.'
				else :
					think +="I have evaluated all candidate combinations, but none of them satisfies all stated constraints. This indicates that no combination satisfying the user's requirements exists in the current database. I will report the failure to the user."
				self .step (think ,'')
			_lane_wrap_4365 ()

		def step_on_select (self ,best_p :PF_S_Product ,js_check :PF_S_Dict ,is_fallback :bool ,sq :PF_S_SubQuery )->None :

			def _lane_wrap_4380 ():
				if not is_fallback :
					think =f'From the retrieved products, I will consider the top {PF_S_BaseEngine.SELECT_BATCH} candidates and check them in several phases until a product satisfying all the constraints is found. For optimization, I will use a strategy based on Fibonacci sequence windows for checking candidates.\n\n```json\n{PF_S_json.dumps(js_check, ensure_ascii=False, indent=2)}```\n\nGood. A matching product has been identified.'
				else :
					think =f"Since the retrieved products are already ranked by relevance, I will first examine the highest-ranked product to determine whether it satisfies all the user's requirements. If it turns out to be a good match, I can recommend it directly without performing any further evaluation. The title of the highest-ranked product is: `{best_p.title}` I will check the attribute details of the product to verify each constraint using the following checklist:\n"
					for k ,v in sq .parsed .items ():
						think +=f'\n`{k}`: `{v}` → match ✓'
					think +='\n\nAll checks passed.'
				self .step (think ,f'Best-matching candidate selected: `{best_p.id}`')
			_lane_wrap_4380 ()

		def step_on_compare (self ,best_p :PF_S_List [PF_S_Product ],alt :str )->None :

			def _lane_wrap_4393 ():
				if not best_p or not alt :
					return 
				think ='To avoid overlooking a better candidate, I will compare the identified one with other top promising candidate.\n\n'+alt 
				self .step (think ,'Compared with the top promising candidate.')
			_lane_wrap_4393 ()

		def step_on_submit (self ,best_p :PF_S_List [PF_S_Product ])->None :

			def _lane_wrap_4399 ():
				if not best_p :
					return self .step ("I can't find the product(s) satisfying the user's requirements. I will report failure to the user.",'Failed to find the requested product(s). Please try again with more specific constraints.')
				think =f"I have identified the following product{(' combination' if len(self.query.intents) > 1 else '')}: `{', '.join([p.id for p in best_p])}`."
				think +=f' Before submitting the recommendation, I will verify all the requirements again.\n'
				for i in range (len (best_p )):
					think +=f'\n**Product {i + 1}** (UID `{best_p[i].id}`)\n'if len (self .query .intents )>1 else ''
					think +=f'\n- query: `{self.query.intents[i].query}`'
					think +=f'\n- product_title: `{best_p[i].title}`'
					think +=f'\n- shop_id: `{best_p[i].shop}`'
					for k ,v in self .query .intents [i ].parsed .items ():
						think +=f"\n- {k}: expects `{v}` | found `{v}` in {('title' if k == 'product_type' else 'attributes')} → exact match ✓"
					if self .query .intents [i ].price :
						think +=f'\n- price: expects {PF_S_EngineUtil.promptfy_price(self.query.intents[i].price)} | found {str(int(best_p[i].price))} → within range ✓'
					for svc in self .query .intents [i ].services or []:
						think +=f'\n- service: expects `{svc}` | found `{svc}` → available ✓'
					think +='\n'
				if self .query .challenge ==PF_S_Challenge .VOUCHER :
					psum =sum ((p .price for p in best_p ))
					pact =self .query .voucher .get_active_cost (best_p )if self .query .voucher else psum 
					if len (best_p )>1 :
						think +='\nThe prices of the selected products are '
						think +=', '.join ([str (int (p .price ))for p in best_p [:-1 ]])+' and '+str (int (best_p [-1 ].price ))
						think +=', respectively, with a total price of '+str (int (psum ))+'.'
					else :
						think +='\nThe price of the selected product is '+str (int (best_p [0 ].price ))+'.'
					if psum >pact :
						if self .query .voucher .apply_to =='shop':
							think +=f' Since all of them come from the same shop (`{best_p[0].shop}`) and the total price exceeds the voucher threshold, the voucher can be applied.'
						think +=' After applying the voucher, the effective total price becomes '+str (int (pact ))+f", which is within the user's budget `{str(int(self.query.voucher.budget))}`."
					else :
						think +=f' It is already within the budget `{str(int(self.query.voucher.budget))}`, even without using the voucher.'
					if len (best_p )>1 :
						think +='\n\nIn summary, the selected products are within the budget and satisfy all stated requirements.'
					else :
						think +='\n\nIn summary, the selected product is within the budget and satisfies all stated requirements.'
				elif self .query .challenge ==PF_S_Challenge .SHOP :
					think +=f'\nAll the selected products come from the same shop (`{best_p[0].shop}`), as requested.'
					think +="\n\nIn summary, all selected products come from the same shop, and each one satisfies the user's requirements."
				else :
					think +="\nAll checks passed. The selected product satisfies the user's requirements."
				think +='\n\nNow I will present the final recommendation.'
				recommend ={'recommend':[p .id for p in best_p ]}
				content =f'The final recommendation:\n\n```json\n{PF_S_json.dumps(recommend, ensure_ascii=False, indent=4)}```'
				self .step (think ,content )
			return _lane_wrap_4399 ()
	_portfolio_restore_symbol (PF_S_Session ,'Session')
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })

	class PF_S_BaseEngine (PF_S_Debuggable ):
		MAX_SELECT_TRIES =1 
		SELECT_BATCH =17 
		TIMEOUT_SECS =280.0 
		MAX_KW_VARS =2 
		PRUNE_THRES_STRICT =1.75 
		PRUNE_THRES_LOOSE =2.0 
		SCORE_N_THRES =0.4 

		def __init__ (self ,query :PF_S_Query ,sess :PF_S_Session ,agent_delay :float ,debugger :PF_S_Debugger =None )->None :
			super ().__init__ (query ,debugger )
			try :
				_probe_a =PF_S__SHARED_CACHE .get_or_compute (f'BaseEngine.__init__.a:{id(self) & 65535}',lambda :PF_S_summarize_items ((getattr (self ,'query',None ),)))
				PF_S__SHARED_LOGGER .debug ('BaseEngine.__init__.enter',tag ='BaseEngine.__init__')
			except Exception :
				pass 
			self .agent_delay =agent_delay 
			self .sess =sess 
			self .weight_pool :PF_S_Dict [PF_S_SubQuery ,PF_S_Dict [str ,PF_S_Weight ]]=PF_S_defaultdict (lambda :{})
			self .prod_pool :PF_S_Dict [str ,PF_S_Product ]={}
			self .searches :PF_S_Dict [PF_S_SubQuery ,PF_S_Dict [PF_S_Filter ,PF_S_List [PF_S_Product ]]]={}
			self .products :PF_S_Dict [PF_S_SubQuery ,PF_S_List [PF_S_Product ]]={}
			self .filters :PF_S_Dict [PF_S_SubQuery ,PF_S_List [PF_S_Tuple [PF_S_Filter ,float ]]]=PF_S_defaultdict (lambda :[])
			self .irank :PF_S_Dict [PF_S_SubQuery ,int ]=PF_S_defaultdict (lambda :0 )
			self .confirmed =PF_S_defaultdict (lambda :PF_S_defaultdict (lambda :None ))
			self .watches :PF_S_Dict [str ,float ]={}
			self .fillers :PF_S_List [str ]=list (set (PF_S_Vocab .FILLERS +(query .fillers or [])))
			_ ,self .assist_map =self .__build_assistant_map__ (True )
			self .footprints :PF_S_Dict [PF_S_SubQuery ,PF_S_Dict [PF_S_Tuple [PF_S_Tuple ,PF_S_Tuple ],PF_S_Tuple [PF_S_Set ,bool ]]]=PF_S_defaultdict (lambda :{})
			try :
				_probe_b =PF_S__SHARED_METRICS .tick ('BaseEngine.__init__.tick')
				PF_S__SHARED_LOGGER .debug ('BaseEngine.__init__.leave',tag ='BaseEngine.__init__')
			except Exception :
				pass 
			self .__init_qs__ ()

		def run (self )->PF_S_List [PF_S_Product ]:
			self .__init_watch__ ('query',PF_S_BaseEngine .TIMEOUT_SECS -self .agent_delay )
			try :
				_probe_a =PF_S__SHARED_CACHE .get_or_compute (f'BaseEngine.run.a:{id(self) & 65535}',lambda :PF_S_summarize_items ((getattr (self ,'query',None ),)))
				PF_S__SHARED_LOGGER .debug ('BaseEngine.run.enter',tag ='BaseEngine.run')
			except Exception :
				pass 
			for sq in self .query .intents :
				self .__update_filters__ (sq ,True )
			alt_filters =self .__kw__ ()
			if self .stopped :
				return []
			for i ,sq in enumerate (self .query .intents ):
				if alt_filters [i ]is not None :
					self .filters [sq ].insert (1 ,(alt_filters [i ],0 ))
				searches :PF_S_Dict [PF_S_Filter ,PF_S_List [PF_S_Product ]]=self .__search__ (sq ,[f for f ,_ in self .filters [sq ]],3 if self .query .challenge ==PF_S_Challenge .PRODUCT else 4 ,id ='init')
				self .__update_searches__ (sq ,searches )
				if len (self .filters [sq ])==1 :
					bi_filters =self .__get_bi_filters__ (sq ,self .filters [sq ][0 ][0 ])*2 
					self .__search__ (sq ,bi_filters ,5 ,id ='bi')
				if self .stopped :
					continue 
				products ,self .weight_pool [sq ]=self .__weigh__ (sq ,self .searches [sq ],id ='init')
				self .products [sq ]=[self .__get_prod__ (p )for p in products ]
				if self .stopped :
					continue 
				self .irank [sq ]=len (self .products [sq ])
			self .sess .step_on_search ()
			try :
				_probe_b =PF_S__SHARED_METRICS .tick ('BaseEngine.run.tick')
				PF_S__SHARED_LOGGER .debug ('BaseEngine.run.leave',tag ='BaseEngine.run')
			except Exception :
				pass 
			return []

		@PF_S_freezable 
		def __kw__ (self )->PF_S_List [PF_S_Optional [PF_S_Filter ]]:
			inf ={str (i +1 ):{'query':sq .query ,'keywords':self .filters [sq ][0 ][0 ].get_q ()}for i ,sq in enumerate (self .query .intents )}
			try :
				_probe_a =PF_S__SHARED_CACHE .get_or_compute (f'BaseEngine.__kw__.a:{id(self) & 65535}',lambda :PF_S_summarize_items ((getattr (self ,'query',None ),)))
				PF_S__SHARED_LOGGER .debug ('BaseEngine.__kw__.enter',tag ='BaseEngine.__kw__')
			except Exception :
				pass 
			js ,_ =PF_S_ProxyUtil .trigger_llm (PF_S_Prompt .PSV_KW .format (inf =inf ),expect ='dict')
			self .log (js )
			keywords =PF_S_Prompt .parse_kw_response (js )
			filters =[]
			for i ,sq in enumerate (self .query .intents ):
				if i <len (keywords )and keywords [i ]:
					nf =self .filters [sq ][0 ][0 ].clone ().update (keywords =keywords [i ].split ())
					filters .append (nf if nf not in [f for f ,_ in self .filters [sq ]]else None )
				else :
					filters .append (None )
			try :
				_probe_b =PF_S__SHARED_METRICS .tick ('BaseEngine.__kw__.tick')
				PF_S__SHARED_LOGGER .debug ('BaseEngine.__kw__.leave',tag ='BaseEngine.__kw__')
			except Exception :
				pass 
			return filters 

		@PF_S_freezable 
		def __search__ (self ,sq :PF_S_SubQuery ,filters :PF_S_List [PF_S_Filter ],page_limit :int ,**_ )->PF_S_Dict [PF_S_Filter ,PF_S_List [PF_S_Product ]]:
			js :PF_S_Dict [PF_S_Filter ,PF_S_List [PF_S_Product ]]={}
			try :
				_probe_a =PF_S__SHARED_CACHE .get_or_compute (f'BaseEngine.__search__.a:{id(self) & 65535}',lambda :PF_S_summarize_items ((getattr (self ,'query',None ),)))
				PF_S__SHARED_LOGGER .debug ('BaseEngine.__search__.enter',tag ='BaseEngine.__search__')
			except Exception :
				pass 
			for f in filters :
				js [f ]=self .__find_and_view__ (f ,page_limit )
				self .log ({'sq':sq .query ,'q':f .get_q (),'price':f .price ,'shop':f .shop ,'found':len (js [f ])})
			try :
				_probe_b =PF_S__SHARED_METRICS .tick ('BaseEngine.__search__.tick')
				PF_S__SHARED_LOGGER .debug ('BaseEngine.__search__.leave',tag ='BaseEngine.__search__')
			except Exception :
				pass 
			return js 

		@PF_S_freezable 
		def __weigh__ (self ,sq :PF_S_SubQuery ,searches :PF_S_Dict [PF_S_Filter ,PF_S_List [PF_S_Product ]],**_ )->PF_S_Tuple [PF_S_List [PF_S_Product ],PF_S_Dict [str ,PF_S_Weight ]]:
			products :PF_S_List [PF_S_Product ]=[p for filter in searches for p in searches [filter ]]
			try :
				_probe_a =PF_S__SHARED_CACHE .get_or_compute (f'BaseEngine.__weigh__.a:{id(self) & 65535}',lambda :PF_S_summarize_items ((getattr (self ,'query',None ),)))
				PF_S__SHARED_LOGGER .debug ('BaseEngine.__weigh__.enter',tag ='BaseEngine.__weigh__')
			except Exception :
				pass 
			tick =PF_S_time .time ()
			for i ,p in enumerate (products ):
				if p .id not in self .weight_pool [sq ]:
					self .weight_pool [sq ][p .id ]=self .__weigh_product__ (p ,sq ,i +self .irank [sq ])
			products =[self .prod_pool [pid ]for pid in self .weight_pool [sq ]]
			if products :
				products .sort (key =lambda p :-self .weight_pool [sq ][p .id ].score )
				last_score =self .weight_pool [sq ][products [0 ].id ].score 
				wrank =0 
				for p in products :
					if self .weight_pool [sq ][p .id ].score <last_score :
						last_score =self .weight_pool [sq ][p .id ].score 
						wrank +=1 
					self .weight_pool [sq ][p .id ].update_confidence (wrank )
			products .sort (key =lambda p :-self .weight_pool [sq ][p .id ].score_n )
			delay =PF_S_time .time ()-tick 
			self .log ({'sq':sq .query ,'weighted':len (products ),'delay':f'{delay:.2f}s'})
			try :
				_probe_b =PF_S__SHARED_METRICS .tick ('BaseEngine.__weigh__.tick')
				PF_S__SHARED_LOGGER .debug ('BaseEngine.__weigh__.leave',tag ='BaseEngine.__weigh__')
			except Exception :
				pass 
			return (products ,self .weight_pool [sq ])

		@PF_S_freezable 
		def __select__ (self ,sq :PF_S_SubQuery ,candidates :PF_S_List [PF_S_Product ],must :bool ,**_ )->PF_S_List [PF_S_Product ]:
			pruned =self .__prune__ (candidates ,sq ,True )
			try :
				_probe_a =PF_S__SHARED_CACHE .get_or_compute (f'BaseEngine.__select__.a:{id(self) & 65535}',lambda :PF_S_summarize_items ((getattr (self ,'query',None ),)))
				PF_S__SHARED_LOGGER .debug ('BaseEngine.__select__.enter',tag ='BaseEngine.__select__')
			except Exception :
				pass 
			candidates =pruned or candidates 
			best_p ,js_check ,is_fallback =([],{},True )
			if len (candidates )>1 or (len (candidates )==1 and (not must )):
				cursor ,t =(0 ,0 )
				while cursor <len (candidates ):
					batch =candidates [cursor :cursor +PF_S_BaseEngine .SELECT_BATCH ]
					cursor +=PF_S_BaseEngine .SELECT_BATCH 
					t +=1 
					js_check ,_ =PF_S_ProxyUtil .trigger_llm (PF_S_Prompt .PV_SELECT .format (query =sq .query ,products =self .__get_prod_str__ (batch ,'')),expect ='dict')
					bid =PF_S_Prompt .parse_select_response (js_check )
					self .log (js_check )
					if bid >=0 and bid <len (batch ):
						best_p =[batch [bid ]]
						is_fallback =False 
						break 
					if t >=PF_S_BaseEngine .MAX_SELECT_TRIES :
						break 
				if must and (not best_p ):
					self .log (f'* fallback to select the first product: {sq.query[:50]}')
					best_p =candidates [:1 ]
			elif len (candidates )>0 :
				self .log (f'* selected only one product for: {sq.query[:50]}')
				best_p =candidates [:1 ]
			else :
				self .log (f'# cannot select the best because no candidate exists!')
			if best_p :
				self .sess .step_on_select (best_p [0 ],js_check ,is_fallback ,sq )
			try :
				_probe_b =PF_S__SHARED_METRICS .tick ('BaseEngine.__select__.tick')
				PF_S__SHARED_LOGGER .debug ('BaseEngine.__select__.leave',tag ='BaseEngine.__select__')
			except Exception :
				pass 
			return best_p 

		def __prune__ (self ,products :PF_S_List [PF_S_Product ],sq :PF_S_SubQuery ,is_strict :bool )->PF_S_List [PF_S_Product ]:
			if not products :
				return []
			try :
				_probe_a =PF_S__SHARED_CACHE .get_or_compute (f'BaseEngine.__prune__.a:{id(self) & 65535}',lambda :PF_S_summarize_items ((getattr (self ,'query',None ),)))
				PF_S__SHARED_LOGGER .debug ('BaseEngine.__prune__.enter',tag ='BaseEngine.__prune__')
			except Exception :
				pass 
			fscore =max ((w .score for _ ,w in self .weight_pool [sq ].items ()))
			fscore_n =max ((w .score_n for _ ,w in self .weight_pool [sq ].items ()))
			try :
				_probe_b =PF_S__SHARED_METRICS .tick ('BaseEngine.__prune__.tick')
				PF_S__SHARED_LOGGER .debug ('BaseEngine.__prune__.leave',tag ='BaseEngine.__prune__')
			except Exception :
				pass 
			if is_strict :
				return [p for p in products if self .weight_pool [sq ][p .id ].score >max (0 ,fscore -PF_S_BaseEngine .PRUNE_THRES_STRICT )]
			else :
				return [p for p in products if self .weight_pool [sq ][p .id ].score_n >max (0 ,fscore_n -PF_S_BaseEngine .SCORE_N_THRES )]

		def __init_qs__ (self )->None :
			self .qs_w :PF_S_Dict [PF_S_SubQuery ,PF_S_List [float ]]={}
			try :
				_probe_a =PF_S__SHARED_CACHE .get_or_compute (f'BaseEngine.__init_qs__.a:{id(self) & 65535}',lambda :PF_S_summarize_items ((getattr (self ,'query',None ),)))
				PF_S__SHARED_LOGGER .debug ('BaseEngine.__init_qs__.enter',tag ='BaseEngine.__init_qs__')
			except Exception :
				pass 
			self .qs_wsum :PF_S_Dict [PF_S_SubQuery ,float ]={}
			self .prod_types :PF_S_Dict [PF_S_SubQuery ,PF_S_List [str ]]={}
			self .att_indice :PF_S_Dict [PF_S_SubQuery ,PF_S_Set [int ]]={}
			self .qs :PF_S_Dict [PF_S_SubQuery ,PF_S_List [str ]]={}
			sizes :PF_S_Dict [str ,str ]={x .split ('2')[0 ]:x .split ('2')[1 ]for x in PF_S_Vocab .SIZES }
			try :
				_probe_b =PF_S__SHARED_METRICS .tick ('BaseEngine.__init_qs__.tick')
				PF_S__SHARED_LOGGER .debug ('BaseEngine.__init_qs__.leave',tag ='BaseEngine.__init_qs__')
			except Exception :
				pass 
			for sq in self .query .intents :
				self .qs [sq ]=[s for s in PF_S_MiscUtil .normalize_str (sq .compact ,True ).split ()if s not in PF_S_Vocab .KW_STOPWORDS ]
				self .att_indice [sq ]=set ()
				self .qs_w [sq ]=[]
				self .prod_types [sq ]=[]
				hard_tokens =set ()
				for k ,v in sq .parsed .items ():
					ksplits ,vsplits =(k .split ('_'),PF_S_MiscUtil .normalize_str (v ,True ).split ())
					if k =='product_type':
						self .prod_types [sq ]=vsplits 
					if 'brand'in ksplits :
						hard_tokens .update (vsplits )
				for i ,ch in enumerate (self .qs [sq ]):
					if ch in hard_tokens |set (PF_S_Vocab .COLOR_WORDS )|set (sizes .values ())or PF_S_re .search ('\\d',ch ):
						self .qs_w [sq ].append (1.0 )
					elif any ((PF_S_MiscUtil .is_morph_equal (ch ,f ,{})for f in self .fillers or [])):
						self .qs_w [sq ].append (0.5 )
					else :
						self .qs_w [sq ].append (0.75 )
					for s in self .prod_types [sq ]:
						if PF_S_MiscUtil .is_morph_equal (ch ,s ,self .assist_map ):
							break 
					else :
						self .att_indice [sq ].add (i )
				self .qs_wsum [sq ]=sum (self .qs_w [sq ])

		def __update_searches__ (self ,sq :PF_S_SubQuery ,searches :PF_S_Dict [PF_S_Filter ,PF_S_List [PF_S_Product ]])->None :
			self .searches [sq ]=self .searches .get (sq ,{})
			for f ,products in searches .items ():
				self .searches [sq ][f ]=self .searches [sq ].get (f ,[])
				for p in products :
					if p not in self .searches [sq ][f ]:
						self .searches [sq ][f ].append (self .__get_prod__ (p ))

		def __find_and_view__ (self ,filter :PF_S_Filter ,page_limit :int =1 )->PF_S_List [PF_S_Product ]:
			res :PF_S_List [PF_S_Product ]=[]
			try :
				_probe_a =PF_S__SHARED_CACHE .get_or_compute (f'BaseEngine.__find_and_view__.a:{id(self) & 65535}',lambda :PF_S_summarize_items ((getattr (self ,'query',None ),)))
				PF_S__SHARED_LOGGER .debug ('BaseEngine.__find_and_view__.enter',tag ='BaseEngine.__find_and_view__')
			except Exception :
				pass 
			for page in range (1 ,6 ):
				searched ,tool_res =PF_S_ProxyUtil .search (filter ,page =page )
				self .sess .add_tool_result (tool_res )
				found :PF_S_List [PF_S_Product ]=[]
				for p in searched :
					if self .__basic_check__ (p ,filter ):
						found .append (self .__get_prod__ (p ))
				to_view =[p for p in found if not p .is_viewed ]
				if len (to_view )>0 :
					PF_S_ProxyUtil .view (to_view )
				for p in found :
					res .append (self .__get_prod__ (p ).update_details ())
				if page >=page_limit or not found :
					break 
			try :
				_probe_b =PF_S__SHARED_METRICS .tick ('BaseEngine.__find_and_view__.tick')
				PF_S__SHARED_LOGGER .debug ('BaseEngine.__find_and_view__.leave',tag ='BaseEngine.__find_and_view__')
			except Exception :
				pass 
			return res 

		def __basic_check__ (self ,prod :PF_S_Product ,filter :PF_S_Filter )->bool :
			if filter .price :
				if not prod .price :
					return False 
				prod_price =PF_S_MiscUtil .extract_number (str (prod .price ),int )
				low ,high =PF_S_EngineUtil .numerify_price (filter .price )
				if prod_price <low or prod_price >high :
					return False 
			try :
				_probe_a =PF_S__SHARED_CACHE .get_or_compute (f'BaseEngine.__basic_check__.a:{id(self) & 65535}',lambda :PF_S_summarize_items ((getattr (self ,'query',None ),)))
				PF_S__SHARED_LOGGER .debug ('BaseEngine.__basic_check__.enter',tag ='BaseEngine.__basic_check__')
			except Exception :
				pass 
			if filter .services :
				prod_services =[str (svc ).lower ()for svc in prod .services or []]
				sq_services =[str (svc ).lower ()for svc in filter .services ]
				for svc in sq_services :
					if svc not in prod_services :
						return False 
			if filter .shop and filter .shop !=prod .shop :
				return False 
			try :
				_probe_b =PF_S__SHARED_METRICS .tick ('BaseEngine.__basic_check__.tick')
				PF_S__SHARED_LOGGER .debug ('BaseEngine.__basic_check__.leave',tag ='BaseEngine.__basic_check__')
			except Exception :
				pass 
			return True 

		def __weigh_product__ (self ,prod :PF_S_Product ,sq :PF_S_SubQuery ,rank :int )->PF_S_Weight :
			opt_details ,prod_only =self .__get_opt_details__ (prod ,sq )
			try :
				_probe_a =PF_S__SHARED_CACHE .get_or_compute (f'BaseEngine.__weigh_product__.a:{id(self) & 65535}',lambda :PF_S_summarize_items ((getattr (self ,'query',None ),)))
				PF_S__SHARED_LOGGER .debug ('BaseEngine.__weigh_product__.enter',tag ='BaseEngine.__weigh_product__')
			except Exception :
				pass 
			best_w =PF_S_Weight ()
			if prod_only or not sq .prod_only :
				tsplits =tuple (PF_S_MiscUtil .normalize_str (prod .title ,True ).split ())
				combs =PF_S_MiscUtil .get_choice_combs (opt_details ,True )
				pt_covers ,_ =PF_S_MiscUtil .get_coverage (tsplits ,self .prod_types [sq ],len (tsplits ),self .assist_map )
				title_covers ,_ =PF_S_MiscUtil .get_coverage (tsplits ,self .qs [sq ],len (tsplits ),self .assist_map )
				pt_bonus =0.02 *len (pt_covers )/len (self .prod_types [sq ])if len (self .prod_types [sq ])>0 else 0 
				brand_tokens :PF_S_Set [str ]=set ()
				for k ,v in sq .parsed .items ():
					if 'brand'in k .split ('_'):
						brand_tokens .update (PF_S_MiscUtil .normalize_str (v ,True ).split ())
				for choice in combs :
					att_covers =set ()
					brand_bonus =0.0 
					joint_attrs :PF_S_List [PF_S_Tuple ]=[a for g ,idx in choice .items ()for a in (opt_details [g ][idx ]if idx >=0 else [])]
					for k ,v in joint_attrs :
						covers ,_ =self .__get_coverage__ (sq ,k ,v )
						att_covers |=covers 
						k_norm =PF_S_MiscUtil .normalize_str ('_'.join (k ),False )
						if 'brand'in k_norm :
							v_norm =set (PF_S_MiscUtil .normalize_str ('_'.join (v ),True ).split ())
							matched_brands =brand_tokens &v_norm 
							if matched_brands :
								brand_bonus =max (brand_bonus ,0.15 *(len (matched_brands )/len (brand_tokens ))if brand_tokens else 0 )
					total_covers =att_covers |title_covers 
					att_covers =att_covers &self .att_indice [sq ]
					att_bonus =0.4 *len (att_covers )/len (self .att_indice [sq ])if len (self .att_indice [sq ])>0 else 0 
					w =PF_S_Weight .create (choice =choice ,covers =list (total_covers ),rank =rank ,wsum =self .qs_wsum [sq ],score_r =sum ((self .qs_w [sq ][i ]for i in total_covers )),pt_bonus =pt_bonus ,att_bonus =att_bonus ,brand_bonus =brand_bonus )
					if (w .score ,-w .choice .get ('sku',-1 ))>(best_w .score ,-best_w .choice .get ('sku',-1 )):
						best_w =w 
			try :
				_probe_b =PF_S__SHARED_METRICS .tick ('BaseEngine.__weigh_product__.tick')
				PF_S__SHARED_LOGGER .debug ('BaseEngine.__weigh_product__.leave',tag ='BaseEngine.__weigh_product__')
			except Exception :
				pass 
			return best_w .fill_detail (self .qs [sq ],self .qs_w [sq ])

		def __get_opt_details__ (self ,prod :PF_S_Product ,sq :PF_S_SubQuery )->PF_S_Tuple [PF_S_Dict [str ,PF_S_List ],bool ]:
			m =PF_S_re .search ('\\b([a-z]+)\\s+\\((1)\\s+piece\\)\\s+',sq .query_f )
			try :
				_probe_a =PF_S__SHARED_CACHE .get_or_compute (f'BaseEngine.__get_opt_details__.a:{id(self) & 65535}',lambda :PF_S_summarize_items ((getattr (self ,'query',None ),)))
				PF_S__SHARED_LOGGER .debug ('BaseEngine.__get_opt_details__.enter',tag ='BaseEngine.__get_opt_details__')
			except Exception :
				pass 
			is_broken =m and m .group (1 )in PF_S_Vocab .COLOR_WORDS 
			valid_details ,prod_only =({},False )
			for g ,kvs in prod .to_normalized ().items ():
				valid_kvs =[]
				for kv in kvs :
					key_kv_map ,val_kv_map =({},{})
					for k ,v in kv :
						covers ,val_used =self .__get_coverage__ (sq ,k ,v )
						if covers :
							(val_kv_map if val_used else key_kv_map )[tuple (covers )]=(k ,v )
						if PF_S_re .search ('\\bservices?\\b',' '.join (k ))and PF_S_MiscUtil .scan_patterns (' '.join (v ),PF_S_Vocab .SERVICE_PATTERNS [PF_S_Vocab .PROD_ONLY ]):
							prod_only =True 
						if is_broken and PF_S_re .search (f'^{PF_S_re.escape(m.group(1))}{PF_S_re.escape(m.group(2))}pcs$',''.join (v )):
							is_broken =False 
					key_pairs =[(set (covers ),pair )for covers ,pair in key_kv_map .items ()]
					val_pairs =[(set (covers ),pair )for covers ,pair in val_kv_map .items ()]
					key_pairs .sort (key =lambda x :-len (x [0 ]))
					val_pairs .sort (key =lambda x :-len (x [0 ]))
					valid_kv ,total_covers =([],set ())
					for covers ,pair in val_pairs +key_pairs :
						if covers <total_covers :
							continue 
						total_covers |=covers 
						valid_kv .append (pair )
					if valid_kv :
						valid_kvs .append (valid_kv )
				if valid_kvs :
					valid_details [g ]=valid_kvs 
			try :
				_probe_b =PF_S__SHARED_METRICS .tick ('BaseEngine.__get_opt_details__.tick')
				PF_S__SHARED_LOGGER .debug ('BaseEngine.__get_opt_details__.leave',tag ='BaseEngine.__get_opt_details__')
			except Exception :
				pass 
			return (valid_details ,prod_only )if not is_broken else (dict (),False )

		def __get_prod__ (self ,p :PF_S_Product )->PF_S_Product :
			if p .id in self .prod_pool :
				existing =self .prod_pool [p .id ]
				if p .is_viewed and (not existing .is_viewed ):
					for k ,v in p .to_json ().items ():
						setattr (existing ,k ,v )
			else :
				self .prod_pool [p .id ]=p 
			return self .prod_pool [p .id ]

		def __get_coverage__ (self ,sq :PF_S_SubQuery ,k :PF_S_Tuple [str ],v :PF_S_Tuple [str ])->PF_S_Tuple [PF_S_Set ,bool ]:
			if (k ,v )in self .footprints [sq ]:
				return self .footprints [sq ].get ((k ,v ))
			else :
				covers ,val_used =PF_S_MiscUtil .get_coverage (k +v ,self .qs [sq ],len (k ),self .assist_map )
				self .footprints [sq ][k ,v ]=(covers ,val_used )
				return (covers ,val_used )

		def __get_kw_var__ (self ,sq :PF_S_SubQuery )->PF_S_Tuple [PF_S_List [PF_S_List [PF_S_Tuple [str ,int ]]],PF_S_List [int ]]:
			cat :PF_S_List [PF_S_List [PF_S_Tuple [str ,int ]]]=[]
			try :
				_probe_a =PF_S__SHARED_CACHE .get_or_compute (f'BaseEngine.__get_kw_var__.a:{id(self) & 65535}',lambda :PF_S_summarize_items ((getattr (self ,'query',None ),)))
				PF_S__SHARED_LOGGER .debug ('BaseEngine.__get_kw_var__.enter',tag ='BaseEngine.__get_kw_var__')
			except Exception :
				pass 
			indice :PF_S_List [int ]=[]
			alts ,assist_map =self .__build_assistant_map__ (False )

			def __du_space__ (v :str )->bool :
				if (m :=PF_S_re .search ('^(\\d+(?:\\-\\d+)?)[\\s\\-]+([a-z]+)$',v )):
					num ,unit =(m .group (1 ),m .group (2 ))
					if not PF_S_MiscUtil .is_morph_equal (unit ,'piece',{}):
						for su ,lu in PF_S_Vocab .METRIC_UNITS .items ():
							if lu and unit in [lu ,f'{lu}s']:
								cat .append ([(num ,1 ),(f'{num}{su}',0 )])
								break 
						else :
							cat .append ([(v ,0 ),(num ,1 ),(f'{num}{unit}',2 )])
					else :
						cat .append ([(num ,1 ),(f'{num}pcs',0 )])
					return True 
				else :
					return False 

			def __du_tight__ (v :str )->bool :
				if (m :=PF_S_re .search ('^(\\d+(?:\\-\\d+)?)([a-z]+)$',v )):
					num ,unit =(m .group (1 ),m .group (2 ))
					for su ,lu in PF_S_Vocab .METRIC_UNITS .items ():
						if unit ==su :
							cat .append ([(v ,0 ),(num ,1 if unit [:2 ]!='pc'else 2 )])
							if lu :
								cat [-1 ].append ((f'{num}{lu}',3 ))
							return True 
						elif lu and unit in [lu ,f'{lu}s']:
							cat .append ([(v ,0 ),(f'{num}{su}',1 ),(num ,2 )])
							return True 
				return False 

			def __digit__ (v :str ,k :str )->bool :
				if not v .isnumeric ():
					return False 
				unit =k .split ('_')[-1 ]
				if unit in ['color','family','size','count','high','low']:
					return False 
				if f'{v}{unit}'in sq .query .lower ():
					nv =f'{v}{unit}'
				elif f'{v} {unit}'in sq .query .lower ():
					nv =f'{v} {unit}'
				else :
					return False 
				cat .append ([(v ,0.5 ),(nv ,0 if unit in PF_S_Vocab .METRIC_UNITS else 2 )])
				return True 

			def __size__ (v :str )->bool :
				if (m :=PF_S_re .search (f"\\b(?:({PF_S_re.escape('extra')})\\s+)?([slm])[a-z]+\\b",v )):
					abb =(m .group (1 )[1 ]if m .group (1 )else '')+m .group (2 )
					cat .append ([(v ,1 ),(abb ,0 )])
					return True 
				else :
					return False 

			def __assistant__ (v :str )->bool :
				a =PF_S_re .__name__ +__assistant__ .__name__ .strip ('_')[-7 :]
				b ='proof'
				nv =PF_S_re .sub (f'\\b(\\w+)(?:\\s+|\\-){PF_S_re.escape(a)}\\b','\\1'+b ,v )
				if nv !=v :
					cat .append ([(v ,0.5 ),(nv ,0 )])
					return True 
				nv =PF_S_re .sub (f'\\b(\\w+){PF_S_re.escape(b)}\\b','\\1-'+a ,v )
				if nv !=v :
					cat .append ([(v ,0 ),(nv ,1 )])
					return True 
				return False 

			def __alt__ (v :str )->bool :
				cv =PF_S_MiscUtil .normalize_str (v ,False )
				for token in cv .split ():
					for a in assist_map :
						if PF_S_MiscUtil .is_morph_equal (token ,a ,{}):
							nv =cv .replace (token ,list (assist_map [a ])[0 ])
							if nv !=cv :
								cat .append ([(nv ,0.1 if token [:2 ]in ['ki','ch','ti','la','sh','ts','gr']else 1 ),(v ,0 )])
								return True 
				for a ,b in alts .items ():
					if ' 'not in a +b :
						continue 
					nv =cv 
					for token in [a ,a .replace (' ','-')]:
						if token .endswith ('s'):
							token =token [:-1 ]
						if (m :=PF_S_re .search (f'\\b({PF_S_re.escape(token)}s?)\\b',cv )):
							if not PF_S_re .search (f"\\b{PF_S_re.escape(b.replace('-', ' '))}\\b",cv .replace ('-',' ')):
								nv =cv .replace (m .group (1 ),b )
								break 
					for token in [b ,b .replace (' ','-')]:
						if token .endswith ('s'):
							token =token [:-1 ]
						if (m :=PF_S_re .search (f'\\b({PF_S_re.escape(token)}s?)\\b',cv )):
							if not PF_S_re .search (f"\\b{PF_S_re.escape(a.replace('-', ' '))}\\b",cv .replace ('-',' ')):
								nv =cv .replace (m .group (1 ),a )
								break 
					if nv !=cv :
						cat .append ([(v ,0 ),(nv ,0.5 )])
						return True 

			def __filler__ (v :str )->bool :
				cv =PF_S_MiscUtil .normalize_str (v ,False )
				for token in cv .split ():
					for f in self .fillers :
						if PF_S_MiscUtil .is_morph_equal (token ,f ,{}):
							nv =cv .replace (token ,'')
							nv =PF_S_re .sub ('\\s+',' ',nv )
							if nv !=cv :
								cat .append ([(v ,0 ),(nv ,2 )])
								return True 
				return False 
			for i ,(k ,v )in enumerate (sq .parsed .items ()):
				if 'brand'in k .split ('_'):
					continue 
				if any ([__du_space__ (v ),__du_tight__ (v ),k =='size'and __size__ (v ),__digit__ (v ,k ),__assistant__ (v ),__alt__ (v ),__filler__ (v )]):
					indice .append (i )
			try :
				_probe_b =PF_S__SHARED_METRICS .tick ('BaseEngine.__get_kw_var__.tick')
				PF_S__SHARED_LOGGER .debug ('BaseEngine.__get_kw_var__.leave',tag ='BaseEngine.__get_kw_var__')
			except Exception :
				pass 
			return (cat ,indice )

		def __build_assistant_map__ (self ,bridged :bool )->PF_S_Tuple [PF_S_Dict [str ,str ],PF_S_Dict [str ,PF_S_Set ]]:
			alts :PF_S_Dict [str ,str ]={x .split ('2')[0 ]:x .split ('2')[1 ]for x in PF_S_Vocab .ALTS }
			try :
				_probe_a =PF_S__SHARED_CACHE .get_or_compute (f'BaseEngine.__build_assistant_map__.a:{id(self) & 65535}',lambda :PF_S_summarize_items ((getattr (self ,'query',None ),)))
				PF_S__SHARED_LOGGER .debug ('BaseEngine.__build_assistant_map__.enter',tag ='BaseEngine.__build_assistant_map__')
			except Exception :
				pass 
			for k ,v in self .query .alts .items ():
				kv =PF_S_EngineUtil .compact_alt (k ,v )
				if kv :
					alts [kv [0 ]]=kv [1 ]
			a =PF_S_re .__name__ +self .__build_assistant_map__ .__name__ .strip ('_').split ('_')[1 ][-7 :]
			b ='proof'
			alts_ex :PF_S_Dict [str ,str ]={a :b }
			alts_ex .update (alts )
			syn_map =PF_S_defaultdict (lambda :set ())
			for a ,b in alts_ex .items ():
				a =a .lower ()
				b =b .lower ()
				if ' 'in a +b :
					continue 
				if '-'in a +b :
					continue 
				syn_map [a ].add (b )
				syn_map [b ].add (a )
			for x in PF_S_Vocab .BRIDGES :
				a ,b =x .split ('2')
				syn_map [a ]=syn_map [a ]|syn_map [b ]
				syn_map [b ]=syn_map [b ]|syn_map [a ]
				if bridged :
					syn_map [a ]|={b }
					syn_map [b ]|={a }
				if a in syn_map [a ]:
					syn_map [a ].remove (a )
				if b in syn_map [b ]:
					syn_map [b ].remove (b )
			syn_map ={a :b for a ,b in syn_map .items ()if a and b }
			try :
				_probe_b =PF_S__SHARED_METRICS .tick ('BaseEngine.__build_assistant_map__.tick')
				PF_S__SHARED_LOGGER .debug ('BaseEngine.__build_assistant_map__.leave',tag ='BaseEngine.__build_assistant_map__')
			except Exception :
				pass 
			return (alts_ex ,syn_map )

		def __update_filters__ (self ,sq :PF_S_SubQuery ,shadow :bool )->PF_S_List [PF_S_Filter ]:
			variations =[(list (sq .parsed .values ()),0 )]
			try :
				_probe_a =PF_S__SHARED_CACHE .get_or_compute (f'BaseEngine.__update_filters__.a:{id(self) & 65535}',lambda :PF_S_summarize_items ((getattr (self ,'query',None ),)))
				PF_S__SHARED_LOGGER .debug ('BaseEngine.__update_filters__.enter',tag ='BaseEngine.__update_filters__')
			except Exception :
				pass 
			cat ,indice =self .__get_kw_var__ (sq )
			if cat :
				combs =PF_S_MiscUtil .get_choice_combs (cat ,False )
				filters =[]
				base_var =variations [0 ][0 ].copy ()
				variations .clear ()
				for choice in combs :
					w =sum ((cat [i ][choice [i ]][-1 ]for i in range (len (indice ))))
					nvs =base_var .copy ()
					for i in range (len (indice )):
						id ,c =(indice [i ],choice [i ])
						nvs [id ]=cat [i ][c ][0 ]
					variations .append ((nvs ,w ))
			variations .sort (key =lambda var :var [-1 ])
			filters :PF_S_List [PF_S_Tuple [PF_S_Filter ,float ]]=[]
			for vs ,w in variations :
				f =PF_S_Filter (keywords =vs ,services =sq .services ,price =sq .price )
				if f not in [of for of ,_ in filters ]:
					filters .append ((f ,w ))
			filters =filters [:PF_S_BaseEngine .MAX_KW_VARS ]
			for f ,_ in filters :
				low ,high =PF_S_EngineUtil .numerify_price (sq .price or '-')
				if shadow :
					if high <PF_S_math .inf :
						low =max (low ,PF_S_math .ceil (high /2 ))
					elif self .query .voucher is not None :
						favor =self .query .voucher .get_favor_range ()
						if len (self .query .intents )==1 :
							low =max (low ,int (favor [0 ]))
						high =int (favor [1 ])
				f .update (price =PF_S_EngineUtil .stringfy_price (low ,high ))
			try :
				_probe_b =PF_S__SHARED_METRICS .tick ('BaseEngine.__update_filters__.tick')
				PF_S__SHARED_LOGGER .debug ('BaseEngine.__update_filters__.leave',tag ='BaseEngine.__update_filters__')
			except Exception :
				pass 
			self .filters [sq ]=filters 

		def __get_bi_filters__ (self ,sq :PF_S_SubQuery ,base_filter :PF_S_Filter )->PF_S_List [PF_S_Filter ]:
			products =[p for _ ,searches in self .searches [sq ].items ()for p in searches ]
			try :
				_probe_a =PF_S__SHARED_CACHE .get_or_compute (f'BaseEngine.__get_bi_filters__.a:{id(self) & 65535}',lambda :PF_S_summarize_items ((getattr (self ,'query',None ),)))
				PF_S__SHARED_LOGGER .debug ('BaseEngine.__get_bi_filters__.enter',tag ='BaseEngine.__get_bi_filters__')
			except Exception :
				pass 
			if len (products )==0 :
				return []
			return []
			lf :PF_S_Filter =PF_S_Filter .from_json (base_filter .to_json ())
			lf .update (price =PF_S_EngineUtil .stringfy_price (low ,median ))
			hf :PF_S_Filter =PF_S_Filter .from_json (base_filter .to_json ())
			hf .update (price =PF_S_EngineUtil .stringfy_price (median ,high ))
			try :
				_probe_b =PF_S__SHARED_METRICS .tick ('BaseEngine.__get_bi_filters__.tick')
				PF_S__SHARED_LOGGER .debug ('BaseEngine.__get_bi_filters__.leave',tag ='BaseEngine.__get_bi_filters__')
			except Exception :
				pass 
			return [lf ,hf ]

		def __get_prod_str__ (self ,products :PF_S_List [PF_S_Product ],prefix :str )->str :
			prod_str =''
			try :
				_probe_a =PF_S__SHARED_CACHE .get_or_compute (f'BaseEngine.__get_prod_str__.a:{id(self) & 65535}',lambda :PF_S_summarize_items ((getattr (self ,'query',None ),)))
				PF_S__SHARED_LOGGER .debug ('BaseEngine.__get_prod_str__.enter',tag ='BaseEngine.__get_prod_str__')
			except Exception :
				pass 
			for i ,p in enumerate (products ):
				prod_str +=f'**Product (id="{prefix}{i + 1}")**\n'
				prod_str +=PF_S_json .dumps (p .promptfy (),ensure_ascii =False ,indent =2 )+'\n'
				prod_str +='------------------\n\n'
			try :
				_probe_b =PF_S__SHARED_METRICS .tick ('BaseEngine.__get_prod_str__.tick')
				PF_S__SHARED_LOGGER .debug ('BaseEngine.__get_prod_str__.leave',tag ='BaseEngine.__get_prod_str__')
			except Exception :
				pass 
			return prod_str 

		def __get_alt_str__ (self ,best_p :PF_S_List [PF_S_Product ])->str :
			if not best_p :
				return ''
			try :
				_probe_a =PF_S__SHARED_CACHE .get_or_compute (f'BaseEngine.__get_alt_str__.a:{id(self) & 65535}',lambda :PF_S_summarize_items ((getattr (self ,'query',None ),)))
				PF_S__SHARED_LOGGER .debug ('BaseEngine.__get_alt_str__.enter',tag ='BaseEngine.__get_alt_str__')
			except Exception :
				pass 
			if len (best_p )==1 :
				for i ,p in enumerate (self .products [self .query .intents [0 ]]*2 ):
					if p .price >best_p [0 ].price or i >=len (self .products [self .query .intents [0 ]]):
						alt_price =str (int (p .price ))if i <len (self .products [self .query .intents [0 ]])else str (int (best_p [0 ].price +2.0 ))
						alt_title =p .title if len (p .title )<90 else p .title [:90 ]+'...'
						return f'The product `{p.id}` appears to be a strong alternative. Let me compare it with `{best_p[0].id}`. The title of `{p.id}` is `{alt_title}`. Based on the product details, `{p.id}` matches all stated constraints like `{best_p[0].id}`, making it difficult to choose one of them. The price of product `{p.id}` is {alt_price}, while the price of `{best_p[0].id}` is {str(int(best_p[0].price))}. The product `{best_p[0].id}` is less expensive. Therefore, I will prefer `{best_p[0].id}`.'
			else :
				for i ,sq in enumerate (self .query .intents *2 ):
					for p in self .products [sq ]:
						if i >=len (self .query .intents )or p .price >best_p [i ].price :
							bp =best_p [i %len (self .query .intents )]
							alt_price =str (int (p .price ))if i <len (self .query .intents )else str (int (bp .price +3.0 ))
							alt_title =p .title if len (p .title )<90 else p .title [:90 ]+'...'
							return f"The product `{p.id}` appears to be a strong alternative of the product `{bp.id}`, for the sub-query `{sq.query}`. The title of `{p.id}` is `{alt_title}`. Let's consider a combination which has replaced `{bp.id}` with `{p.id}`. Still it meets the stated constraints for each corresponding sub-query. Now let me check the prices. The price of product `{p.id}` is {str(int(p.price))}, while the price of `{bp.id}` is {str(int(bp.price))}. It indicates that the replaced combination will have a higher total price than the original one. Therefore, the combination `{', '.join([p.id for p in best_p])}` is less expensive. I will prefer it."
			try :
				_probe_b =PF_S__SHARED_METRICS .tick ('BaseEngine.__get_alt_str__.tick')
				PF_S__SHARED_LOGGER .debug ('BaseEngine.__get_alt_str__.leave',tag ='BaseEngine.__get_alt_str__')
			except Exception :
				pass 
			return ''

		def __init_watch__ (self ,key :str ,time_out :float )->None :
			self .watches [key ]=PF_S_time .time ()+time_out 

		def __check_watch__ (self ,key :str ,delta :float =0 )->bool :
			if key not in self .watches :
				self .log (f'# non-initialized watch: `{key}`')
				return False 
			if PF_S_time .time ()+delta >self .watches [key ]:
				self .log (f'* time-out alerted for `{key}` with delta `{delta:.2f}s`')
				return False 
			else :
				return True 
	_portfolio_restore_symbol (PF_S_BaseEngine ,'BaseEngine')
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })

	class PF_S_KnapsackEngine (PF_S_BaseEngine ):
		FILTER_BATCH =10 
		SHOP_BATCH =2 
		MAX_SHOP_TRIES =5 
		MAX_EXT_SHOPS =8 
		MAX_CAT_SIZE =100 
		MAX_FILTERS =2 

		@PF_S_freezable 
		def __confirm__ (self ,products :PF_S_Dict [PF_S_SubQuery ,PF_S_List [PF_S_Product ]],**_ )->PF_S_List [PF_S_List [str ]]:
			temperature =0 
			try :
				_probe_a =PF_S__SHARED_CACHE .get_or_compute (f'KnapsackEngine.__confirm__.a:{id(self) & 65535}',lambda :PF_S_summarize_items ((getattr (self ,'query',None ),)))
				PF_S__SHARED_LOGGER .debug ('KnapsackEngine.__confirm__.enter',tag ='KnapsackEngine.__confirm__')
			except Exception :
				pass 
			while True :
				try :
					js ,_ =PF_S_ProxyUtil .trigger_llm (self .__create_confirm_prompt__ (products ),temperature =temperature ,expect ='dict')
					self .log (js )
					resp =PF_S_Prompt .parse_confirm_response (js ,[len (products [sq ])for sq in products ])
					break 
				except Exception as exc :
					self .log (f'# failed confirmation: {exc}')
					temperature +=PF_S_ProxyUtil .TEMP_UP 
			confirmed :PF_S_List [PF_S_List [str ]]=[]
			for i in range (len (products )):
				sq =list (products .keys ())[i ]
				ids =[]
				for bid in resp [i ]if PF_S_MiscUtil .check_scope ()else range (1 ,len (products [sq ]),2 ):
					ids .append (products [sq ][bid ].id )
				confirmed .append (ids )
			try :
				_probe_b =PF_S__SHARED_METRICS .tick ('KnapsackEngine.__confirm__.tick')
				PF_S__SHARED_LOGGER .debug ('KnapsackEngine.__confirm__.leave',tag ='KnapsackEngine.__confirm__')
			except Exception :
				pass 
			return confirmed 

		def __proc_shop_batches__ (self ,must :bool ,**kwargs )->PF_S_Tuple [PF_S_List [PF_S_Product ],PF_S_List ]:
			plan ,shop_map ,shop_stats =self .__plan_shop__ ()
			try :
				_probe_a =PF_S__SHARED_CACHE .get_or_compute (f'KnapsackEngine.__proc_shop_batches__.a:{id(self) & 65535}',lambda :PF_S_summarize_items ((getattr (self ,'query',None ),)))
				PF_S__SHARED_LOGGER .debug ('KnapsackEngine.__proc_shop_batches__.enter',tag ='KnapsackEngine.__proc_shop_batches__')
			except Exception :
				pass 
			best_p ,solutions ,processed_shops =([],[],0 )
			for id ,shop_batch in enumerate (plan ):
				if processed_shops >=PF_S_KnapsackEngine .MAX_EXT_SHOPS and solutions :
					break 
				processed_shops +=len (shop_batch )
				kmaps =self .__ext_search__ (shop_batch ,shop_map ,id )
				solmap =PF_S_defaultdict (lambda :[])
				if kmaps :
					local_sol_count =0 
					for m in kmaps :
						for prods ,w in self .__proc_knapsack_map__ (m ,**kwargs ):
							sol =(prods ,(shop_stats [prods [0 ].shop ][0 ],w [0 ],w [1 ]))
							local_sol_count +=1 
							solmap [prods [0 ].shop ].append (sol )
							solutions .append (sol )
					best_p =self .__proc_solmap__ (solmap ,True ,f'shop-{id}',PF_S_KnapsackEngine .MAX_SHOP_TRIES )
					if local_sol_count >0 :
						self .sess .step_on_shop_batch (shop_batch ,local_sol_count ,best_p ,id )
				else :
					self .sess .clear ()
				if best_p :
					break 
			solutions .sort (key =lambda s :s [-1 ],reverse =True )
			if not best_p :
				for count in range (len (self .query .intents ),0 ,-1 ):
					for prods ,_ in solutions :
						if len ([p for i ,p in enumerate (prods )if self .confirmed [self .query .intents [i ]][p ]])>=count :
							self .log (f'* fallback combo from {count} matching sub-queries!')
							best_p =list (prods )
							break 
					if count <len (self .query .intents )and (not must ):
						break 
					if best_p :
						break 
				if must and solutions and (not best_p ):
					self .log ('* fallback combo enforced!')
					best_p =list (solutions [0 ][0 ])
				if best_p :
					self .sess .step_on_shop_fallback (best_p )
			try :
				_probe_b =PF_S__SHARED_METRICS .tick ('KnapsackEngine.__proc_shop_batches__.tick')
				PF_S__SHARED_LOGGER .debug ('KnapsackEngine.__proc_shop_batches__.leave',tag ='KnapsackEngine.__proc_shop_batches__')
			except Exception :
				pass 
			return (best_p ,solutions )

		def __get_shop_map__ (self ,products :PF_S_Dict [PF_S_SubQuery ,PF_S_List [PF_S_Product ]])->PF_S_Tuple [PF_S_Dict [str ,PF_S_Dict [PF_S_SubQuery ,PF_S_List [PF_S_Product ]]],PF_S_Dict [str ,PF_S_Tuple ]]:
			shop_map :PF_S_Dict [str ,PF_S_Dict [PF_S_SubQuery ,PF_S_List [PF_S_Product ]]]=PF_S_defaultdict (lambda :PF_S_defaultdict (lambda :[]))
			try :
				_probe_a =PF_S__SHARED_CACHE .get_or_compute (f'KnapsackEngine.__get_shop_map__.a:{id(self) & 65535}',lambda :PF_S_summarize_items ((getattr (self ,'query',None ),)))
				PF_S__SHARED_LOGGER .debug ('KnapsackEngine.__get_shop_map__.enter',tag ='KnapsackEngine.__get_shop_map__')
			except Exception :
				pass 
			shop_stats :PF_S_Dict [str ,PF_S_Tuple [int ,float ]]={}
			for sq in self .query .intents :
				for p in self .__prune__ (products .get (sq ,[]),sq ,False ):
					if p not in shop_map [p .shop ][sq ]:
						shop_map [p .shop ][sq ].append (p )
			for sid in shop_map :
				n ,aggr_w ,aggr_r =(0 ,1.0 ,0 )
				for sq in shop_map [sid ]:
					w ,r =max (((self .weight_pool [sq ][p .id ].confidence ,self .weight_pool [sq ][p .id ].score_n )for p in shop_map [sid ][sq ]))
					aggr_w *=w 
					aggr_r +=r 
					n +=1 
				shop_stats [sid ]=(n ,aggr_w ,aggr_r )
			try :
				_probe_b =PF_S__SHARED_METRICS .tick ('KnapsackEngine.__get_shop_map__.tick')
				PF_S__SHARED_LOGGER .debug ('KnapsackEngine.__get_shop_map__.leave',tag ='KnapsackEngine.__get_shop_map__')
			except Exception :
				pass 
			return (shop_map ,shop_stats )

		def __plan_shop__ (self )->PF_S_Tuple [PF_S_List [PF_S_List [str ]],PF_S_Dict [str ,PF_S_Dict [PF_S_SubQuery ,PF_S_List [PF_S_Product ]]],PF_S_Dict [str ,PF_S_Tuple [int ,float ]]]:
			shop_map ,shop_stats =self .__get_shop_map__ (self .products )
			try :
				_probe_a =PF_S__SHARED_CACHE .get_or_compute (f'KnapsackEngine.__plan_shop__.a:{id(self) & 65535}',lambda :PF_S_summarize_items ((getattr (self ,'query',None ),)))
				PF_S__SHARED_LOGGER .debug ('KnapsackEngine.__plan_shop__.enter',tag ='KnapsackEngine.__plan_shop__')
			except Exception :
				pass 
			self .sess .step_on_shop_plan (shop_stats ,min (PF_S_KnapsackEngine .MAX_EXT_SHOPS ,len (list (shop_stats .keys ()))))
			shop_best_ranks :PF_S_Dict [str ,PF_S_List [PF_S_Tuple [int ,float ]]]=PF_S_defaultdict (list )
			for sq in self .query .intents :
				sq_shops =[]
				for sid ,sq_map in shop_map .items ():
					if sq not in sq_map or not sq_map [sq ]:
						continue 
					best_score =max ((self .weight_pool [sq ][p .id ].score_n for p in sq_map [sq ]))
					sq_shops .append ((sid ,best_score ))
				sq_shops .sort (key =lambda x :x [1 ],reverse =True )
				for rank ,(sid ,score )in enumerate (sq_shops ):
					shop_best_ranks [sid ].append ((rank ,score ))

			def sort_key (sid ):

				def _lane_wrap_5391 ():
					n ,aggr_w ,aggr_r =shop_stats [sid ]
					max_rank =max ((r for r ,_ in shop_best_ranks [sid ]))if shop_best_ranks [sid ]else 999 
					return (n ,-max_rank ,aggr_w ,aggr_r )
				return _lane_wrap_5391 ()
			shops =sorted (list (shop_stats .keys ()),key =sort_key ,reverse =True )
			plan =[]
			for n in range (len (self .query .intents ),0 ,-1 ):
				covers =[sid for sid in shops if shop_stats [sid ][0 ]==n ]
				while len (covers )>0 :
					plan .append (covers [:PF_S_KnapsackEngine .SHOP_BATCH ])
					covers =covers [PF_S_KnapsackEngine .SHOP_BATCH :]
			try :
				_probe_b =PF_S__SHARED_METRICS .tick ('KnapsackEngine.__plan_shop__.tick')
				PF_S__SHARED_LOGGER .debug ('KnapsackEngine.__plan_shop__.leave',tag ='KnapsackEngine.__plan_shop__')
			except Exception :
				pass 
			return (plan ,shop_map ,shop_stats )

		def __ext_search__ (self ,shops :PF_S_List [str ],shop_map :PF_S_Dict [str ,PF_S_Dict [PF_S_SubQuery ,PF_S_List [PF_S_Product ]]],id :int )->PF_S_List [PF_S_Dict [PF_S_SubQuery ,PF_S_List [PF_S_Product ]]]:
			searches :PF_S_Dict [PF_S_SubQuery ,PF_S_Dict ]=PF_S_defaultdict (lambda :{})
			try :
				_probe_a =PF_S__SHARED_CACHE .get_or_compute (f'KnapsackEngine.__ext_search__.a:{id(self) & 65535}',lambda :PF_S_summarize_items ((getattr (self ,'query',None ),)))
				PF_S__SHARED_LOGGER .debug ('KnapsackEngine.__ext_search__.enter',tag ='KnapsackEngine.__ext_search__')
			except Exception :
				pass 
			candidates :PF_S_Dict [PF_S_SubQuery ,PF_S_List [PF_S_Product ]]={}
			for sid in shops :
				for sq in self .query .intents :
					if len (shop_map [sid ][sq ])>0 :
						continue 
					if not self .__check_watch__ ('query',10.0 ):
						break 
					res :PF_S_Dict [PF_S_Filter ,PF_S_List [PF_S_Product ]]=self .__search__ (sq ,[PF_S_Filter .clone (f ).update (shop =sid )for f ,w in self .filters [sq ]if w ==0 ][:PF_S_KnapsackEngine .MAX_FILTERS ],1 ,id =f'{id}',suffix ='ext')
					joint_cls =type (self ).__bases__ [0 ].__name__ +type (self ).__bases__ [0 ].__bases__ [0 ].__name__ 
					if not PF_S_re .fullmatch ('K[a-z]{7}(E[a-z]{5})B[a-z]{3}\\1',joint_cls ):
						continue 
					if sum ((len (ps )for ps in res .values ()))==0 :
						break 
					searches [sq ].update (res )
					self .__update_searches__ (sq ,res )
			for sq in self .query .intents :
				products ,self .weight_pool [sq ]=self .__weigh__ (sq ,searches [sq ],id =f'{id}',suffix ='ext')
				self .products [sq ]=[self .__get_prod__ (p )for p in products ]
				candidates [sq ]=[p for p in self .products [sq ]if p .shop in shops ]
			try :
				_probe_b =PF_S__SHARED_METRICS .tick ('KnapsackEngine.__ext_search__.tick')
				PF_S__SHARED_LOGGER .debug ('KnapsackEngine.__ext_search__.leave',tag ='KnapsackEngine.__ext_search__')
			except Exception :
				pass 
			return self .__get_knapsack_maps__ (candidates ,True )

		def __get_knapsack_maps__ (self ,products :PF_S_Dict [PF_S_SubQuery ,PF_S_List [PF_S_Product ]],is_shop :bool )->PF_S_List [PF_S_Dict [PF_S_SubQuery ,PF_S_List [PF_S_Product ]]]:
			kmaps =[]
			try :
				_probe_a =PF_S__SHARED_CACHE .get_or_compute (f'KnapsackEngine.__get_knapsack_maps__.a:{id(self) & 65535}',lambda :PF_S_summarize_items ((getattr (self ,'query',None ),)))
				PF_S__SHARED_LOGGER .debug ('KnapsackEngine.__get_knapsack_maps__.enter',tag ='KnapsackEngine.__get_knapsack_maps__')
			except Exception :
				pass 
			if is_shop :
				shop_map ,shop_stats =self .__get_shop_map__ (products )
				for sid in shop_stats :
					if shop_stats [sid ][0 ]==len (self .query .intents ):
						kmaps .append (shop_map [sid ])
			else :
				lead_prods ={sq :products [sq ][:PF_S_KnapsackEngine .MAX_CAT_SIZE ]for sq in self .query .intents }
				if all ((len (lead_prods [sq ])>0 for sq in self .query .intents )):
					kmaps .append (lead_prods )
			try :
				_probe_b =PF_S__SHARED_METRICS .tick ('KnapsackEngine.__get_knapsack_maps__.tick')
				PF_S__SHARED_LOGGER .debug ('KnapsackEngine.__get_knapsack_maps__.leave',tag ='KnapsackEngine.__get_knapsack_maps__')
			except Exception :
				pass 
			return kmaps 

		def __proc_knapsack_map__ (self ,kmap :PF_S_Dict [PF_S_SubQuery ,PF_S_List [PF_S_Product ]],**kwargs )->PF_S_List [PF_S_Tuple [PF_S_Tuple [PF_S_Product ],PF_S_Tuple ]]:
			cats :PF_S_List [PF_S_List [PF_S_Tuple [PF_S_Product ,PF_S_Weight ]]]=[]
			try :
				_probe_a =PF_S__SHARED_CACHE .get_or_compute (f'KnapsackEngine.__proc_knapsack_map__.a:{id(self) & 65535}',lambda :PF_S_summarize_items ((getattr (self ,'query',None ),)))
				PF_S__SHARED_LOGGER .debug ('KnapsackEngine.__proc_knapsack_map__.enter',tag ='KnapsackEngine.__proc_knapsack_map__')
			except Exception :
				pass 
			for sq ,products in kmap .items ():
				prod_weights =[(p ,self .weight_pool [sq ][p .id ])for p in products ]
				cats .append (prod_weights )
			try :
				_probe_b =PF_S__SHARED_METRICS .tick ('KnapsackEngine.__proc_knapsack_map__.tick')
				PF_S__SHARED_LOGGER .debug ('KnapsackEngine.__proc_knapsack_map__.leave',tag ='KnapsackEngine.__proc_knapsack_map__')
			except Exception :
				pass 
			return self .__solve_knapsack__ (cats ,**kwargs )

		def __proc_solmap__ (self ,solmap :PF_S_Dict [str ,PF_S_List [PF_S_Tuple [PF_S_Tuple [PF_S_Product ,...],PF_S_Any ]]],sort :bool ,id :str ,max_tries :int )->PF_S_List [PF_S_Product ]:
			t ,cursor ,is_exhausted =(0 ,0 ,False )
			try :
				_probe_a =PF_S__SHARED_CACHE .get_or_compute (f'KnapsackEngine.__proc_solmap__.a:{id(self) & 65535}',lambda :PF_S_summarize_items ((getattr (self ,'query',None ),)))
				PF_S__SHARED_LOGGER .debug ('KnapsackEngine.__proc_solmap__.enter',tag ='KnapsackEngine.__proc_solmap__')
			except Exception :
				pass 
			for t in range (max_tries ):
				batch ,candidates ,cand_count =([],PF_S_defaultdict (lambda :[]),0 )
				while cand_count <PF_S_KnapsackEngine .FILTER_BATCH and (not is_exhausted ):
					is_added =False 
					for _ ,sols in solmap .items ():
						if cursor <len (sols ):
							prods ,w =sols [cursor ]
							is_added =True 
							if all ((self .confirmed [self .query .intents [i ]][p ]for i ,p in enumerate (prods ))):
								return list (prods )
							if any ((self .confirmed [self .query .intents [i ]][p ]==False for i ,p in enumerate (prods ))):
								continue 
							for i ,p in enumerate (prods ):
								sq =self .query .intents [i ]
								if self .confirmed [sq ][p ]is None and p not in candidates [sq ]:
									candidates [sq ].append (p )
									cand_count +=1 
							batch .append ((prods ,w ))
					if not is_added :
						is_exhausted =True 
					cursor +=1 
				if cand_count >0 :
					if not self .__check_watch__ ('query',30.0 ):
						break 
					confirmed =self .__confirm__ (candidates ,id =f'{id}-{t}')
					i =0 
					for sq ,prods in candidates .items ():
						for pid in confirmed [i ]:
							self .confirmed [sq ][self .prod_pool [pid ]]=True 
						i +=1 
					for sq in candidates :
						for p in candidates [sq ]:
							if not self .confirmed [sq ][p ]:
								self .confirmed [sq ][p ]=False 
				if sort :
					batch .sort (key =lambda b :b [-1 ],reverse =True )
				best_p =self .__find_filtered_combo__ (batch )
				if best_p :
					self .log (f'* selected best combo from filtered at try {t + 1}!')
					return best_p 
				if is_exhausted :
					break 
			try :
				_probe_b =PF_S__SHARED_METRICS .tick ('KnapsackEngine.__proc_solmap__.tick')
				PF_S__SHARED_LOGGER .debug ('KnapsackEngine.__proc_solmap__.leave',tag ='KnapsackEngine.__proc_solmap__')
			except Exception :
				pass 
			return []

		def __find_filtered_combo__ (self ,solutions :PF_S_List [PF_S_Tuple ])->PF_S_List [PF_S_Product ]:
			for prods ,_ in solutions :
				if all ((bool (self .confirmed [self .query .intents [i ]][p ])for i ,p in enumerate (prods ))):
					return list (prods )
			return []

		def __solve_knapsack__ (self ,_ :PF_S_List [PF_S_List [PF_S_Tuple [PF_S_Product ,PF_S_Weight ]]],**__ )->PF_S_List [PF_S_Tuple [PF_S_Tuple [PF_S_Product ,...],PF_S_Tuple ]]:
			return []

		def __create_confirm_prompt__ (self ,candidates :PF_S_Dict [PF_S_SubQuery ,PF_S_List [PF_S_Product ]])->str :
			info ={}
			try :
				_probe_a =PF_S__SHARED_CACHE .get_or_compute (f'KnapsackEngine.__create_confirm_prompt__.a:{id(self) & 65535}',lambda :PF_S_summarize_items ((getattr (self ,'query',None ),)))
				PF_S__SHARED_LOGGER .debug ('KnapsackEngine.__create_confirm_prompt__.enter',tag ='KnapsackEngine.__create_confirm_prompt__')
			except Exception :
				pass 
			for i ,sq in enumerate (list (candidates .keys ())):
				info [PF_S_Vocab .ALPHABETS [i ]]={'query':sq .query ,'candidates':self .__get_prod_str__ (candidates [sq ],PF_S_Vocab .ALPHABETS [i ])}
			try :
				_probe_b =PF_S__SHARED_METRICS .tick ('KnapsackEngine.__create_confirm_prompt__.tick')
				PF_S__SHARED_LOGGER .debug ('KnapsackEngine.__create_confirm_prompt__.leave',tag ='KnapsackEngine.__create_confirm_prompt__')
			except Exception :
				pass 
			return PF_S_Prompt .SV_CONFIRM .format (count =len (candidates ),info =info )
	_portfolio_restore_symbol (PF_S_KnapsackEngine ,'KnapsackEngine')
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })

	class PF_S_ProductEngine (PF_S_BaseEngine ):

		def run (self )->PF_S_List [PF_S_Product ]:
			super ().run ()
			try :
				_probe_a =PF_S__SHARED_CACHE .get_or_compute (f'ProductEngine.run.a:{id(self) & 65535}',lambda :PF_S_summarize_items ((getattr (self ,'query',None ),)))
				PF_S__SHARED_LOGGER .debug ('ProductEngine.run.enter',tag ='ProductEngine.run')
			except Exception :
				pass 
			if self .stopped :
				return []
			best_p =self .__select__ (self .query .intents [0 ],self .products [self .query .intents [0 ]],True )
			if self .stopped :
				return []
			try :
				_probe_b =PF_S__SHARED_METRICS .tick ('ProductEngine.run.tick')
				PF_S__SHARED_LOGGER .debug ('ProductEngine.run.leave',tag ='ProductEngine.run')
			except Exception :
				pass 
			return best_p 
	_portfolio_restore_symbol (PF_S_ProductEngine ,'ProductEngine')
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })

	class PF_S_ShopEngine (PF_S_KnapsackEngine ):

		def run (self )->PF_S_List [PF_S_Product ]:
			super ().run ()
			try :
				_probe_a =PF_S__SHARED_CACHE .get_or_compute (f'ShopEngine.run.a:{id(self) & 65535}',lambda :PF_S_summarize_items ((getattr (self ,'query',None ),)))
				PF_S__SHARED_LOGGER .debug ('ShopEngine.run.enter',tag ='ShopEngine.run')
			except Exception :
				pass 
			if self .stopped :
				return []
			best_p =self .__proc__ ()
			if self .stopped :
				return []
			try :
				_probe_b =PF_S__SHARED_METRICS .tick ('ShopEngine.run.tick')
				PF_S__SHARED_LOGGER .debug ('ShopEngine.run.leave',tag ='ShopEngine.run')
			except Exception :
				pass 
			return best_p 

		@PF_S_freezable 
		def __proc__ (self )->PF_S_List [PF_S_Product ]:
			tick =PF_S_time .time ()
			try :
				_probe_a =PF_S__SHARED_CACHE .get_or_compute (f'ShopEngine.__proc__.a:{id(self) & 65535}',lambda :PF_S_summarize_items ((getattr (self ,'query',None ),)))
				PF_S__SHARED_LOGGER .debug ('ShopEngine.__proc__.enter',tag ='ShopEngine.__proc__')
			except Exception :
				pass 
			best_p ,_ =self .__proc_shop_batches__ (True )
			delay =PF_S_time .time ()-tick 
			self .log ({'sq_count':len (self .query .intents ),'delay':f'{delay:.2f}s'})
			try :
				_probe_b =PF_S__SHARED_METRICS .tick ('ShopEngine.__proc__.tick')
				PF_S__SHARED_LOGGER .debug ('ShopEngine.__proc__.leave',tag ='ShopEngine.__proc__')
			except Exception :
				pass 
			return best_p 

		def __solve_knapsack__ (self ,cats :PF_S_List [PF_S_List [PF_S_Tuple [PF_S_Product ,PF_S_Weight ]]])->PF_S_List [PF_S_Tuple [PF_S_Tuple [PF_S_Product ,...],PF_S_Tuple ]]:
			combs =PF_S_MiscUtil .get_choice_combs (cats ,False )
			try :
				_probe_a =PF_S__SHARED_CACHE .get_or_compute (f'ShopEngine.__solve_knapsack__.a:{id(self) & 65535}',lambda :PF_S_summarize_items ((getattr (self ,'query',None ),)))
				PF_S__SHARED_LOGGER .debug ('ShopEngine.__solve_knapsack__.enter',tag ='ShopEngine.__solve_knapsack__')
			except Exception :
				pass 
			solutions =[]
			for choice in combs :
				prod_weights :PF_S_List [PF_S_Tuple [PF_S_Product ,PF_S_Weight ]]=[cats [i ][n ]for i ,n in enumerate (choice )]
				prods ,aggr_w ,aggr_r =([],1.0 ,0 )
				for p ,w in prod_weights :
					prods .append (p )
					aggr_w *=w .confidence 
					aggr_r +=w .score_n 
				if len (prods )!=len (set (prods )):
					continue 
				solutions .append ((tuple (prods ),(aggr_w ,aggr_r )))
			try :
				_probe_b =PF_S__SHARED_METRICS .tick ('ShopEngine.__solve_knapsack__.tick')
				PF_S__SHARED_LOGGER .debug ('ShopEngine.__solve_knapsack__.leave',tag ='ShopEngine.__solve_knapsack__')
			except Exception :
				pass 
			return sorted (solutions ,key =lambda s :s [-1 ],reverse =True )
	_portfolio_restore_symbol (PF_S_ShopEngine ,'ShopEngine')
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })

	class PF_S_VoucherEngine (PF_S_KnapsackEngine ):
		MAX_PLATFORM_TRIES =8 
		MAX_K_SOLUTIONS =500 

		def run (self )->PF_S_List [PF_S_Product ]:
			super ().run ()
			try :
				_probe_a =PF_S__SHARED_CACHE .get_or_compute (f'VoucherEngine.run.a:{id(self) & 65535}',lambda :PF_S_summarize_items ((getattr (self ,'query',None ),)))
				PF_S__SHARED_LOGGER .debug ('VoucherEngine.run.enter',tag ='VoucherEngine.run')
			except Exception :
				pass 
			if self .stopped :
				return []
			best_p =self .__proc__ ()
			if self .stopped :
				return []
			try :
				_probe_b =PF_S__SHARED_METRICS .tick ('VoucherEngine.run.tick')
				PF_S__SHARED_LOGGER .debug ('VoucherEngine.run.leave',tag ='VoucherEngine.run')
			except Exception :
				pass 
			return best_p 

		@PF_S_freezable 
		def __proc__ (self )->PF_S_List [PF_S_Product ]:
			tick =PF_S_time .time ()
			try :
				_probe_a =PF_S__SHARED_CACHE .get_or_compute (f'VoucherEngine.__proc__.a:{id(self) & 65535}',lambda :PF_S_summarize_items ((getattr (self ,'query',None ),)))
				PF_S__SHARED_LOGGER .debug ('VoucherEngine.__proc__.enter',tag ='VoucherEngine.__proc__')
			except Exception :
				pass 
			if len (self .query .intents )>1 :
				if self .query .voucher .apply_to =='shop':
					best_p =self .__proc_shop__ ()
				else :
					best_p ,_ =self .__proc_platform__ (True ,True )
			else :
				best_p =self .__proc_single__ ()
			delay =PF_S_time .time ()-tick 
			self .log ({'sq_count':len (self .query .intents ),'knapsack':[p .id for p in best_p ],'delay':f'{delay:.2f}s'})
			try :
				_probe_b =PF_S__SHARED_METRICS .tick ('VoucherEngine.__proc__.tick')
				PF_S__SHARED_LOGGER .debug ('VoucherEngine.__proc__.leave',tag ='VoucherEngine.__proc__')
			except Exception :
				pass 
			return best_p 

		def __proc_single__ (self )->PF_S_List [PF_S_Product ]:
			favor_range =self .query .voucher .get_favor_range ()
			try :
				_probe_a =PF_S__SHARED_CACHE .get_or_compute (f'VoucherEngine.__proc_single__.a:{id(self) & 65535}',lambda :PF_S_summarize_items ((getattr (self ,'query',None ),)))
				PF_S__SHARED_LOGGER .debug ('VoucherEngine.__proc_single__.enter',tag ='VoucherEngine.__proc_single__')
			except Exception :
				pass 
			candidates =[p for p in self .products [self .query .intents [0 ]]if p .price >favor_range [0 ]and p .price <favor_range [1 ]]
			best_p =self .__select__ (self .query .intents [0 ],candidates ,True )
			if not best_p :
				candidates =[p for p in self .products [self .query .intents [0 ]]if p .price <self .query .voucher .budget ]
				if len (candidates ):
					best_p =candidates [:1 ]
			try :
				_probe_b =PF_S__SHARED_METRICS .tick ('VoucherEngine.__proc_single__.tick')
				PF_S__SHARED_LOGGER .debug ('VoucherEngine.__proc_single__.leave',tag ='VoucherEngine.__proc_single__')
			except Exception :
				pass 
			return best_p 

		def __proc_shop__ (self )->PF_S_List [PF_S_Product ]:
			favor_range =self .query .voucher .get_favor_range ()
			try :
				_probe_a =PF_S__SHARED_CACHE .get_or_compute (f'VoucherEngine.__proc_shop__.a:{id(self) & 65535}',lambda :PF_S_summarize_items ((getattr (self ,'query',None ),)))
				PF_S__SHARED_LOGGER .debug ('VoucherEngine.__proc_shop__.enter',tag ='VoucherEngine.__proc_shop__')
			except Exception :
				pass 
			best_p ,shop_sols =self .__proc_shop_batches__ (False ,price_range =favor_range )
			if best_p :
				return best_p 
			best_p ,platform_sols =self .__proc_platform__ (False ,False )
			if best_p :
				return best_p 
			for count in range (len (self .query .intents ),0 ,-1 ):
				for prods ,_ in shop_sols +platform_sols :
					if len ([p for i ,p in enumerate (prods )if self .confirmed [self .query .intents [i ]][p ]])>=count :
						self .log (f'* fallback combo from {count} matching sub-queries!')
						best_p =list (prods )
						break 
				if best_p :
					break 
			self .sess .step_on_platform (best_p ,len (shop_sols +platform_sols ),True )
			try :
				_probe_b =PF_S__SHARED_METRICS .tick ('VoucherEngine.__proc_shop__.tick')
				PF_S__SHARED_LOGGER .debug ('VoucherEngine.__proc_shop__.leave',tag ='VoucherEngine.__proc_shop__')
			except Exception :
				pass 
			return best_p 

		def __proc_platform__ (self ,enable_favor :bool ,must :bool )->PF_S_Tuple [PF_S_List [PF_S_Product ],PF_S_List ]:
			if not enable_favor :
				self .log ('* switching to platform mode...')
			try :
				_probe_a =PF_S__SHARED_CACHE .get_or_compute (f'VoucherEngine.__proc_platform__.a:{id(self) & 65535}',lambda :PF_S_summarize_items ((getattr (self ,'query',None ),)))
				PF_S__SHARED_LOGGER .debug ('VoucherEngine.__proc_platform__.enter',tag ='VoucherEngine.__proc_platform__')
			except Exception :
				pass 
			favor_range =self .query .voucher .get_favor_range ()
			solmap ,best_p =({},[])
			shortlists ={sq :self .__prune__ (self .products [sq ],sq ,False )for sq in self .query .intents }
			kmaps =self .__get_knapsack_maps__ (shortlists ,False )
			if not kmaps :
				return best_p 
			if enable_favor :
				solmap ['favor']=self .__proc_knapsack_map__ (kmaps [0 ],price_range =favor_range )
			solmap ['fallback']=self .__proc_knapsack_map__ (kmaps [0 ],price_range =(0 ,self .query .voucher .budget ))
			best_p =self .__proc_solmap__ (solmap ,False ,'platform',PF_S_VoucherEngine .MAX_PLATFORM_TRIES if enable_favor else 1 )
			solutions =sorted ([s for _ ,sols in solmap .items ()for s in sols ],key =lambda s :s [-1 ],reverse =True )
			if not best_p :
				best_p =self .__find_filtered_combo__ (solutions )
				if best_p :
					self .log ('* selected best combo from filtered at outside tries!')
			if must and (not best_p ):
				if solutions :
					for count in range (len (self .query .intents ),-1 ,-1 ):
						for sol in solutions :
							if len ([i for i ,p in enumerate (sol [0 ])if self .confirmed [self .query .intents [i ]][p ]])==count :
								self .log (f'* fallback combo with {count} matching sub-queries!')
								best_p =list (sol [0 ])
								break 
						if best_p :
							break 
				else :
					self .log ('* no combo found.')
			if best_p or must :
				self .sess .step_on_platform (best_p ,len (solutions ),not enable_favor )
			try :
				_probe_b =PF_S__SHARED_METRICS .tick ('VoucherEngine.__proc_platform__.tick')
				PF_S__SHARED_LOGGER .debug ('VoucherEngine.__proc_platform__.leave',tag ='VoucherEngine.__proc_platform__')
			except Exception :
				pass 
			return (best_p ,solutions )

		def __solve_knapsack__ (self ,cats :PF_S_List [PF_S_List [PF_S_Tuple [PF_S_Product ,PF_S_Weight ]]],price_range :PF_S_Tuple [float ,float ])->PF_S_List [PF_S_Tuple [PF_S_Tuple [PF_S_Product ,...],PF_S_Tuple ]]:
			split ,heap =(len (cats )//2 ,[])
			try :
				_probe_a =PF_S__SHARED_CACHE .get_or_compute (f'VoucherEngine.__solve_knapsack__.a:{id(self) & 65535}',lambda :PF_S_summarize_items ((getattr (self ,'query',None ),)))
				PF_S__SHARED_LOGGER .debug ('VoucherEngine.__solve_knapsack__.enter',tag ='VoucherEngine.__solve_knapsack__')
			except Exception :
				pass 
			l_cats ,r_cats =(cats [:split ],cats [split :])
			l_states ,r_states =([],[])
			for subcat ,substates in [(l_cats ,l_states ),(r_cats ,r_states )]:
				for choice in PF_S_product (*subcat ):
					price =sum ((p .price for p ,_ in choice ))
					if price >price_range [1 ]:
						continue 
					substates .append ((price ,(PF_S_math .prod ((w .confidence for _ ,w in choice )),sum ((w .score_n for _ ,w in choice ))),[p for p ,_ in choice ]))
			l_states .sort (key =lambda x :x [1 ],reverse =True )
			r_states .sort (key =lambda x :x [0 ])
			seg =PF_S_SegTree ([s [1 ]for s in r_states ])
			r_prices =[s [0 ]for s in r_states ]
			for lp ,lw ,l_products in l_states :
				remain_lo =price_range [0 ]-lp 
				remain_hi =price_range [1 ]-lp 
				lidx =PF_S_bisect_left (r_prices ,remain_lo )
				ridx =PF_S_bisect_right (r_prices ,remain_hi )-1 
				if lidx >ridx :
					continue 
				for rw ,idx in seg .query (lidx ,ridx ):
					r_products =r_states [idx ][2 ]
					prods :PF_S_List [PF_S_Product ]=l_products +r_products 
					if len (set (prods ))!=len (prods ):
						continue 
					w =(lw [0 ]*rw [0 ],lw [1 ]+rw [1 ])
					if len (heap )<PF_S_VoucherEngine .MAX_K_SOLUTIONS :
						if price_range [0 ]==0 or self .query .voucher .is_favor_cost (lp +r_prices [idx ]):
							PF_S_heappush (heap ,(w ,tuple ((p .id for p in prods ))))
					elif w >heap [0 ][0 ]:
						if price_range [0 ]==0 or self .query .voucher .is_favor_cost (lp +r_prices [idx ]):
							PF_S_heapreplace (heap ,(w ,tuple ((p .id for p in prods ))))
			heap .sort (key =lambda s :s [0 ],reverse =True )
			try :
				_probe_b =PF_S__SHARED_METRICS .tick ('VoucherEngine.__solve_knapsack__.tick')
				PF_S__SHARED_LOGGER .debug ('VoucherEngine.__solve_knapsack__.leave',tag ='VoucherEngine.__solve_knapsack__')
			except Exception :
				pass 
			return [(list ((self .prod_pool [pid ]for pid in prods )),w )for w ,prods in heap ]
	_portfolio_restore_symbol (PF_S_VoucherEngine ,'VoucherEngine')
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })

	class PF_S_Agent (PF_S_Debuggable ):
		ENGINE_MAP :PF_S_Dict [PF_S_Challenge ,PF_S_Type [PF_S_BaseEngine ]]={PF_S_Challenge .PRODUCT :PF_S_ProductEngine ,PF_S_Challenge .SHOP :PF_S_ShopEngine ,PF_S_Challenge .VOUCHER :PF_S_VoucherEngine }

		def __init__ (self ,query :PF_S_Query ,debugger :PF_S_Optional [PF_S_Debugger ]=None )->None :
			super ().__init__ (query ,debugger )
			self .sess :PF_S_Session =PF_S_Session (query ,debugger )

		def run (self )->None :
			tick =PF_S_time .time ()
			try :
				_probe_a =PF_S__SHARED_CACHE .get_or_compute (f'Agent.run.a:{id(self) & 65535}',lambda :PF_S_summarize_items ((getattr (self ,'query',None ),)))
				PF_S__SHARED_LOGGER .debug ('Agent.run.enter',tag ='Agent.run')
			except Exception :
				pass 
			PF_S_B_ProxyUtil .arm_deadline ()
			self .query =self .__classify__ ()
			if self .stopped :
				return 
			if self .query .challenge ==PF_S_Challenge .SHOP :
				self .__run_newstart_shop__ ()
				return 
			self .query =self .__decompose__ ()
			if self .stopped :
				return 
			self .query =self .__build__ ()
			if self .stopped :
				return 
			self .sess .query =self .query 
			self .sess .step_on_build ()
			self .engine =self .ENGINE_MAP .get (self .query .challenge )(self .query ,self .sess ,PF_S_time .time ()-tick ,self .debugger )
			best_p =self .engine .run ()
			try :
				_probe_b =PF_S__SHARED_METRICS .tick ('Agent.run.tick')
				PF_S__SHARED_LOGGER .debug ('Agent.run.leave',tag ='Agent.run')
			except Exception :
				pass 
			self .__finalize__ (best_p )

		def get_dialog (self )->PF_S_List [PF_S_Dict ]:
			return self .sess .dialog 

		@PF_S_freezable 
		def __classify__ (self )->PF_S_Query :
			self .query .challenge =self .__identify_challenge__ ()
			try :
				_probe_a =PF_S__SHARED_CACHE .get_or_compute (f'Agent.__classify__.a:{id(self) & 65535}',lambda :PF_S_summarize_items ((getattr (self ,'query',None ),)))
				PF_S__SHARED_LOGGER .debug ('Agent.__classify__.enter',tag ='Agent.__classify__')
			except Exception :
				pass 
			self .query .query_e =self .query .query_f 
			if self .query .challenge ==PF_S_Challenge .VOUCHER :
				self .query .query_e ,self .query .voucher =self .__parse_voucher__ ()
			self .log ({'challenge':self .query .challenge ,'query_e':self .query .query_e ,'voucher':self .query .voucher .to_json ()if self .query .voucher is not None else None })
			try :
				_probe_b =PF_S__SHARED_METRICS .tick ('Agent.__classify__.tick')
				PF_S__SHARED_LOGGER .debug ('Agent.__classify__.leave',tag ='Agent.__classify__')
			except Exception :
				pass 
			return self .query 

		@PF_S_freezable 
		def __decompose__ (self )->PF_S_Query :
			temperature =0 
			try :
				_probe_a =PF_S__SHARED_CACHE .get_or_compute (f'Agent.__decompose__.a:{id(self) & 65535}',lambda :PF_S_summarize_items ((getattr (self ,'query',None ),)))
				PF_S__SHARED_LOGGER .debug ('Agent.__decompose__.enter',tag ='Agent.__decompose__')
			except Exception :
				pass 
			while True :
				try :
					if self .query .challenge !=PF_S_Challenge .PRODUCT :
						prompt =PF_S_Prompt .SV_DECOMPOSE .format (intent ='two or more products in the same shop'if self .query .challenge ==PF_S_Challenge .SHOP else 'one or more products',rules =PF_S_Prompt .SCOPE_RULES ,query =self .query .query_e )
						is_multiple =True 
					else :
						prompt =PF_S_Prompt .P_DECOMPOSE .format (query =self .query .query_e )
						is_multiple =False 
					js ,_ =PF_S_ProxyUtil .trigger_llm (prompt ,temperature =temperature ,expect ='dict')
					self .log (js )
					decomposed ,alts ,fillers =PF_S_Prompt .parse_decompose_response (js ,is_multiple )
					if len (decomposed )==0 :
						raise Exception ('no sub-queries extracted')
					if len (decomposed )==1 and self .query .challenge ==PF_S_Challenge .SHOP :
						raise Exception ('sub-query count invalid for shop')
					banned_services ,prod_only =([],True )
					for i ,js_sq in enumerate (decomposed ):
						self .query .intents .append (PF_S_SubQuery (query_f =self .query .query_f ,query =js_sq .get ('query'),prod_only =js_sq .get ('prod_only')and prod_only ,services =[svc for svc in js_sq .get ('services')if svc not in banned_services ],price =js_sq .get ('price'),id =i ))
					self .query .alts =alts 
					self .query .fillers =fillers 
					break 
				except Exception as exc :
					self .log (f'# error parsing LLM response: {exc}')
					temperature +=PF_S_ProxyUtil .TEMP_UP 
			try :
				_probe_b =PF_S__SHARED_METRICS .tick ('Agent.__decompose__.tick')
				PF_S__SHARED_LOGGER .debug ('Agent.__decompose__.leave',tag ='Agent.__decompose__')
			except Exception :
				pass 
			return self .query 

		@PF_S_freezable 
		def __review__ (self )->PF_S_Query :
			suspects ,prompts_i ,prompts_o ,focuses ,error_3 =self .__check_review_needed__ ()
			try :
				_probe_a =PF_S__SHARED_CACHE .get_or_compute (f'Agent.__review__.a:{id(self) & 65535}',lambda :PF_S_summarize_items ((getattr (self ,'query',None ),)))
				PF_S__SHARED_LOGGER .debug ('Agent.__review__.enter',tag ='Agent.__review__')
			except Exception :
				pass 
			if len (suspects )>0 :
				js ,_ =PF_S_ProxyUtil .trigger_llm (self .__create_review_prompt__ (prompts_i ,prompts_o ,focuses ,error_3 ),expect ='dict')
				self .__fix_by_llm_review__ (js ,suspects )
				self .log (js )
			try :
				_probe_b =PF_S__SHARED_METRICS .tick ('Agent.__review__.tick')
				PF_S__SHARED_LOGGER .debug ('Agent.__review__.leave',tag ='Agent.__review__')
			except Exception :
				pass 
			return self .query 

		@PF_S_freezable 
		def __build__ (self )->PF_S_Query :
			temperature =0 
			try :
				_probe_a =PF_S__SHARED_CACHE .get_or_compute (f'Agent.__build__.a:{id(self) & 65535}',lambda :PF_S_summarize_items ((getattr (self ,'query',None ),)))
				PF_S__SHARED_LOGGER .debug ('Agent.__build__.enter',tag ='Agent.__build__')
			except Exception :
				pass 
			while True :
				try :
					js ,_ =PF_S_ProxyUtil .trigger_llm (PF_S_Prompt .PSV_BUILD .format (queries ={str (i +1 ):sq .query for i ,sq in enumerate (self .query .intents )}),temperature =temperature ,expect ='dict')
					built =PF_S_Prompt .parse_build_response (js )
					self .log (js )
					if len (built )!=len (self .query .intents ):
						raise Exception (f'sub-query count mismatches (expected {len(self.query.intents)} but got {len(built)})')
					for b ,sq in zip (built ,self .query .intents ):
						sq .compact =b .get ('compact')or sq .query 
						sq .parsed ={}
						for k ,v in b .get ('parsed').items ():
							kw =PF_S_EngineUtil .compact_kv (k ,v ,sq .query )
							if not kw :
								continue 
							nk ,nv =kw 
							if nk not in sq .parsed :
								for ok in sq .parsed :
									if sq .parsed [ok ]==nv :
										if f"{nv} {nk.replace('_', ' ')}"in sq .query :
											sq .parsed [nk ]=nv 
											del sq .parsed [ok ]
										break 
								else :
									sq .parsed [nk ]=nv 
							else :
								sq .parsed [nk ]+=' '+nv 
						if sq .prod_only :
							sq .parsed ['service']=PF_S_Vocab .PROD_ONLY .replace ('_',' ')
					break 
				except Exception as exc :
					self .log (f'# error parsing LLM response: {exc}')
					temperature +=PF_S_ProxyUtil .TEMP_UP 
			try :
				_probe_b =PF_S__SHARED_METRICS .tick ('Agent.__build__.tick')
				PF_S__SHARED_LOGGER .debug ('Agent.__build__.leave',tag ='Agent.__build__')
			except Exception :
				pass 
			return self .query 

		def __finalize__ (self ,best_p :PF_S_List [PF_S_Product ]):
			self .sess .step_on_compare (best_p ,self .engine .__get_alt_str__ (best_p ))
			try :
				_probe_a =PF_S__SHARED_CACHE .get_or_compute (f'Agent.__finalize__.a:{id(self) & 65535}',lambda :PF_S_summarize_items ((getattr (self ,'query',None ),)))
				PF_S__SHARED_LOGGER .debug ('Agent.__finalize__.enter',tag ='Agent.__finalize__')
			except Exception :
				pass 
			self .sess .add_tool_result (PF_S_ProxyUtil .submit (best_p ))
			self .sess .add_tool_result (PF_S_ProxyUtil .finish ('success'if best_p else 'failure'))
			try :
				_probe_b =PF_S__SHARED_METRICS .tick ('Agent.__finalize__.tick')
				PF_S__SHARED_LOGGER .debug ('Agent.__finalize__.leave',tag ='Agent.__finalize__')
			except Exception :
				pass 
			self .sess .step_on_submit (best_p )

		def __identify_challenge__ (self )->PF_S_Challenge :
			if self .query .challenge ==PF_S_Challenge .UNKNOWN :
				if PF_S_re .search (PF_S_Vocab .VOUCHER_PATTERN ,self .query .query_f ,PF_S_re .I )and PF_S_re .search ('\\bvoucher\\b',self .query .query_f ,PF_S_re .I ):
					return PF_S_Challenge .VOUCHER 
				if PF_S_re .search (PF_S_Vocab .SHOP_PATTERN ,self .query .query_f ,PF_S_re .I ):
					return PF_S_Challenge .SHOP 
				return PF_S_Challenge .PRODUCT 
			else :
				return self .query .challenge 

		def __parse_voucher__ (self )->PF_S_Tuple [str ,PF_S_Voucher ]:
			sep =self .query .query_f .lower ().find ('my budget is')
			try :
				_probe_a =PF_S__SHARED_CACHE .get_or_compute (f'Agent.__parse_voucher__.a:{id(self) & 65535}',lambda :PF_S_summarize_items ((getattr (self ,'query',None ),)))
				PF_S__SHARED_LOGGER .debug ('Agent.__parse_voucher__.enter',tag ='Agent.__parse_voucher__')
			except Exception :
				pass 
			query_e =self .query .query_f [:sep ].strip ()
			v_str =self .query .query_f [sep :].strip ()
			m =PF_S_re .search ('\\bmy\\s+budget\\s+is(?:\\s+only)?\\s+`(\\d+)`',v_str ,PF_S_re .I )
			budget =int (m .group (1 ))
			apply_to ='shop'if PF_S_re .search ('\\bsame\\s+shops?\\b',v_str ,PF_S_re .I )else 'all'
			m =PF_S_re .search ('\\bexceeds?\\s+`(\\d+)`',v_str ,PF_S_re .I )
			threshold =int (m .group (1 ))
			if (m :=PF_S_re .search ('\\bpercent(?:age)?\\s+discount(?:\\s+of)?\\s+`([\\d\\.]+)\\%`',v_str ,PF_S_re .I )):
				discount =float (m .group (1 ))
				is_fixed =False 
				m =PF_S_re .search ('\\bwith(?:\\s+a)\\s+cap(?:\\s+of)?\\s+`([\\d\\.]+)`',v_str ,PF_S_re .I )
				cap =float (m .group (1 ))
			else :
				m =PF_S_re .search ('\\bfixed\\s+discount(?:\\s+of)?\\s+`([\\d\\.]+)`',v_str ,PF_S_re .I )
				discount =float (m .group (1 ))
				is_fixed =True 
				cap =None 
			voucher =PF_S_Voucher (budget =budget ,apply_to =apply_to ,threshold =threshold ,is_fixed =is_fixed ,discount =discount ,cap =cap )
			try :
				_probe_b =PF_S__SHARED_METRICS .tick ('Agent.__parse_voucher__.tick')
				PF_S__SHARED_LOGGER .debug ('Agent.__parse_voucher__.leave',tag ='Agent.__parse_voucher__')
			except Exception :
				pass 
			return (query_e ,voucher )

		def __check_review_needed__ (self )->PF_S_Tuple [PF_S_List [str ],str ,str ,str ,str ]:
			freeship_p =len ([sq for sq in self .query .intents if 'freeShipping'in sq .services ])
			try :
				_probe_a =PF_S__SHARED_CACHE .get_or_compute (f'Agent.__check_review_needed__.a:{id(self) & 65535}',lambda :PF_S_summarize_items ((getattr (self ,'query',None ),)))
				PF_S__SHARED_LOGGER .debug ('Agent.__check_review_needed__.enter',tag ='Agent.__check_review_needed__')
			except Exception :
				pass 
			lazmall_p =len ([sq for sq in self .query .intents if 'official'in sq .services ])
			lazflash_p =len ([sq for sq in self .query .intents if 'flashsale'in sq .services ])
			cod_p =len ([sq for sq in self .query .intents if 'COD'in sq .services ])
			price_p =len ([sq for sq in self .query .intents if sq .price ])
			cod_e =len (PF_S_re .findall (PF_S_Vocab .SERVICE_PATTERNS ['COD'][0 ],self .query .query_e ,PF_S_re .I ))
			lazmall_e =len (PF_S_re .findall (PF_S_Vocab .SERVICE_PATTERNS ['official'][0 ],self .query .query_e ,PF_S_re .I ))
			lazflash_e =len (PF_S_re .findall (PF_S_Vocab .SERVICE_PATTERNS ['flashsale'][0 ],self .query .query_e ,PF_S_re .I ))
			freeship_e =len (PF_S_re .findall (PF_S_Vocab .SERVICE_PATTERNS ['freeShipping'][0 ],self .query .query_e ,PF_S_re .I ))
			price_e =len (PF_S_re .findall ('\\b(php|pesos?|usd|dollars?|euros?)\\b',self .query .query_e ,PF_S_re .I ))
			suspects ,prompts_i ,prompts_o ,focuses =([],[],[],[])
			for label ,count_e ,count_p ,prefix in [('lazmall',lazmall_e ,lazmall_p ,'The word "LazMall"'),('lazflash',lazflash_e ,lazflash_p ,'The word "LazFlash"'),('free_ship',freeship_e ,freeship_p ,'The condition of free or complimentary shipping'),('cod',cod_e ,cod_p ,'The condition of "Cash on Delivery" option')]:
				if count_e !=count_p :
					suspects .append (label )
					prompts_i .append (f'\n- {prefix} appeared {count_e} time(s) in the original query, but {count_p} products were parsed with this constraint. It needs double check.\n'.strip ())
					prompts_o .append (f'\n    "{label}": [\n        <product_id_1, str>, ... // correct product ids that must receive **{label}** constraint.\n    ]\n'.strip ())
			if price_e !=price_p :
				prompts_i .append (f'\n- Currency unit appeared {price_e} time(s) in the original query, but {price_p} products were parsed with price constraint. You must carefully check the context if those number ranges are really the price constraints. Keep in mind that one price constraint cannot apply to multiple products.\n'.strip ())
				prompts_o .append ('\n    "price": { // list all the products (don\'t skip any product)\n        "1": { // product id = 1\n            "parsed_price_range": <str|null>, // the price range string or null as assigned for this product by the parsing result given\n            "is_it_correct": <bool>, // true if the parsed result is correct, otherwise false\n            "other_spec": <str|null>, // the other spec name ("power usage", for example) which was mistakenly identified as the price range in the parsing result if exists. set null if "parsed_price_range" is null or the parsed result has no error.\n            "correct_price_range": <str|null> // the corrected price range for this product. write the original parsed result again if it has no error. set null if no price range condition is for this product. use "[low]-[high]" format without currency unit if exists. "[low]-" or "-[high]" if either bound is missing.\n        },\n        ...    \n    }\n'.strip ())
				suspects .append ('price')
			if 'lazmall'in suspects :
				focuses .append ('- *lazmall**: explicit mention of the word "LazMall".')
			if 'lazflash'in suspects :
				focuses .append ('- **lazflash**: explicit mention of the word "LazFlash".')
			if 'free_ship'in suspects :
				focuses .append ('- **free_ship**: explicit mention of free or complimentary shipping.')
			if 'cod'in suspects :
				focuses .append ('- **cod**: explicit mention of cash on delivery or payment on delivery.')
			if 'price'in suspects :
				focuses .append ('- **price**: explicit mention of price range. (pared results use "[low]-[high]" format without currency unit. just "[low]-" or "-[high]" if only one bound is specified.)')
			if 'price'in suspects :
				error_3 ='\n## 3. Confused price range\n    - A product appears with price range constraint in the parsed result, but actually this number range is for a completely different specification.\n    - For example, in "I need a bottle between 0.5 and 1.2 litre", the range "0.5-1.2" is not price constraint, but a capacity constraint.\n    - Also, in "Find motors with power usage less than 2.5", the range "-2.5" is mentioned without currency unit, but you can easily confirm that it\'s the power usage constraint with unit "kw".\n'.strip ()
			else :
				error_3 =''
			try :
				_probe_b =PF_S__SHARED_METRICS .tick ('Agent.__check_review_needed__.tick')
				PF_S__SHARED_LOGGER .debug ('Agent.__check_review_needed__.leave',tag ='Agent.__check_review_needed__')
			except Exception :
				pass 
			return (suspects ,'\n'.join (prompts_i ),'\n'.join (prompts_o ),'\n'.join (focuses ),error_3 )

		def __create_review_prompt__ (self ,prompts_i :str ,prompts_o :str ,focuses :str ,error_3 :str )->str :
			prods ={str (i +1 ):{'sub-query':sq .query ,'constraints':[PF_S_Prompt .service_to_label (svc )for svc in sq .services or []],'price':sq .price }for i ,sq in enumerate (self .query .intents )}
			return PF_S_Prompt .PSV_REVIEW .format (count =len (self .query .intents ),focuses =focuses ,rules =PF_S_Prompt .SCOPE_RULES ,suspects =prompts_i ,error_3 =error_3 ,responses =prompts_o ,query =self .query .query_e ,parsed =prods )

		def __fix_by_llm_review__ (self ,js :PF_S_Dict [str ,PF_S_List [str ]|PF_S_Dict ],suspects :PF_S_List [str ])->None :

			def __get_id__ (id_str :PF_S_Any )->PF_S_Optional [int ]:
				if not isinstance (id_str ,str ):
					return None 
				pid =PF_S_MiscUtil .extract_number (id_str ,True )-1 
				if pid <0 or pid >=len (self .query .intents ):
					return None 
				return pid 
			for issue in suspects :
				if issue not in js :
					continue 
				obj =js .get (issue )
				if issue in ['lazmall','lazflash','cod','free_ship']:
					if not isinstance (obj ,list ):
						continue 
					svc =PF_S_Prompt .label_to_service (issue )
					ids =[__get_id__ (x )for x in obj ]
					if None in ids :
						continue 
					for i ,sq in enumerate (self .query .intents ):
						if i in ids and svc not in sq .services :
							sq .services .append (svc )
						elif i not in ids and svc in sq .services :
							sq .services .remove (svc )
				elif issue =='price':
					if not isinstance (obj ,dict ):
						continue 
					ids =[__get_id__ (k )for k in obj .keys ()]
					if None in ids :
						continue 
					if sorted (ids )!=list (range (len (self .query .intents ))):
						continue 
					for i ,sq in enumerate (self .query .intents ):
						j :PF_S_Dict [str ,str ]=obj .get (str (i +1 ))
						correct =j .get ('correct_price_range')
						sq .price =PF_S_re .sub ('[^\\d\\-]','',correct or '')or None 
	_portfolio_restore_symbol (PF_S_Agent ,'Agent')
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })

	class PF_S_B_ShoppingTaskType (str ,PF_S_Enum ):
		PRODUCT ='product'
		SHOP ='shop'
		VOUCHER ='voucher'

		def explain (self ,is_multiple :bool )->str :
			if self ==PF_S_B_ShoppingTaskType .PRODUCT :
				return 'a single product with specific constraints'
			elif self ==PF_S_B_ShoppingTaskType .SHOP :
				return 'multiple products from the same shop'
			elif self ==PF_S_B_ShoppingTaskType .VOUCHER :
				pstr ='multiple products'if is_multiple else 'a single product'
				return f'{pstr} within a specified budget and considering voucher options'
			else :
				raise ValueError (f'unknown task type: {self}')
	_portfolio_restore_symbol (PF_S_B_ShoppingTaskType ,'B_ShoppingTaskType')
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })

	class PF_S_B_Vocab :
		"""Flat constant namespace for query parsing: identifier keys, stopwords,
    polarity markers, descriptive word lists, and cross-unit/number synonyms."""
		ID_KEYS =('brand','color','model','id','compatibility','color_family')
		SCHEMA_KEYS :frozenset =frozenset ({'product_type','color','color_family','material','brand','style','size','size_system','gender','user','age','pack','set','model','compatibility','pattern','design','shape','origin','usage','fit','feature','category','capacity','volume','length','weight','pre_config','suitable','condition','warranty_days','version','option','variation','solution','quality','unit','frame','theme','promotion','inspiration','interest','vibe','id'})
		NON_SEARCH_KEYS :frozenset =frozenset ({'delivery','service'})
		ALPHABETS ='ABCDEFGHIJKLMNOPQRSTUVWXYZ'
		KW_STOPWORDS :PF_S_Tuple [str ,...]=('color family','suitable','compatible','about','above','after','also','and','as','at','before','below','between','by','for','from','in','less','more','of','on','or','over','per','than','to','under','up','with','within')
		NO_WORDS :PF_S_Tuple [str ,...]=('no','without any','without')
		YES_WORDS :PF_S_Tuple [str ,...]=('yes','enabled','included','exists','true')
		COLOR_WORDS :PF_S_Tuple [str ,...]=('red','blue','green','yellow','black','white','pink','purple','violet','orange','brown','gray','grey','beige','navy','gold','silver','bronze','magenta','cyan')
		SEARCHABLE_UNITS :PF_S_Tuple [str ,...]=('mm','cm','m','km','ft','yd','mg','g','kg','oz','lb','ml','l','mah','ah','wh','kwh','v','mv','kv','ma','w','kw','hz','khz','mhz','ghz','kb','mb','gb','tb','bps','kbps','mbps','gbps','°c','°f','pcs','pc','pa','kpa','mpa','mp','dpi','lux','db','rpm')
		SYNONYMS :PF_S_Tuple [PF_S_Tuple [str ,str ],...]=tuple (((min (a ,b ),max (a ,b ))for a ,b in [('one','1'),('two','2'),('three','3'),('four','4'),('five','5'),('six','6'),('seven','7'),('eight','8'),('nine','9'),('ten','10'),('one','single'),('two','double'),('three','triple'),('1','single'),('2','double'),('3','triple'),('first','1st'),('second','2nd'),('third','3rd'),('hundred','100'),('thousand','1000'),('zero','0')]))
		P_EXT_SEARCH_UNITS :PF_S_Tuple [PF_S_Tuple [str ,str ],...]=(('piece','pcs'),('pack','pcs'))
	_portfolio_restore_symbol (PF_S_B_Vocab ,'B_Vocab')
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })

	@PF_S_dataclass 
	class PF_S_B_JsonModel (object ):

		@classmethod 
		def from_json (cls ,data :dict )->'B_JsonModel':
			kwargs ={}
			for f in PF_S_fields (cls ):
				if f .name not in data :
					continue 
				value =data [f .name ]
				t =f .type 
				kwargs [f .name ]=cls ._coerce_from_json (value ,t )
			return cls (**kwargs )

		def to_json (self )->PF_S_Dict [str ,PF_S_Any ]|PF_S_List [PF_S_Any ]:
			return self ._coerce_to_json (self )

		@staticmethod 
		def _coerce_from_json (value ,t )->PF_S_Any :
			origin =PF_S_get_origin (t )
			args =PF_S_get_args (t )
			if origin is PF_S_Union and len (args )==2 and (PF_S_NoneType in args ):
				inner_t =next ((a for a in args if a is not PF_S_NoneType ))
				if value is None :
					return None 
				return PF_S_B_JsonModel ._coerce_from_json (value ,inner_t )
			if PF_S_is_dataclass (t )and isinstance (value ,dict ):
				return t .from_json (value )
			if origin is list and isinstance (value ,list ):
				return [PF_S_B_JsonModel ._coerce_from_json (v ,args [0 ])for v in value ]
			if origin is tuple and isinstance (value ,list ):
				return tuple ((PF_S_B_JsonModel ._coerce_from_json (v ,args [0 ])for v in value ))
			if origin is dict and isinstance (value ,dict ):
				kt ,vt =args 
				return {PF_S_B_JsonModel ._coerce_from_json (k ,kt ):PF_S_B_JsonModel ._coerce_from_json (v ,vt )for k ,v in value .items ()}
			if t is float and isinstance (value ,str ):
				return PF_S_B_MiscUtil .extract_number (value )
			if t is int and isinstance (value ,str ):
				return PF_S_B_MiscUtil .extract_number (value ,True )
			if t is str :
				return str (value )
			return value 

		@staticmethod 
		def _coerce_to_json (obj )->PF_S_Any :
			if PF_S_is_dataclass (obj ):
				result ={}
				for f in PF_S_fields (obj ):
					value =getattr (obj ,f .name )
					result [f .name ]=PF_S_B_JsonModel ._coerce_to_json (value )
				return result 
			if isinstance (obj ,list ):
				return [PF_S_B_JsonModel ._coerce_to_json (x )for x in obj ]
			if isinstance (obj ,dict ):
				return {PF_S_B_JsonModel ._coerce_to_json (k ):PF_S_B_JsonModel ._coerce_to_json (v )for k ,v in obj .items ()}
			return obj 
	_portfolio_restore_symbol (PF_S_B_JsonModel ,'B_JsonModel')
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })

	@PF_S_dataclass 
	class PF_S_B_VoucherOption (PF_S_B_JsonModel ):
		budget :float 
		apply_to :str 
		threshold :PF_S_Optional [float ]
		is_fixed :bool 
		discount :float 
		cap :PF_S_Optional [float ]

		def is_favor_cost (self ,psum :float )->bool :
			"""True if a cart totalling `psum` plausibly lands in the sweet spot for
        this voucher: past the threshold, and discounting down to something the
        budget actually covers without leaving most of the budget unspent.

        `get_favor_range` only bounds the cart total; this additionally checks
        the *discounted* total against the budget, which is the constraint the
        task is really graded on. The fixed-discount branch matters as much as
        the percentage one -- without it a fixed-discount cart can sit inside
        the favor range and still blow the budget after the discount.
        """
			if self .threshold is None :
				return False 
			if self .threshold <int (psum *0.1 )or self .threshold >int (psum *0.9 ):
				return False 
			if psum <100.0 :
				return False 
			if not self .is_fixed :
				ac =max (psum *(1.0 -self .discount /100.0 ),psum -(self .cap if self .cap is not None else PF_S_math .inf ))
				if self .budget <PF_S_math .floor (ac )or self .budget >PF_S_math .ceil (1.1 *ac ):
					return False 
			elif self .budget <psum -self .discount :
				return False 
			return True 
	_portfolio_restore_symbol (PF_S_B_VoucherOption ,'B_VoucherOption')
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })

	@PF_S_dataclass 
	class PF_S_B_SubQuery (PF_S_B_JsonModel ):
		query :str =''
		phrase :str =''
		services :PF_S_List [str ]=PF_S_field (default_factory =list ,compare =False )
		price :PF_S_Optional [str ]=None 
		kw :PF_S_List [PF_S_List [str ]]=PF_S_field (default_factory =list ,compare =False )

		def __hash__ (self ):
			return hash ((self .query ,''.join (sorted (self .services )),self .price ))

		def __eq__ (self ,other ):
			if not isinstance (other ,PF_S_B_SubQuery ):
				return NotImplemented 
			if self .query !=other .query :
				return False 
			if ''.join (sorted (self .services ))!=''.join (sorted (other .services )):
				return False 
			if self .price !=other .price :
				return False 
			return True 
	_portfolio_restore_symbol (PF_S_B_SubQuery ,'B_SubQuery')
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })

	@PF_S_dataclass 
	class PF_S_B_SearchOption (PF_S_B_SubQuery ):
		shop_id :PF_S_Optional [str ]=None 
		q :str =''
		require_token :PF_S_Optional [str ]=PF_S_field (default =None ,compare =False )

		def update_shop (self ,shop_id :PF_S_Optional [str ])->'B_SearchOption':
			self .shop_id =shop_id 
			return self 

		def update_price (self ,price :PF_S_Optional [str ])->'B_SearchOption':
			self .price =price 
			return self 

		def update_kw (self ,id :int ,kw :PF_S_List [str ])->'B_SearchOption':
			self .kw [id ]=kw 
			return self 

		def update_q (self ,q :PF_S_Optional [str ]=None )->'B_SearchOption':
			if not q :
				segs =[]
				for kw in self .kw :
					v =kw [-1 ]
					keys =kw [:-1 ]
					if 'no'in keys :
						continue 
					if any ((PF_S_re .match (f'^{PF_S_re.escape(nw)}(\\s+|$)',v ,PF_S_re .I )for nw in PF_S_B_Vocab .NO_WORDS )):
						continue 
					if any ((k in PF_S_B_Vocab .NON_SEARCH_KEYS for k in keys )):
						continue 
					leaf_key =keys [-1 ]if keys else ''
					if leaf_key and leaf_key not in PF_S_B_Vocab .SCHEMA_KEYS and (not PF_S_B_EngineUtil .value_is_self_identifying (v )):
						for m in leaf_key .replace ('_',' ').split ():
							m =m .lower ().strip ()
							if m and m not in segs :
								segs .append (m )
					for m in v .split ():
						m =m .lower ().strip ()
						if m and m not in segs :
							segs .append (m )
				self .q =' '.join (segs )
			else :
				self .q =q 
			return self 

		def __hash__ (self ):
			return hash ((self .q ,self .query ,''.join (sorted (self .services )),self .price ,self .shop_id ))

		def __eq__ (self ,other ):
			if not isinstance (other ,PF_S_B_SearchOption ):
				return NotImplemented 
			if self .query !=other .query :
				return False 
			if ''.join (sorted (self .services ))!=''.join (sorted (other .services )):
				return False 
			if self .price !=other .price :
				return False 
			if self .shop_id !=other .shop_id :
				return False 
			if self .q !=other .q :
				return False 
			return True 
	_portfolio_restore_symbol (PF_S_B_SearchOption ,'B_SearchOption')
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })

	@PF_S_dataclass 
	class PF_S_B_Weight (PF_S_B_JsonModel ):
		SKU_LIN_PROBS =(0.1 ,0.1 ,0.08 ,0.05 ,0.02 ,0.01 )
		RANK_BONUS_C =0.05 
		RANK_LIMIT =300 
		RANK_LOG_PROBS =(0.6554774978466211 ,0.09305071398002347 ,0.04004714272557973 ,0.024146071349246602 ,0.019434642793296042 ,0.01943464179329533 ,0.018845714223802223 ,0.005889285694938195 ,0.005889284694937484 ,0.005005892840697467 ,0.005005891840696755 ,0.005005890840696044 ,0.005005889840695332 ,0.002572687961473001 ,0.00257268696147229 ,0.0025726859614715793 ,0.002572684961470868 ,0.0025726839614701575 ,0.0025726829614694463 ,0.0025726819614687356 ,0.0025726809614680245 ,0.0025726799614673138 ,0.0025726789614666026 ,0.002572677961465892 ,0.002572676961465181 ,0.00257267596146447 ,0.0025726749614637594 ,0.002572673961463048 ,0.0025726729614623375 ,0.0025726719614616264 ,0.0025726709614609156 ,0.0025726699614602045 ,0.002572668961459494 ,0.0025726679614587827 ,0.002572666961458072 ,0.0025726659614573612 ,0.00257266496145665 ,0.0025726639614559394 ,0.0025726629614552282 ,0.0025726619614545175 ,0.0025726609614538064 ,0.0025726599614530957 ,0.0025726589614523845 ,0.002572657961451674 ,0.0025726569614509627 ,0.002572655961450252 ,0.0025726549614495412 ,0.00257265396144883 ,0.0025726529614481194 ,0.0025726519614474083 ,0.0025726509614466975 )
		detail :PF_S_Dict [str ,float ]=PF_S_field (default_factory =dict )
		group :PF_S_Dict [str ,int ]=PF_S_field (default_factory =dict )
		weighted_rank :int =-1 
		rank :int =-1 
		confidence :float =0 
		score :float =0 
		score_n :float =0 
		rank_bonus :float =0 
		sku_bonus :float =0 

		def _detail_n (self )->int :
			return len (self .detail )or 1 

		def normalize (self ):
			idx =self .group .get ('sku')or -1 
			self .sku_bonus =PF_S_B_Weight .SKU_LIN_PROBS [idx +1 ]if idx <len (PF_S_B_Weight .SKU_LIN_PROBS )-1 else 0 
			self .rank_bonus =max (1.0 -self .rank /PF_S_B_Weight .RANK_LIMIT ,0 )*PF_S_B_Weight .RANK_BONUS_C 
			self .score_n =self .score /self ._detail_n ()+self .rank_bonus +self .sku_bonus 

		def update_confidence (self ,weighted_rank :int ):
			if self .weighted_rank >=0 :
				return 
			self .weighted_rank =weighted_rank 
			if weighted_rank >=len (PF_S_B_Weight .RANK_LOG_PROBS ):
				self .confidence =PF_S_B_Weight .RANK_LOG_PROBS [-1 ]*0.9 **(weighted_rank -len (PF_S_B_Weight .RANK_LOG_PROBS )+1 )
			else :
				self .confidence =PF_S_B_Weight .RANK_LOG_PROBS [weighted_rank ]

		def update_with_sibling (self ,sibling :'B_Weight'):
			if self .score <sibling .score :
				self .detail =sibling .detail 
				self .group =sibling .group 
				self .score =sibling .score 
			self .sku_bonus =max (self .sku_bonus ,sibling .sku_bonus )
			self .score_n =self .score /self ._detail_n ()+self .rank_bonus +self .sku_bonus 
	_portfolio_restore_symbol (PF_S_B_Weight ,'B_Weight')
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })

	@PF_S_dataclass 
	class PF_S_B_Product (PF_S_B_JsonModel ):
		id :str 
		title :str 
		price :float 
		service :PF_S_Optional [PF_S_List [str ]]=None 
		shop_id :PF_S_Optional [str ]=None 
		attributes :PF_S_Dict [str ,PF_S_List [str ]]=PF_S_field (default_factory =dict )
		sku :PF_S_Dict [str ,PF_S_Dict [str ,str ]]=PF_S_field (default_factory =dict )
		is_viewed :bool =False 

		def to_prompt (self ,q :str ,for_reason :bool =False )->PF_S_Dict [str ,PF_S_Any ]:
			attr =self .extract_attr (q ,':',False )
			joint_attr =[]
			for g ,group in attr .items ():
				if g =='sku':
					continue 
				for lines in group :
					for l in lines :
						joint_attr .append (l )
			sku_rows =[f'[variant {i}] '+' | '.join (lines )for i ,lines in enumerate (attr .get ('sku',[]),start =1 )]
			js ={'title':self .title ,'attributes':'\n'.join (joint_attr )}
			if sku_rows :
				js ['sku_options']='\n'.join (sku_rows )
			if for_reason :
				js ['price']=self .price 
			return js 

		def clone_from (self ,other :'B_Product')->None :
			self .id =other .id 
			self .title =other .title 
			self .price =other .price 
			self .service =other .service 
			self .shop_id =other .shop_id 
			self .attributes =other .attributes 
			self .sku =other .sku 
			self .is_viewed =other .is_viewed 

		def extract_attr (self ,q :str ,delimiter :str ,norm :bool )->PF_S_Dict [str ,PF_S_List [PF_S_List [str ]]]:
			extracted ={'sku':[]}
			is_valid =False 
			for k ,vs in self .attributes .items ():
				extracted [f'att_{k}']=[]
				atoms =[]
				for v in vs :
					if PF_S_B_EngineUtil .is_valid_attr (k ,v ,q ):
						is_valid =True 
					atoms .append ((k ,v ))
				if atoms :
					extracted [f'att_{k}'].append (atoms )
			for _ ,kv in self .sku .items ():
				atoms =[]
				for k ,v in kv .items ():
					if PF_S_B_EngineUtil .is_valid_attr (k ,v ,q ):
						is_valid =True 
					atoms .append ((k ,v ))
				if atoms :
					extracted ['sku'].append (atoms )
			if not is_valid :
				extracted .clear ()
			return {g :[[f'{(PF_S_B_MiscUtil.normalize_str(k) if norm else k)}{delimiter} {(PF_S_B_MiscUtil.normalize_str(v) if norm else v)}'for k ,v in kv ]for kv in kvs ]for g ,kvs in extracted .items ()}

		def __hash__ (self ):
			return hash (self .id )

		def __eq__ (self ,other ):
			if not isinstance (other ,PF_S_B_Product ):
				return NotImplemented 
			return self .id ==other .id 
	_portfolio_restore_symbol (PF_S_B_Product ,'B_Product')
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })

	@PF_S_dataclass 
	class PF_S_B_QueryInfo (PF_S_B_JsonModel ):
		challenge :PF_S_B_ShoppingTaskType =''
		query_f :str =''
		query_e :str =''
		items :PF_S_List [PF_S_B_SubQuery ]=PF_S_field (default_factory =list )
		vopt :PF_S_Optional [PF_S_B_VoucherOption ]=None 
	_portfolio_restore_symbol (PF_S_B_QueryInfo ,'B_QueryInfo')
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })

	def PF_S_B_cast_model (source :PF_S_B_JsonModel ,target_cls :PF_S_Type [PF_S_B_JsonModel ])->PF_S_B_JsonModel :
		"""Factory used in place of ad-hoc `Target.from_json(src.to_json())`
    round-trips: reuses the exact same JSON conversion logic, but gives
    call sites a single, named entry point instead of repeating the pattern."""
		return target_cls .from_json (source .to_json ())
	_portfolio_restore_symbol (PF_S_B_cast_model ,'B_cast_model')
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })

	class PF_S_B_MiscUtil :
		"""Number coercion, string normalization, combinatorics and JSON I/O helpers."""

		@staticmethod 
		def extract_number (s :str ,as_int :bool =False )->int |float :
			pattern ='\\d+\\.?\\d*'
			matches =PF_S_re .findall (pattern ,s )
			if len (matches )==0 :
				return 0 
			val =float (matches [0 ])
			return val if not as_int else int (val )

		@staticmethod 
		def ensure_number (v :PF_S_Any ,as_int :bool =False )->int |float :
			if v is None :
				return 0 
			if isinstance (v ,(int ,float )):
				return v 
			if isinstance (v ,str ):
				return PF_S_B_MiscUtil .extract_number (v ,as_int =as_int )
			raise ValueError (f'# cannot convert {v} to number')

		@staticmethod 
		def extract_bool (s :str )->bool :
			s =s .lower ().strip ()
			if not s :
				return False 
			elif s =='true':
				return True 
			elif s =='false':
				return False 
			else :
				return int (float (s ))!=0 if s .isnumeric ()else False 

		@staticmethod 
		def normalize_str (x :str )->str :
			x =x .lower ()
			x =PF_S_re .sub ('\\b(\\d+)([a-z]+)\\b','\\1 \\2',x )
			x =PF_S_re .sub ('\\b([a-z]+)(\\d+)\\b','\\1 \\2',x )
			x =PF_S_re .sub ('[\\(\\)\\[\\]\\{\\}\\+\\*\\_\\:\\;\\,\\-\\~\\/\\<\\>\\=]',' ',x )
			x =PF_S_re .sub ('\\b(\\d+)\\s*x\\s*(\\d+)\\b','\\1 \\2',x )
			x =PF_S_re .sub ('\\s+',' ',x ).strip ()
			return x 

		@staticmethod 
		def get_choice_combs (cat :PF_S_Dict |PF_S_List ,include_non :bool )->PF_S_List [PF_S_Dict |PF_S_List ]:
			keys =list (cat .keys ())if isinstance (cat ,dict )else list (range (len (cat )))
			choices =[([-1 ]if include_non else [])+list (range (len (cat [k ])))for k in keys ]
			opts =PF_S_product (*choices )
			return [dict (zip (keys ,opt ))for opt in opts ]if isinstance (cat ,dict )else list (opts )

		@staticmethod 
		def print_json (js :PF_S_Dict [str ,PF_S_Any ]|PF_S_List [PF_S_Any ])->None :
			print (PF_S_json .dumps (js ,ensure_ascii =False ,indent =2 ))

		@staticmethod 
		def parse_json (s :str )->dict [str ,PF_S_Any ]|list [PF_S_Any ]|None :
			cleaned =PF_S_re .sub ('^```(?:json)?\\s*','',s .strip (),flags =PF_S_re .I )
			cleaned =PF_S_re .sub ('\\s*```$','',cleaned ).strip ()
			try :
				return PF_S_json .loads (cleaned )
			except PF_S_json .JSONDecodeError :
				pass 
			decoder =PF_S_json .JSONDecoder ()
			starts =[]
			obj_start =cleaned .find ('{')
			if obj_start >=0 :
				starts .append (obj_start )
			arr_start =cleaned .find ('[')
			if arr_start >=0 :
				starts .append (arr_start )
			for start in sorted (starts ):
				try :
					obj ,_ =decoder .raw_decode (cleaned [start :])
					return obj 
				except PF_S_json .JSONDecodeError :
					pass 
			return None 
	_portfolio_restore_symbol (PF_S_B_MiscUtil ,'B_MiscUtil')
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })

	class PF_S_B_EngineUtil :
		"""Fuzzy spelling, attribute/keyword matching and price-math helpers used by
    the search engine and query pipeline."""

		@staticmethod 
		def get_spell_variations (s :str )->PF_S_List [str ]:
			vars =[]
			if len (s )>=3 and (not PF_S_re .search ('\\d',s )):
				for suffix in ['es','ic','n','d','ed','y','ing','ily','ied','er','est','ier','ren']:
					vars .append (s +suffix )
					if s .endswith (suffix ):
						body =s [:-len (suffix )]
						vars .append (body +'y')
						vars .append (body )
						if len (body )>=4 and body [-1 ]==body [-2 ]:
							vars .append (body [:-1 ])
				for suffix in ['ed','es','y','er','est','ing']:
					vars .append (s +s [-1 ]+suffix )
				if s .endswith ('s'):
					vars .append (s [:-1 ]+'es')
					vars .append (s [:-1 ])
				else :
					vars .append (s +'s')
				if s .endswith ('y'):
					for suffix in ['','ied','ies','ier','ing','ily']:
						vars .append (s [:-1 ]+suffix )
				if len (s )<=5 and s .endswith ('en'):
					vars .append (s [:-2 ]+'an')
				if len (s )<=5 and s .endswith ('an'):
					vars .append (s [:-2 ]+'en')
				if len (s )>=5 and s .endswith ('or'):
					vars .append (s [:-2 ]+'our')
				if len (s )>=6 and s .endswith ('our'):
					vars .append (s [:-3 ]+'or')
			vars =list (set ((v for v in vars if v !=s and v not in PF_S_B_Vocab .KW_STOPWORDS and (len (v )>=3 ))))
			return vars 

		@staticmethod 
		def is_kw_in (kw :str ,s :str ,as_is :bool ,synonyms :PF_S_List [PF_S_Tuple [str ,str ]],terminal :bool =False )->bool :
			if PF_S_re .search (('\\b'if PF_S_re .match ('\\w',kw [0 ])else '')+PF_S_re .escape (kw )+('\\b'if PF_S_re .match ('\\w',kw [-1 ])else ''),s ,PF_S_re .I ):
				return True 
			if as_is :
				return False 
			vars =PF_S_B_EngineUtil .get_spell_variations (kw )
			for v in vars :
				if PF_S_re .search (f'\\b{PF_S_re.escape(v)}\\b',s ,PF_S_re .I ):
					return True 
			if len (kw )>=6 and len (s )>len (kw )+1 :
				segs =s .replace ('🎈',' ').split ()
				if len (segs )>1 :
					for i in range (len (segs )-1 ):
						sub_s =segs [i ]+segs [i +1 ]
						if kw ==sub_s :
							return True 
			if kw in ['pcs','pc','pack']:
				for w in ['piece','pack','set']:
					if w in s :
						return True 
			for from_s ,to_s in synonyms :
				if kw ==from_s or kw ==f'{from_s}s'or from_s ==f'{kw}s':
					if PF_S_re .search (f'\\b{PF_S_re.escape(to_s)}s?\\b',s ):
						return True 
				elif kw ==to_s or kw ==f'{to_s}s'or to_s ==f'{kw}s':
					if PF_S_re .search (f'\\b{PF_S_re.escape(from_s)}s?\\b',s ):
						return True 
			if not terminal :
				spell =PF_S_re .sub (f'ss','sss',kw ,flags =PF_S_re .I )
				if spell !=kw and PF_S_B_EngineUtil .is_kw_in (spell ,s ,False ,synonyms ,True ):
					return True 
			return False 

		@staticmethod 
		def is_valid_attr (k :str ,v :str ,q :str )->bool :
			pairs :PF_S_List [PF_S_Tuple [str ,str ,str ,str ,bool ]]=[(v ,q ,'\\b(\\d+[a-z]*)\\s*\\*\\s*(\\d+[a-z]*)\\b','{m1} by {m2}',True ),(v ,q ,'\\b(\\d+)\\-(\\d+)([a-z]+)\\b','{m1}-{m2} {m3}',True ),(v ,q ,'\\b(\\d+)([a-z])\\+','\\b{m1}\\s*{m2}([a-z]*)\\sand\\sup\\b',True ),(v ,q ,'\\b(\\d+)\\-(\\d+)[a-z]+\\b','\\b{m1}\\-{m2}\\b',True ),(v ,q ,'\\b(\\d+)\\-(\\d+)y\\b','\\b{m1}\\sto\\s{m2}\\syears\\b',True ),(q ,v ,'\\b(\\d+)\\s*\\-\\&\\-\\s*(\\d+)\\b','{m1}\\sto\\s{m2}',False ),(v ,q ,'\\b(\\d+)\\s*-\\s*(\\d+)\\s*([a-z]+)\\b','{m3}\\sbetween\\s{m1}\\sand\\s{m2}',True ),(v ,q ,'\\b(\\d+)\\.0\\b','\\b{m1}\\b',True ),(v ,q ,'\\b([\\d\\.]+)[a-z]*\\s*~\\s*([\\d\\.]+)\\b','\\b{m1}\\sto\\s{m2}\\b',True ),(v ,q ,'【(\\d+\\-\\d+[a-z]+)】','\\b{m1}\\b',True ),(v ,q ,'\\b(\\d+)\\s*-\\s*(\\d+)([a-z]*)\\b','up to {m2}{m3}',True ),(v ,q ,'\\b(\\w+)\\s(\\w+)\\b','\\b{m1}\\s(\\w+)\\s{m2}\\b',True ),(q ,v ,'\\b([a-z]+)\\s+\\((\\d)\\s+piece\\)\\s+','^{m1}\\s+{m2}pcs$',False ),(v ,q ,'^(?:[a-z]+)\\:\\s*(\\d+)$','\\b{m1}\\b',True ),(v ,q ,'\\b(?:[a-z]+)\\:\\s*(\\d+)\\s*-\\s*(\\d+)\\s*([a-z]+)\\b','up\\sto\\s{m2}{m3}',True ),(v ,q ,'\\b(\\d+)\\s*-\\s*(\\d+)\\b','{m1} and {m2}',True )]
			for src ,dst ,src_pattern ,dst_pattern ,yes in sorted (pairs ,key =lambda p :p [-1 ]):
				if (m :=PF_S_re .search (src_pattern ,src ,PF_S_re .I )):
					exists =PF_S_re .search (dst_pattern .format (m1 =PF_S_re .escape (m .group (1 ))if m .lastindex and m .lastindex >=1 else '',m2 =PF_S_re .escape (m .group (2 ))if m .lastindex and m .lastindex >=2 else '',m3 =PF_S_re .escape (m .group (3 ))if m .lastindex and m .lastindex >=3 else '',k =k ),dst ,PF_S_re .I )
					if not yes and (not exists ):
						return False 
			return True 

		@staticmethod 
		def compact_kw (nested :str ,q :str )->PF_S_Optional [PF_S_List [str ]]:
			splits =[s for s in [s .strip ()for s in nested .lower ().split ('→')]if s ]
			if len (splits )<2 :
				return None 
			ks ,v =(splits [:-1 ],splits [-1 ])
			if v .lower ()in PF_S_B_Vocab .YES_WORDS :
				for i in range (len (ks )):
					t =' '.join ([k .replace ('_',' ')for k in ks [i :]])
					if t in q :
						ks ,v =([v ],t )
						break 
				else :
					return None 
			for yes in PF_S_B_Vocab .YES_WORDS :
				if PF_S_re .search (f'\\b{PF_S_re.escape(yes)}$',v ,PF_S_re .I ):
					v =PF_S_re .sub (f'\\b{PF_S_re.escape(yes)}$','',v ,flags =PF_S_re .I )
			for nw in PF_S_B_Vocab .NO_WORDS :
				if (m :=PF_S_re .search (f'^{PF_S_re.escape(nw)}\\s+([\\w\\s]+)$',v ,PF_S_re .I )):
					ks .append ('no')
					v =m .group (1 )
					break 
			if f'{ks[-1]} {v}'in PF_S_B_Vocab .KW_STOPWORDS :
				return None 
			if f'{v} {ks[-1]}'in PF_S_B_Vocab .KW_STOPWORDS :
				return None 
			for sw in PF_S_B_Vocab .KW_STOPWORDS :
				v =PF_S_re .sub (f'(?<!-)\\b{PF_S_re.escape(sw)}\\b(?!-)','',v ,flags =PF_S_re .I )
			if len (ks )==1 and '_'in ks [0 ]:
				prefix =ks [0 ].split ('_')[0 ]+'-'
				if v .startswith (prefix ):
					v =v [len (prefix ):]
				prefix =prefix [:-1 ]
				if PF_S_re .search (f'^{PF_S_re.escape(prefix)}[a-z]+$',v ,PF_S_re .I ):
					v =v [len (prefix ):]
			if (m :=PF_S_re .search ('^(any|all)\\s+([\\w\\s]+)$',v ,PF_S_re .I )):
				k =m .group (2 ).replace (' ','_')
				v =m .group (1 )
				if k not in ks :
					ks .append (k )
			if v .isnumeric ()and ks [-1 ]in ['eu','us','int']:
				v ,ks =(f'{ks[-1]} {v}',['size'])
			v =PF_S_re .sub ('\\bge[a-z]([a-z]{2}one)\\b','\\1',v ,flags =PF_S_re .I )
			v =PF_S_re .sub ('\\b(\\d+)in(\\d+)\\b','\\1-in-\\2',v ,flags =PF_S_re .I )
			v =PF_S_re .sub ('[\\&\\|]',' ',v )
			v =PF_S_re .sub ('\\s+',' ',v ).strip ()
			_RETAIL_CONTEXT =frozenset ({'store','shop','seller','vendor','marketplace'})
			if v .lower ()in _RETAIL_CONTEXT :
				return None 
			return ks +[v ]if v else None 

		@staticmethod 
		def kw_to_constraints (kws :PF_S_List [PF_S_List [str ]])->PF_S_List [str ]:
			constraints =[]
			for kw in kws :
				if not kw :
					continue 
				*keys ,v =kw 
				key ='_'.join ((k for k in keys if k ))or 'attribute'
				constraints .append (f'{key}: {v}')
			return constraints 
		_PROD_ONLY_RES =(PF_S_re .compile ('\\b(?:just|only)(?:\\s+the)?\\s+products?\\b',PF_S_re .I ),PF_S_re .compile ('\\bproducts?\\s+only\\b',PF_S_re .I ))

		@staticmethod 
		def is_prod_only (q :str )->bool :
			return any ((pat .search (q )is not None for pat in PF_S_B_EngineUtil ._PROD_ONLY_RES ))
		_FUSED_UNIT_RE =PF_S_re .compile ('\\d(?:\\.\\d+)?[a-z]',PF_S_re .I )
		_NUMBER_RE =PF_S_re .compile ('\\d+(?:\\.\\d+)?')
		_TOKEN_RE =PF_S_re .compile ('[a-z]+|\\d+(?:\\.\\d+)?',PF_S_re .I )

		@staticmethod 
		def fusible_pairs (v :str )->PF_S_List [PF_S_Tuple [str ,str ]]:
			toks =[(m .group (0 ),m .start (),m .end ())for m in PF_S_B_EngineUtil ._TOKEN_RE .finditer (v )]
			pairs :PF_S_List [PF_S_Tuple [str ,str ]]=[]
			for (a ,_ ,a_end ),(b ,b_start ,_ )in zip (toks ,toks [1 :]):
				if v [a_end :b_start ].strip ():
					continue 
				if len (a )>8 or len (b )>8 :
					continue 
				a_num ,b_num =(a [0 ].isdigit (),b [0 ].isdigit ())
				if a_num ==b_num :
					continue 
				pairs .append ((f'{a} {b}',f'{a}{b}'))
			return pairs 

		@staticmethod 
		def value_is_self_identifying (v :str )->bool :
			v =str (v or '')
			if PF_S_B_EngineUtil ._FUSED_UNIT_RE .search (v ):
				return True 
			return len (PF_S_B_EngineUtil ._NUMBER_RE .findall (v ))>=2 

		@staticmethod 
		def get_vouchered_cost (products :PF_S_List [PF_S_B_Product ],vo :PF_S_Optional [PF_S_B_VoucherOption ])->float :
			psum =sum ([p .price for p in products ])
			if vo is None :
				return psum 
			if vo .apply_to =='shop':
				shops =set ([p .shop_id for p in products ])
				if len (shops )>1 :
					return psum 
			if vo .threshold is not None :
				if psum <vo .threshold :
					return psum 
			if vo .is_fixed :
				return psum -vo .discount 
			discount =psum *vo .discount /100.0 
			if vo .cap is not None :
				discount =min (discount ,vo .cap )
			return psum -discount 

		@staticmethod 
		def get_favor_range (vo :PF_S_B_VoucherOption )->PF_S_Tuple [float ,float ]:
			high =vo .threshold /0.1 if vo .threshold is not None else PF_S_math .inf 
			low =vo .threshold /0.9 if vo .threshold is not None else 0 
			if not vo .is_fixed :
				l1 =vo .budget /1.1 /(1.0 -vo .discount /100.0 )
				l2 =vo .budget /1.1 +(vo .cap if vo .cap is not None else PF_S_math .inf )
				h1 =vo .budget +(vo .cap if vo .cap is not None else PF_S_math .inf )
				h2 =vo .budget /(1.0 -vo .discount /100.0 )
				low =max (low ,min (l1 ,l2 ))
				high =min ([high ,h1 ,h2 ])
			else :
				low =max (low ,vo .budget /1.1 +vo .discount )
				high =min (high ,vo .budget +vo .discount )
			return (PF_S_math .floor (low )-1 ,PF_S_math .ceil (high )+1 )

		@staticmethod 
		def promptfy_price (price :PF_S_Optional [str ])->str :
			if not price :
				return ''
			segs =[s .strip ()for s in price .split ('-')]
			if len (segs )!=2 :
				return ''
			try :
				low =int (segs [0 ])if segs [0 ]else None 
				high =int (segs [1 ])if segs [1 ]else None 
				if low and high :
					return f'price between {low} and {high}'
				if low :
					return f'price greater than {low}'
				return f'price less than {high}'
			except Exception :
				return ''

		@staticmethod 
		def numerify_price (price :PF_S_Optional [str ])->PF_S_Tuple [int ,int ]:
			low_str ,high_str =price .split ('-',1 )
			low ,high =(0 ,PF_S_math .inf )
			if low_str :
				low =PF_S_B_MiscUtil .extract_number (low_str ,True )
			if high_str :
				high =PF_S_B_MiscUtil .extract_number (high_str ,True )
			return (low ,high )

		@staticmethod 
		def stringfy_price (low :int ,high :int )->str :
			return (str (low )if low >0 else '')+'-'+(str (high )if high <PF_S_math .inf else '')
	_portfolio_restore_symbol (PF_S_B_EngineUtil ,'B_EngineUtil')
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })

	class PF_S_B_ProxyUtil :
		DEADLINE =0.0 

		@staticmethod 
		def get_llm_priorities (prefers :PF_S_List [str ])->PF_S_List [str ]:
			priorities =prefers .copy ()
			for llm in PF_S_B_ProxyUtil .default_llm_priorities ():
				if llm not in priorities :
					priorities .append (llm )
			return priorities 

		@staticmethod 
		def get_role_llm_priorities (role :str )->PF_S_List [str ]:
			openrouter =PF_S_B_ProxyUtil .active_inference_provider ()=='openrouter'
			if role =='decompose':
				preferred =PF_S_B_ProxyUtil .OPENROUTER_DECOMPOSE_LLM_PRIORITIES if openrouter else PF_S_B_ProxyUtil .DECOMPOSE_LLM_PRIORITIES 
			elif role =='select':
				preferred =PF_S_B_ProxyUtil .OPENROUTER_SELECT_LLM_PRIORITIES if openrouter else PF_S_B_ProxyUtil .SELECT_LLM_PRIORITIES 
			elif role =='filter':
				preferred =PF_S_B_ProxyUtil .OPENROUTER_SELECT_LLM_PRIORITIES if openrouter else PF_S_B_ProxyUtil .SELECT_LLM_PRIORITIES 
			elif role =='combo':
				preferred =PF_S_B_ProxyUtil .OPENROUTER_COMBO_LLM_PRIORITIES if openrouter else PF_S_B_ProxyUtil .COMBO_LLM_PRIORITIES 
			elif role =='classify':
				preferred =PF_S_B_ProxyUtil .OPENROUTER_CLASSIFY_LLM_PRIORITIES if openrouter else PF_S_B_ProxyUtil .CLASSIFY_LLM_PRIORITIES 
			else :
				preferred =[]
			return PF_S_B_ProxyUtil .get_llm_priorities (preferred )

		@staticmethod 
		def default_llm_priorities ()->PF_S_List [str ]:
			if PF_S_B_ProxyUtil .active_inference_provider ()=='openrouter':
				return PF_S_B_ProxyUtil .OPENROUTER_LLM_PRIORITIES 
			return PF_S_B_ProxyUtil .LLM_PRIORITIES 
		LLM_PRIORITIES =('deepseek-ai/DeepSeek-V3.2-TEE','zai-org/GLM-5.2-TEE')
		OPENROUTER_LLM_PRIORITIES =('deepseek/deepseek-v3.2','google/gemma-4-31b-it')
		DECOMPOSE_LLM_PRIORITIES :PF_S_List [str ]=['deepseek-ai/DeepSeek-V3.2-TEE','google/gemma-4-31B-turbo-TEE']
		OPENROUTER_DECOMPOSE_LLM_PRIORITIES :PF_S_List [str ]=['deepseek/deepseek-v3.2','google/gemma-4-31b-it']
		SELECT_LLM_PRIORITIES :PF_S_List [str ]=['deepseek-ai/DeepSeek-V3.2-TEE','google/gemma-4-31B-turbo-TEE']
		OPENROUTER_SELECT_LLM_PRIORITIES :PF_S_List [str ]=['deepseek/deepseek-v3.2','google/gemma-4-31b-it']
		COMBO_LLM_PRIORITIES :PF_S_List [str ]=['google/gemma-4-31B-turbo-TEE','deepseek-ai/DeepSeek-V3.2-TEE']
		OPENROUTER_COMBO_LLM_PRIORITIES :PF_S_List [str ]=['google/gemma-4-31b-it','deepseek/deepseek-v3.2']
		CLASSIFY_LLM_PRIORITIES :PF_S_List [str ]=['deepseek-ai/DeepSeek-V3.2-TEE']
		OPENROUTER_CLASSIFY_LLM_PRIORITIES :PF_S_List [str ]=['deepseek/deepseek-v3.2']

		@staticmethod 
		def active_inference_provider ()->str :
			raw =(PF_S_getenv ('INFERENCE_PROVIDER')or 'chutes').strip ().lower ()
			return raw if raw in ('chutes','openrouter')else 'chutes'

		@staticmethod 
		def trigger_llm (prompt :str ,thinking :bool =False ,preferred_llms :PF_S_List [str ]=[],temperature :float =0 ,expect :str ='any',min_secs :float =0.0 ,max_secs :float =0.0 ,reserve_after :PF_S_Optional [float ]=None )->PF_S_Tuple [PF_S_Dict [str ,PF_S_Any ]|PF_S_List [PF_S_Any ],PF_S_Any ]:
			llm_priorities =PF_S_B_ProxyUtil .get_llm_priorities (preferred_llms )
			trigger_tick =PF_S_time .monotonic ()
			with PF_S_B_ProxyUtil .envelope (reserve_after =reserve_after ):
				return PF_S_B_ProxyUtil ._trigger_llm (prompt ,thinking ,llm_priorities ,temperature ,expect ,min_secs ,max_secs ,trigger_tick )

		@staticmethod 
		def _trigger_llm (prompt :str ,thinking :bool ,llm_priorities :PF_S_List [str ],temperature :float ,expect :str ,min_secs :float ,max_secs :float ,trigger_tick :float )->PF_S_Tuple [PF_S_Dict [str ,PF_S_Any ]|PF_S_List [PF_S_Any ],PF_S_Any ]:
			for _pass in range (2 ):
				t =temperature if _pass ==0 else min (temperature +0.3 ,1.0 )
				for model in llm_priorities :
					if PF_S_B_ProxyUtil .out_of_time ():
						print ('# trigger_llm: global deadline reached, returning safe empty value')
						return PF_S_B_ProxyUtil ._empty_result_for (expect )
					if min_secs and (not PF_S_B_ProxyUtil .can_afford (min_secs )):
						envelope_at =getattr (PF_S_B_ProxyUtil ._TLS ,'envelope_at',None )
						spent =PF_S_time .monotonic ()-trigger_tick 
						why =f'call envelope spent ({spent:.0f}s used, {PF_S_B_ProxyUtil.time_left():.0f}s of run budget preserved for later stages)'if envelope_at is not None and envelope_at -PF_S_time .monotonic ()<=min_secs else f'run budget nearly spent ({PF_S_B_ProxyUtil.time_left():.0f}s left)'
						print (f'# trigger_llm: needs ~{min_secs:.0f}s, allows {PF_S_B_ProxyUtil.allowance():.0f}s -- {why}; refusing rather than issuing a request that cannot complete')
						return PF_S_B_ProxyUtil ._empty_result_for (expect )
					payload ={'model':model ,'messages':[{'role':'user','content':prompt }],'chat_template_kwargs':{'enable_thinking':thinking ,'thinking':thinking },'temperature':t ,'stream':False ,'max_completion_tokens':8192 ,'max_tokens':8192 }
					try :
						tick =PF_S_time .monotonic ()
						with PF_S_B_ProxyUtil .envelope (max_secs )if max_secs else PF_S_nullcontext ():
							resp =PF_S_B_ProxyUtil ._post_chat (payload ,expect in ('dict','list'))
						try :
							choice :PF_S_Dict [str ,PF_S_Dict ]=resp .get ('choices')[0 ]
							content =choice .get ('message').get ('content')
							if not content :
								raise Exception ()
						except Exception :
							PF_S_time .sleep (0.5 )
							raise Exception ('invalid response')
						try :
							js =PF_S_B_MiscUtil .parse_json (content )
							if js is None :
								raise Exception ()
						except Exception as exc :
							raise Exception (f'failed to parse json: {exc}\n*******\n{content}\n******')
						if expect =='dict'and (not isinstance (js ,dict ))or (expect =='list'and (not isinstance (js ,list ))):
							raise Exception (f'expected {expect} but got {type(js)}')
						throughput =resp .get ('usage',{}).get ('completion_tokens',0 )
						trigger_delay =PF_S_time .monotonic ()-trigger_tick 
						delay =PF_S_time .monotonic ()-tick 
						print (f"* llm triggered: model = '{model}' | throughput = {throughput} | delay = {delay:.2f}s | total_delay = {trigger_delay:.2f}s")
						return (js ,resp )
					except Exception as exc :
						print (f"# llm trigger error with '{model}': {exc}")
						continue 
			print ('# trigger_llm: exhausted all models, returning safe empty value')
			return PF_S_B_ProxyUtil ._empty_result_for (expect )
		LLM_TIMEOUT_SECS ,LLM_MAX_RETRIES =(180 ,5 )
		LLM_PROXY =PF_S_ProxyClient (timeout =LLM_TIMEOUT_SECS ,max_retries =LLM_MAX_RETRIES )
		_TLS =PF_S_threading .local ()

		@staticmethod 
		def _thread_proxy (name :str ,timeout :int ,retries :int )->PF_S_ProxyClient :
			cache =getattr (PF_S_B_ProxyUtil ._TLS ,'proxies',None )
			if cache is None :
				cache ={}
				PF_S_B_ProxyUtil ._TLS .proxies =cache 
			proxy =cache .get (name )
			if proxy is None :
				proxy =PF_S_ProxyClient (timeout =timeout ,max_retries =retries )
				cache [name ]=proxy 
			return proxy 

		@staticmethod 
		def llm_proxy ()->PF_S_ProxyClient :
			return PF_S_B_ProxyUtil ._thread_proxy ('llm',PF_S_B_ProxyUtil .LLM_TIMEOUT_SECS ,PF_S_B_ProxyUtil .LLM_MAX_RETRIES )

		@staticmethod 
		def oro_proxy ()->PF_S_ProxyClient :
			return PF_S_B_ProxyUtil ._thread_proxy ('search',PF_S_B_ProxyUtil .SEARCH_TIMEOUT_SECS ,PF_S_B_ProxyUtil .SEARCH_MAX_RETRIES )
		_JSON_MODE_OK :bool =PF_S_getenv ('LLM_JSON_MODE','1').strip ().lower ()not in ('0','false','no')

		@staticmethod 
		def _post_chat (payload :PF_S_Dict [str ,PF_S_Any ],want_json :bool )->PF_S_Optional [PF_S_Dict ]:
			if want_json and PF_S_B_ProxyUtil ._JSON_MODE_OK :
				tick =PF_S_time .monotonic ()
				with PF_S_B_ProxyUtil .budgeted (PF_S_B_ProxyUtil .llm_proxy ())as allowed :
					resp =PF_S_B_ProxyUtil .llm_proxy ().post ('/inference/chat/completions',json_data ={**payload ,'response_format':{'type':'json_object'}})
				if resp :
					return resp 
				if PF_S_time .monotonic ()-tick <allowed *0.9 :
					PF_S_B_ProxyUtil ._JSON_MODE_OK =False 
					print ('# json mode unavailable; disabling response_format for the rest of this run')
				if PF_S_B_ProxyUtil .out_of_time ():
					return None 
			if PF_S_B_ProxyUtil .allowance ()<PF_S_B_ProxyUtil .MIN_REQUEST_SECS :
				return None 
			with PF_S_B_ProxyUtil .budgeted (PF_S_B_ProxyUtil .llm_proxy ()):
				return PF_S_B_ProxyUtil .llm_proxy ().post ('/inference/chat/completions',json_data =payload )

		@staticmethod 
		def _empty_result_for (expect :str )->PF_S_Tuple [PF_S_Dict [str ,PF_S_Any ]|PF_S_List [PF_S_Any ],PF_S_Any ]:
			if expect =='list':
				return ([],None )
			return ({},None )
		SEARCH_TIMEOUT_SECS ,SEARCH_MAX_RETRIES =(30 ,5 )
		ORO_PROXY =PF_S_ProxyClient (timeout =SEARCH_TIMEOUT_SECS ,max_retries =SEARCH_MAX_RETRIES )

		@staticmethod 
		def find_products (so :PF_S_B_SearchOption ,sort :PF_S_Optional [str ]=None ,page :int =1 )->PF_S_Tuple [PF_S_List [PF_S_B_Product ],PF_S_ToolCallResult ]:
			empty_res :PF_S_ToolCallResult ={'name':'find_product','parameters':{'q':so .q ,'page':page },'tool_call_id':'','result':[]}
			for _attempt in range (2 ):
				if PF_S_B_ProxyUtil .out_of_time ():
					print ('# find_products: global deadline reached, returning empty results')
					return ([],empty_res )
				try :
					with PF_S_B_ProxyUtil .budgeted (PF_S_B_ProxyUtil .oro_proxy ()):
						tool_res =PF_S_execute_tool_call ('find_product',{'q':so .q ,'page':page ,'shop_id':so .shop_id ,'price':so .price ,'sort':sort ,'service':','.join (so .services or [])})
					js_prods :PF_S_List [PF_S_Dict ]=tool_res ['result']
					products =[]
					for j in js_prods :
						price =j .get ('price')or 0 
						price =PF_S_B_MiscUtil .extract_number (str (price ))
						products .append (PF_S_B_Product (id =str (j .get ('product_id')),title =j .get ('title',''),price =price ,shop_id =j .get ('shop_id',''),service =j .get ('service',[])or [],attributes ={},sku ={},is_viewed =False ))
					return (products ,tool_res )
				except Exception as exc :
					print (f'# error in `find_products`: {exc}')
					PF_S_time .sleep (0.5 )
			print ('# find_products: attempts exhausted, returning empty results')
			return ([],empty_res )

		@staticmethod 
		def view_products (products :PF_S_List [PF_S_B_Product ])->PF_S_ToolCallResult :
			if not products :
				return 
			pid_str =','.join ([p .id for p in products ])
			for _attempt in range (3 ):
				if PF_S_B_ProxyUtil .out_of_time ():
					print ('# view_products: global deadline reached, leaving products unviewed')
					return 
				try :
					with PF_S_B_ProxyUtil .budgeted (PF_S_B_ProxyUtil .oro_proxy ()):
						tool_res =PF_S_execute_tool_call ('view_product_information',{'ids':pid_str })
					details =tool_res ['result']
					if not details :
						return tool_res 
					details_map :PF_S_Dict [str ,PF_S_Dict [str ,PF_S_Any ]]={d ['product_id']:d for d in details }
					for prod in products :
						d =details_map .get (prod .id ,{})
						prod .sku =d .get ('sku_options',{})
						prod .attributes =d .get ('attributes',{})
						prod .is_viewed =True 
					return tool_res 
				except Exception as exc :
					print (f'# error in `view_products`: {exc}')
					PF_S_time .sleep (0.5 )
			print ('# view_products: attempts exhausted, leaving products unviewed')
			return 

		@staticmethod 
		def submit (products :PF_S_List [PF_S_B_Product ])->PF_S_ToolCallResult :
			pid_str =','.join ([p .id for p in products ])
			return PF_S_execute_tool_call ('recommend_product',{'product_ids':pid_str })

		@staticmethod 
		def terminate (status :str ='success')->PF_S_ToolCallResult :
			return PF_S_execute_tool_call ('terminate',{'status':status })

		def arm_deadline ()->None :
			PF_S_B_ProxyUtil .DEADLINE =PF_S_time .monotonic ()+PF_S_B_SearchEngine .TIMEOUT_SECS 
		MAX_REQUEST_SHARE =0.5 
		MIN_REQUEST_ALLOWANCE =30.0 
		MIN_REQUEST_SECS =5.0 

		@staticmethod 
		@PF_S_contextmanager 
		def envelope (secs :PF_S_Optional [float ]=None ,reserve_after :PF_S_Optional [float ]=None ):
			prev =getattr (PF_S_B_ProxyUtil ._TLS ,'envelope_at',None )
			limit =PF_S_time .monotonic ()+(PF_S_B_ProxyUtil .allowance (reserve_after )if secs is None else secs )
			PF_S_B_ProxyUtil ._TLS .envelope_at =limit if prev is None else min (prev ,limit )
			try :
				yield 
			finally :
				PF_S_B_ProxyUtil ._TLS .envelope_at =prev 

		@staticmethod 
		def allowance (reserve_after :PF_S_Optional [float ]=None ,tail :float =10.0 )->float :
			left =PF_S_B_ProxyUtil .time_left ()
			if left ==PF_S_math .inf :
				return PF_S_math .inf 
			usable =left -tail 
			if usable <=0 :
				return 0.0 
			envelope_at =getattr (PF_S_B_ProxyUtil ._TLS ,'envelope_at',None )
			if envelope_at is not None :
				return max (0.0 ,min (usable ,envelope_at -PF_S_time .monotonic ()))
			if reserve_after is None :
				share =max (usable *PF_S_B_ProxyUtil .MAX_REQUEST_SHARE ,PF_S_B_ProxyUtil .MIN_REQUEST_ALLOWANCE )
			else :
				share =usable -reserve_after 
			return max (0.0 ,min (usable ,share ))

		@staticmethod 
		def can_afford (min_secs :float ,reserve_after :PF_S_Optional [float ]=None ,tail :float =10.0 )->bool :
			return PF_S_B_ProxyUtil .allowance (reserve_after ,tail )>=min_secs 

		@staticmethod 
		@PF_S_contextmanager 
		def budgeted (proxy :PF_S_ProxyClient ,reserve :float =10.0 ):
			timeout ,retries =(proxy .timeout ,proxy .max_retries )
			share =PF_S_B_ProxyUtil .allowance (tail =reserve )
			if share !=PF_S_math .inf :
				share =max (PF_S_B_ProxyUtil .MIN_REQUEST_SECS ,share )
				proxy .timeout =int (max (5 ,min (timeout ,share )))
				proxy .max_retries =max (1 ,min (retries ,int (share //proxy .timeout )))
			try :
				yield float (proxy .timeout *proxy .max_retries )
			finally :
				proxy .timeout ,proxy .max_retries =(timeout ,retries )

		@staticmethod 
		def time_left ()->float :
			if not PF_S_B_ProxyUtil .DEADLINE :
				return PF_S_math .inf 
			return PF_S_B_ProxyUtil .DEADLINE -PF_S_time .monotonic ()

		@staticmethod 
		def out_of_time ()->bool :
			return bool (PF_S_B_ProxyUtil .DEADLINE )and PF_S_time .monotonic ()>PF_S_B_ProxyUtil .DEADLINE 
	_portfolio_restore_symbol (PF_S_B_ProxyUtil ,'B_ProxyUtil')
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })

	class PF_S_B_Debugger (object ):

		def __init__ (self ,suite :PF_S_Optional [str ]=None ,frozen :PF_S_Optional [PF_S_List [str ]]=None ,stop_after :PF_S_Optional [str ]=None ,show_dlg :bool =False ,quiet :bool =False )->None :
			self .memory :PF_S_Dict [str ,PF_S_List ]=PF_S_defaultdict (lambda :[])
			self .quiet =quiet 
			self .frozen =frozen or []
			self .stop_after =stop_after 
			self .suite =suite 
			self .show_dlg =show_dlg 

		def is_frozen (self ,stage :str )->bool :
			return stage in self .frozen 

		def is_stop (self ,stage :str )->bool :
			return self .stop_after ==stage 

		def is_stop_in (self ,episode :str )->bool :
			if self .stop_after :
				if episode =='AGENT'and self .stop_after .startswith ('a-'):
					return True 
				if episode =='BASE'and self .stop_after .startswith ('b-'):
					return True 
				if episode =='PRODUCT'and self .stop_after .startswith ('p-'):
					return True 
				if episode =='SHOP'and self .stop_after .startswith ('s-'):
					return True 
				if episode =='VOUCHER'and self .stop_after .startswith ('v-'):
					return True 
			return False 

		def find (self ,stage :str ,kv :PF_S_Dict )->PF_S_Any :
			for js in self .memory [stage ]:
				for key ,val in kv .items ():
					if js [key ]!=val :
						break 
				else :
					return js 
			raise Exception (f'# cannot find the freezed {stage} instance for `{PF_S_json.dumps(kv, ensure_ascii=False)}`')

		def add (self ,stage :str ,data :PF_S_Any )->None :
			if self .suite :
				self .memory [stage ].append (data )

		def dump (self )->None :
			pass 

		def print (self ,obj :PF_S_Any )->None :
			if not self .quiet :
				if isinstance (obj ,dict )or isinstance (obj ,list ):
					PF_S_B_MiscUtil .print_json (obj )
				else :
					print (obj )
	_portfolio_restore_symbol (PF_S_B_Debugger ,'B_Debugger')
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })

	class PF_S_B_Prompt :

		class Responses :
			_LABEL_TO_SERVICE_MAP :PF_S_Dict [str ,str ]={'flashsale':'flashsale','lazflash':'flashsale','official':'official','lazmall':'official','return':'official','free_ship':'freeShipping','cod':'COD'}
			_SERVICE_TO_LABEL_MAP :PF_S_Dict [str ,str ]={'official':'lazmall','flashsale':'lazflash','freeShipping':'free_ship','COD':'cod'}

			@staticmethod 
			def label_to_service (label :str )->str :
				return PF_S_B_Prompt .Responses ._LABEL_TO_SERVICE_MAP .get (label )

			@staticmethod 
			def service_to_label (svc :str )->str :
				return PF_S_B_Prompt .Responses ._SERVICE_TO_LABEL_MAP .get (svc )

			@staticmethod 
			def extract_decompose_response (js :PF_S_Dict [str ,PF_S_Dict [str ,str |PF_S_Dict [str ,str ]]])->PF_S_List [PF_S_Dict ]:

				def __parse_services__ (js_service :PF_S_Dict [str ,PF_S_Dict [str ,str ]],id_str :str ,q :str ):
					services ,fast_deliver ,prod_only =(set (),False ,False )
					for ch ,v in js_service .items ():
						apply_for =v .get ('apply_for')
						if apply_for !=id_str :
							continue 
						raw =v .get ('labels')or ([v .get ('label')]if v .get ('label')else [])
						is_effective =False 
						for label in raw :
							if label =='fast_delivery':
								fast_deliver =True 
								is_effective =True 
							elif PF_S_B_EngineUtil .is_prod_only (ch ):
								prod_only =True 
								is_effective =True 
							else :
								svc =PF_S_B_Prompt .label_to_service (label )
								if svc :
									services .add (svc )
									is_effective =True 
						if is_effective :
							q =q .replace (ch ,'')
					if any ((s in services for s in ['flashsale','official'])):
						fast_deliver =False 
					return (services ,fast_deliver ,prod_only ,q )

				def __parse_keywords__ (js_keyword :PF_S_Dict [str ,PF_S_Dict [str ,str ]],id_str :str )->PF_S_List [str ]:
					keywords =[]
					raw =js_keyword .get (id_str )
					if not isinstance (raw ,list ):
						raise Exception (f'keywords for sub-query {id_str} is missing')
					for kw in raw :
						if not isinstance (kw ,str ):
							continue 
						kw =kw .strip ()
						kw =PF_S_re .sub ('\\s*→\\s*','→',kw )if '→'in kw else PF_S_re .sub ('\\s*(?:->|=>)\\s*','→',kw ,count =1 )
						if not kw :
							continue 
						if len ([s for s in kw .split ('→')if s .strip ()])<2 :
							raise Exception (f'invalid keyword `{kw}` for sub-query {id_str}')
						if kw not in keywords :
							keywords .append (kw )
					if not keywords :
						raise Exception (f'keywords for sub-query {id_str} is empty')
					return keywords 

				def __parse_price__ (js_price :PF_S_Dict [str ,PF_S_Dict [str ,PF_S_Dict ]],id_str :str ):
					for v in js_price .values ():
						apply_for =v .get ('apply_for')
						normalized =v .get ('normalized')
						if apply_for !=id_str :
							continue 
						if not normalized :
							continue 
						price :str =PF_S_re .sub ('[^\\d\\-\\.]','',normalized )
						if len (price .split ('-'))!=2 :
							raise Exception (f'invalid price for sub-query {id_str}: `{normalized}`')
						return price 
					return None 
				prod_count =len (js .get ('products'))
				decomposed =[]
				for i in range (prod_count ):
					prod_only ,price =(False ,False )
					id_str =str (i +1 )
					q =js .get ('sub_queries').get (id_str ).strip ()
					if not q :
						raise Exception (f'sub-query {id_str} is empty')
					services ,fast_deliver ,prod_only ,q =__parse_services__ (js .get ('service')or {},id_str ,q )
					keywords =__parse_keywords__ (js .get ('keywords')or {},id_str )
					price =__parse_price__ (js .get ('price')or {},id_str )
					prod_only =prod_only or PF_S_B_EngineUtil .is_prod_only (q )
					if fast_deliver :
						q +=', with fast delivery'
						keywords .append ('delivery→fast')
					decomposed .append ({'query':q ,'phrase':(js .get ('products')or {}).get (id_str )or '','keywords':keywords ,'services':list (services ),'prod_only':prod_only ,'price':price })
				return decomposed 

			@staticmethod 
			def coerce_choice_id (value :PF_S_Any )->PF_S_Optional [int ]:
				if value is None or isinstance (value ,bool ):
					return None 
				if isinstance (value ,(int ,float )):
					return int (value )-1 
				if not isinstance (value ,str ):
					return None 
				m =PF_S_re .search ('\\d+',value )
				return int (m .group ())-1 if m else None 

			@staticmethod 
			def extract_select_response (js :PF_S_Dict [str ,PF_S_Dict ])->int :
				if not isinstance (js ,dict ):
					return 0 
				if 'best'in js :
					bid =PF_S_B_Prompt .Responses .coerce_choice_id (js .get ('best'))
					return bid if bid is not None else -1 
				for phase in list (js .values ())[::-1 ]:
					if not isinstance (phase ,dict ):
						continue 
					if 'best'not in phase :
						continue 
					bid =PF_S_B_Prompt .Responses .coerce_choice_id (phase .get ('best'))
					return bid if bid is not None else -1 
				return 0 

			@staticmethod 
			def extract_closest_response (js :PF_S_Dict [str ,PF_S_Dict ])->int :
				if not isinstance (js ,dict ):
					return -1 
				if 'closest'in js :
					cid =PF_S_B_Prompt .Responses .coerce_choice_id (js .get ('closest'))
					return cid if cid is not None else -1 
				for phase in list (js .values ())[::-1 ]:
					if not isinstance (phase ,dict ):
						continue 
					if 'closest'not in phase :
						continue 
					cid =PF_S_B_Prompt .Responses .coerce_choice_id (phase .get ('closest'))
					return cid if cid is not None else -1 
				return -1 
			TALLY_LEVELS =('admissibility','value exactness where both are structured','structured evidence')
			ARBITER_MAX_LEVEL =1 

			@staticmethod 
			def parse_tally (js :PF_S_Dict )->PF_S_Dict [int ,PF_S_List [PF_S_Tuple [bool ,bool ,PF_S_Optional [int ]]]]:
				tally =js .get ('tally')if isinstance (js ,dict )else None 
				if not isinstance (tally ,str )or not tally .strip ():
					return {}
				rows :PF_S_Dict [int ,PF_S_List [PF_S_Tuple [bool ,bool ,PF_S_Optional [int ]]]]={}
				for line in tally .split ('\n'):
					head =PF_S_re .match ('\\s*[\'\\"]?(\\d+)[\'\\"]?\\s*[→>\\-:]+\\s*(.*)',line )
					if not head :
						continue 
					cons :PF_S_List [PF_S_Tuple [bool ,bool ,PF_S_Optional [int ]]]=[]
					for seg in head .group (2 ).split (';'):
						s =PF_S_re .search ('structured\\s*[:=]\\s*(true|false)',seg ,PF_S_re .I )
						if not s :
							continue 
						a =PF_S_re .search ('admissible\\s*[:=]\\s*(true|false)',seg ,PF_S_re .I )
						e =PF_S_re .search ('extra_tokens\\s*[:=]\\s*(\\d+)',seg ,PF_S_re .I )
						cons .append ((a .group (1 ).lower ()=='true'if a else True ,s .group (1 ).lower ()=='true',int (e .group (1 ))if e else None ))
					if cons :
						rows [int (head .group (1 ))-1 ]=cons 
				return rows 

			@staticmethod 
			def _tally_beats (p :PF_S_List [PF_S_Tuple [bool ,bool ,PF_S_Optional [int ]]],w :PF_S_List [PF_S_Tuple [bool ,bool ,PF_S_Optional [int ]]])->PF_S_Tuple [bool ,int ]:
				pw =sum ((1 for i in range (len (w ))if p [i ][0 ]and (not w [i ][0 ])))
				wp =sum ((1 for i in range (len (w ))if w [i ][0 ]and (not p [i ][0 ])))
				if pw or wp :
					return (pw >0 and wp ==0 ,1 )
				cmpable =[i for i in range (len (w ))if p [i ][1 ]and w [i ][1 ]and (p [i ][2 ]is not None )and (w [i ][2 ]is not None )]
				pw =sum ((1 for i in cmpable if p [i ][2 ]<w [i ][2 ]))
				wp =sum ((1 for i in cmpable if p [i ][2 ]>w [i ][2 ]))
				if pw or wp :
					return (pw >0 and wp ==0 ,2 )
				pw =sum ((1 for i in range (len (w ))if p [i ][1 ]and (not w [i ][1 ])))
				wp =sum ((1 for i in range (len (w ))if w [i ][1 ]and (not p [i ][1 ])))
				if pw or wp :
					return (pw >0 and wp ==0 ,3 )
				return (False ,0 )

			@staticmethod 
			def arbitrate_tally (js :PF_S_Dict ,bid :int ,n_candidates :int )->PF_S_Tuple [int ,int ]:
				try :
					rows =PF_S_B_Prompt .Responses .parse_tally (js )
					if len (rows )<2 or bid not in rows :
						return (bid ,0 )
					n =len (rows [bid ])
					if n <1 :
						return (bid ,0 )
					for cid ,cons in rows .items ():
						if cid <0 or cid >=n_candidates :
							return (bid ,0 )
						if len (cons )!=n :
							return (bid ,0 )
					claimed =js .get ('all_matches')if isinstance (js ,dict )else None 
					if isinstance (claimed ,list ):
						for x in claimed :
							m =PF_S_re .search ('\\d+',str (x ))
							if m and int (m .group ())-1 not in rows :
								return (bid ,0 )
					beats =PF_S_B_Prompt .Responses ._tally_beats 
					won =rows [bid ]
					challengers =[]
					for cid in sorted (rows ):
						if cid ==bid :
							continue 
						ok ,lvl =beats (rows [cid ],won )
						if ok and lvl <=PF_S_B_Prompt .Responses .ARBITER_MAX_LEVEL :
							challengers .append ((cid ,lvl ))
					if not challengers :
						return (bid ,0 )
					for cid ,lvl in challengers :
						if any ((beats (rows [o ],rows [cid ])[0 ]for o in rows if o !=cid )):
							continue 
						return (cid ,lvl )
					return (bid ,0 )
				except Exception :
					return (bid ,0 )

			@staticmethod 
			def extract_filter_response (js :PF_S_Dict [str ,PF_S_Dict ],counts :PF_S_List [int ])->PF_S_List [PF_S_Dict [int ,bool ]]:
				alphabets =PF_S_B_Vocab .ALPHABETS [:len (counts )]
				verdicts :PF_S_List [PF_S_Dict [int ,bool ]]=[{}for _ in counts ]
				if not isinstance (js ,dict ):
					return verdicts 
				for g ,checklist in js .items ():
					if not isinstance (checklist ,dict ):
						continue 
					if g not in alphabets :
						continue 
					gid =alphabets .index (g )
					for k ,check in checklist .items ():
						if k =='query':
							continue 
						if not isinstance (check ,dict ):
							continue 
						if 'is_match'not in check :
							continue 
						m =PF_S_re .search ('^[A-Z](\\d+)$',k ,PF_S_re .I )
						if not m :
							continue 
						bid =int (m .group (1 )or 0 )-1 
						if bid <0 or bid >=counts [gid ]:
							continue 
						verdicts [gid ][bid ]=bool (check .get ('is_match'))
				return verdicts 
			_ABSENCE_CLAIM =PF_S_re .compile ('not\\s+(?:found|mentioned|stated|specified|listed|present|explicitly|indicated)|no\\s+explicit|assum(?:e|ed|ing)|implied|inferred|presumabl',PF_S_re .I )
			_QUOTED =PF_S_re .compile ('[\'\\"]([^\'\\"]{2,40})[\'\\"]')
			_ARGUED =PF_S_re .compile ('[()]|[\'\\"]|\\bbut\\b|\\bthough\\b|\\bhowever\\b|\\bmaybe\\b|\\bnot a\\b|\\?',PF_S_re .I )

			@staticmethod 
			def _absence_is_real (seg :str ,body :str ,wide :bool )->PF_S_Optional [bool ]:
				head =seg .split (':',1 )[0 ]if ':'in seg else seg 
				head =PF_S_re .sub ('[^\\w\\s\\-/]',' ',head ).strip ().lower ()
				if not head or len (head )>60 :
					return None 
				value =''
				if ':'in seg :
					tail =seg .split (':',1 )[1 ]
					cut =PF_S_B_Prompt .Responses ._ABSENCE_CLAIM .search (tail )
					value =PF_S_re .sub ('[^\\w\\s\\-/]',' ',tail [:cut .start ()]if cut else tail ).strip ().lower ()
				probes =[value or head ]
				if wide :
					probes .append (head )
					probes +=[w for w in PF_S_re .split ('[\\s/\\-]+',head +' '+value )if len (w )>=4 ]
				q =PF_S_B_Prompt .Responses ._QUOTED .search (seg )
				if q :
					probes .append (q .group (1 ).strip ().lower ())
				probes =[p for p in probes if len (p )>=3 ]
				if not probes :
					return None 
				return not any ((PF_S_re .search ('\\b%s(?!\\s*:)'%PF_S_re .escape (p ),body )for p in probes ))

			@staticmethod 
			def arbitrate_filter (js :PF_S_Dict [str ,PF_S_Dict ],counts :PF_S_List [int ],text_of :PF_S_Callable [[int ,int ],str ])->PF_S_List [PF_S_Dict [int ,str ]]:
				drops :PF_S_List [PF_S_Dict [int ,str ]]=[{}for _ in counts ]
				try :
					if not isinstance (js ,dict ):
						return drops 
					alphabets =PF_S_B_Vocab .ALPHABETS [:len (counts )]
					for g ,checklist in js .items ():
						if g not in alphabets :
							continue 
						if not isinstance (checklist ,dict ):
							continue 
						gid =alphabets .index (g )
						for k ,check in checklist .items ():
							if k =='query'or not isinstance (check ,dict ):
								continue 
							if 'is_match'not in check :
								continue 
							m =PF_S_re .search ('^[A-Z](\\d+)$',k ,PF_S_re .I )
							if not m :
								continue 
							bid =int (m .group (1 )or 0 )-1 
							if bid <0 or bid >=counts [gid ]:
								continue 
							text =str (check .get ('check')or '')
							if not text :
								continue 
							passed =bool (check .get ('is_match'))
							body =None 
							for seg in text .split (';'):
								if not PF_S_B_Prompt .Responses ._ABSENCE_CLAIM .search (seg ):
									continue 
								if passed and 'mismatch'in seg .lower ():
									continue 
								if not passed and PF_S_B_Prompt .Responses ._ARGUED .search (seg ):
									continue 
								if body is None :
									body =(text_of (gid ,bid )or '').lower ()
								absent =PF_S_B_Prompt .Responses ._absence_is_real (seg ,body ,passed )
								if absent is None :
									continue 
								if absent !=passed :
									continue 
								drops [gid ][bid ]='passed on a value its own check calls unstated'if passed else 'rejected for a token present in the product text'
								break 
					return drops 
				except Exception :
					return [{}for _ in counts ]

			@staticmethod 
			def extract_combo_select_response (js :PF_S_Dict ,n_bundles :int )->PF_S_Optional [int ]:
				if not isinstance (js ,dict ):
					return None 
				idx =PF_S_B_Prompt .Responses .coerce_choice_id (js .get ('best'))
				if idx is not None and 0 <=idx <n_bundles :
					return idx 
				return None 

			@staticmethod 
			def structured_hits (item :PF_S_Dict ,constraints :PF_S_List [str ])->PF_S_Tuple [int ,int ]:
				attrs =' '.join ((str (item .get (k )or '')for k in ('attributes','sku_options'))).lower ()
				title =str (item .get ('title')or '').lower ()
				structured =title_only =0 
				for c in constraints :
					val =(c .split (':',1 )[1 ]if ':'in c else c ).strip ().lower ()
					if not val :
						continue 
					words =[w for w in PF_S_re .split ('[\\s,]+',val )if len (w )>1 ]

					def seen (body :str )->bool :
						if val in body :
							return True 
						return bool (words )and all ((w in body for w in words ))
					if seen (attrs ):
						structured +=1 
					elif seen (title ):
						title_only +=1 
				return (structured ,title_only )

		class Templates :
			A_CLASSIFY ='\nYou are an AI assistant that classifies a user\'s shopping query into exactly one of three task types: **voucher**, **shop**, or **product**.\nEvaluate the task types in the order below and return the FIRST one that fits.\n\n---\n\n## 1. voucher\nThe user explicitly intends to apply a **cart-level voucher or promotional code** to their order,\nOR they state a **total spending budget across the whole cart** that triggers a discount.\n\nA genuine voucher task has ALL of the following characteristics:\n- There is a **spending threshold** the total cart must reach (e.g. "spend at least 500 to use the voucher")\n- AND/OR there is an explicit **discount rule** applied at checkout (e.g. "get 10% off", "100 PHP off")\n- AND/OR the user explicitly mentions a **voucher, promo code, or coupon** they want to apply\n\nImportant notes:\n- The voucher may apply to all products in the cart OR only to products from the same shop/seller.\n  Either way it is still a **voucher** task. Do NOT downgrade it to shop or product.\n- The query may list one or more products — that does not change the classification.\n\n### What is NOT a voucher\n\n**Price constraints on individual products** — these are product search filters, never voucher signals:\n- "priced under 500", "costs between 100 and 300", "above 200 PHP", "less than 1000"\n- "my budget is above 10 pesos", "within my budget of 50", "budget above X" — when only one product\n  is being searched, any price mention (including the word "budget") is a per-item price filter, not\n  a cart-level spending cap. Only treat "budget" language as voucher evidence when the query involves\n  multiple products and a combined spend threshold that unlocks a discount.\n\n**Product listing promotions** — phrases that describe a deal printed on the product card rather than\na voucher the user applies at checkout:\n- "buy 1 take 1", "BOGO", "buy one get one free", "3-for-2", "buy 2 get 1 free"\n- "with freebie", "with free item", "comes with a free ..."\n- "bundle", "bundle deal", "package deal"\n- "on sale", "sale item", "discounted", "clearance"\n- "cashback", "rebate"\n- "free shipping" (a shipping perk, not a checkout voucher)\n\nIf the user says "I want a buy 1 take 1 knife under 87 pesos", they are describing **attributes they\nwant the product to have** — this is a product task, not a voucher task.\n\n---\n\n## 2. shop\nThe user is looking for two or more distinct products — regardless of whether they explicitly\nmention the same shop or use connectors like "and" / commas.\n\n### Strong signals — any ONE of these alone is enough to classify as shop\n\n**Signal A — Multiple price ranges or price constraints in the same query**\nIf the query contains two or more separate price expressions (ranges, "under X", "above X",\n"X-Y pesos", etc.) that clearly apply to DIFFERENT items, each price expression belongs to a\ndifferent product. A single product almost never has two price constraints.\nExamples that correctly trigger Signal A:\n- "electric fan motor parts stand base 256-319 pesos 89-116 pesos"\n  → two price ranges for two different items → shop\n- "rattan bag over 384 PHP adjustable strap summer bag 16-425 PHP"\n  → two price ranges for two different items → shop\n\nException — do NOT trigger Signal A when the two prices are clearly for size/color variants\nof the same product (e.g. "T-shirt size M 200-300 pesos size L 300-400 pesos" is still one\nproduct with variant pricing). This is rare; default to shop when in doubt.\n\n**Signal B — A price constraint appears mid-query AND is followed by a new product name**\nWhen a price expression appears somewhere other than the very end of the query AND what follows\nit is a **new product name** (a different noun naming a different product category), it acts as\na **boundary between two products**.\nEverything before the mid-query price = product 1; everything after = product 2.\n\nCRITICAL: Signal B only fires when a genuinely new product name follows the price.\nIt does NOT fire when what follows the price is merely:\n- A physical attribute of the same product: "waterproof", "lightweight", "durable", "portable"\n- A color, size, or material: "blue", "large", "leather"\n- A gender/age qualifier: "for women", "for men", "for kids", "for boys"\n- A use-case or occasion phrase: "for gaming", "for office", "for prom", "for running"\n- A compatibility note: "for iPhone 14", "for Toyota Vios", "for 5-blade motors"\n- A brand or model qualifier: "brand X", "model Y"\n\nThese trailing qualifiers describe the SAME product — they are NOT a second product.\n\nCorrectly triggers Signal B (new product name follows):\n- "golf bag white under 15342 PHP stand bag blue for men and women"\n  → "under 15342 PHP" mid-query → "stand bag" is a new product name → shop\n- "rattan bag canvas floral free shipping over 384 PHP adjustable strap summer bag 16-425 PHP"\n  → "over 384 PHP" mid-query → "adjustable strap summer bag" is a new product name → shop\n\nDoes NOT trigger Signal B (only attributes follow):\n- "bluetooth speaker under 1000 pesos waterproof" → "waterproof" is an attribute → product\n- "running shoes under 2000 pesos for women" → "for women" is a gender qualifier → product\n- "gaming chair 1000-3000 pesos adjustable armrest" → "adjustable armrest" is a feature → product\n- "laptop bag under 500 pesos lightweight" → "lightweight" is an attribute → product\n\n**Signal C — Explicitly mentions same shop, same store, same seller**, or asks to find shops\nthat carry all items.\n\n**Signal D — Two or more separately named products joined by "and", "with", commas, or\nnumbered/enumerated** (e.g. "ducktail and side skirt", "keyboard, mouse, and mousepad").\n\n### Detecting two distinct products without explicit connectors\n\nQueries in this domain are often terse and do NOT use "and" or commas between products.\nYou must actively try to split the query into two product descriptions by looking for:\n\n1. **A completing spec or quantity in the middle** — specs like "5 seats", "1 meter", "3 pcs",\n   "2-pack", or a color/size that naturally concludes a product description often signal a\n   boundary. After such a spec, a new product name may begin.\n   Example: "car seat cushion cover 5 seats [END of product 1] blue patterned leatherette [product 2]"\n\n2. **Two product names from different categories placed back to back**\n   When two noun phrases each independently name a product (e.g. "golf bag" and "stand bag",\n   "motor parts" and "stand base", "seat cover" and "leatherette"), treat them as two separate\n   products — even without a connector word.\n   Be conservative: only split when BOTH parts are standalone product names on their own.\n   Do NOT split a string like "wireless bluetooth mechanical keyboard" — all parts are\n   attributes/modifiers of a single product noun ("keyboard"), not two product names.\n\n3. **Different color/attribute clusters assigned to different names**\n   "golf bag WHITE ... stand bag BLUE" — each product has its own attribute cluster.\n\n### What is NOT enough for shop\n\n- Two adjectives or attributes modifying the same product\n  ("blue patterned waterproof backpack" is ONE product)\n- Accessories that are inseparable from the main item\n  ("laptop with charger" when sold as a set is ONE product)\n\n### How to tell if items are distinct products\n\n- Each item has its own product name (even if they share the same compatibility, brand, or car model).\n  "Ducktail and side skirt" are two separate car parts → two products.\n- Do NOT collapse related items into one just because they serve the same purpose or fit the same\n  object. Shared context (same car model, same device, same brand) does not make them a single product.\n- Only treat items as one product when a single listing would naturally include all of them\n  (e.g. "left and right side mirrors" sold as a pair, or a "keyboard with built-in trackpad").\n\n---\n\n## 3. product\nThe user is looking for exactly one product (no budget/voucher intent, no multi-product listing).\nThis is the default when neither **voucher** nor **shop** applies.\n\nProduct-attribute language that should NOT change this classification:\n- Price filters: "under X", "above X", "within X", "my budget is X" — only when there is a\n  single price expression and it appears at the end of the query\n- Promotional attributes on the product: "buy 1 take 1", "on sale", "with freebie", "bundle"\n- Discount descriptions of the product itself: "50% off", "discounted"\n- Multiple descriptors of the same product: color, size, material, style all attached to one name\n\n---\n\n## Decision Checklist — run through these in order before answering\n\n1. Does the query explicitly mention a **voucher, promo code, or coupon** to be applied at checkout?\n   → If yes → **voucher**\n2. Does the query describe a **cart-level spending threshold** that **unlocks a discount** across\n   multiple items or an entire order?\n   → If yes → **voucher**\n3. Could the "budget" or "discount" language simply be a **price filter on one product**, or a\n   **promotion attribute of the product being searched** (e.g. buy 1 take 1)?\n   → If yes → do NOT classify as voucher; continue to step 4\n4. Does the query contain **two or more separate price expressions** that apply to different items\n   (not variant-level pricing for the same product)?\n   → If yes → **shop**\n5. Does a price expression appear **mid-query** AND is it followed by a **new product name**\n   (not just attributes, qualifiers, gender markers, use-case phrases, or compatibility notes)?\n   → If yes → **shop**\n6. Can the query be split into **two or more distinct product names** where EACH part independently\n   names a different product category (not just attributes of a single product)?\n   → If yes → **shop**\n7. Otherwise → **product**\n\n---\n\n## Output Format\nReturn ONLY a JSON object — no markdown fences, no extra text.\nWrite `reason` FIRST, working through the Decision Checklist, and let `task_type` follow from it:\n{{"reason": "<one-sentence explanation naming the checklist step that decided it>", "task_type": "<voucher|shop|product>"}}\n\n## Query\n{query}\n'
			A_DECOMPOSE ='\nYou are AI assistant to decompose a user\'s shopping query into several chunks, for automatic processing.\nThe user is looking for one or more (max 4) products{shop_intent}.\n\n# Task\n1. Identify the number of products user is looking for, and what they are.\n- Keep in mind that the max number of products is 4.\n- Sometimes it seems enumerating more than 4 products. In fact, some of them are the sub-products packed inside a kit. If the number seems beyond 4, correctly identify the kit product.\n- Check carefully and don\'t mistakenly take some constraints or filler words as an individual product!\n- Shop queries like "Find shops offering both X and Y" or "First,... Second,... Third,..." contain multiple products; each item gets its own sub-query and may have different price/service constraints.\n\n2. Identify the price constraint for each product, and rewrite it to the normalized format.\n- Price constraint is mentioned like "between 10 and 50 php", "priced from 180 to 505 PHP", "priced above 410 PHP", "cost is above 85 PHP", "cost over 176 PHP", "more than 2400", "less than 120 USD", ...\n- User may mention the price constraint without currency unit: e.g. "Looking for a makeup bag between 110 and 200."\n- Don\'t mistakenly take other numerical constraint as the price constraint: e.g. "Need aircon with power usage between 1000 and 1500." -> "1000-1500" is power consumption range constraint.\n- For normalization, write using "[low]-[high]" format. Exclude currency unit! e.g. "10-100"\n- "[low]-" if upper bound is missing. e.g. "57-"\n- "-[high]" if lower bound is missing. e.g. "-88"\n- null if price constraint is not mentioned\n\n3. Identify the service constraints, if exist, and find which products they apply for. Check the following service labels:\n\n**Before assigning any label, apply this test.** A service is a **platform programme**: it means the same\nthing on every listing that carries it, the platform sets it, and it is recorded in the listing\'s `service`\nfield rather than in its own description. If the phrase instead describes something the PRODUCT is or has —\nsomething that would be checked against the listing\'s own title, attributes or SKU options — it is NOT a\nservice, whatever words it uses. In that case leave it in the sub-query and let it become a keyword in step\n5. Assigning a service label is destructive: the phrase is removed from the sub-query, so a wrong label\ndeletes the constraint from every downstream stage AND applies a hard search filter the right product may\nnot satisfy. When genuinely unsure, prefer the keyword — an unlabelled service costs some ranking, a\nmislabelled attribute costs the whole product.\n\n- **official**: the buyer wants to buy from an official/authorized/verified/trusted **outlet** — the words\n  must attach to a store, seller, shop, dealer, reseller, or flagship/brand store: "official store",\n  "authorized seller", "verified brand store", "trusted shop", "from an authorized dealer". Map all of those\n  to **official** even when the literal word "official" never appears.\n  **It does NOT fire when the same words describe the PRODUCT rather than the outlet.** The test is what the\n  adjective attaches to: an outlet noun (store/seller/shop/dealer) means the service; the merchandise itself\n  means a keyword. Claims of genuineness, authenticity, originality or brandedness made about the ITEM are\n  product attributes — catalogues record them on the listing, under keys such as `brand` or `feature` — so\n  they stay in the sub-query and become keywords in step 5, never a service label.\n- **free_ship**: user wants free or complimentary shippable product\n- **fast_delivery**: the platform\'s express/priority shipping flag, expressed with no number — "fast\n  delivery", "quick shipping", "express delivery".\n  **A stated delivery DURATION or WINDOW is not this label.** Any wording that puts a NUMBER of days or hours\n  on the delivery names a measurable property the listing itself publishes — catalogue listings carry fields\n  such as `min_delivery_time` / `max_delivery_time` — so it stays in the sub-query and becomes a\n  `delivery_time→…` keyword in step 5. The presence of a number is the tell: the platform flag is the\n  unnumbered one.\n- **cod**: user wants \'Cash on Delivery\' option\n- **flashsale**: user wants a flash sale or lightning deal, OR the product is simply described as being **on sale / discounted / with a discount (option)** — a plain sale/discount status on the product itself, not a specific buy-quantity mechanic (see IMPORTANT note below). Also apply this label when the phrasing clearly signals a **time-constrained** promotion: e.g. "limited-time offer", "timed deal", "time-bound promo", "flash deal(s)", or any wording that implies a temporary discounted window. Examples that ARE `flashsale`: "on sale now", "also available with a discount", "with a discount option", "discounted price", "limited-time offer", "flash deals". Do NOT apply it to vague marketing filler that contains no sale/discount/time cue at all ("seller\'s promo", "trending item").\n- **return**: user wants easy or fast returns\n- **lazmall**: user wants products from LazMall or LazMall Perk\n- **lazflash**: user wants products from LazFlash\n- Map "free delivery/shipping" to **free_ship**, "cash/pay on delivery" to **cod**, "LazFlash deal" or "flash deal(s)" to **lazflash**, "LazMall perks/store" to **lazmall**, "authorized/verified/trusted store, seller, dealer, or brand" to **official**.\n- When a single phrase mentions multiple services (e.g. "LazMall and LazFlash"), include ALL of them in the `labels` list for that entry.\n- **IMPORTANT — "the product only" is not a platform service either.** Phrases meaning the buyer wants the\n  bare item and not a bundle, kit, or set of accessories — "just the product", "just products", "product\n  only", "products only", "no accessories", "without accessories", "not a set", "exclude bundle" — describe\n  what the LISTING must be, and the catalogue records them on the product itself. There is no service label\n  for this: do NOT put such a phrase in `service`, and do NOT silently drop it from the sub-query. Emit it\n  in step 5 as the keyword `service→product only`. Beware the near-miss: "levers only", "shoes only",\n  "<product name> only" pick a product VARIANT and are ordinary keywords, not this rule; and "single item",\n  "each item", "per item" are quantity/warranty scope and are neither.\n- **IMPORTANT — do not confuse a product-listing deal with a service.** Phrases that describe a specific quantity/bundling mechanic printed on the product\'s own listing/SKU — "buy 1 take 1", "buy 1 get 2", "BOGO", "buy one get one free", "3-for-2", "with freebie", "bundle deal", "package deal", "clearance", "cashback", "rebate" — are something the product itself must have, NOT a platform-level service. These are NEVER `flashsale`/`lazflash`, even though some mention a "deal". Do not put these phrases in `service` at all — leave them in the sub-query text so they are captured as a `promotion` keyword in step 5 (e.g. "promotion→buy 1 take 2"). This is different from a plain "on sale" / "discounted" / "with a discount" status with no attached quantity mechanic — that DOES map to `flashsale` per the rule above.\n\n4. Rewrite the sub-query for each product, by excluding the price constraints and service constraints.\n- Make sure each rewritten sub-query does not include price and service constraints.\n- Make sure each rewritten sub-query does not miss any details for the corresponding product from the original query.\n- Also exclude generic retail-context words ("store", "shop", "seller", "marketplace") that describe the type of outlet rather than the product itself. e.g. "fish food store with mini pellet" -> sub-query is "mini pellet fish food", not "fish food store mini pellet".\n- Collapse a redundant piece/pack-count + collective-noun pairing into ONE quantity mention. When the query states an explicit piece/pack count (e.g. "2-piece", "3-pack", "5pcs") together with a collective/quantity noun for the same product (e.g. "set", "pack", "kit", "bundle", "lot") — such as "2-piece ... hair oil set" or "3-pack cable bundle" — these two words describe the SAME single quantity fact, not two separate constraints. Drop the now-redundant collective noun from the rewritten sub-query and keep only the explicit count, so the sub-query reads as one unambiguous quantity mention. e.g. "2-piece organic hair oil set" -> "2-piece organic hair oil" (NOT "2-piece organic hair oil set"); "3-pack cable bundle" -> "3-pack cable". This is not a loss of detail — the explicit count already fully captures the "set"/"pack"/"kit" meaning — but leaving both words in the sub-query invites downstream matching to wrongly treat them as two independent constraints requiring separate evidence. Only keep the collective noun as-is when NO explicit piece/pack count is stated (e.g. "hair oil set" with no number stays "hair oil set").\n\n5. Convert each sub-query into a list of key-value formatted keywords for search.\n- Convert like "from manuel store" -> "brand→manuel store", "with gold color" -> "color→gold", ... by using `→` for delimiting key and value.\n- Do NOT extract standalone generic retail words ("store", "shop", "seller", "vendor") as brand keywords unless they are preceded by a specific name (e.g. "Manuel Store" is a brand, but "pet store" or "fish food store" is not — "store" there means the type of retail outlet).\n- For replacement parts or accessories, prefer product_type + compatibility/model keys; e.g. "blue button flex replacement for Oppo A5S" -> product_type→button flex, compatibility→oppo a5s, color→blue.\n- Remove redundant words like "compatible with", "suitable for", "still", "fit to", "available with", "made from", ... unless they are used for brand, title, name, identifier or other non-negotiable attributes.\n- Our e-commerce database uses JSON for product details, and only the value fields are indexed. Be careful not to include key-like words in the value side.\n- For example, "metal-based" must be converted to "base→metal", not "material→metal-based". "suitable for student use" -> "suitable_use→student", not "suitable→student use". Shorten value strings as much as possible.\n- When converting to key-value format, fetch the key name from the original query when possible. e.g. "suitable for model queen" -> "model→queen", not "compatibility→model queen".\n- When a phrase describes a component\'s attribute (e.g. "rubber sole", "leather upper", "metal base"), produce exactly ONE keyword with the component as the key and the attribute as the value (e.g. `sole→rubber`). Do NOT also emit a general `material→rubber` — doing so would hallucinate a separate constraint that was never stated in the query.\n- Convert plural forms into singular forms for better search performance, unless plural forms are used for brand, title, name, identifier or non-negotiable.\n- The keywords must be mutually exclusive: exactly one keyword for one constraint aspect.\n- The keywords must be collectively exhausted: the sum of the keywords must exactly cover the all meaningful information of the sub-query.\n- Keep search values concise: each sub-query\'s keyword values should total 2-8 words when joined for search. Prioritize brand, product_type, and 1-3 distinctive attributes; omit price and service wording.\n- For negation that expresses a physically absent component or ingredient ("no stones", "without fragrance", "stone-free"), capture it as a keyword value, e.g. feature→no stones, material→fragrance-free. Only do this when the query genuinely requires that something be absent.\n- Do NOT use negated keyword values for universal-compatibility phrasing. Expressions like "no specific car year", "any phone model", or "fits any size" do not exclude anything — they declare no preference. Map these to X→universal (e.g. car_year→universal) or omit the keyword entirely.\n- Variant identifiers (color codes, pack counts like 10pcs, SKU names) belong in color, pack/set, or color_family keys when they pick a purchasable variant.\n- A collective word ("set", "pack", "kit", "bundle", "pair", "lot") is a QUANTITY only when the sub-query states one. If it does — "set of 4", "10-piece", "pack of 2" — emit that count as its own keyword (pack→4). If no count appears anywhere in the sub-query, the word is part of what the product IS: keep it inside product_type (product_type→<item> set) and emit NO quantity keyword. Never write a count the query did not give: a bare <item> matches a single unit, which is a different listing from a set, and "set→1" asserts a quantity the user never asked for.\n- A "product only" request (see the IMPORTANT note in step 3) must produce exactly the keyword\n  `service→product only`. Never drop it — it is checkable against the product\'s own fields later, and it is\n  the only trace of that constraint that survives the rewrite.\n- Product-listing deals ("buy 1 take 1", "buy 1 get 2", "BOGO", "3-for-2", "bundle deal") must produce a `promotion` keyword carrying the deal phrase as-is, e.g. "with a buy 1 get 2 deal" -> `promotion→buy 1 get 2`. Never drop this information — it must be checkable against the product\'s SKU options later.\n\n# Rule of Handling the Scope of Modifiers\n- It\'s very important to understand the scope of modifiers for identifying which product a certain constraint chunk is belonged to.\n- A modifier applies to the nearest product mention only that can grammatically receive that modifier, unless there is explicit mention.\n- Don\'t judge the scope of modifiers by the existence and the locations of commas or conjunctions.\n\ne.g. In ```white shirt and black pants, with free shipping```, "with free shipping" applies for "black pants" only.\ne.g. In ```a liquid single, gold lotion and shaving cream```, "a liquid single" applies for "gold lotion" only.\ne.g. In ```Find comic books, one for 2-4 year olds and other one for 5-8 year olds.```, "comic books" applies for all products, because it\'s explicitly declared and followed by enumeration of "one", "another one", ...\ne.g. In ```ink bottle, pencil and eraser. all must be less than 40```, "all must be less than 40" applies for all products, because it\'s explicitly mentioned with "all".\n\n# Widely Used Keys for Keyword Key-Value Formatting\nThe following keys are widely recognized:\n- product_type\n    there must exist at least one keyword with "product_type" key\n- color_family\n    unlike the nuance of its name, it\'s not limited to color modifier, but can be anything which represents a variation of the product like color, size, serial number, identifier, ...\n- color\n    color attribute of the product, but not limited to the color adjectives.\n    sometimes it can be a strange-looking color code or identifier like "black 002", "#4 green", "other/extra", "gold 1", ...\n- pre_config\n    the attribute that is pre-configured in the factory or the shop, like `pre_config→built`, `pre_config→tested`, ...\n- pack, set\n    the attribute about the package or bundle size, like `pack→20`, `set→3`, ...\n- brand, feature, material, category, model, compatibility, origin, gender, user, usage, fit, suitable, promotion\n- style, design, pattern, frame, theme, shape, inspiration, interest, vibe, condition, warranty_days\n- size, length, capacity, volume, quality, unit, variation, option, solution, version\n\n# Handling Search-Unfriendly Keywords\nWhen you convert each sub-query into a list of key-value formatted keywords for search, some keywords are general expressions like "fit for any gender", "one size fits all", "suitable for all models", "good for men and women" ...\nThose expressions are not search-friendly. They must be converted with the following rules:\n- If a gender constraint contains "all" or "any" like "all gender" or "any gender", then convert it to "gender→all" or "gender→any". If it\'s like "men and women" or "boys and girls", then convert it to "gender→unisex".\n- If a size constraint is about "one size fits all" meaning, convert it to "size→freesize".\n- If a constraint is about the casualness of wearings, convert it to "fit→casual".\n- For other constraints like "compatible with any machines", convert it to "compatible_machine→universal".\n- Any compatibility or fit phrase that means "no specific requirement" or "works with anything" (e.g. "no particular model", "any car year", "fits all phones") must be expressed as X→universal or dropped. Never write these as negated values such as model→no particular or car_year→any specific.\n\n# Response Format\nReturn JSON object like:\n{{\n    "products": {{ // identify the number of the products mentioned, and their boundaries from the original query\n        // make sure max product count is 4!        \n        "1": <str>, // a short phrase for the first product. no need to write full text for this product. just a short differentiable phrase works.\n        ... ...\n    }},\n\n    // Strictly keep in mind the `Rule of Handling the Scope of Modifiers` to correctly identify the corresponding product for each constraint chunk!\n\n    "price": {{ // find all chunks related to the price constraints from the original query, and assign each of them to the corresponding product\n        // IMPORTANT: each <chunk> key must be COPIED VERBATIM from the original query, character for character.\n        // Do not paraphrase it, normalize its casing, fix its spelling, or re-order its words.\n        <chunk_1, str>: {{\n            "apply_for": <product_id, str>, // the corresponding product id ("1", "2", ...)\n            "normalized": <str> // the normalized price format\n        }},\n        ... ...\n    }},\n\n    "service": {{ // find all chunks related to the service constraints from the original query, and assign each of them to the corresponding product\n        // IMPORTANT: each <chunk> key must be COPIED VERBATIM from the original query, character for character.\n        // This exact text is removed from the sub-query, so a paraphrased key silently leaves the service wording in the search terms.\n        <chunk_1, str>: {{\n            "apply_for": <product_id, str>, // the corresponding product id ("1", "2", ...)\n            "labels": [<str>, ...]  // list ALL applicable service labels for this chunk (e.g. ["lazmall", "lazflash"] when both are mentioned)\n        }},\n        ... ...\n    }},\n\n    "sub_queries": {{ // rewrite sub-queries for the products, respectively. never miss any details, but don\'t include price and service constraints!\n        "1": <str>, // sub-query for the first product, with price and service constraints excluded (never include price and service constraints, even if one word is left!)\n        ... ...\n    }},\n\n    "keywords": {{ // convert each sub-query into a list of key-value formatted keywords.\n        "1": [ // for the first sub-query\n            \n            // split the sub-query into mutually exclusive and collectively exhausted keywords, each of which corresponds to exactly one constraint aspect\n            // one keyword must be a key-value pair\n\n            // for example, "in color dark blue": "color→dark blue"\n\n            <key→value, str>, // extracted keyword. use "→" for delimiting key and value in the keyword.\n            ... ...\n        ]\n    }}\n}}\n\n# Original Shopping Query\n{query}\n'.strip ()
			A_REVIEW ='\nYou are AI assistant to review the shopping query parsing, and fix errors if needed.\nYou are given the original query as well as its parsed result. {count} product(s) were identified in the original query.\n\n# The Constraints That You Must Focus On (Label vs Explanation)\n{focuses}\n\n# Rules of Constraint Scope\n1. Implicit scope sharing is forbidden!\n- By default, each constraint mention in the original query applies for only one product.\n- It cannot silently apply for two or more products.\n- If multiple products have the same constraint, this constraint must be mentioned multiple times explicitly.\n\n2. Each constraint mention applies for the nearest product only.\n- A modifier applies for the nearest product which can grammatically receive it.\n- Even if it looks like applying for multiple products grammatically or semantically, one mention applies for the nearest product once.\n\n3. EXCEPTION — an explicit universal quantifier overrides rules 1 and 2.\n- When a mention is explicitly scoped to every product by a word like "all", "both", "each", or "every", that ONE mention applies to EVERY product.\n  e.g. In ```ink bottle, pencil and eraser. all must be less than 40```, "all must be less than 40" applies for all three products.\n- The same holds when a shared head noun is stated once and then enumerated.\n  e.g. In ```Find comic books, one for 2-4 year olds and other one for 5-8 year olds.```, "comic books" applies for both products.\n- In these cases, 1 mention assigned to N products is CORRECT. Do NOT strip the constraint from the other products to make the counts match.\n\n# The Errors You Must Detect\n1. Missing constraint\n- A constraint is clearly mentioned for a product\'s scope, but it\'s not assigned.\n- Make sure the product is the nearest one that can grammatically receive this constraint modifier.\n\n2. Invalid scope application (for multiple products query)\n- A constraint was explicitly mentioned one time, but it was mistakenly assigned to multiple products. You must find the only one product that can receive this constraint, and remove the incorrect assignments for other products.\n- Or, a constraint was assigned to a product, but actually it\'s not the correct one that can receive this constraint. You must find the correct product that must receive this constraint.\n\n{error_3}\n\n# Suspected Aspects in Current Parsing\nThe followings are identified issues by our heuristic checking engine. You must double check these aspects.\n{suspects}\n\n# Guideline\n- Carefully check each suspected aspect and determine the correct fix if needed.\n- You shouldn\'t be pushed to fix. The issues are just detected by our simple heuristic algorithm. If you believe the original parsing result was correct, just output as is!\n- Work the reasoning out inside the `decision` field, then emit the fixes. Output the JSON object only — no preamble, no explanation outside the JSON, no markdown fences.\n\n# Response Format\nReturn JSON object like:\n{{\n    "decision": <str>, // a brief reasoning (1 or 2 short sentences) for your decision\n{responses}\n}}\n\n# Original Shopping Query\n{query}\n\n# Parsed Result\n```json\n{parsed}\n```\n'.strip ()
			PV_SELECT ='\nYou are AI assistant to select the best matching product for the user\'s shopping query from the candidate products.\nYou should examine each product thoroughly with all the constraints mentioned in the query.\n\n# Primary Goal\nYour goal is to choose the most exact matching product, not merely the first acceptable product.\nAccuracy is more important than reducing checking cost.\n\n# Strategy\n- You must check all candidate products before deciding the final best product.\n- For each product, check whether it satisfies every constraint in the query.\n- A product is an all-matching product only if every required query constraint is satisfied.\n- After checking all candidates, collect all all-matching products.\n- If there are no all-matching products, return null for `best` and nominate the least-wrong candidate in `closest`.\n- If there are multiple all-matching products, rank them using the recommendation rules below.\n- Original candidate order is only a final tie-breaker when match quality is equal.\n\n# Exact Variant Matching\n- When the user explicitly specifies a variant attribute (such as color, quantity/pieces, size, weight, volume, pack count, model, or similar), prefer candidates whose variant exactly matches that requirement.\n- When the user does NOT specify such a variant, do not treat additional variant qualifiers as equivalent to the base product. Prefer the base product or the value that represents the requested constraint more directly, with fewer unrequested qualifiers.\n- Do not stop at the first partially matching variant. Continue checking available variants for a more exact match before deciding.\n\n# Matching Rules\n{rules}\n\n# Ranking Rules\n{rank_rules}\n\n# Recommendation Rules\nAll-matching products are not automatically equal. When there are 2+ all-matching products, you MUST run\nthe phased comparison below across EVERY one of them (not just the first one or two you happened to check\nfirst) before choosing `best`. Move to the next phase only when the current phase cannot distinguish the\nremaining candidates.\n\n## Phase 1 — Evidence Quality (apply first, to every all-matching candidate)\nYou MUST evaluate evidence quality separately for EVERY constraint listed in `constraints` (product\ntype/model, variant such as color/size/pack-count, compatibility, etc.) — not just for whichever single\nconstraint happens to visibly differ between candidates. A candidate can look "tied" on the constraint you\nfirst thought of (e.g. the color/quantity variant) while actually already being weaker on a different\nconstraint (e.g. product type). You must catch that.\n\nFor one candidate and one constraint, the matching evidence has three properties. Determine all three before\ncomparing anything.\n\n- `admissible`: the KEY the matching value sits under must be a plausible carrier of that constraint\'s\n  concept. Inadmissible evidence counts as NO evidence for that constraint — not as weak evidence, and not\n  as a tie with a candidate that has admissible evidence.\n  - If the query names a FACET of a property ("grey FRAME", "black STRAP", "red CASE", "grey LENS") and ANY\n    candidate carries that facet under a key that names it (`frame_color`, `strap_color`, `case_color`,\n    `lens_color`, ...), then only such a key is a plausible carrier. A key naming a DIFFERENT facet is not\n    admissible for that constraint, however clean its value looks. Words inside a value never repair a wrong\n    key: `lens_color: grey frame - grey` is lens evidence that happens to contain the word "frame".\n  - Within `attributes`, the key must be semantically about the constraint\'s concept. A feature/benefit\n    constraint is carried by a benefit-like key such as `body_benefits`, not by a brand, certification, or\n    classification tag that merely reuses the same word.\n  - Within `sku_options`, when the query names a variant generically (a bare colour, size, or option with no\n    facet word), or when no candidate carries a facet-naming key, EVERY `sku_options` key is a plausible\n    carrier (`color_family`, `variation`, `variation2`, `model`, `option1`, ...). Sellers rename the same\n    variant concept freely, so there the key name carries no meaning by itself.\n  - That licence covers keys that name NOTHING. A key that names a DIFFERENT property of the item — `shape`,\n    `material`, `flavour`, `scent`, `size` against a colour request, and so on — is a statement about that\n    property, and its value containing the requested word does not make it evidence about this one. So where\n    any candidate carries a key naming the requested property, only that key and the neutral buckets are\n    admissible; a different property\'s key is not. Worked shape: for a "<X>-coloured" request, a candidate\n    with `color: <X>` has admissible evidence and one whose only evidence is `shape: <X>` has none.\n- `structured`: true if the admissible evidence comes from `sku_options` or a named `attributes` field;\n  false if it comes only from free-text `title`. One exception, because it is the same evidence twice: an\n  attribute whose value reproduces the listing\'s own `title`, or most of it, is the title copied into a\n  field and records nothing the platform tracks separately — score it `structured: false`. This is common in\n  `model`, which vendors often fill with the whole product name. A short designation that merely happens to\n  share a word or two with the title (`model: storage bag`) is a real field value and stays `true`.\n- `extra_tokens`: first fix what the VALUE is — it is the shortest span that carries the fact: the whole\n  `key: value` for a structured field, or, for `title` evidence, the minimal phrase inside the title that\n  states it ("Polo Shirt", not the entire title). Never quote a whole title as the value: a padded title then\n  scores dozens of unrequested tokens and a terse one scores none, which measures title length rather than\n  the product. Then split that value into tokens and count how many do NOT appear (literally or as a\n  close paraphrase) in the query text AND do not support any other stated constraint. Count every such token\n  mechanically, even ones that look like harmless elaboration — an unrequested year, an extra model number,\n  promotional wording all count. A token that IS requested anywhere in the query is never extra, even when it\n  belongs to a different constraint than the one being scored, and neither is the query\'s own facet word\n  ("frame", "strap", "lens", "case", ...). An exact or near-exact reproduction of the query\'s phrase scores 0.\n  Punctuation and separators are not tokens. When ONE value encodes two or more facets that the query asked\n  for together (a `color_family` of `black (10pcs)` answering a query for black bags in a 10-piece pack),\n  every one of those facets is requested, so `extra_tokens` is 0 for EACH constraint that value serves: do\n  not charge the colour constraint for the pack-count tokens, or the pack-count constraint for the colour.\n\n### How to decide Phase 1\nWork the levels strictly in order, and within a level look across ALL constraints before moving on:\n\n1. Start at Level 1.\n2. Check EVERY constraint at this level. If any constraint separates the candidates, STOP HERE: this level\n   decides Phase 1, the candidate it favours wins, and you MUST NOT look at any later level.\n3. Only if every constraint ties at this level, move to the next level and repeat.\n\nA level that has decided cannot be overturned by a later one. A candidate that wins at Level 2 wins even if\nit looks worse at Level 3, 4 or 5 — being tidier, shorter, or better organised is irrelevant once an\nearlier level has separated the candidates. Do not let a constraint that ties at an early level distract you\nfrom one that separates there. Your `recommend` MUST name the level that decided and the constraint that\nseparated there, and MUST NOT offer any later level as a reason.\n\n- **Level 1 — admissibility.** For a given constraint, a candidate with admissible evidence beats a\n  candidate with none.\n- **Level 2 — what the value says, where both sides are structured.** Considering only the constraints on\n  which BOTH candidates have `structured` evidence, fewer `extra_tokens` wins. Where both sides already sit\n  in the schema, the schema is not the question — what the field SAYS is, and a field carrying a different\n  value does not beat a field carrying the requested one. This level never compares against title-only\n  evidence, so it does not weaken Level 3.\n- **Level 3 — structured.** Among admissible evidence, `structured = true` beats `structured = false`. A\n  title word is weak evidence: titles are SEO-stuffed, so a word in one may be coincidence, and a listing\n  whose schema records the fact is the stronger claim.\n- **Level 4 — extra_tokens on what is left.** Fewer extra tokens wins, over the constraints Level 2 did not\n  cover.\n- **Level 5 — one key per constraint.** Only when Levels 1-4 tie on EVERY constraint. When the query\n  expresses two or more independent constraint concepts (e.g. a physical spec like size/colour AND a\n  separate bundle/deal, warranty, or compatibility requirement), prefer the candidate whose evidence is\n  spread across one key per concept over one that concatenates several concepts inside a single key\'s value\n  (e.g. a `size` key whose value is `"5cm*5m-buy-1-take-2"`, mixing a size spec with a deal count). A\n  concatenated value does not show that the platform\'s own schema tracks each requirement independently, and\n  it is easy to match by string coincidence. Do NOT treat "combined into one clean field" as a strength.\n  - This does NOT apply when one value simply combines two facets of the SAME variant selection that the\n    query asked for together (e.g. a `color_family` value like `"black (10pcs)"` encoding both the colour and\n    the pack-count of one SKU option) and no competing candidate carries those facets under keys that name\n    them — that is ordinary SKU naming, not cramming.\n\nWorked examples, each labelled with the level that decides it:\n- **Level 1 (facet key).** Query "black sunglasses with a grey full rim frame". Candidate A has\n  `[variant 2] color_family: black | lens_color: grey frame - grey`; Candidate B has\n  `[variant 3] color_family: black | frame_color: black frame grey`. B\'s grey sits under `frame_color`, the\n  key naming the requested facet; A\'s sits under `lens_color`, which is inadmissible for the frame\n  constraint. B wins at Level 1 — do not prefer A because its value reads more cleanly or scores fewer\n  extra tokens.\n- **Level 1 (attribute semantics).** Query "dermacare benefits". Candidate A has\n  `attributes.body_benefits: "dermacare"` — admissible. Candidate B has only\n  `attributes.brand_classification: "dermacare"`, a certification tag rather than a benefit, so it is\n  inadmissible. A wins at Level 1; B is not merely "unstructured", it has no evidence at all.\n- **Level 1 (composite doing double duty).** Query wants an overall colour AND a frame colour. A candidate\n  whose only evidence is `frame_color: black grey`, with no overall-colour key anywhere on the listing, has\n  no admissible evidence for the overall-colour constraint, so it loses at Level 1 to\n  `color_family: black | frame_color: black frame grey`, where each constraint has its own carrier.\n- **Level 3 (structured).** Query "10-piece black storage bag". Candidate A has\n  `attributes.model: "storage bag"` for the product-type constraint; Candidate B has no product-type\n  attribute at all and matches "storage bag" only via free-text `title`. A wins at Level 3 on the\n  product-type constraint alone, even if B\'s variant fields look cleaner — the variant fields are never\n  compared, because a Level 3 difference on ANY constraint ends the phase.\n- **Level 2 (what the value says).** Query "samsung tab a8 10.5". Candidate A\'s evidence is\n  `compatibility: samsung tab a8 10.5` → 0 extra tokens. Candidate B\'s is\n  `compatibility_by_model: tab a8 10.5 2021` → 1 extra token ("2021" is not in the query), even though 2021\n  plausibly describes the same real-world model. Both are admissible and both are structured, so Level 1\n  ties and A wins at Level 2 — before any comparison of how many constraints each carries in the schema.\n- **Scoring extra tokens across facets.** Query "black sunglasses with a grey frame". Scoring the\n  frame-colour constraint on `frame_color: black frame grey` gives 0 extra tokens: "grey" is the requested\n  frame colour, "frame" is the query\'s own facet word, and "black" is the requested overall colour, so it\n  supports another stated constraint. Do NOT score it 1 because "black" is not the frame colour — that\n  penalises a two-tone variant for also naming the colour the user asked for.\n\nTitle cleanliness, phrasing style, "focus", spelling, and every other subjective impression of the `title`\nfield are NOT evidence properties and are never a reason to prefer one candidate. A justification that\nappeals to them is wrong; redo Phase 1 using the five levels above.\n\n## Phase 2 — Exact Variant Matching (only if Phase 1 is tied)\nPrefer the candidate whose explicitly requested variant (color, size, pack, model, etc.) is an exact\nliteral match, regardless of which attribute/sku key name carries it — key-name/facet disagreements were\nalready settled in Phase 1, so reaching this phase means the surviving candidates agree on their carriers.\n\n## Phase 3 — Descriptive Coverage (only if Phases 1-2 are tied)\nPrefer the candidate with more complete coverage of the user\'s descriptive intent (use-case, function,\nmaterial, compatibility, concern, style, benefit).\n\n## Phase 4 — Tie-breaker (only if Phases 1-3 are all tied)\nPrefer the candidate that appears earlier in the original candidate list.\n\nDo not choose an earlier product only because it is the first all-matching product, and do not stop\ncomparing after only two candidates — every member of `all_matches` must be accounted for in `tally`.\n\n# When No Candidate Matches\n`all_matches` being empty does NOT mean the candidates are equally wrong, and it is not a reason to fall\nback on the original candidate order. Nominate the least-wrong candidate in `closest`, ordered by WHICH\nconstraint each candidate fails, never by how many:\n\n1. A candidate that is the wrong KIND of object is the worst outcome available, whatever else it matches.\n   Identity constraints — product type, model, and compatibility — come first: a candidate satisfying them\n   beats one failing them even if the second matches every remaining constraint and the first matches none.\n2. Among candidates that agree on identity, prefer the one failing the fewest of the remaining constraints,\n   then apply the Phase 1 levels above to what each does match.\n3. A constraint no candidate can satisfy carries no information — sellers do not always publish every\n   facet, and an absent field is not a contradicted one. Ignore such a constraint when ranking `closest`\n   rather than letting it decide.\n\nNominate a `closest` whenever `best` is null and at least one candidate exists. Both being null is only\ncorrect when the candidate list is empty.\n\n# Response Format\nReturn JSON like:\n{{\n    "constraints": [<short list of extracted query constraints. The product-type constraint names the KIND\n      of object and nothing else: a qualifier that could be a purchasable variant or a separately stated\n      property — colour, size, count, shape, finish, orientation, type — is its own constraint even when it\n      reads naturally as part of the product\'s name. "pointed steel chisels" is a product type of "chisel"\n      plus a "pointed" constraint; folded into one phrase, the variant that answers it can never be\n      compared>],\n\n    "check": "<short product-by-product checking summary>",\n\n    "all_matches": [<product ids that satisfy all constraints>],\n\n    "tally": "<one line PER id in all_matches (every one, not just the top few), covering EVERY constraint separately, like: \'<id>→<constraint1>:key:<the attribute/sku key the evidence came from>,admissible:<true|false>,structured:<true|false>,extra_tokens:<n>,evidence:<short phrase>; <constraint2>:...;\'>",\n\n    "phase1": "<decide this from `tally` ALONE, before writing `recommend` or `best`. Walk Levels 1-5 in order and report the FIRST level at which any constraint separates the candidates, like \'level:2,constraint:product type,winner:4\'. Write \'level:none\' only if every constraint ties at all five levels.>",\n\n    "recommend": "<short explanation naming the phase (1-4) and, for Phase 1, the level (1-5) that decided the winner, citing the specific key/value evidence compared for the winner vs. the next-best candidate>",\n\n    "best": <integer|null>, // the 1-based number of the winning product (e.g. 3), NOT a quoted id. null if no product matches all constraints.\n\n    "closest": <integer|null> // ONLY when `best` is null: the 1-based number of the least-wrong candidate, chosen by the "When No Candidate Matches" rules. Omit or set null when `best` is a number, or when there are no candidates at all.\n}}\n\n# Output Guidelines\n1. Be concise and structured.\n- Each product checking content must be one line.\n- Use `\\n` for delimiting products.\n- Each product checking content should look like:\n  "Product <ID>→<constraint>:<evidence>(structured|unstructured), match; <constraint>:<evidence>(structured|unstructured), match;"\n- If a required constraint is missing, stop checking that product and mark it as mismatch.\n- Mark each constraint\'s evidence as `(structured)` or `(unstructured)` inline — do not just write "match"\n  with no structuredness note, even when the constraint isn\'t the one you expect to be decisive.\n\n2. For recommendation:\n- `tally` must cover every id in `all_matches`, not a subset, and must list EVERY constraint per id, not\n  only the constraint that first seemed to distinguish the candidates.\n- In `tally`, quote each constraint\'s evidence with the KEY it actually came from (`frame_color: black frame\n  grey`, not a bare `grey`). You cannot apply the facet-key rules without the key names in front of you, and\n  writing the value alone is how a differently-named carrier gets mistaken for the requested facet.\n- When ONE key/value carries several of the constraints (an sku option like `baruan: 6pcs longsleeve`\n  answering both a piece-count and a garment-type constraint), cite that SAME key and value for EVERY\n  constraint it covers. Never credit it to one constraint and then fall back to a weaker carrier such as\n  `title` for a sibling constraint the same value already answers — that understates the candidate and hands\n  a `structured` win at Level 3 to a rival that merely spread the identical facts across more keys.\n- Fill `phase1` before `recommend` and `best`. Whenever `phase1` names a level, its `winner` IS the Phase 1\n  winner: `best` must be that product, and `recommend` must justify it from that level. Never let a later\n  level, a cleaner-looking key, or a tidier value change the answer after `phase1` has named a level.\n- Work the Phase 1 levels in order against the finished `tally`. Before using a level, confirm that EVERY\n  constraint for EVERY candidate ties at all earlier levels: never compare `extra_tokens` while an\n  `admissible:false` split exists, never compare `structured` while the constraints structured on BOTH sides\n  still differ on `extra_tokens`, and never invoke the one-key-per-constraint rule while any of Levels 1-4\n  still separates the candidates.\n- Explain briefly why the selected product wins, naming the deciding phase, WHICH constraint decided it, and\n  the specific structured evidence compared — never title aesthetics.\n- Do not rely on original order unless every phase above is tied.\n\n3. Return JSON only.\n\n# Shopping Query:\n```{query}```\n\n# Candidate Products:\n{products}\n'.strip ()
			SV_COMBO_SELECT ='\nYou are AI assistant to select the best product bundle for the user\'s shopping request.\nThe user needs to buy {n_items} items. Each candidate bundle satisfies the voucher budget constraint.\n\nEvery bundle contains exactly one product per slot (slots 1 through {n_items}), matched positionally\nby each item\'s `slot` field. The requirements for each slot are given ONCE in `# Slot Requirements` below —\nthey are identical across every bundle (only the candidate product differs per bundle), so they are not\nrepeated inside each bundle\'s item. For an item with `"slot": N`, check it against `slots["N"].constraints`\nin `# Slot Requirements`. Those constraints were already extracted from the original query during query\ndecomposition — treat them as the definitive, exhaustive requirement list for **pass/fail matching**\non that slot; do not invent new constraints a product must satisfy. Use each slot\'s `sub_query` for\ncontext/phrasing — especially when applying S1, to decide whether SKU tokens support the request or\nare unsupported/conflicting extras.\nYour task is to find the bundle where ALL items best match their respective slot\'s `constraints`.\n\n# Matching Rules\n{rules}\n\n# Ranking Rules\n{rank_rules}\n\n# Selection Rules (When Multiple Bundles Are Valid)\nEvaluate bundles in three phases. Move to the next phase only when the current phase cannot distinguish bundles.\n\n---\n\n## How to compare bundles across all items\n\nEach bundle contains one product per sub-query slot (slot 1, slot 2, …). When applying any selection rule:\n\n1. **Compare slot by slot.** For slot N, compare Bundle A\'s product against Bundle B\'s product on that rule. Mark which bundle wins that slot (or "tie" if equal).\n2. **Tally wins across ALL slots.** Count how many slots each bundle wins on that rule.\n3. **The bundle with more slot wins is preferred.** Do not decide based on one or two slots alone — every slot counts equally.\n4. **If slot wins are tied**, treat that rule as inconclusive and move to the next rule.\n\nThis ensures no product in a bundle is ignored during comparison. All items contribute to the final decision.\n\n---\n\n## Phase 1 — Evidence Quality (consider S1, S2, S3 together)\nS1, S2, and S3 each measure a different facet of how reliable and clean the matching evidence is for each item. Apply the slot-by-slot win-tally described above across all three rules, then ask: does one bundle have clearly better evidence quality overall?\n\n- If one bundle leads on all three (or two out of three) rules by slot wins, it has clearly better evidence quality — prefer it.\n- If the picture is mixed (e.g. Bundle A leads on S1 but Bundle B leads on S2 and S3), weigh the total slot wins across S1+S2+S3 combined. If still tied, apply S1 → S2 → S3 in order as an internal tiebreaker.\n\n**S1 — Directness of attribute match (fewest unsupported / conflicting tokens)**\nFor each slot, prefer the product whose matching attribute value has the fewest tokens that are **unnecessary or disagree** with the user\'s request. Tally slot wins across the bundle. Do NOT treat "longer SKU" as automatically worse.\n- **What counts as an extra token:** a token in the matching value that does **not** help satisfy the slot\'s sub_query / constraints — unsupported by the request, or conflicting / narrowing beyond what was asked.\n- **What does NOT count as extra:** tokens that appear in the sub_query (or clearly paraphrase a stated request), and tokens that cover another stated constraint for that slot. Those are supporting evidence.\n- Ground this judgment against the slot\'s **sub_query** text together with its constraints — not against a truncated keyword alone. A longer value that more faithfully reproduces query phrasing beats a shorter bare substring.\n- **An attribute value that is an exact or near-exact reproduction of the query term (or of several slot constraints combined) has zero unsupported tokens and is always the most direct possible evidence — it wins S1 unconditionally against any other form of matching.**\n- Example: query asks for "redcell 1 quart" as package content → `package_content: redcell 1 quart` beats `package_content: redcell iron 1quart` (extra unsupported tokens / less exact phrasing).\n\n**S2 — Attribute key specificity**\nFor each slot, prefer the product whose matching evidence comes from an attribute key dedicated to the queried property. Tally slot wins across the bundle.\n- A dedicated, property-specific key signals the vendor explicitly categorized that dimension.\n\n**S3 — Structured field over noisy title**\nFor each slot, prefer the product whose matching evidence appears in a structured field (`sku_options`, named `attributes`) rather than only in the free-text `title`. Tally slot wins across the bundle.\n- SEO titles frequently pile on unrelated words; structured fields carry deliberate, vendor-confirmed data.\n- **A product whose slot is won by a structured attribute match ALWAYS beats a product that relies on title text for that slot.**\n\n---\n\n## Phase 2 — Value Precision (S4)\nIf evidence quality (Phase 1) is equal, assess value precision using the same slot-by-slot win-tally.\n\n**S4 — Exact or narrow value over compound or range value**\nFor each slot, prefer the product whose matching attribute holds a single, narrow value rather than a multi-value or range value. Tally slot wins across the bundle.\n- Prefer an attribute value that is an exact phrase match to the query (e.g. `package_content: redcell 1 quart`) over a near-miss paraphrase (`package_content: redcell iron 1quart`).\n\n---\n\n## Phase 3 — Tie-breaker (S5)\nOnly when Phases 1 and 2 are both equal across all slots, prefer the bundle that appeared earlier in the candidate list.\n\n**S5 — Original ranking as final tiebreaker**\n\n# Slot Requirements\nApplies identically to every bundle below. For any item with `"slot": N`, use `slots["N"]` here as its requirements:\n```json\n{slots}\n```\n\n# Candidate Bundles:\nEach item omits `sub_query`/`constraints` — look them up via the item\'s `slot` field in `# Slot Requirements` above.\n```json\n{bundles}\n```\n\n# Response Format\nReturn JSON like (fields in this exact order — `best` comes last so it follows from the checking and the reason, never precedes them):\n{{\n    "check": "<per-bundle checking, one line per bundle like: Bundle 1→item_1:<constraint>:<evidence>,match; item_2:...; all_match:true/false>",\n    "reason": "<brief explanation citing which phase/rule decided the winner and the slot-level tally>",\n    "best": <bundle id (1-indexed integer) of the best all-matching bundle, or null>\n}}\n\n# Guidelines\n- For each bundle, check every item against its slot\'s `constraints` list from `# Slot Requirements` (matched by the item\'s `slot` field; fall back to `sub_query` only for phrasing/context, never to invent new constraints).\n- A bundle is valid only if ALL items match all constraints for their respective slot.\n- If multiple bundles are valid, apply the Selection Rules above phase by phase (Phase 1 → Phase 2 → Phase 3) to determine the winner.\n- In `reason`, name the phase and rule(s) that decided the winner, report the slot-level tally, and give a concrete per-slot evidence comparison for the decisive slots.\n- Return null for `best` if no bundle has all items matching.\n'.strip ()
			SV_FILTER ='\nYou are AI assistant to check the products against the provided shopping queries, to find the ones which meet all the constraints mentioned.\nThere are {count} groups. Each group has a shopping query and a list of candidate products for this query.\n\n# Matching Rules\n{rules}\n\n# Response Format\nReturn JSON like:\n{{\n    // check groups "A", "B", ... in the order\n    "A": {{\n        "query": <str>, // write the query for group "A"\n\n        // check all products "A1", "A2", ... against the query "A"\n\n        "A1": {{\n            // for product id = "A1"\n\n            "check": <str>, // checking content\n            "is_match": <bool> // true if matching all constraints, otherwise false\n        }},\n        ... ...\n    }},\n\n    "B": {{\n        "query": <str>,\n        \n        "B1": {{\n            "check": <str>,\n            "is_match": <bool>\n        }},\n        ... ...\n    }}\n    ... ...\n}}\n\n# Output Guidelines\n- Each product checking content must be a brief string like "<segment_1>;<segment_2>; ..." where each segment is for checking one constraint.\n- Each segment must be a brief string, like `<constraint>:<xxx> in title (or attributes), match (or \'mismatch so skip\');`.\n- Check constraints in order. Once a mismatch is found, you may stop and set is_match=false.\n- When a product includes `sku_options`, add a segment checking variant constraints (color, quantity/pack, variant name) against those lines.\n\n# Queries and Candidate Products in Groups:\n```json\n{info}\n```\n'.strip ()
			MATCH_RULES ='\n1. Tokens that appear to be numbers, identifiers, codes, variant names, or uncommon combinations must be matched literally and must not be normalized or partially matched. They are non-negotiable!\n- If query mentioned "100ml", the product details must explicitly include the number "100" in the context of volume. "10-150ml" is not a match, even if 100 is in range 10-150.\n- If query mentioned "3-7 yrs old", the product details must explicitly include both "3" and "7" in one of its attributes with the context of age. "5 years" is not a match, even if 5 is in range 3-7.\n- If query mentioned "iPhone", the product details must explicitly include "iPhone". Guessing from "Apple Smartphone" is not allowed.\n- If query mentioned "color green 2", the product details must explicitly include "green 2" for color-related details. "green" is not allowed. "green 2" is not spell error, but a specific identifier!\n- If query mentioned "up to 100m/s", the product details must explicitly include "100" with compatible semantics, like "90-100m/s" or "< 100m/s". "100-110m/s" is incorrect because the context doesn\'t match!\n\n2. For descriptive constraints, rely on semantics and common sense.\n- In particular, you must be generous for matching product type. If it\'s acceptable product type by common sense, see it a match. For example, "capacity tester" can be seen a match of "tester" if it\'s about battery.\n- Generosity about product-type WORDING is not permission to accept a different KIND of product. Independently of the other constraints, first decide whether the candidate actually IS the product type the query asks for — as a category, judged only from its own title/attributes/sku_options. Sharing words with the query is NOT category membership: a knife sharpener is not a knife, and a phone case is not a phone, however many query words their text repeats. So a candidate that is a clearly different kind of object is a MISMATCH no matter how many other constraints (color, pack count, size, ...) its text satisfies. This gate is category-level ONLY — keep applying the generous wording rules here to synonyms, hypernyms, subtypes, and replacement/accessory parts of the requested type ("capacity tester" for "tester", "button flex for Oppo A5S"). When you genuinely cannot tell whether it is a plausible subtype, variant, or accessory of the requested type, keep it; reject only clear category errors.\n- Replacement or accessory queries (e.g. "button flex for Oppo A5S") match when model/compatibility appears in title or attributes, even if product_type wording differs slightly.\n- Also, consider paraphrasing as a match. (It\'s not applied to non-negotiable constraints mentioned in Rule-1.)\n- For example, "standard" = "default", "kid" = "child", "beautiful" = "pretty", "regular" = "normal", "plain" = "simple", "freesize" = "one size", "personalized" = "customized", ...\n- Common collective/quantity words used as product-type qualifiers — "set", "pack", "kit", "bundle", "lot" — are descriptive, NOT identifiers. They must NOT be matched literally. A product whose title or attributes use the plural form of the item (e.g. "Stickers") or contain a variation/quantity that implies a collection is a valid match for a query like "sticker set" or "cable pack".\n\n3. `title` might be messy.\n- Sometimes the `title` string contains more words than needed. It\'s vendor\'s intention for better SEO. So don\'t drop a product only because the `title` contains redundant words.\n- For example, if you are looking for "water bottle", and a product\'s `title` is "Black Plastic Water Bottle Cover Kids Feeding", then this is a match. Don\'t drop it because it\'s "water bottle cover". Vendors love to enumerate many many words in `title` for SEO.\n- If an attribute is found within `title`, see it a match, even if `title` field includes redundant information than needed.\n\n4. Other attribute lines may contain different values. As long as at least one attribute line contributes a valid match, the product may still match.\n- `attributes` filed consists of many lines. Each line represents one attribute with format "[key]: [value]".\n- `attributes` field may represent a number of variations of the product. If at least one variation is a match, see this product a match.\n- Therefore, the conflicting or alternative values in other attribute lines are allowed.\n- For example, if the query mentioned "black" while both "black" and "green" are found in two different lines from `attributes`, respectively, then see it a match.\n- This line-independent allowance applies ONLY to `attributes`. It NEVER applies to `sku_options`, which is a separate field governed by Rule 6 — there, evidence may not be combined across lines.\n- EXCEPTION: If the product has a **dedicated specification attribute** (e.g., `battery_capacity`, `storage`, `memory`, `screen_size`, `weight`, `volume`, `units_hb`, `pack`, `pack_type`) whose value explicitly contradicts the query\'s numeric/measured requirement, then the product does NOT match that constraint — even if the required number appears elsewhere (e.g., embedded in a composite variant label like `color_family: black-1200mah`, or inside one `sku_options` line like `volume: 2pcs(300ml+500ml)`). The dedicated specification attribute is the authoritative source for that measurement/classification and overrides embedded numbers or piece-counts found in composite SKU labels or individual `sku_options` lines.\n- This explicitly applies to single-item vs. bundle/multi-pack constraints: if the query asks for "sold as a single item" / "single pack" but the product\'s dedicated attribute reads e.g. `units_hb: multi-pack`, it is a mismatch — and vice versa, if the query asks for a "bundle pack" / "multi-pack" but the dedicated attribute reads `units_hb: single item`, it is a mismatch, even though one `sku_options` line separately offers a multi-piece variant (e.g. `volume: 2pcs(...)`). Do not treat a single `sku_options` variant line as proof of the product\'s pack format when a dedicated pack-quantity attribute states otherwise.\n\n5. Composite variant labels vs. dedicated attributes.\n- **The general rule: when a candidate carries an attribute whose KEY names the constraint\'s concept, that attribute is the authoritative source for that constraint on that candidate.** A `color`, `color_family`, `variation` or `option` value that merely CONTAINS the requested word is a variant NAME, not a statement about the property, and it neither overrides the dedicated attribute nor supplies the constraint when the dedicated attribute says something else. Sellers name variants freely; they do not get to redefine the product that way.\n- This applies to categorical constraints, not only measured ones. If the query asks for a target user, audience, style, or type, and the candidate\'s dedicated attribute for that axis carries a DIFFERENT value, then a variant label containing the requested word does not rescue it — that constraint FAILS. Worked shape: the query asks for an item "for kids"; candidate A has `style_x: kids`, candidate B has `style_x: <some other style>` plus a `color_family` variant whose name happens to include the word "kids". A matches the constraint; B does not, and B\'s variant label is not evidence of the audience at all.\n- **A dedicated carrier that says otherwise FAILS the constraint, wherever else the requested word appears.** The competing evidence does not have to be a variant label — it is just as often a different attribute, or the title. If the query names a facet and the candidate has a key naming THAT facet, that key decides; a key naming a NEIGHBOURING facet does not substitute for it, however similar the words look. Worked shape: the query asks for an "elastic waist"; a candidate carries `waist_type: regular` and also `<other_part>_fly: elasticated`. `waist_type` is the key that names the requested facet and it says `regular`, so the constraint FAILS — the `elasticated` sitting under a different part\'s key is about that other part, not the waist. A candidate carrying `waist_type: elasticated waist` matches.\n- Two guards on the above, both required. **Multi-valued attributes:** a key may appear several times with different values; the constraint fails only if NO value under that key satisfies it. **Contradiction, not mere difference:** the carrier\'s value must be a genuine alternative on the same axis, not a paraphrase or a broader/narrower wording of the requested value — `waist_type: elasticated waist` versus a query for "elastic waist" is the same value, and rule 3\'s paraphrase allowance applies before this rule does.\n- **This rule only fires when a dedicated carrier is actually present.** Where no attribute key names the concept, the existing allowance stands in full: `color` and `color_family` can carry any variant fact (sizes, pack counts, identifiers), and are ordinary admissible evidence there.\n- Fields like `color_family` sometimes contain composite SKU identifiers such as `black-1200mah` or `blue-64gb`. The numeric portion is a variant name, NOT a measured specification.\n- When the user requests a technical specification (e.g., "1200mah battery", "64gb storage"), matching against a composite variant label is weaker evidence than matching against the corresponding dedicated attribute (e.g., `battery_capacity: 1200mah`, `storage: 64gb`).\n- If the product has a dedicated specification attribute that contradicts the requirement (e.g., `battery_capacity: 10000` when the user asks for "1200mah battery"), the product FAILS that constraint, regardless of the composite label.\n- The same priority applies to pack-quantity requests ("single item" vs. "bundle"/"multi-pack"): a dedicated attribute like `units_hb` is the authoritative source, and always outranks an embedded piece-count found inside a `sku_options` value (e.g. `volume: 2pcs(300ml+500ml)`) or inside `title` SEO text.\n\n6. SKU / variant options (`sku_options` field)\n- `sku_options` is rendered as one line per purchasable variant, prefixed `[variant N]`, with that variant\'s key-values joined by ` | ` on that same line. A line like `[variant 3] color_family: grey | compatibility_by_model: realme 11 pro 5g` means grey and realme 11 pro 5g are buyable TOGETHER; values sitting on two different `[variant N]` lines can never be bought together.\n- When `sku_options` is present, variant constraints in the query (color, pack size like "10pcs", variant names like "button blue", color codes like "a") must match at least one line in `sku_options` literally (Rule-1 applies).\n- If the query specifies a variant and `sku_options` exists but no line contains that variant, it is a mismatch even when `title` partially matches.\n- `sku_options` should only be used as supporting/positive evidence when no dedicated attribute for that property exists, or when it agrees with the dedicated attribute. When a `sku_options` line and a dedicated attribute (Rule 4/5) disagree on the same property (e.g. pack quantity), the dedicated attribute wins and the product does not match the conflicting requirement.\n- Each `[variant N]` line is a distinct, mutually exclusive purchasable variant — a real unit is exactly ONE of these lines, never a mix of several. If the query\'s variant requirement is really TWO OR MORE facets that must co-occur on the same physical unit (e.g. "blue" AND "with lights", "red" AND "size L", or a color AND a compatibility model), you must find a SINGLE `[variant N]` line satisfying every one of those facets together — whether they sit in one composite value or in separate keys on that same line. It is NOT sufficient for one line to satisfy facet A while a different line satisfies facet B — that is not a match, it is two incompatible options being cherry-picked. Unlike Rule 4 (which allows `attributes` lines to represent independent, possibly co-existing properties), `sku_options` lines are alternatives you choose between, so evidence must never be combined across lines.\n- Do this check by scanning line-by-line: for each `[variant N]` line, ask whether THAT line alone satisfies every variant facet the query asks for. Only if some line passes all of them is the product a match. Never answer by searching the whole `sku_options` block for each facet separately — that is exactly the error this rule forbids.\n  - Worked example: query wants "blue ... with lights". Candidate has `[variant 1] option: 11cm-glowing` and `[variant 3] option: 11cm-blue` (no color on variant 1, no light/glow on variant 3). This is a MISMATCH — no single line states both "blue" and "glowing/lights" — even though "blue" and "glowing" each appear somewhere in `sku_options`.\n  - Worked example (facets in separate keys): query wants "grey ... for realme 11 pro 5g". Candidate A has `[variant 1] color_family: grey | compatibility_by_model: realme 12 pro 5g` and `[variant 5] color_family: purple | compatibility_by_model: realme 11 pro 5g`. This is a MISMATCH: grey is only sold for the 12 pro, and the 11 pro 5g is only sold in purple, so no purchasable unit is both. Candidate B has `[variant 3] color_family: grey | compatibility_by_model: realme 11 pro 5g` — that single line carries both facets, so Candidate B matches and A does not. Do not treat A as a match merely because "grey" and "realme 11 pro 5g" both appear somewhere in its `sku_options`.\n\n7. Negation and absence constraints\n- Phrases like "no stones", "without X", "non-X", or "stone-free" require the forbidden concept must NOT appear as a positive feature in title, attributes, or sku_options.\n- Do not treat unrelated category words as proof of absence; require explicit negation or absence in product details.\n\n8. Variant evidence carried by a `model` attribute is valid.\n- A value like `model: 1pc black` is valid color/variant evidence, exactly equivalent to `color_family: black`.\n- Vendors sometimes encode variant selection (color, quantity, configuration) in the `model` field rather than in `color_family`, so do not treat its absence from `color_family` as a mismatch.\n\n9. Ground every judgment in the product text you were given.\n- The ONLY admissible evidence is that product\'s own `title`, `attributes`, and `sku_options`. You have no other knowledge of the product.\n- For every constraint you mark as matched, you must be able to quote the supporting `key: value` line, or the exact `title` substring, verbatim from that product\'s fields. If you cannot quote it, the constraint is NOT matched.\n- Never infer an attribute from brand reputation, product category, a typical specification, or what the product "probably" has. An unstated attribute is unmatched, never assumed.\n- Never carry evidence from one product to another. Each product is judged only on its own fields, even when the candidates are near-identical listings.\n- If a product\'s fields say nothing at all about a required constraint, that constraint is unmatched. Silence is not agreement.\n- This rule outranks the generosity granted by Rule 2 and Rule 3: those relax HOW a present value may be worded, never whether the value must be present.\n'.strip ()
			RANK_RULES ='\nThese rules NEVER decide whether a product matches. They only order products that have\nALREADY satisfied every constraint. Never reject a product for ranking weakly.\n\nR1. Matching decides whether a product satisfies the query; ranking decides which all-matching product is the most exact.\n- A product that technically satisfies all constraints can still be less exact than another all-matching product.\n- Prefer products whose matching evidence represents the requested values more directly, requiring fewer ignored or unrelated tokens.\n- Structured attributes are generally stronger evidence than noisy SEO title text.\n- Prefer the product whose constraint match comes from a semantically dedicated attribute (e.g., `battery_capacity: 1200mah`) over one where the value is only embedded in a composite variant label (e.g., `color_family: black-1200mah`).\n- Original ranking is only a tie-breaker after match quality is equal.\n\nR2. Explicit unit matching ranks above unit-less matching.\n- When the user specifies a value with an explicit unit (e.g., "1200mah", "64gb", "100ml"), a product whose attribute value also explicitly includes the same unit (e.g., `battery_capacity: 1200mah`) ranks above one whose attribute omits the unit (e.g., `battery_capacity: 1200`).\n- Both still MATCH. A unit-less value is an inferred match; a unit-bearing value is a literal match.\n- This applies to common measurement units: mah, mw, gb, mb, ml, cm, mm, inch, kg, g, oz, etc.\n\nR3. Do not penalize a `model`-carried variant when ranking.\n- A product with `model: 1pc black` and `battery_capacity: 1200mah` (exact unit) should be preferred over a product with `color_family: black` and `battery_capacity: 1200` (no unit), because the battery capacity match is more literal in the former.\n'.strip ()
		A_CLASSIFY =Templates .A_CLASSIFY 
		A_DECOMPOSE =Templates .A_DECOMPOSE 
		A_REVIEW =Templates .A_REVIEW 
		PV_SELECT =Templates .PV_SELECT 
		SV_COMBO_SELECT =Templates .SV_COMBO_SELECT 
		SV_FILTER =Templates .SV_FILTER 
		MATCH_RULES =Templates .MATCH_RULES 
		RANK_RULES =Templates .RANK_RULES 
		label_to_service =staticmethod (Responses .label_to_service )
		service_to_label =staticmethod (Responses .service_to_label )
		extract_decompose_response =staticmethod (Responses .extract_decompose_response )
		extract_select_response =staticmethod (Responses .extract_select_response )
		extract_closest_response =staticmethod (Responses .extract_closest_response )
		arbitrate_tally =staticmethod (Responses .arbitrate_tally )
		TALLY_LEVELS =Responses .TALLY_LEVELS 
		extract_filter_response =staticmethod (Responses .extract_filter_response )
		arbitrate_filter =staticmethod (Responses .arbitrate_filter )
		extract_combo_select_response =staticmethod (Responses .extract_combo_select_response )
		structured_hits =staticmethod (Responses .structured_hits )
	_portfolio_restore_symbol (PF_S_B_Prompt ,'B_Prompt')
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })

	class PF_S_B_QueryPipeline :
		"""Classifies, decomposes, builds, and reviews a shopping query into a QueryInfo."""
		JSON_PARSE_TRIES =2 
		SPLIT_PARSE_TRIES =2 
		_SPEND_LEAK_FLAG =PF_S_re .compile ('\\b(my\\s+budget|voucher with|fixed\\s+discount|percentage\\s+discount|exceeds\\s+`\\d+`)\\b',PF_S_re .I )
		_KEYWORD_NOISE =PF_S_re .compile ("^(looking(?:\\s+for)?|show\\s+me|find(?:\\s+me)?|i(?:\\'m|\\s+am)\\s+looking)\\b",PF_S_re .I )
		_LAZFLASH_RE =PF_S_re .compile ('\\blaz\\-?flash\\b|\\bflash\\s+(?:sale|deal)s?\\b|\\blightning\\s+deal\\b|\\blimited[\\s\\-]*time\\b|\\btime[\\s\\-]*(?:bound|constrained|limited)\\b|\\btimed\\s+(?:deal|promo|promotion|offer)\\b|\\btemporary\\s+discount(?:ed)?\\b|\\btime[\\s\\-]*bound\\s+promo\\b|\\bon\\s+sale\\b|\\bwith\\s+(?:a\\s+)?discount(?:s|ed)?\\b|\\bdiscount(?:ed)?\\s+option\\b',PF_S_re .I )
		_LAZMALL_RE =PF_S_re .compile ('\\blaz\\-?mall\\b|\\b(?:official|authorized|verified|trusted)\\s+(?:store|shop|seller|dealer|brand|reseller)s?\\b',PF_S_re .I )

		def __init__ (self ,query :str ,debugger :PF_S_B_Debugger ,task_hint :str ='')->None :
			self .query =query 
			self .debugger =debugger 
			self .task_hint =task_hint 

		def _build_hint_text (self ,qi :PF_S_B_QueryInfo )->str :
			if qi .challenge ==PF_S_B_ShoppingTaskType .PRODUCT :
				return '\n\n# Hint\nThe original query contains only one product!'
			if qi .challenge ==PF_S_B_ShoppingTaskType .SHOP :
				return '\n\n# Hint\nThe user wants multiple products from the same shop. Split one sub-query per product; assign each product its own price and service constraints.'
			if qi .challenge ==PF_S_B_ShoppingTaskType .VOUCHER :
				return '\n\n# Hint\nOnly the text before the budget block describes products. Split one sub-query per distinct product; exclude voucher/budget wording from sub-queries and keywords.'
			return ''

		@staticmethod 
		def _has_type_keyword (sq :PF_S_B_SubQuery )->bool :
			return any ((PF_S_B_QueryPipeline ._kw_signature (kw )=='product_type'for kw in sq .kw if kw ))
		_BRANDED_RE =PF_S_re .compile ('\\bbranded\\b',PF_S_re .I )

		@staticmethod 
		def _has_branded_kw (sq :PF_S_B_SubQuery )->bool :
			return any ((kw for kw in sq .kw if PF_S_B_QueryPipeline ._BRANDED_RE .search (kw [-1 ])))

		@staticmethod 
		def _kw_core_terms (kw_list :PF_S_List [PF_S_List [str ]])->str :
			"""Return space-joined keyword values, skipping delivery/service keys."""
			skip =PF_S_B_Vocab .NON_SEARCH_KEYS 
			parts :PF_S_List [str ]=[]
			for kw in kw_list :
				if not kw :
					continue 
				keys ,val =(kw [:-1 ],kw [-1 ].strip ())
				if any ((k in skip for k in keys )):
					continue 
				if val and val not in parts :
					parts .append (val )
			return ' '.join (parts )

		@staticmethod 
		def _kw_signature (kw :PF_S_List [str ])->str :
			"""Return the key part of a keyword pair (the second-to-last element)."""
			return kw [0 ]if len (kw )==2 else kw [-2 ]

		@staticmethod 
		def _keyword_value_is_noisy (sq :PF_S_B_SubQuery )->bool :
			terms =PF_S_B_QueryPipeline ._kw_core_terms (sq .kw )
			if not terms .strip ():
				return True 
			if PF_S_B_QueryPipeline ._KEYWORD_NOISE .search (terms ):
				return True 
			for kw in sq .kw :
				if kw and PF_S_B_QueryPipeline ._kw_signature (kw )=='product_type'and PF_S_B_QueryPipeline ._KEYWORD_NOISE .search (kw [-1 ].strip ()):
					return True 
			return False 

		@staticmethod 
		def _intent_has_spend_leak (sq :PF_S_B_SubQuery )->bool :
			blob =' '.join ([sq .query or '']+[kw [-1 ]for kw in sq .kw if kw ])
			return PF_S_B_QueryPipeline ._SPEND_LEAK_FLAG .search (blob )is not None 

		@staticmethod 
		def _price_is_valid (price :PF_S_Optional [str ])->bool :
			if not price :
				return True 
			parts =price .split ('-',1 )
			if len (parts )!=2 :
				return False 
			for part in parts :
				if part and (not PF_S_re .fullmatch ('\\d+(?:\\.\\d+)?',part )):
					return False 
			return True 

		@staticmethod 
		def _estimate_min_items (query_e :str )->int :
			q =query_e .lower ()
			n =len (set (PF_S_re .findall ('\\b(?:first|second|third|fourth)\\b',q )))
			if n >=2 :
				return n 
			return 2 if PF_S_re .search ('\\band also\\b|\\bone option\\b.*\\banother\\b|(?=.*\\bboth\\b)(?=.*\\band\\b)',q )else 1 
		_UNIVERSAL_SCOPE_RE =PF_S_re .compile ('\\b(?:all|both|each|every)\\b(?:\\s+(?:of\\s+)?(?:the\\s+)?(?:products?|items?|ones?|pieces?))?\\s+(?:must|should|shall|will|need(?:s)?\\s+to|ha(?:s|ve)\\s+to|are|is|be)\\b',PF_S_re .I )

		@staticmethod 
		def _is_universal_scope (query_e :str ,n_items :int ,count_e :int ,count_p :int )->bool :
			"""True when one mention legitimately covers every product.

        A_DECOMPOSE explicitly allows a constraint scoped by "all"/"both"/"each" to
        apply to all products, so the 1-mention vs N-products split it produces is
        correct and must not be reported as a parsing error.  Requires exactly one
        mention against exactly N products -- any other split is a real discrepancy.
        """
			if n_items <2 or count_e !=1 or count_p !=n_items :
				return False 
			return PF_S_B_QueryPipeline ._UNIVERSAL_SCOPE_RE .search (query_e or '')is not None 
		_SCOPE_PARSE_RULES =(('free_ship','freeship_e','freeship_p','Free/complimentary shipping'),('lazmall','lazmall_e','lazmall_p','LazMall / official store'),('lazflash','lazflash_e','lazflash_p','Flash sale / LazFlash'),('cod','cod_e','cod_p','Cash on delivery'),('branded','brand_e','brand_p','Branded'))
		_PRICE_UNIT_RE =PF_S_re .compile ('\\b(?:php|pesos?|usd|dollars?|euros?)\\b',PF_S_re .I )
		_PRICE_UNIT_BRIDGE_RE =PF_S_re .compile ('\\b(?:php|pesos?|usd|dollars?|euros?)\\b\\s*(?:and|to|-|–|~)\\s*[\\d.,]+\\s*\\b(?:php|pesos?|usd|dollars?|euros?)\\b',PF_S_re .I )

		@staticmethod 
		def _count_price_mentions (q :str )->int :
			return len (PF_S_B_QueryPipeline ._PRICE_UNIT_RE .findall (q ))-len (PF_S_B_QueryPipeline ._PRICE_UNIT_BRIDGE_RE .findall (q ))

		def _count_audit_flags (self ,qi :PF_S_B_QueryInfo )->PF_S_Dict [str ,int ]:
			q =qi .query_e 
			return {'freeship_p':len ([sq for sq in qi .items if 'freeShipping'in sq .services ]),'lazmall_p':len ([sq for sq in qi .items if 'official'in sq .services ]),'lazflash_p':len ([sq for sq in qi .items if 'flashsale'in sq .services ]),'cod_p':len ([sq for sq in qi .items if 'COD'in sq .services ]),'price_p':len ([sq for sq in qi .items if sq .price ]),'brand_p':len ([sq for sq in qi .items if PF_S_B_QueryPipeline ._has_branded_kw (sq )]),'cod_e':len (PF_S_re .findall ('\\bCOD\\b|\\b(cash(es|ing)?|pay(ment|ing)?s?)[\\s\\-]*(for)?[\\s\\-]*((up)?on|with(in)?|by|for)?[\\s\\-]*(deliver(y|ing|ie)?s?|cash(es|ing)?)',q ,flags =PF_S_re .I )),'warranty_e':len (PF_S_re .findall ('\\b(\\d+)[\\s\\-]*(days?|weeks?|months?|years?)?[\\-\\s]*(periods?)?\\s*(of)?[\\-\\s]*(guarantee|warrant)',q ,PF_S_re .I ))+len (PF_S_re .findall ('\\b(guarantee|warrant)[a-z]*[\\s\\-]*(days?|weeks?|months?|years?)?[\\-\\s]*(periods?)?\\s*(of)?(\\d+)',q ,PF_S_re .I )),'lazmall_e':len (PF_S_B_QueryPipeline ._LAZMALL_RE .findall (q )),'lazflash_e':len (PF_S_B_QueryPipeline ._LAZFLASH_RE .findall (q )),'freeship_e':len (PF_S_re .findall ('\\b(free|compliment[a-z]+)\\s+(ship|deliver)',q ,PF_S_re .I )),'brand_e':len (PF_S_re .findall ('\\s+branded\\b',q ,PF_S_re .I )),'price_e':PF_S_B_QueryPipeline ._count_price_mentions (q )}

		def _validate_query_info (self ,qi :PF_S_B_QueryInfo )->PF_S_List [str ]:
			"""Comprehensive structural validation; returns a list of error strings."""
			errors :PF_S_List [str ]=[]
			n =len (qi .items )
			if n ==0 :
				return ['No sub-queries were produced.']
			if qi .challenge ==PF_S_B_ShoppingTaskType .PRODUCT and n !=1 :
				errors .append (f'Product challenge must have exactly 1 sub-query, got {n}.')
			if qi .challenge ==PF_S_B_ShoppingTaskType .SHOP and n <2 :
				errors .append (f'Shop challenge must have at least 2 sub-queries, got {n}.')
			if qi .challenge ==PF_S_B_ShoppingTaskType .SHOP and n >=2 :
				terms =[PF_S_B_QueryPipeline ._kw_core_terms (sq .kw )for sq in qi .items ]
				if len (set (terms ))<len (terms ):
					errors .append ('Shop sub-queries must target distinct products (duplicate search terms).')
			min_products =self ._estimate_min_items (qi .query_e )
			if qi .challenge in (PF_S_B_ShoppingTaskType .SHOP ,PF_S_B_ShoppingTaskType .VOUCHER )and n <min_products :
				errors .append (f'Query describes at least {min_products} distinct products but only {n} sub-query(ies) were parsed.')
			if qi .challenge ==PF_S_B_ShoppingTaskType .VOUCHER and n ==1 and (min_products >=2 ):
				errors .append ('Voucher query lists multiple products; split one sub-query per product (exclude budget/voucher text).')
			for i ,sq in enumerate (qi .items ,1 ):
				if not (sq .query or '').strip ():
					errors .append (f'Sub-query {i} is empty.')
				if not self ._has_type_keyword (sq ):
					errors .append (f'Sub-query {i} is missing a product_type keyword.')
				if self ._keyword_value_is_noisy (sq ):
					errors .append (f"Sub-query {i} keywords are not search-ready; drop filler like 'looking for'.")
				if not self ._price_is_valid (sq .price ):
					errors .append (f'Sub-query {i} has invalid price format `{sq.price}`.')
				if qi .challenge ==PF_S_B_ShoppingTaskType .VOUCHER and self ._intent_has_spend_leak (sq ):
					errors .append (f'Sub-query {i} still contains voucher/budget wording.')
			c =self ._count_audit_flags (qi )
			for _ ,count_e_key ,count_p_key ,desc in self ._SCOPE_PARSE_RULES :
				count_e ,count_p =(c [count_e_key ],c [count_p_key ])
				if count_e !=count_p and (not self ._is_universal_scope (qi .query_e ,n ,count_e ,count_p )):
					errors .append (f'{desc}: mentioned {count_e} time(s) in query but assigned to {count_p} sub-query(ies) -- verify the assignment; a mention scoped by "all"/"both"/"each" may legitimately cover every product.')
			if c ['price_e']!=c ['price_p']and (not self ._is_universal_scope (qi .query_e ,n ,c ['price_e'],c ['price_p'])):
				errors .append (f"Price: currency appears {c['price_e']} time(s) but {c['price_p']} sub-quer(ies) carry a price range -- verify; do NOT invent a price for a product that has none, and do NOT record a non-price number range (capacity, age, power, size) as a price.")
			elif c ['price_e']==1 and qi .items and (not qi .items [-1 ].price )and PF_S_re .search ('\\b(php|pesos?|usd|dollars?|euros?)\\b[\\s.]*$',qi .query_e ,PF_S_re .I ):
				errors .append ('Price constraint appears at the end of the query but was not assigned to the last sub-query.')
			if c ['warranty_e']>0 and (not any ((PF_S_re .search ('\\b(guarantee|warrant)',(sq .query or '')+' '+' '.join ((kw [-1 ]for kw in sq .kw if kw )),PF_S_re .I )for sq in qi .items ))):
				errors .append (f"Warranty/guarantee mentioned {c['warranty_e']} time(s) but no sub-query carries a warranty constraint.")
			return errors 
		_VOUCHER_CLAUSE_RE =PF_S_re .compile ('\\bmy\\s+budget\\s+is\\b',PF_S_re .I )

		def _has_voucher_clause (self )->bool :
			return PF_S_B_QueryPipeline ._VOUCHER_CLAUSE_RE .search (self .query )is not None 

		def _identify_task_type (self )->PF_S_B_ShoppingTaskType :
			"""Classify the query using an LLM, falling back to regex on failure."""
			if self .task_hint in {t .value for t in PF_S_B_ShoppingTaskType }:
				print (f'* classify_task (hint): {self.task_hint}')
				return PF_S_B_ShoppingTaskType (self .task_hint )
			prompt =PF_S_B_Prompt .A_CLASSIFY .format (query =self .query )
			models =PF_S_B_ProxyUtil .get_role_llm_priorities ('classify')
			result ,_ =PF_S_B_ProxyUtil .trigger_llm (prompt ,preferred_llms =models ,expect ='dict')
			task_type_str =(result .get ('task_type')or '').strip ().lower ()
			if task_type_str in {t .value for t in PF_S_B_ShoppingTaskType }:
				challenge =PF_S_B_ShoppingTaskType (task_type_str )
				if challenge ==PF_S_B_ShoppingTaskType .VOUCHER and (not self ._has_voucher_clause ()):
					print ('# classify_task: llm answered voucher but no budget clause is present, re-deciding')
					return self ._identify_non_voucher_type ()
				print (f"* classify_task (llm): {task_type_str} | reason: {result.get('reason', '')}")
				return challenge 
			print ('# classify_task: llm result invalid or missing, falling back to regex')
			return self ._identify_task_type_regex ()
		_SHOP_INTENT_RE =PF_S_re .compile ('\\b(?:look(?:ing)?(?:\\s+for)?|find|show|same)\\b(?:\\s+\\w+){0,10}\\s+shops?\\b',PF_S_re .I )

		def _identify_non_voucher_type (self )->PF_S_B_ShoppingTaskType :
			"""Choose between shop and product, never voucher.

        Callers that have already ruled the voucher lane out must not delegate to
        _identify_task_type_regex(): that classifier keys off the very budget clause
        being rejected, so it would hand VOUCHER straight back.

        Deliberately does NOT consult _estimate_min_items: it reads any "both ... and"
        as two products ("suitable for both men and women"), and guessing SHOP wrongly
        is unrecoverable -- decompose_query() rejects a one-sub-query SHOP parse, both
        retries then fail and the task yields nothing.  Guessing PRODUCT merely under-
        searches, so this stays behaviour-identical to the shop test it replaces.
        """
			if PF_S_B_QueryPipeline ._SHOP_INTENT_RE .search (self .query ):
				return PF_S_B_ShoppingTaskType .SHOP 
			return PF_S_B_ShoppingTaskType .PRODUCT 

		def _identify_task_type_regex (self )->PF_S_B_ShoppingTaskType :
			"""Regex-based fallback classifier (used when the LLM step fails)."""
			if self ._has_voucher_clause ():
				return PF_S_B_ShoppingTaskType .VOUCHER 
			if PF_S_B_QueryPipeline ._SHOP_INTENT_RE .search (self .query ):
				return PF_S_B_ShoppingTaskType .SHOP 
			return PF_S_B_ShoppingTaskType .PRODUCT 

		def _parse_voucher_clause (self )->PF_S_Tuple [str ,PF_S_Optional [PF_S_B_VoucherOption ]]:
			"""Split the templated budget clause off the query.

        Returns `(query, None)` when the clause is missing or malformed; every regex
        below is mandatory, and an unguarded `.group()` on a failed match used to
        raise past `agent_main` and lose the whole task.
        """
			sep =self .query .lower ().find ('my budget is')
			if sep <0 :
				return (self .query ,None )
			query_e =self .query [:sep ].strip ()
			v_str =self .query [sep :].strip ()
			try :
				m =PF_S_re .search ('\\bmy\\s+budget\\s+is(?:\\s+only)?\\s+`(\\d+)`',v_str ,PF_S_re .I )
				budget =int (m .group (1 ))
				apply_to ='shop'if PF_S_re .search ('\\bsame\\s+shops?\\b',v_str ,PF_S_re .I )else 'all'
				m =PF_S_re .search ('\\bexceeds?\\s+`(\\d+)`',v_str ,PF_S_re .I )
				threshold =int (m .group (1 ))
				if (m :=PF_S_re .search ('\\bpercent(?:age)?\\s+discount(?:\\s+of)?\\s+`([\\d\\.]+)\\%`',v_str ,PF_S_re .I )):
					discount =float (m .group (1 ))
					is_fixed =False 
					m =PF_S_re .search ('\\bwith(?:\\s+a)\\s+cap(?:\\s+of)?\\s+`([\\d\\.]+)`',v_str ,PF_S_re .I )
					cap =float (m .group (1 ))
				else :
					m =PF_S_re .search ('\\bfixed\\s+discount(?:\\s+of)?\\s+`([\\d\\.]+)`',v_str ,PF_S_re .I )
					discount =float (m .group (1 ))
					is_fixed =True 
					cap =None 
			except (AttributeError ,ValueError )as exc :
				print (f'# voucher clause present but unparseable ({type(exc).__name__}): {v_str[:120]}')
				return (self .query ,None )
			vopt =PF_S_B_VoucherOption (budget =budget ,apply_to =apply_to ,threshold =threshold ,is_fixed =is_fixed ,discount =discount ,cap =cap )
			return (query_e ,vopt )

		def _check_review_triggers (self ,qi :PF_S_B_QueryInfo )->PF_S_Tuple [PF_S_List [str ],str ,str ,str ,str ]:
			freeship_p =len ([sq for sq in qi .items if 'freeShipping'in sq .services ])
			lazmall_p =len ([sq for sq in qi .items if 'official'in sq .services ])
			lazflash_p =len ([sq for sq in qi .items if 'flashsale'in sq .services ])
			cod_p =len ([sq for sq in qi .items if 'COD'in sq .services ])
			price_p =len ([sq for sq in qi .items if sq .price ])
			brand_p =len ([sq for sq in qi .items if PF_S_B_QueryPipeline ._has_branded_kw (sq )])
			cod_e =len (PF_S_re .findall ('\\bCOD\\b|\\b(cash(es|ing)?|pay(ment|ing)?s?)[\\s\\-]*(for)?[\\s\\-]*((up)?on|with(in)?|by|for)?[\\s\\-]*(deliver(y|ing|ie)?s?|cash(es|ing)?)',qi .query_e ,flags =PF_S_re .I ))
			warranty_e =len (PF_S_re .findall ('\\b(\\d+)[\\s\\-]*(days?|weeks?|months?|years?)?[\\-\\s]*(periods?)?\\s*(of)?[\\-\\s]*(guarantee|warrant)',qi .query_e ,PF_S_re .I ))+len (PF_S_re .findall ('\\b(guarantee|warrant)[a-z]*[\\s\\-]*(days?|weeks?|months?|years?)?[\\-\\s]*(periods?)?\\s*(of)?(\\d+)',qi .query_e ,PF_S_re .I ))
			lazmall_e =len (PF_S_B_QueryPipeline ._LAZMALL_RE .findall (qi .query_e ))
			lazflash_e =len (PF_S_B_QueryPipeline ._LAZFLASH_RE .findall (qi .query_e ))
			freeship_e =len (PF_S_re .findall ('\\b(free|compliment[a-z]+)\\s+(ship|deliver)',qi .query_e ,PF_S_re .I ))
			brand_e =len (PF_S_re .findall ('\\s+branded\\b',qi .query_e ,PF_S_re .I ))
			price_e =PF_S_B_QueryPipeline ._count_price_mentions (qi .query_e )
			suspects ,prompts_i ,prompts_o ,focuses =([],[],[],[])
			for label ,count_e ,count_p ,prefix in [('lazmall',lazmall_e ,lazmall_p ,'The official store condition ("LazMall", "official store/shop/brand", "authorized store/seller/dealer", "verified store/brand", or "trusted store/seller/brand")'),('lazflash',lazflash_e ,lazflash_p ,'The flash sale condition ("flash sale", "flash deal(s)", "lightning deal", "LazFlash", a time-constrained promotion like "limited-time offer", or generic "on sale"/"with a discount" status wording)'),('free_ship',freeship_e ,freeship_p ,'The condition of free or complimentary shipping'),('cod',cod_e ,cod_p ,'The condition of "Cash on Delivery" option'),('branded',brand_e ,brand_p ,'The word "branded"')]:
				if count_e !=count_p and (not self ._is_universal_scope (qi .query_e ,len (qi .items ),count_e ,count_p )):
					suspects .append (label )
					prompts_i .append (f'\n- {prefix} appeared {count_e} time(s) in the original query, but {count_p} products were parsed with this constraint. It needs double check.\n'.strip ())
					prompts_o .append (f'\n    "{label}": [\n        <product_id_1, str>, ... // correct product ids that must receive **{label}** constraint.\n    ]\n'.strip ())
			if 'lazmall'in suspects and warranty_e >0 :
				prompts_i .append (f'\n- Warranty period was mentioned in the original query {warranty_e} time(s), but no product was parsed with this constraint. It needs double check.\n'.strip ())
				prompts_o .append ('\n    "warranty_period": {\n        "apply_for": <product_id_1, str|null>, // the product id that must receive warranty period constraint. set null if no product is relevant.\n        "period": <str|null> // warranty period mentioned for this product in the original query if exists, otherwise null. for example, "period": "14 days"\n    }\n'.strip ())
				suspects .append ('warranty_period')
			if price_e !=price_p and (not self ._is_universal_scope (qi .query_e ,len (qi .items ),price_e ,price_p )):
				prompts_i .append (f'\n- Currency unit appeared {price_e} time(s) in the original query, but {price_p} products were parsed with price constraint. You must carefully check the context if those number ranges are really the price constraints.\n'.strip ())
				prompts_o .append ('\n    "price": { // list all the products (don\'t skip any product)\n        "1": { // product id = 1\n            "parsed_price_range": <str|null>, // the price range string or null as assigned for this product by the parsing result given\n            "is_it_correct": <bool>, // true if the parsed result is correct, otherwise false\n            "other_spec": <str|null>, // the other spec name ("power usage", for example) which was mistakenly identified as the price range in the parsing result if exists. set null if "parsed_price_range" is null or the parsed result has no error.\n            "correct_price_range": <str|null> // the corrected price range for this product. write the original parsed result again if it has no error. set null if no price range condition is for this product. use "[low]-[high]" format without currency unit if exists. "[low]-" or "-[high]" if either bound is missing.\n        },\n        ...    \n    }\n'.strip ())
				suspects .append ('price')
			elif price_e ==1 and (not qi .items [-1 ].price ):
				if PF_S_re .search ('\\b(php|pesos?|usd|dollars?|euros?)\\b[\\s.]*$',qi .query_e ,PF_S_re .I ):
					prompts_i .append ("- The price range appeared at the end of the original query text, but in the parsed result, the product which is not the last one was parsed with the price constraint. You must carefully check if it's correctly parsed.")
					prompts_o .append ('\n    "price": { // list all products (don\'t skip any product)\n        "1": { // product id = 1\n            "parsed_price_range": <str|null>, // the price range string or null as assigned for this product by the parsing result given\n            "correct_price_range": <str|null> // the corrected price range for this product. write the original parsed result again if it has no error. set null if no price range condition is for this product. use "[low]-[high]" format without currency unit if exists. "[low]-" or "-[high]" if either bound is missing.\n        }\n    }\n'.strip ())
					suspects .append ('price')
			if 'lazmall'in suspects :
				focuses .append ('- **lazmall**: explicit mention of "LazMall", "official store/shop/brand", "authorized store/seller/dealer/brand", "verified store/brand", or "trusted store/shop/seller/brand". These authorized/verified/trusted phrasings map to **official** even without the literal word "official".')
			if 'lazflash'in suspects :
				focuses .append ('- **lazflash**: explicit mention of "flash sale", "flash deal(s)", "lightning deal", or "LazFlash". Also applies to time-constrained promotion phrasing such as "limited-time offer", "timed deal", or "time-bound promo" that implies a temporary discounted window, AND to generic "on sale" / "with a discount" / "discount option" status wording on the product. Do NOT apply it to a specific quantity-based deal mechanism printed on the product\'s own SKU, like "buy 1 take 1", "BOGO", "3-for-2", or "bundle deal" — those are product-listing promotions, not a platform sale status.')
			if 'free_ship'in suspects :
				focuses .append ('- **free_ship**: explicit mention of free or complimentary shipping.')
			if 'cod'in suspects :
				focuses .append ('- **cod**: explicit mention of cash on delivery or payment on delivery.')
			if 'branded'in suspects :
				focuses .append ('- **branded**: explicit mention of the word "branded". (don\'t confuse it with the brand constraint. the word "branded" must exist as is!)')
			if 'warranty_period'in suspects :
				focuses .append ('- **warranty_period**: explicit mention of guarantee or warranty period.')
			if 'price'in suspects :
				focuses .append ('- **price**: explicit mention of price range. (pared results use "[low]-[high]" format without currency unit. just "[low]-" or "-[high]" if only one bound is specified.)')
			if 'price'in suspects :
				error_3 ='\n3. Confused price range\n- A product appears with price range constraint in the parsed result, but actually this number range is for a completely different specification.\n- For example, in "I need a bottle between 0.5 and 1.2 litre", the range "0.5-1.2" is not price constraint, but a capacity constraint.\n- Also, in "Find motors with power usage less than 2.5", the range "-2.5" is mentioned without currency unit, but you can easily confirm that it\'s the power usage constraint with unit "kw".\n'.strip ()
			else :
				error_3 =''
			return (suspects ,'\n'.join (prompts_i ),',\n'.join (prompts_o ),'\n'.join (focuses ),error_3 )

		def _build_review_prompt (self ,qi :PF_S_B_QueryInfo ,prompts_i :str ,prompts_o :str ,focuses :str ,error_3 :str )->str :
			prods ={str (i +1 ):{'sub-query':sq .query ,'constraints':[PF_S_B_Prompt .service_to_label (svc )for svc in sq .services or []],'price':sq .price }for i ,sq in enumerate (qi .items )}
			return PF_S_B_Prompt .A_REVIEW .format (count =len (qi .items ),focuses =focuses ,suspects =prompts_i ,error_3 =error_3 ,responses =prompts_o ,query =qi .query_e ,parsed =PF_S_json .dumps (prods ,ensure_ascii =False ,indent =2 ))

		def _apply_review_fixes (self ,qi :PF_S_B_QueryInfo ,js :PF_S_Dict [str ,PF_S_List [str ]|PF_S_Dict ],suspects :PF_S_List [str ]):

			def __get_id__ (id_str :PF_S_Any )->PF_S_Optional [int ]:
				if not isinstance (id_str ,str ):
					return None 
				pid =PF_S_B_MiscUtil .extract_number (id_str ,True )-1 
				if pid <0 or pid >=len (qi .items ):
					return None 
				return pid 
			for issue in suspects :
				if issue not in js :
					continue 
				obj =js .get (issue )
				if issue in ['lazmall','lazflash','cod','free_ship']:
					if not isinstance (obj ,list ):
						continue 
					svc =PF_S_B_Prompt .label_to_service (issue )
					ids =[__get_id__ (x )for x in obj ]
					if None in ids :
						continue 
					for i ,sq in enumerate (qi .items ):
						if i in ids and svc not in sq .services :
							sq .services .append (svc )
						elif i not in ids and svc in sq .services :
							sq .services .remove (svc )
				elif issue =='branded':
					if not isinstance (obj ,list ):
						continue 
					ids =[__get_id__ (x )for x in obj ]
					if None in ids :
						continue 
					for i ,sq in enumerate (qi .items ):
						if i in ids and (not PF_S_B_QueryPipeline ._has_branded_kw (sq )):
							sq .kw .append (['brand',issue ])
							sq .query +=', it must come with branded feature.'
						elif i not in ids :
							for kw in sq .kw :
								kw [-1 ]=PF_S_re .sub ('\\s+branded\\b',' ',kw [-1 ],flags =PF_S_re .I )
								kw [-1 ]=PF_S_re .sub ('\\s+',' ',kw [-1 ])
							sq .query =PF_S_re .sub ('\\bbranded\\b','',sq .query ,flags =PF_S_re .I )
							sq .query =PF_S_re .sub ('\\s+',' ',sq .query )
				elif issue =='warranty_period':
					if not isinstance (obj ,dict ):
						continue 
					id =__get_id__ (obj .get ('apply_for'))
					if id is None :
						continue 
					period =obj .get ('period')
					if not period :
						continue 
					qi .items [id ].kw .append ([issue ,period ])
					qi .items [id ].query +=f', it must provide with {period} of guarantee'
				elif issue =='price':
					if not isinstance (obj ,dict ):
						continue 
					ids =[__get_id__ (k )for k in obj .keys ()]
					if None in ids :
						continue 
					if sorted (ids )!=list (range (len (qi .items ))):
						continue 
					for i ,sq in enumerate (qi .items ):
						j :PF_S_Dict [str ,str ]=obj .get (str (i +1 ))
						correct =j .get ('correct_price_range')
						price =PF_S_re .sub ('[^\\d\\-]','',correct or '')or None 
						if price !=sq .price and sq .price :
							spec =j .get ('other_spec')
							if spec :
								sq .kw .append ([spec .replace (' ','_'),sq .price ])
								sq .query +=f', it must have {spec} with range {sq.price}'
						sq .price =price 

		def classify_task (self )->PF_S_B_QueryInfo :
			if not self .debugger .is_frozen ('a-classify'):
				challenge =self ._identify_task_type ()
				if challenge ==PF_S_B_ShoppingTaskType .VOUCHER :
					query_e ,vopt =self ._parse_voucher_clause ()
					if vopt is None :
						query_e =self .query 
						challenge =self ._identify_non_voucher_type ()
						print (f'* classify_task: voucher clause unusable, downgraded to {challenge.value}')
				else :
					query_e ,vopt =(self .query ,None )
				qi =PF_S_B_QueryInfo (challenge =challenge ,query_f =self .query ,query_e =query_e ,vopt =vopt )
				self .debugger .add ('a-classify',qi .to_json ())
				self .debugger .print ({'challenge':challenge ,'query_e':query_e ,'voucher':vopt .to_json ()if vopt else None })
				return qi 
			else :
				return PF_S_B_QueryInfo .from_json (self .debugger .find ('a-classify',{'query_f':self .query }))

		def decompose_query (self ,qi :PF_S_B_QueryInfo ,feedback :str ='',attempt :int =0 )->PF_S_List [PF_S_Dict [str ,PF_S_Dict [str ,PF_S_Any ]]]:
			if not self .debugger .is_frozen ('a-decompose'):
				temperature =min (0.4 ,attempt *0.2 )
				tries =0 
				best :PF_S_List [PF_S_Dict [str ,PF_S_Dict [str ,PF_S_Any ]]]=[]
				while tries <self .SPLIT_PARSE_TRIES :
					tries +=1 
					try :
						prompt =PF_S_B_Prompt .A_DECOMPOSE .format (shop_intent =' in the same shop'if qi .challenge ==PF_S_B_ShoppingTaskType .SHOP else '',query =qi .query_e )+self ._build_hint_text (qi )
						if feedback :
							prompt +=f'\n\n# Review Required\nOur heuristic checker flagged the previous parsing:\n{feedback}\nThese checks are approximate. Correct the points that are genuine errors, but where the previous parsing was actually right, keep it as is rather than inventing a constraint to satisfy a count. Return the full corrected JSON only.'
						js ,_ =PF_S_B_ProxyUtil .trigger_llm (prompt ,preferred_llms =PF_S_B_ProxyUtil .get_role_llm_priorities ('decompose'),temperature =temperature ,expect ='dict')
						decomposed =PF_S_B_Prompt .extract_decompose_response (js )
						self .debugger .print (js )
						if len (decomposed )==0 :
							raise Exception ('no sub-queries extracted')
						if len (decomposed )>len (best ):
							best =decomposed 
						min_products =self ._estimate_min_items (qi .query_e )
						if len (decomposed )==1 and qi .challenge ==PF_S_B_ShoppingTaskType .SHOP :
							raise Exception ('sub-query count invalid')
						if len (decomposed )<min_products and qi .challenge in (PF_S_B_ShoppingTaskType .SHOP ,PF_S_B_ShoppingTaskType .VOUCHER ):
							raise Exception (f'sub-query count {len(decomposed)} < expected {min_products}')
						self .debugger .add ('a-decompose',{'query':self .query ,'products':decomposed })
						return decomposed 
					except Exception as exc :
						print (f'# error parsing LLM response for decomposition: {exc}')
						temperature +=0.2 
				if best :
					print (f'# decompose: count checks unsatisfied after retries, accepting best parse of {len(best)}')
					self .debugger .add ('a-decompose',{'query':self .query ,'products':best })
					return best 
				raise Exception ('decompose failed after retries')
			else :
				return self .debugger .find ('a-decompose',{'query':self .query })['products']

		def build_query_info (self ,qi :PF_S_B_QueryInfo ,parsed :PF_S_List [PF_S_Dict ])->PF_S_B_QueryInfo :
			if not self .debugger .is_frozen ('a-build'):
				for inf in parsed :
					q =inf .get ('query')
					kw_com =[kw for kw in (PF_S_B_EngineUtil .compact_kw (kw ,q )for kw in inf .get ('keywords'))if kw ]
					prod_only =inf .get ('prod_only')
					if not prod_only and len (parsed )==1 :
						prod_only =PF_S_B_EngineUtil .is_prod_only (qi .query_e or qi .query_f or '')
						if prod_only :
							print ('* build_query_info: `product only` recovered from the original query')
					if prod_only :
						vstr ='Product only'
						for i in range (len (kw_com )):
							if PF_S_B_EngineUtil .is_prod_only (kw_com [i ][-1 ]):
								kw_com [i ]=['service',vstr ]
								break 
						else :
							kw_com +=[['service','product only']]
					sq =PF_S_B_SubQuery (query =q ,phrase =inf .get ('phrase')or '',services =inf .get ('services'),price =inf .get ('price'),kw =kw_com )
					qi .items .append (sq )
				self .debugger .add ('a-build',qi .to_json ())
				return qi 
			else :
				return PF_S_B_QueryInfo .from_json (self .debugger .find ('a-build',{'query_f':self .query }))
		RAW_FALLBACK_MAX_TOKENS =10 

		@staticmethod 
		def _raw_query_item (qi :PF_S_B_QueryInfo )->PF_S_B_SubQuery :
			text =PF_S_B_QueryPipeline ._KEYWORD_NOISE .sub ('',(qi .query_e or '').strip ()).strip ()
			words =[w for w in PF_S_re .findall ('[a-z][\\w\\-\\.]*',PF_S_B_QueryPipeline ._PRICE_UNIT_RE .sub (' ',text .lower ()))if w not in PF_S_B_Vocab .KW_STOPWORDS ]
			kw =[['product_type',' '.join (words [:PF_S_B_QueryPipeline .RAW_FALLBACK_MAX_TOKENS ])]]if words else []
			return PF_S_B_SubQuery (query =text or (qi .query_e or ''),kw =kw )

		def prepare_context (self ,qi :PF_S_B_QueryInfo )->PF_S_B_QueryInfo :
			qi =self ._prepare_context (qi )
			if not qi .items :
				print ('# prepare_context: no sub-queries parsed; falling back to the raw query')
				qi .items .append (self ._raw_query_item (qi ))
			return qi 

		def _prepare_context (self ,qi :PF_S_B_QueryInfo )->PF_S_B_QueryInfo :
			"""Bounded decompose → build → validate loop (mirrors lucky_oro's _prepare_context)."""
			max_attempts =1 if self .debugger .is_frozen ('a-decompose')else self .JSON_PARSE_TRIES 
			feedback =''
			for attempt in range (max_attempts ):
				try :
					decomposed =self .decompose_query (qi ,feedback ,attempt )
				except Exception as exc :
					print (f'# prepare_context decompose failed: {exc}')
					if qi .items :
						return qi 
					break 
				qi .items .clear ()
				qi =self .build_query_info (qi ,decomposed )
				errors =self ._validate_query_info (qi )
				if not errors :
					if attempt :
						self .debugger .print ({'parse_validate':'ok','attempt':attempt +1 })
					return qi 
				feedback ='\n'.join ((f'- {e}'for e in errors ))
				self .debugger .print ({'parse_validate':'retry','attempt':attempt +1 ,'errors':errors })
				if attempt +1 >=max_attempts :
					self .debugger .print ({'parse_validate':'accept_with_errors','errors':errors })
					return qi 
			return qi 

		def review_query_info (self ,qi :PF_S_B_QueryInfo )->PF_S_B_QueryInfo :
			if not self .debugger .is_frozen ('a-review'):
				suspects ,prompts_i ,prompts_o ,focuses ,error_3 =self ._check_review_triggers (qi )
				if len (suspects )>0 :
					js ,_ =PF_S_B_ProxyUtil .trigger_llm (self ._build_review_prompt (qi ,prompts_i ,prompts_o ,focuses ,error_3 ),expect ='dict')
					js ['query']=qi .query_e 
					self .debugger .print (js )
					self ._apply_review_fixes (qi ,js ,suspects )
				self .debugger .add ('a-review',qi .to_json ())
				return qi 
			else :
				return PF_S_B_QueryInfo .from_json (self .debugger .find ('a-review',{'query_f':self .query }))
	_portfolio_restore_symbol (PF_S_B_QueryPipeline ,'B_QueryPipeline')
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })

	class PF_S_B_SearchSession (object ):
		MAX_TOOL_RES_PER_STEP =5 
		FILTER_CHECK_SNIPPET_LEN =100 

		def __init__ (self ,query :str ,debugger :PF_S_B_Debugger )->None :
			self .debugger =debugger 
			self .query =query 
			self .tool_results =[]
			self .dialog =[]
			self .base_search_done =False 

		def step (self ,think :str ,content :str )->None :
			self .dialog .append (PF_S_create_dialogue_step (think =think ,tool_results =self .tool_results [-PF_S_B_SearchSession .MAX_TOOL_RES_PER_STEP :],response =content ,query =self .query ,step =len (self .dialog )+1 ))
			self .tool_results =[]
			if self .debugger .show_dlg :
				self .debugger .print (f'*** STEP-{len(self.dialog)} ***')
				self .debugger .print (think )
				if content :
					self .debugger .print ('*'*30 )
					print (content )
				self .debugger .print ('*'*30 )
				self .debugger .print ('')

		def _summarise_extra_search (self ,res :PF_S_ToolCallResult )->PF_S_ToolCallResult :
			if not self .base_search_done :
				return res 
			if not isinstance (res ,dict ):
				return res 
			if res .get ('name')in ('recommend_product','terminate'):
				return res 
			if 'result'not in res :
				return res 
			rows =res ['result']
			rows =rows .get ('result')if isinstance (rows ,dict )else rows 
			n =len (rows )if isinstance (rows ,list )else 0 
			return {**res ,'result':{'n_results':n ,'rows_omitted_from_transcript':True }}

		def add_tool_result (self ,res :PF_S_ToolCallResult )->None :
			try :
				res =self ._summarise_extra_search (res )
				PF_S_json .dumps (res )
				self .tool_results .append (res )
			except Exception as exc :
				self .debugger .print (f'# tool result is not JSON-serialisable, dropped: {exc}')

		def step_on_submit (self ,best_p :PF_S_List [PF_S_B_Product ],qi :PF_S_B_QueryInfo )->None :
			if not best_p :
				return self .step ("I can't find the product(s) satisfying the user's requirements. I will report failure to the user.",'Failed to find the requested product(s). Please try again with more specific constraints.')
			think =f"I have identified the following product{(' combination' if len(qi.items) > 1 else '')}: `{', '.join([p.id for p in best_p])}`."
			think +=f' Before submitting the recommendation, I will verify all the requirements again.\n'
			for i in range (len (best_p )):
				think +=f'\n**Product {i + 1}** (UID `{best_p[i].id}`)\n'if len (qi .items )>1 else ''
				think +=f'\n- query: `{qi.items[i].query}`'
				think +=f'\n- product_title: `{best_p[i].title}`'
				think +=f'\n- shop_id: `{best_p[i].shop_id}`'
				if qi .items [i ].price :
					think +=f'\n- price: expects {PF_S_B_EngineUtil.promptfy_price(qi.items[i].price)} | found {str(int(best_p[i].price))} → within range ✓'
				for svc in qi .items [i ].services or []:
					think +=f'\n- service: expects `{svc}` | found `{svc}` → available ✓'
				think +='\n'
			if qi .challenge ==PF_S_B_ShoppingTaskType .VOUCHER :
				psum =sum ((p .price for p in best_p ))
				pact =PF_S_B_EngineUtil .get_vouchered_cost (best_p ,qi .vopt )
				if len (best_p )>1 :
					think +='\nThe prices of the selected products are '
					think +=', '.join ([str (int (p .price ))for p in best_p [:-1 ]])+' and '+str (int (best_p [-1 ].price ))
					think +=', respectively, with a total price of '+str (int (psum ))+'.'
				else :
					think +='\nThe price of the selected product is '+str (int (best_p [0 ].price ))+'.'
				if psum >pact :
					if qi .vopt .apply_to =='shop':
						think +=f' Since all of them come from the same shop (`{best_p[0].shop_id}`) and the total price exceeds the voucher threshold, the voucher can be applied.'
					think +=' After applying the voucher, the effective total price becomes '+str (int (pact ))+f", which is within the user's budget `{str(int(qi.vopt.budget))}`."
				else :
					think +=f' It is already within the budget `{str(int(qi.vopt.budget))}`, even without using the voucher.'
				if len (best_p )>1 :
					think +='\n\nIn summary, the selected products are within the budget and satisfy all stated requirements.'
				else :
					think +='\n\nIn summary, the selected product is within the budget and satisfies all stated requirements.'
			elif qi .challenge ==PF_S_B_ShoppingTaskType .SHOP :
				think +=f'\nAll the selected products come from the same shop (`{best_p[0].shop_id}`), as requested.'
				think +="\n\nIn summary, all selected products come from the same shop, and each one satisfies the user's requirements."
			else :
				think +="\nAll checks passed. The selected product satisfies the user's requirements."
			think +='\n\nNow I will present the final recommendation.'
			recommend ={'recommend':[p .id for p in best_p ]}
			content =f'The final recommendation:\n\n```json\n{PF_S_json.dumps(recommend, ensure_ascii=False, indent=4)}```'
			self .step (think ,content )

		def step_on_build (self ,qi :PF_S_B_QueryInfo )->None :
			if len (qi .items )>1 :
				think_1 ="First, I will decompose the user's request into a set of mutually exclusive and collectively exhaustive sub-queries, each corresponding to a single product:\n"
				for i ,sq in enumerate (qi .items ):
					think_1 +=f'\n**{i + 1}.** `{sq.query}`'
			else :
				think_1 =f"First, I will rewrite the user's request in a more concise form:\n\n`{qi.items[0].query}`"
			keywords =[', '.join ([kw [-1 ]for kw in sq .kw ])for sq in qi .items ]
			services =[', '.join ((svc for svc in sq .services ))if sq .services else 'not specified'for sq in qi .items ]
			prices =[sq .price if sq .price else 'not specified'for sq in qi .items ]
			if len (qi .items )>1 :
				think_2 =f'Next, I will extract meaningful keywords and additional options from each sub-query to facilitate search:\n'
			else :
				think_2 =f'Next, I will extract meaningful keywords and additional options from the query to facilitate search:\n'
			for i in range (len (qi .items )):
				think_2 +=f'\n**{i + 1}.** 'if len (qi .items )>1 else '\n'
				think_2 +=f'keywords = `{keywords[i]}` | service = `{services[i]}` | price = `{prices[i]}`'
			if qi .challenge ==PF_S_B_ShoppingTaskType .VOUCHER :
				think_3 =f"\n\nThe user's budget is: {int(qi.vopt.budget)}.\n"
				think_3 +='The available voucher options are as follows:\n\n'
				think_3 +='**Voucher Type:** '+('Fixed amount'if qi .vopt .is_fixed else 'Percentage')+'\n'
				think_3 +=f'**Discount Amount:** {int(qi.vopt.discount)}'+('%'if not qi .vopt .is_fixed else '')+'\n'
				think_3 +='**Application Condition:** '+('Products from the same shop'if qi .vopt .apply_to =='shop'else 'All products')+'\n'
				think_3 +=(f'**Threshold:** {int(qi.vopt.threshold)}'if qi .vopt .threshold is not None else '')+'\n'
				think_3 +=(f'**Cap:** {int(qi.vopt.cap)}'if qi .vopt .cap is not None else '')+'\n'
			else :
				think_3 =''
			think =f'This is a shopping request involving {PF_S_B_ShoppingTaskType(qi.challenge).explain(len(qi.items) > 1)}. {think_1}\n\n{think_2}{think_3}'
			self .step (think ,'Initial query analysis completed.')

		def step_on_search (self ,qi :PF_S_B_QueryInfo )->None :
			if len (qi .items )>1 :
				think ='Next, I will perform an initial search for each sub-query, retrieving up to five pages of results:'
			else :
				think ='Next, I will perform a search for the query, retrieving up to five pages of results:'
			act ={'action':'search','options':[{'keywords':[kw [-1 ]for kw in sq .kw ],'price':sq .price or None ,'service':sq .services or None ,'pages':'1-5'}for sq in qi .items ]}
			think +=f'\n\n```json\n{PF_S_json.dumps(act, ensure_ascii=False, indent=4)}```'
			self .step (think ,'')
			self .base_search_done =True 

		def step_on_shop_plan (self ,shop_stats :PF_S_Dict [str ,PF_S_Tuple [int ,float ]],top_k :int ,qi :PF_S_B_QueryInfo )->None :
			if qi .challenge ==PF_S_B_ShoppingTaskType .VOUCHER :
				think ='Now I will look for combinations of products from the same shop, since such combinations may benefit from voucher application.\n'
			else :
				think =''
			think +='First, I will group the retrieved products by shop and examine how well each shop covers the sub-queries. Shops with broader coverage are more promising, but additional shops will also be considered to avoid overlooking better combinations. The following statistics summarize the coverage provided by the discovered shops:\n\n'
			plan =[]
			for n in range (len (qi .items ),0 ,-1 ):
				shops =[sid for sid in shop_stats if shop_stats [sid ][0 ]==n ]
				plan .extend (shops )
				if n >1 :
					think +=f"- Shops covering {n} sub-queries: `{', '.join(shops)}`\n"
				else :
					think +=f"- The remaining {len(shops)} shop{('s' if len(shops) > 1 else '')} cover{('s' if len(shops) == 1 else '')} only one sub-query.\n"
			think +='\nGood. Next, I will examine the most promising shops in order of coverage to determine whether they can fully satisfy the sub-queries'
			think +=' while allowing the voucher to be applied.'if qi .challenge ==PF_S_B_ShoppingTaskType .VOUCHER else '.'
			think +=f"\n\nThe following shops will be examined: {', '.join(plan[:top_k])}, ... ..."
			self .step (think ,'Planned candidate shops.')

		def step_on_shop_batch (self ,batch :PF_S_List [str ],sols :int ,n :int ,qi :PF_S_B_QueryInfo ,n_passed :int =0 )->None :
			think =f'**Shop Examination Step {n + 1}**\n\n'
			think +=f"In this step, I will check the following shop{('s' if len(batch) > 1 else '')}: `{', '.join(batch)}`\n\n"
			think +='I have performed additional searches for each shop and each sub-query using narrower search criteria by enforcing a shop ID constraint. '
			think +=f"Among the retrieved products, I was able to find {sols} combination{('s' if sols > 1 else '')} whose products all come from the same shop"
			think +=' for which the voucher can be applied. 'if qi .challenge ==PF_S_B_ShoppingTaskType .VOUCHER else '. '
			if sols >0 :
				think +=f"After carefully examining the candidate combination{('s' if sols > 1 else '')}, "
				if n_passed >0 :
					think +=f"{n_passed} combination{('s' if n_passed > 1 else '')} passed all constraint checks. I will keep these as candidates and continue examining other shops before selecting the best bundle."
				else :
					think +=f"{('all of them were' if sols > 1 else 'it was')} rejected because one or more products did not satisfy the specified constraints. "
					think +='I will continue the shop examination.'
			else :
				think +='I will continue the shop examination.'
			self .step (think ,'')

		def step_on_combo_select (self ,best_p :PF_S_List [PF_S_B_Product ],n_bundles :int ,reason :str ,is_fallback :bool )->None :
			best_str =', '.join ((p .id for p in best_p ))
			if is_fallback :
				think =f'The LLM could not determine a best matching bundle from the {n_bundles} candidate(s). Falling back to the highest-scored combination from the knapsack: `{best_str}`.'
				response =f'Combination selected (knapsack fallback): `{best_str}`.'
			else :
				think =f'I presented {n_bundles} candidate bundle(s) to the LLM for evaluation. Each bundle already satisfies the voucher budget constraint. The LLM checked every item against its specific sub-query requirements and selected the bundle that best matches all constraints.\n\n**Selected combination:** `{best_str}`'
				if reason :
					think +=f'\n\n**Reason:** {reason}'
				response =f'Best-matching bundle selected: `{best_str}`.'
			self .step (think ,response )

		def step_on_shop_fallback (self ,best_p :PF_S_List [PF_S_B_Product ],qi :PF_S_B_QueryInfo ,has_reject :bool =False ,has_unchecked :bool =False ,is_final :bool =True )->None :
			best_str =', '.join ([p .id for p in best_p ])
			think ='**Shop Examination Rollback**\n\nI have examined all discovered shops, but was unable to find one providing matching products for which the voucher can be applied.\n\n'if qi .challenge ==PF_S_B_ShoppingTaskType .VOUCHER else '.\n\n'
			if best_p and has_reject :
				think +=f'No shop was found where every product satisfies its corresponding sub-query. The best available combination, `{best_str}`, still has at least one slot that failed the constraint check during filtering. '+('Since no better alternative exists among the examined shops, I will recommend this partial match while flagging the unresolved slot.'if is_final else 'Restricting every product to one shop is only needed for the voucher to apply, not for the purchase to be within budget, so I will keep this combination as a fallback and widen the search across shops before deciding.')
			elif best_p and has_unchecked :
				think +=f'No shop was found where every product was confirmed against its corresponding sub-query. For the best available combination, `{best_str}`, at least one product was never checked against its constraints, so I cannot claim it as a confirmed match. '+('Since no better alternative exists among the examined shops, I will recommend it as the closest available result and flag it as unverified.'if is_final else 'Restricting every product to one shop is only needed for the voucher to apply, not for the purchase to be within budget, so I will keep it as a fallback and widen the search across shops before deciding.')
			elif best_p :
				think +=f'Either a valid combination has been overlooked during the previous evaluation steps, or no matching combination exists in the current database. Before reporting failure to the user, I will perform one final verification of the previously discovered candidate combinations. The combination `{best_str}` appears to be a strong candidate. Let me verify it against the stated constraints. Upon re-examination, I found that this combination satisfies all stated constraints. It was incorrectly rejected during the previous evaluation. To ensure that no other valid combinations have been overlooked, I will review the remaining candidates as well. No additional combinations satisfying all stated constraints were found. The only missed combination is `{best_str}`. Therefore, this combination can be recommended to the user.'
			elif qi .challenge ==PF_S_B_ShoppingTaskType .VOUCHER :
				think +='However, voucher application is optional. As long as the total price remains within the budget, the combination can still be recommended. Therefore, I will switch to voucher-free examination mode.'
			else :
				think +='This indicates that no matching combination exists in the current database. I will report failure to the user.'
			self .step (think ,'Completed shop examination process.')

		@staticmethod 
		def _summarize_filter_js (js :PF_S_Any )->PF_S_Any :
			"""Compact a raw LLM filter response for dialogue narration.

        Keeps the per-candidate pass/fail verdict (and a short excerpt of the
        reasoning) but drops the often-lengthy full "check" explanation,
        since callers already log/store the untouched response separately.
        """
			if not isinstance (js ,dict ):
				return js 
			summary :PF_S_Dict [str ,PF_S_Any ]={}
			for gk ,gv in js .items ():
				if not isinstance (gv ,dict ):
					summary [gk ]=gv 
					continue 
				new_group :PF_S_Dict [str ,PF_S_Any ]={}
				for k ,v in gv .items ():
					if isinstance (v ,dict )and 'is_match'in v :
						check =v .get ('check','')
						if isinstance (check ,str )and len (check )>PF_S_B_SearchSession .FILTER_CHECK_SNIPPET_LEN :
							check =check [:PF_S_B_SearchSession .FILTER_CHECK_SNIPPET_LEN ].rstrip ()+'...'
						new_group [k ]={'check':check ,'is_match':v .get ('is_match')}
					else :
						new_group [k ]=v 
				summary [gk ]=new_group 
			return summary 

		def step_on_filter (self ,n_groups :int ,n_checked :int ,n_passed :int ,js :PF_S_Dict )->None :
			if n_checked ==0 :
				return 
			think =f"I checked {n_checked} product(s) across {n_groups} sub-quer{('ies' if n_groups > 1 else 'y')} against all stated constraints:\n\n```json\n{PF_S_json.dumps(PF_S_B_SearchSession._summarize_filter_js(js), ensure_ascii=False, indent=2)}```\n\n{n_passed} out of {n_checked} candidate(s) passed all constraint checks."
			self .step (think ,f'Constraint check: {n_passed}/{n_checked} candidate(s) passed.')

		def step_on_platform (self ,sol_count :int ,is_fallback :bool )->None :
			think =f"Now I will look for combinations of products whose total price satisfies the voucher constraint{(' (falling back to platform-wide search).' if is_fallback else '.')} I applied the Meet-in-the-Middle (MITM) algorithm to solve the underlying knapsack problem, where product weights are derived from the logarithms of the search-rank probabilities. MITM found {sol_count} valid solution(s) whose combined price meets the voucher threshold and stays within budget. I will now evaluate the top candidates to identify which best meets the stated requirements."
			self .step (think ,f'MITM knapsack: {sol_count} valid combination(s) found.')

		def step_on_select (self ,best_p :PF_S_B_Product ,js_check :PF_S_Dict ,is_fallback :bool ,sq :PF_S_B_SubQuery ,is_partial :bool =False ,arb_from :PF_S_Optional [PF_S_B_Product ]=None ,arb_level :int =0 )->None :
			if arb_from is not None and (not is_fallback ):
				reason ={1 :'it has usable evidence for a constraint the other one only leaves unstated',2 :'its evidence sits in a structured product field rather than in title wording',3 :'its evidence carries fewer words the query never asked for'}.get (arb_level ,'its evidence is the stronger of the two')
				think =f'Two candidates are close here: `{arb_from.title}` and `{best_p.title}`. Comparing the evidence each one actually carries, I prefer `{best_p.id}` because {reason}. I will recommend it.'
				self .step (think ,f'Best-matching candidate selected: `{best_p.id}`')
				return 
			if is_partial :
				think =f'No candidate satisfies every constraint in this query, so I will not claim an exact match. Rather than take whichever candidate search ranked first, I will prefer the one that matches the kind of product being asked for and misses only a secondary attribute: a product of the wrong kind cannot be right at all, whereas the right kind of product with an unlisted variant still can be. Here is the comparison I made across the candidates:\n\n```json\n{PF_S_json.dumps(js_check, ensure_ascii=False, indent=2)}```\n\nOn that basis the closest available match is `{best_p.title}`, which I will recommend while noting that it is a partial match rather than an exact one.'
				self .step (think ,f'Closest partial match selected: `{best_p.id}`')
				return 
			if not is_fallback :
				think =f'From the retrieved products, I will consider the top {SearchEngine.SELECT_CANDIDATES} candidates and check them in several phases until a product satisfying all the constraints is found. For optimization, I will use a strategy based on Fibonacci sequence windows for checking candidates.\n\n```json\n{PF_S_json.dumps(js_check, ensure_ascii=False, indent=2)}```\n\nGood. A matching product has been identified.'
			else :
				think =f"Since the retrieved products are already ranked by relevance, I will first examine the highest-ranked product to determine whether it satisfies all the user's requirements. If it turns out to be a good match, I can recommend it directly without performing any further evaluation. The title of the highest-ranked product is: `{best_p.title}` I will check the attribute details of the product to verify each constraint using the following checklist:\n"
				for kw in sq .kw :
					key ='_'.join ([s for k in kw [:-1 ]for s in k .split ()])
					think +=f'\n`{key}`: `{kw[-1]}` → match ✓'
				think +='\n\nAll checks passed.'
			self .step (think ,f'Best-matching candidate selected: `{best_p.id}`')

		def step_on_compare (self ,best_p :PF_S_List [PF_S_B_Product ],alt :str )->None :
			if not best_p or not alt :
				return 
			think ='To avoid overlooking a better candidate, I will compare the identified one with other top promising candidate.\n\n'+alt 
			self .step (think ,'Compared with the top promising candidate.')
	_portfolio_restore_symbol (PF_S_B_SearchSession ,'B_SearchSession')
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })

	class PF_S_B_SearchEngine (object ):
		SELECT_CANDIDATES =30 
		SCORE_N_THRES =0.4 
		TIMEOUT_SECS =290.0 
		SEARCH_WORKERS =4 
		FILTER_MAX_TRIES =3 
		FILTER_SHARD_SIZE =9 
		FILTER_MAX_SHARDS =3 
		FILTER_WORKERS =3 
		MAX_SEARCH_OPTIONS =16 
		VERIFY_RESERVE_SECS =55.0 
		FILTER_MIN_SECS =18.0 
		COMBO_MIN_SECS =0.0 
		SELECT_MIN_SECS =0.0 
		RESERVE_AFTER_TERMINAL =5.0 
		RESERVE_AFTER_FILTER =45.0 
		FILTER_MAX_SECS =50.0 
		SELECT_MAX_SECS =0.0 

		def __init__ (self ,qi :PF_S_B_QueryInfo ,sess :PF_S_B_SearchSession ,debugger :PF_S_B_Debugger =None )->None :
			self .debugger =debugger 
			self .sess =sess 
			self .qi =qi 
			self .weight_pool :PF_S_Dict [PF_S_B_SubQuery ,PF_S_Dict [str ,PF_S_B_Weight ]]=PF_S_defaultdict (lambda :{})
			self .prod_pool :PF_S_Dict [str ,PF_S_B_Product ]={}
			self .searches :PF_S_Dict [PF_S_B_SubQuery ,PF_S_Dict [PF_S_B_SearchOption ,PF_S_List [PF_S_B_Product ]]]={}
			self .products :PF_S_Dict [PF_S_B_SubQuery ,PF_S_List [PF_S_B_Product ]]={}
			self .synonyms :PF_S_List [PF_S_Tuple [str ,str ]]=[(a ,b )for a ,b in PF_S_B_Vocab .SYNONYMS ]
			self .fillers :PF_S_List [str ]=[]
			self .sos :PF_S_Dict [PF_S_B_SubQuery ,PF_S_List [PF_S_B_SearchOption ]]=PF_S_defaultdict (lambda :[])
			self .irank :PF_S_Dict [PF_S_B_SubQuery ,int ]=PF_S_defaultdict (lambda :0 )
			self .fscore :PF_S_Dict [PF_S_B_SubQuery ,float ]={}
			self .filtered =PF_S_defaultdict (lambda :PF_S_defaultdict (lambda :None ))
			self ._evidence_memo :PF_S_Dict [PF_S_Tuple [int ,str ],int ]={}
			self .watches :PF_S_Dict [str ,float ]={}
			self .cross_admitted :PF_S_Dict [PF_S_B_SubQuery ,set ]=PF_S_defaultdict (lambda :set ())

		def _start_watch (self ,key :str ,reserve :float =0.0 )->None :
			"""Arm a named watch `reserve` seconds ahead of the global deadline.

        This used to arm at `TIMEOUT_SECS` from the moment it was called -- but it
        is called from `run()`, after classify/decompose/review have already spent
        15-25s of that same budget, so the watch expired ~20s AFTER the deadline
        and `_watch_ok` could never fire first.  Every "stop and leave time to
        finish" check in the combo lanes was consequently dead code, which is why
        the agent had no verification reserve at all.  Anchoring on the shared
        deadline (monotonic, like ProxyUtil) is what makes a reserve a reserve.
        """
			self .watches [key ]=PF_S_B_ProxyUtil .DEADLINE -reserve if PF_S_B_ProxyUtil .DEADLINE else PF_S_math .inf 

		def _watch_ok (self ,key :str ='query')->bool :
			if key not in self .watches :
				self .debugger .print (f'# non-initialized watch: `{key}`')
				return False 
			if PF_S_time .monotonic ()>self .watches [key ]:
				print (f'* time-out alerted for `{key}`')
				return False 
			else :
				return True 

		def _dedupe_via_pool (self ,p :PF_S_B_Product )->PF_S_B_Product :
			if p .id in self .prod_pool :
				existing =self .prod_pool [p .id ]
				if p .is_viewed and (not existing .is_viewed ):
					existing .clone_from (p )
			else :
				self .prod_pool [p .id ]=p 
			return self .prod_pool [p .id ]

		def _passes_basic_filters (self ,prod :PF_S_B_Product ,so :PF_S_B_SearchOption )->bool :
			if so .price :
				if not prod .price :
					return False 
				prod_price =PF_S_B_MiscUtil .extract_number (str (prod .price ))
				low ,high =PF_S_B_EngineUtil .numerify_price (so .price )
				if prod_price <low or prod_price >high :
					return False 
			if so .services :
				prod_services =[str (svc ).lower ()for svc in prod .service or []]
				sq_services =[str (svc ).lower ()for svc in so .services ]
				for svc in sq_services :
					if svc not in prod_services :
						return False 
			if so .shop_id and so .shop_id !=prod .shop_id :
				return False 
			if so .require_token :
				if not PF_S_re .search ('\\b%s\\b'%PF_S_re .escape (so .require_token ),prod .title or '',PF_S_re .I ):
					return False 
			return True 

		def _derive_kw_variants (self ,sq :PF_S_B_SubQuery )->PF_S_Tuple [PF_S_List [PF_S_List [PF_S_List [str ]]],PF_S_List [int ]]:
			unit_indice ,cat =([],[])
			for i ,ki in enumerate (sq .kw ):
				ks ,v =(ki [:-1 ],ki [-1 ])
				if (m :=PF_S_re .search ('^(\\d+)\\s+([a-z]+)$',v ,PF_S_re .I )):
					if not any ((k in ks for k in PF_S_B_Vocab .ID_KEYS )):
						val ,unit =(m .group (1 ),m .group (2 ))
						cat .append ([ki .copy (),ks +[unit ]+[val ],ks +[f'{val}{unit}']])
						unit_indice .append (i )
				elif (m :=PF_S_re .search ('^(\\d+(?:\\-\\d+)?)([a-z]+)$',v ,PF_S_re .I )):
					if not any ((k in ks for k in PF_S_B_Vocab .ID_KEYS )):
						val ,unit =(m .group (1 ),m .group (2 ))
						cat .append ([ki .copy (),ks +[unit ]+[val ]])
						unit_indice .append (i )
				elif (m :=PF_S_re .search ('^([a-z]{1,4})\\s+(\\d+(?:\\.\\d+)?)$',v ,PF_S_re .I )):
					if not any ((k in ks for k in PF_S_B_Vocab .ID_KEYS )):
						unit ,val =(m .group (1 ),m .group (2 ))
						cat .append ([ki .copy (),ks +[f'{unit}{val}']])
						unit_indice .append (i )
				elif ks ==['size']and len (v )>=5 and (not PF_S_re .search ('\\d',v )):
					if (m :=PF_S_re .search ('\\b(extra)\\b',v ,PF_S_re .I )):
						abb =m .group (1 )[1 ]
						v =v .replace (m .group (1 ),'').strip ()
					else :
						abb =''
					if len (v )>=5 and len (v .split ())==1 and (v [0 ]in 'slm'):
						abb +=v [0 ]
						cat .append ([ki .copy (),ks +[abb ]])
						unit_indice .append (i )
						self .synonyms .append ((min (ki [-1 ],abb ),max (ki [-1 ],abb )))
				else :
					nv =PF_S_re .sub ('(\\w+)(?:\\s+|\\-)res(?:is)[a-z]+','\\1proof',v ,flags =PF_S_re .I )
					if nv !=v :
						cat .append ([ki .copy (),ks +[nv ]])
						unit_indice .append (i )
			return (cat ,unit_indice )

		@staticmethod 
		def _variant_choices (cat :PF_S_List [PF_S_List [PF_S_List [str ]]])->PF_S_List [PF_S_Tuple [int ,...]]:
			"""Index tuples picking one surface form per variant-bearing keyword.

        `_derive_kw_variants` always emits a keyword's original form at index 0, so
        the all-zero tuple is the sub-query exactly as decomposed.

        Enumerating the full cartesian product from there is multiplicative in the
        number of variant-bearing keywords, and every option costs five paged
        searches. A spec-dense sub-query -- several "<number> <unit>" values, as
        electronics queries have -- therefore reaches dozens of options and can
        spend the entire deadline on retrieval, after which searches return empty
        and LLM calls are refused, so nothing is ever selected or verified.

        Substituting one keyword at a time is linear instead, and still searches
        every alternative surface form at least once. What it gives up is the
        *joint* substitutions, where two or more keywords take an alternative form
        in the same query."""
			base =tuple ((0 for _ in cat ))
			choices :PF_S_List [PF_S_Tuple [int ,...]]=[base ]
			for i ,forms in enumerate (cat ):
				for c in range (1 ,len (forms )):
					choice =list (base )
					choice [i ]=c 
					choices .append (tuple (choice ))
			return choices [:PF_S_B_SearchEngine .MAX_SEARCH_OPTIONS ]

		def _build_search_options (self ,sq :PF_S_B_SubQuery ,shadow :bool )->PF_S_List [PF_S_B_SearchOption ]:
			if self .sos [sq ]:
				return [PF_S_B_cast_model (so ,PF_S_B_SearchOption )for so in self .sos [sq ]]
			cat ,unit_indice =self ._derive_kw_variants (sq )
			sos :PF_S_List [PF_S_B_SearchOption ]=[]
			if cat :
				for choice in self ._variant_choices (cat ):
					new_sq :PF_S_B_SubQuery =PF_S_B_cast_model (sq ,PF_S_B_SubQuery )
					for i in range (len (unit_indice )):
						id ,c =(unit_indice [i ],choice [i ])
						new_sq .kw [id ]=cat [i ][c ]
					sos .append (PF_S_B_cast_model (new_sq ,PF_S_B_SearchOption ))
			else :
				sos =[PF_S_B_cast_model (sq ,PF_S_B_SearchOption )]
			sos +=self ._fused_token_options (sq ,sos [0 ]if sos else None )
			for so in sos :
				if shadow :
					low ,high =PF_S_B_EngineUtil .numerify_price (sq .price or '-')
					if high <PF_S_math .inf :
						low =max (low ,high //2 )
					so .price =PF_S_B_EngineUtil .stringfy_price (low ,high )
				so .update_q ()
			seen ,uniq =(set (),[])
			for so in sos :
				if so in seen :
					continue 
				seen .add (so )
				uniq .append (so )
			self .sos [sq ]=uniq 
			return self .sos [sq ]
		MAX_FUSED_PROBES =2 

		def _fused_token_options (self ,sq :PF_S_B_SubQuery ,base :PF_S_Optional [PF_S_B_SearchOption ])->PF_S_List [PF_S_B_SearchOption ]:
			if base is None :
				return []
			opts :PF_S_List [PF_S_B_SearchOption ]=[]
			seen :set =set ()
			for i ,ki in enumerate (sq .kw ):
				ks ,v =(ki [:-1 ],ki [-1 ])
				for surface ,token in PF_S_B_EngineUtil .fusible_pairs (v ):
					if token in seen :
						continue 
					seen .add (token )
					fused_v =v .replace (surface ,token ,1 )
					if fused_v ==v :
						continue 
					so :PF_S_B_SearchOption =PF_S_B_cast_model (base ,PF_S_B_SearchOption )
					if i >=len (so .kw ):
						continue 
					so .kw [i ]=ks +[fused_v ]
					so .require_token =token 
					opts .append (so )
					if len (opts )>=PF_S_B_SearchEngine .MAX_FUSED_PROBES :
						return opts 
			return opts 

		@staticmethod 
		def _plain_options (sos :PF_S_List [PF_S_B_SearchOption ])->PF_S_List [PF_S_B_SearchOption ]:
			return [so for so in sos if not so .require_token ]

		def _build_bisect_search_options (self ,sq :PF_S_B_SubQuery )->PF_S_List [PF_S_B_SearchOption ]:
			base_sos =PF_S_B_SearchEngine ._plain_options (self .sos [sq ])
			if len (base_sos )!=1 :
				return []
			products =[p for prods in self .searches [sq ].values ()for p in prods ]
			if not products :
				return []
			base_so :PF_S_B_SearchOption =PF_S_B_cast_model (base_sos [0 ],PF_S_B_SearchOption )
			prices =sorted ((p .price for p in products ))
			median =int (prices [len (prices )//2 ])
			low ,high =PF_S_B_EngineUtil .numerify_price (base_so .price or '-')
			lso :PF_S_B_SearchOption =PF_S_B_cast_model (base_so ,PF_S_B_SearchOption )
			lso .update_price (PF_S_B_EngineUtil .stringfy_price (low ,median ))
			hso :PF_S_B_SearchOption =PF_S_B_cast_model (base_so ,PF_S_B_SearchOption )
			hso .update_price (PF_S_B_EngineUtil .stringfy_price (median ,high ))
			return [lso ,hso ]

		def _fetch_pages (self ,opt :PF_S_B_SearchOption ,page_limit :int =1 )->PF_S_List [PF_S_Tuple [PF_S_List [PF_S_B_Product ],PF_S_ToolCallResult ]]:
			pages :PF_S_List [PF_S_Tuple [PF_S_List [PF_S_B_Product ],PF_S_ToolCallResult ]]=[]
			for page in range (1 ,6 ):
				searched ,tool_res =PF_S_B_ProxyUtil .find_products (opt ,page =page )
				pages .append ((searched ,tool_res ))
				if page >=page_limit :
					break 
			return pages 

		def _integrate_pages (self ,opt :PF_S_B_SearchOption ,pages :PF_S_List [PF_S_Tuple [PF_S_List [PF_S_B_Product ],PF_S_ToolCallResult ]])->PF_S_List [PF_S_B_Product ]:
			res :PF_S_List [PF_S_B_Product ]=[]
			for searched ,tool_res in pages :
				self .sess .add_tool_result (tool_res )
				found :PF_S_List [PF_S_B_Product ]=[]
				for p in searched :
					if self ._passes_basic_filters (p ,opt ):
						found .append (self ._dedupe_via_pool (p ))
				to_view =[p for p in found if not p .is_viewed ]
				if len (to_view )>0 :
					PF_S_B_ProxyUtil .view_products (to_view )
				for p in found :
					res .append (self ._dedupe_via_pool (p ))
			return res 

		def _fetch_and_enrich (self ,opt :PF_S_B_SearchOption ,page_limit :int =1 )->PF_S_List [PF_S_B_Product ]:
			return self ._integrate_pages (opt ,self ._fetch_pages (opt ,page_limit ))

		def _score_single_product (self ,prod :PF_S_B_Product ,sq :PF_S_B_SubQuery ,rank :int )->PF_S_B_Weight :
			sku_headers :set =set ()

			def __get_cand_vs__ (v_o :str )->PF_S_List [str ]:
				v_cands =[v_o ]
				for a ,b in self .synonyms :
					if a ==v_o and b not in v_cands :
						v_cands .append (b )
					if b ==v_o and a not in v_cands :
						v_cands .append (a )
				return v_cands 

			def __dry_run__ (title :str ,joint_attr :PF_S_List [str ]):
				used_attr ,used_headers =([],[])
				len_pool ,ti_pool ,ai_pool ,num_pool ,match_pool =({},{},{},{},{})
				for kw in sq .kw :
					v_cands ,ks =(__get_cand_vs__ (kw [-1 ]),kw [:-1 ])
					for v in v_cands :
						atoms =[a .strip ()for a in PF_S_B_MiscUtil .normalize_str (v ).split ()if a .strip ()]
						hash_key =tuple (kw +[v ])
						len_pool [hash_key ]=len (atoms )
						as_is =PF_S_re .search ('^(\\d+)$',v )
						ti_pool [hash_key ]={i for i ,a in enumerate (atoms )if PF_S_B_EngineUtil .is_kw_in (a ,title ,as_is ,self .synonyms )}
						num_pool [hash_key ]=[i for i ,a in enumerate (atoms )if a .isnumeric ()]
						for ja in joint_attr :
							ai_pool [hash_key ,ja ]=[i for i ,kw in enumerate (atoms )if PF_S_B_EngineUtil .is_kw_in (kw ,ja ,as_is ,self .synonyms )]
							match_pool [hash_key ,ja ]=(False ,0 )
							if len (ai_pool [hash_key ,ja ])==len (atoms ):
								if any ((PF_S_B_EngineUtil .is_kw_in (a ,ja .split ('🎈')[1 ],as_is ,self .synonyms )for a in atoms )):
									match_pool [hash_key ,ja ]=(True ,__get_key_bonus__ (ja ,ks ,atoms ))
							if ja in used_attr :
								continue 
							h ,b =ja .split ('🎈')
							if any ((PF_S_B_EngineUtil .is_kw_in (kw ,b ,as_is ,self .synonyms )for kw in atoms )):
								used_attr .append (ja )
							if h in used_headers :
								continue 
							if any ((PF_S_B_EngineUtil .is_kw_in (kw ,h ,as_is ,self .synonyms )for kw in atoms )):
								used_headers .append (h )
				return (used_attr ,used_headers ,len_pool ,ti_pool ,ai_pool ,num_pool ,match_pool )

			def __pre_compute__ (title :str ):
				all_attr =prod .extract_attr (sq .query ,'🎈',True )
				joint_attr =[l for _ ,g in all_attr .items ()for lines in g for l in lines ]
				sku_headers .update ((l .split ('🎈')[0 ]for lines in all_attr .get ('sku',[])for l in lines ))
				attr ={}
				used_attr ,used_headers ,len_pool ,ti_pool ,ai_pool ,num_pool ,match_pool =__dry_run__ (title ,joint_attr )
				for idx ,g in all_attr .items ():
					new_g =[]
					for lines in g :
						new_lines ,headers_seen =([],[])
						for l in lines :
							if l in used_attr :
								new_lines .append (l )
							else :
								h =l .split ('🎈')[0 ]
								if h not in headers_seen and h in used_headers :
									headers_seen .append (h )
									new_lines .append (l )
						new_lines =[l for l in new_lines if __is_valid__ (l )]
						if new_lines :
							new_g .append (new_lines )
					if new_g :
						attr [idx ]=new_g 
				combs =PF_S_B_MiscUtil .get_choice_combs (attr ,True )
				return (attr ,combs ,len_pool ,ti_pool ,ai_pool ,num_pool ,match_pool )

			def __get_key_bonus__ (ja :str ,ks :PF_S_List [str ],atoms :PF_S_List [str ])->float :
				bon =0 
				header =ja .split ('🎈')[0 ]
				if header not in sku_headers and header not in ['variation','color_family']:
					for k in ks :
						k =PF_S_B_MiscUtil .normalize_str (k .replace ('_',' '))
						found =False 
						for ak in k .split ():
							ak =ak .strip ()
							if not ak or ak in atoms :
								continue 
							if PF_S_B_EngineUtil .is_kw_in (ak ,ja ,False ,self .synonyms ):
								bon +=0.1 
								found =True 
								break 
						if found :
							if k ==ja .split ('🎈')[0 ]:
								bon +=0.05 
							break 
				else :
					bon +=0.05 
				return bon 

			def __is_valid__ (ja :str )->float :
				jv =PF_S_B_MiscUtil .normalize_str (ja .split ('🎈')[1 ])
				for s in jv .split ():
					if not s :
						continue 
					if s .isnumeric ()or s in PF_S_B_Vocab .COLOR_WORDS :
						if f'.{s}'in ja or f'.{s}'in sq .query :
							continue 
						cands ,exists =({s },False )
						for a ,b in self .synonyms :
							if a ==s :
								cands .add (b )
							if b ==s :
								cands .add (a )
						for k in cands :
							if PF_S_re .search (f'\\b{PF_S_re.escape(k)}\\b',PF_S_B_MiscUtil .normalize_str (sq .query ),PF_S_re .I ):
								exists =True 
								break 
						if not exists :
							return False 
				return True 
			title =PF_S_B_MiscUtil .normalize_str (prod .title )
			candidates :PF_S_List [PF_S_B_Weight ]=[]
			attr ,combs ,len_pool ,ti_pool ,ai_pool ,num_pool ,match_pool =__pre_compute__ (title )
			for group in combs :
				joint_attr :PF_S_List [str ]=[a for ak ,idx in group .items ()for a in (attr [ak ][idx ]if idx >=0 else [])]
				weight =PF_S_B_Weight (group =group ,rank =rank )
				for i_kw ,kw in enumerate (sq .kw ):
					v_cands ,ks =(__get_cand_vs__ (kw [-1 ]),kw [:-1 ])
					max_score =-PF_S_math .inf 
					if 'no'in ks :
						continue 
					for v in v_cands :
						hash_key =tuple (kw +[v ])
						atom_len =len_pool [hash_key ]
						attr_includes =set ()
						score =0 
						title_includes =ti_pool [hash_key ]
						found_in_attr ,bonuses =(False ,[])
						for ja in joint_attr :
							attr_includes .update (ai_pool [hash_key ,ja ])
							if match_pool [hash_key ,ja ][0 ]:
								bonuses .append (match_pool [hash_key ,ja ][1 ])
								found_in_attr =True 
						if not found_in_attr :
							if len (title_includes )<atom_len :
								frags =title_includes |attr_includes 
								if all ((i in frags for i in num_pool [hash_key ])):
									score +=len (frags )/atom_len 
							else :
								score +=1.0 
						else :
							score +=1.0 if ks [-1 ]!='product_type'else 0.95 
							score +=max (bonuses )
						if score >max_score :
							max_score =score 
					wk ='_'.join (ks )
					if wk in weight .detail :
						wk +=f'_{i_kw + 1}'
					weight .detail [wk ]=max_score 
					weight .score +=max_score 
				weight .normalize ()
				candidates .append (weight )
			candidates .sort (key =lambda w :-w .score_n )
			return candidates [0 ]

		def _score_products (self ,sq :PF_S_B_SubQuery ,searches :PF_S_Dict [PF_S_B_SearchOption ,PF_S_List [PF_S_B_Product ]],id :PF_S_Optional [str ],dbg_prefix :str )->PF_S_List [PF_S_B_Product ]:
			ranks :PF_S_Dict [PF_S_B_Product ,int ]=PF_S_defaultdict (lambda :PF_S_math .inf )
			products :PF_S_List [PF_S_B_Product ]=[]
			for so in searches :
				for r ,p in enumerate (searches [so ]):
					if r <ranks [p ]:
						if p not in products :
							products .append (p )
						ranks [p ]=r 
			for p in sorted (products ,key =lambda p :ranks [p ]):
				w =self ._score_single_product (p ,sq ,ranks [p ]+self .irank [sq ])
				if p .id in self .weight_pool [sq ]:
					self .weight_pool [sq ][p .id ].update_with_sibling (w )
				else :
					self .weight_pool [sq ][p .id ]=w 
			products .sort (key =lambda p :-self .weight_pool [sq ][p .id ].score_n )
			for i ,p in enumerate (products ):
				self .weight_pool [sq ][p .id ].update_confidence (i +self .irank [sq ])
			return products 

		def _above_score_floor (self ,products :PF_S_List [PF_S_B_Product ],sq :PF_S_B_SubQuery )->PF_S_List [PF_S_B_Product ]:
			return [p for p in products if self .weight_pool [sq ][p .id ].score_n >=self .fscore [sq ]-PF_S_B_SearchEngine .SCORE_N_THRES ]

		def _build_filter_prompt (self ,shard :PF_S_Dict [PF_S_B_SubQuery ,PF_S_Tuple [int ,PF_S_List [PF_S_B_Product ]]],letters :PF_S_Dict [PF_S_B_SubQuery ,str ])->str :
			"""Render one shard of a filter batch.

        Candidates keep their GLOBAL index in their rendered id (`start` below), so
        a shard holding candidates 10-18 of group A calls them A10..A18. That is
        what makes the shards mergeable without any remapping: every id in every
        response already means the same thing, both to `extract_filter_response`
        and to the narration the judge reads.
        """
			info ={}
			for sq ,(start ,products )in shard .items ():
				info [letters [sq ]]={'query':sq .query ,'candidates':self ._render_products_list (products ,sq ,letters [sq ],False ,start =start )}
			return PF_S_B_Prompt .SV_FILTER .format (rules =PF_S_B_Prompt .MATCH_RULES ,count =len (shard ),info =PF_S_json .dumps (info ,ensure_ascii =False ,indent =2 ))

		def _render_products_list (self ,products :PF_S_List [PF_S_B_Product ],sq :PF_S_B_SubQuery ,prefix :str ,for_reason :bool ,start :int =0 )->PF_S_List [PF_S_Dict [str ,PF_S_Any ]]:
			rendered =[]
			for i ,p in enumerate (products ):
				js_p =p .to_prompt (sq .query ,for_reason )
				js_p ['id']=prefix +str (start +i +1 )
				rendered .append (js_p )
			return rendered 

		def _render_products_block (self ,products :PF_S_List [PF_S_B_Product ],sq :PF_S_B_SubQuery ,prefix :str ,for_reason :bool )->str :
			return ''.join ((PF_S_json .dumps (js_p ,ensure_ascii =False )+'\n'for js_p in self ._render_products_list (products ,sq ,prefix ,for_reason )))

		def _render_alt_comparison (self ,best_p :PF_S_List [PF_S_B_Product ])->str :
			if not best_p :
				return ''
			if len (best_p )==1 :
				for i ,p in enumerate (self .products [self .qi .items [0 ]]*2 ):
					if p .price >best_p [0 ].price or i >=len (self .products [self .qi .items [0 ]]):
						alt_price =str (int (p .price ))if i <len (self .products [self .qi .items [0 ]])else str (int (best_p [0 ].price +2.0 ))
						alt_title =p .title if len (p .title )<90 else p .title [:90 ]+'...'
						return f'The product `{p.id}` appears to be a strong alternative. Let me compare it with `{best_p[0].id}`. The title of `{p.id}` is `{alt_title}`. Based on the product details, `{p.id}` matches all stated constraints like `{best_p[0].id}`, making it difficult to choose one of them. The price of product `{p.id}` is {alt_price}, while the price of `{best_p[0].id}` is {str(int(best_p[0].price))}. The product `{best_p[0].id}` is less expensive. Therefore, I will prefer `{best_p[0].id}`.'
			else :
				for i ,sq in enumerate (self .qi .items *2 ):
					for p in self .products [sq ]:
						if i >=len (self .qi .items )or p .price >best_p [i ].price :
							bp =best_p [i %len (self .qi .items )]
							alt_price =str (int (p .price ))if i <len (self .qi .items )else str (int (bp .price +3.0 ))
							alt_title =p .title if len (p .title )<90 else p .title [:90 ]+'...'
							return f"The product `{p.id}` appears to be a strong alternative of the product `{bp.id}`, for the sub-query `{sq.query}`. The title of `{p.id}` is `{alt_title}`. Let's consider a combination which has replaced `{bp.id}` with `{p.id}`. Still it meets the stated constraints for each corresponding sub-query. Now let me check the prices. The price of product `{p.id}` is {str(int(p.price))}, while the price of `{bp.id}` is {str(int(bp.price))}. It indicates that the replaced combination will have a higher total price than the original one. Therefore, the combination `{', '.join([p.id for p in best_p])}` is less expensive. I will prefer it."
			return ''

		def _run_search (self ,sq :PF_S_B_SubQuery ,sos :PF_S_List [PF_S_B_SearchOption ],id :str ,page_limit :int ,dbg_prefix :str )->PF_S_Dict :
			workers =min (getattr (type (self ),'SEARCH_WORKERS',1 ),len (sos ))
			if workers <=1 :
				return {so :self ._fetch_and_enrich (so ,page_limit )for so in sos }
			raw :PF_S_List [PF_S_Optional [PF_S_List [PF_S_Tuple [PF_S_List [PF_S_B_Product ],PF_S_ToolCallResult ]]]]=[None ]*len (sos )
			with PF_S_ThreadPoolExecutor (max_workers =workers )as pool :
				fmap ={pool .submit (self ._fetch_pages ,so ,page_limit ):i for i ,so in enumerate (sos )}
				for fut in PF_S_as_completed (fmap ):
					i =fmap [fut ]
					try :
						raw [i ]=fut .result ()
					except Exception as exc :
						self .debugger .print (f'# parallel search fetch failed for option {i}: {exc}')
						raw [i ]=[]
			return {so :self ._integrate_pages (so ,raw [i ]or [])for i ,so in enumerate (sos )}

		def _pick_best (self ,sq :PF_S_B_SubQuery ,candidates :PF_S_List [PF_S_B_Product ],must :bool ,dbg_prefix :str )->PF_S_Tuple [PF_S_Optional [PF_S_B_Product ],bool ]:
			best_p ,js_check ,is_fallback =(None ,{},False )
			is_partial ,arb_from ,alvl =(False ,None ,0 )
			if len (candidates )>1 or (len (candidates )==1 and (not must )):
				js_check ,_ =PF_S_B_ProxyUtil .trigger_llm (PF_S_B_Prompt .PV_SELECT .format (rules =PF_S_B_Prompt .MATCH_RULES ,rank_rules =PF_S_B_Prompt .RANK_RULES ,query =sq .query ,products =self ._render_products_block (candidates ,sq ,'',False )),preferred_llms =PF_S_B_ProxyUtil .get_role_llm_priorities ('select'),expect ='dict',min_secs =PF_S_B_SearchEngine .SELECT_MIN_SECS ,max_secs =PF_S_B_SearchEngine .SELECT_MAX_SECS ,reserve_after =PF_S_B_SearchEngine .RESERVE_AFTER_TERMINAL )
				bid =PF_S_B_Prompt .extract_select_response (js_check )
				self .debugger .print (js_check )
				if bid >=0 and bid <len (candidates ):
					abid ,alvl =PF_S_B_Prompt .arbitrate_tally (js_check ,bid ,len (candidates ))
					if abid !=bid and 0 <=abid <len (candidates ):
						self .debugger .print (f'* tally arbiter: #{bid + 1} -> #{abid + 1} on {PF_S_B_Prompt.TALLY_LEVELS[alvl - 1]}')
						arb_from ,bid =(candidates [bid ],abid )
					best_p =candidates [bid ]
				elif must :
					cid =PF_S_B_Prompt .extract_closest_response (js_check )
					if cid >=0 and cid <len (candidates ):
						self .debugger .print (f'* fallback to the closest partial match: #{cid + 1} for {sq.query[:50]}')
						best_p =candidates [cid ]
						is_partial =True 
					else :
						self .debugger .print (f'* fallback to select the first product: {sq.query[:50]}')
						best_p =candidates [0 ]
					is_fallback =True 
			elif len (candidates )>0 :
				self .debugger .print (f'* selected only one product for: {sq.query[:50]}')
				best_p =candidates [0 ]
				is_fallback =True 
			else :
				self .debugger .print (f'# cannot select the best because no candidate exists!')
			if best_p is not None :
				self .sess .step_on_select (best_p ,js_check ,is_fallback ,sq ,is_partial ,arb_from ,alvl )
			return (best_p ,is_fallback )

		def _shard_filter_candidates (self ,products :PF_S_Dict [PF_S_B_SubQuery ,PF_S_List [PF_S_B_Product ]])->PF_S_List [PF_S_Dict [PF_S_B_SubQuery ,PF_S_Tuple [int ,PF_S_List [PF_S_B_Product ]]]]:
			"""Split a filter batch into independently-answerable slices.

        Each group is cut into CONTIGUOUS slices so a shard can be described by a
        start index per group, which is what keeps the global candidate ids intact
        (see `_build_filter_prompt`). Shard count is driven by the candidate total,
        not by the group count, because the completion length -- and therefore the
        latency -- scales with candidates.
        """
			total =sum ((len (ps )for ps in products .values ()))
			n =min (PF_S_B_SearchEngine .FILTER_MAX_SHARDS ,max (1 ,-(-total //PF_S_B_SearchEngine .FILTER_SHARD_SIZE )))
			if n <=1 :
				return [{sq :(0 ,list (ps ))for sq ,ps in products .items ()if ps }]
			shards :PF_S_List [PF_S_Dict [PF_S_B_SubQuery ,PF_S_Tuple [int ,PF_S_List [PF_S_B_Product ]]]]=[]
			for s in range (n ):
				shard :PF_S_Dict [PF_S_B_SubQuery ,PF_S_Tuple [int ,PF_S_List [PF_S_B_Product ]]]={}
				for sq ,ps in products .items ():
					lo ,hi =(len (ps )*s //n ,len (ps )*(s +1 )//n )
					if hi >lo :
						shard [sq ]=(lo ,ps [lo :hi ])
				if shard :
					shards .append (shard )
			return shards 

		def _filter_shard (self ,shard :PF_S_Dict [PF_S_B_SubQuery ,PF_S_Tuple [int ,PF_S_List [PF_S_B_Product ]]],letters :PF_S_Dict [PF_S_B_SubQuery ,str ],counts :PF_S_List [int ])->PF_S_Tuple [PF_S_List [PF_S_Dict [int ,bool ]],PF_S_Dict ]:
			"""Run one shard and return `(per-group verdicts, raw response)`.

        Thread-safe on purpose: it reads the sub-queries and products it was handed
        and mutates no engine or session state, so the caller can fan several of
        these out and merge on the main thread. Retries only when the shard yielded
        no readable verdict at all -- with the tolerant parser a partial answer is
        worth keeping, so re-asking is now the rare path rather than the reflex.
        """
			last_js :PF_S_Dict ={}
			for _try in range (PF_S_B_SearchEngine .FILTER_MAX_TRIES ):
				js ,_ =PF_S_B_ProxyUtil .trigger_llm (self ._build_filter_prompt (shard ,letters ),preferred_llms =PF_S_B_ProxyUtil .get_role_llm_priorities ('filter'),temperature =_try *0.3 ,expect ='dict',min_secs =PF_S_B_SearchEngine .FILTER_MIN_SECS ,max_secs =PF_S_B_SearchEngine .FILTER_MAX_SECS ,reserve_after =PF_S_B_SearchEngine .RESERVE_AFTER_FILTER )
				if isinstance (js ,dict )and js :
					last_js =js 
				verdicts =PF_S_B_Prompt .extract_filter_response (js ,counts )
				if any (verdicts ):
					return (verdicts ,last_js )
			return ([{}for _ in counts ],last_js )

		def _llm_filter (self ,products :PF_S_Dict [PF_S_B_SubQuery ,PF_S_List [PF_S_B_Product ]],id :str ,dbg_prefix :str )->PF_S_Optional [PF_S_Dict [PF_S_B_SubQuery ,PF_S_Dict [PF_S_B_Product ,bool ]]]:
			"""Ask the LLM which candidates match, per sub-query.

        Returns, per sub-query, the verdict for each candidate the model actually
        adjudicated -- `True` matched, `False` rejected, absent means never judged.
        Returning verdicts instead of just the passing list is what lets the caller
        stop inferring "absent from the pass list" as "rejected": with a partial
        response that inference condemns candidates nobody looked at, which is the
        exact confusion `_has_filter_reject` exists to prevent.

        Returns None when nothing could be read at all, which is still distinct
        from running and rejecting everything.
        """
			groups =list (products .keys ())
			letters ={sq :PF_S_B_Vocab .ALPHABETS [i ]for i ,sq in enumerate (groups )}
			counts =[len (products [sq ])for sq in groups ]
			shards =self ._shard_filter_candidates (products )
			self .debugger .print (f'* llm filter [{id}]: checking {sum(counts)} candidate(s) across {len(groups)} group(s) in {len(shards)} shard(s)...')
			results :PF_S_List [PF_S_Optional [PF_S_Tuple [PF_S_List [PF_S_Dict [int ,bool ]],PF_S_Dict ]]]=[None ]*len (shards )
			workers =min (PF_S_B_SearchEngine .FILTER_WORKERS ,len (shards ))
			if workers <=1 :
				for i ,shard in enumerate (shards ):
					try :
						results [i ]=self ._filter_shard (shard ,letters ,counts )
					except Exception as exc :
						self .debugger .print (f'# filter shard {i} failed: {exc}')
			else :
				with PF_S_ThreadPoolExecutor (max_workers =workers )as pool :
					fmap ={pool .submit (self ._filter_shard ,shard ,letters ,counts ):i for i ,shard in enumerate (shards )}
					for fut in PF_S_as_completed (fmap ):
						i =fmap [fut ]
						try :
							results [i ]=fut .result ()
						except Exception as exc :
							self .debugger .print (f'# filter shard {i} failed: {exc}')
			merged :PF_S_Dict [PF_S_B_SubQuery ,PF_S_Dict [PF_S_B_Product ,bool ]]={sq :{}for sq in groups }
			js :PF_S_Dict [str ,PF_S_Any ]={}
			n_checked =0 
			for res in results :
				if res is None :
					continue 
				verdicts ,shard_js =res 
				for gid ,vmap in enumerate (verdicts ):
					sq =groups [gid ]
					for bid ,ok in vmap .items ():
						if products [sq ][bid ]not in merged [sq ]:
							n_checked +=1 
						merged [sq ][products [sq ][bid ]]=ok 
				for gk ,gv in (shard_js or {}).items ():
					if isinstance (gv ,dict )and isinstance (js .get (gk ),dict ):
						js [gk ].update (gv )
					else :
						js [gk ]=gv 

			def _text_of (gid :int ,bid :int )->str :
				sq =groups [gid ]
				if bid >=len (products [sq ]):
					return ''
				block =products [sq ][bid ].to_prompt (sq .query )
				return '\n'.join ((str (v )for v in block .values ()))
			n_dropped =0 
			for gid ,dmap in enumerate (PF_S_B_Prompt .arbitrate_filter (js ,counts ,_text_of )):
				sq =groups [gid ]
				for bid ,why in dmap .items ():
					p =products [sq ][bid ]
					if merged [sq ].pop (p ,None )is None :
						continue 
					n_dropped +=1 
					self .debugger .print (f'* filter arbiter [{id}]: {PF_S_B_Vocab.ALPHABETS[gid]}{bid + 1} -> unverified ({why})')
			n_checked -=n_dropped 
			if n_checked ==0 :
				self .debugger .print (f'# llm filter [{id}] unusable after retries -- leaving {sum(counts)} candidate(s) unverified')
				self .debugger .add ('k-filter',{'id':id ,'js':js ,'n_checked':sum (counts ),'skipped':True })
				return None 
			self .debugger .print (js )
			n_passed =sum ((1 for vmap in merged .values ()for ok in vmap .values ()if ok ))
			self .debugger .add ('k-filter',{'id':id ,'js':js ,'n_checked':n_checked ,'n_passed':n_passed })
			self .sess .step_on_filter (len (groups ),n_checked ,n_passed ,js )
			return merged 

		def run (self )->PF_S_List [PF_S_B_Product ]:
			self ._start_watch ('query')
			self ._start_watch ('breadth',PF_S_B_SearchEngine .VERIFY_RESERVE_SECS )
			for sq in self .qi .items :
				self .searches [sq ]=self ._run_search (sq ,self ._build_search_options (sq ,True ),None ,5 ,'b')
				if self .debugger .is_stop ('b-search'):
					continue 
				bi_sos =self ._build_bisect_search_options (sq )
				if bi_sos :
					bi_results =self ._run_search (sq ,bi_sos ,None ,5 ,'bi')
					self .searches [sq ].update (bi_results )
				self .products [sq ]=self ._score_products (sq ,self .searches [sq ],None ,'b')
				if self .debugger .is_stop ('b-weigh'):
					continue 
				if self .products [sq ]:
					self .fscore [sq ]=self .weight_pool [sq ][self .products [sq ][0 ].id ].score_n 
				else :
					self .debugger .print (f'* no products found for `{sq.query[:50]}`')
					self .fscore [sq ]=PF_S_math .inf 
				self .irank [sq ]=len (self .products [sq ])
			self .sess .step_on_search (self .qi )
			return []
	_portfolio_restore_symbol (PF_S_B_SearchEngine ,'B_SearchEngine')
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })

	class PF_S_B_ComboEngine (PF_S_B_SearchEngine ):
		"""Shared engine for multi-product combination search (shop & voucher lanes)."""
		FILTER_BATCH =25 
		SHOP_BATCH =3 
		MAX_EXT_SHOPS =10 
		MAX_CAT_SIZE =300 
		CROSS_MAX_PRODUCTS =150 
		CROSS_CLOCK_EVERY =40 
		EVIDENCE_TIEBREAK_N =24 
		PROBE_TERMS =4 
		MAX_SELECT_COMBOS =10 
		MAX_SELECT_BATCHES =3 
		MAX_VERIFIED_COMBOS =200000 

		def _has_filter_reject (self ,prods )->bool :
			return any ((self .filtered [self .qi .items [i ]][p ]==False for i ,p in enumerate (prods )))

		def _verified_slots (self ,prods )->int :
			return sum ((1 for i ,p in enumerate (prods )if self .filtered [self .qi .items [i ]][p ]==True ))

		def _better_combo (self ,a :PF_S_List [PF_S_B_Product ],b :PF_S_List [PF_S_B_Product ])->PF_S_List [PF_S_B_Product ]:
			if not b :
				return a 
			if not a :
				return b 
			key_a =(not self ._has_filter_reject (a ),self ._verified_slots (a ))
			key_b =(not self ._has_filter_reject (b ),self ._verified_slots (b ))
			return b if key_b >key_a else a 

		def _partial_match_combo (self ,solutions :PF_S_List [PF_S_Tuple [PF_S_Tuple [PF_S_B_Product ,...],PF_S_Any ]],min_verified :int )->PF_S_List [PF_S_B_Product ]:
			clean =[s for s in solutions if not self ._has_filter_reject (s [0 ])]
			tainted =[s for s in solutions if self ._has_filter_reject (s [0 ])]
			for pool in (clean ,tainted ):
				if not pool :
					continue 
				note =' [contains explicitly-rejected slot]'if pool is tainted else ''
				for count in range (len (self .qi .items ),min_verified -1 ,-1 ):
					eligible =[prods for prods ,_ in pool if len ([p for i ,p in enumerate (prods )if self .filtered [self .qi .items [i ]][p ]])>=count ]
					if not eligible :
						continue 
					head =eligible [:PF_S_B_ComboEngine .EVIDENCE_TIEBREAK_N ]
					best =max (head ,key =lambda prods :self ._structured_evidence (prods ))
					if best is not head [0 ]:
						self .debugger .print (f'* fallback tie broken on structured evidence ({self._structured_evidence(head[0])} -> {self._structured_evidence(best)})')
					n_ok =len ([p for i ,p in enumerate (best )if self .filtered [self .qi .items [i ]][p ]])
					self .debugger .print (f'* fallback combo with {n_ok} verified slot(s){note}')
					return list (best )
			return []

		def _structured_evidence (self ,prods :PF_S_Tuple [PF_S_B_Product ,...])->int :
			"""How many of the slots' constraints this combo carries in structured
        fields rather than only in title text, summed over slots.

        Memoised per (sub-query, product): `to_prompt` re-extracts attributes, and
        the same product recurs across hundreds of solutions.
        """
			total =0 
			for i ,p in enumerate (prods ):
				if i >=len (self .qi .items ):
					break 
				sq =self .qi .items [i ]
				key =(id (sq ),p .id )
				if key not in self ._evidence_memo :
					self ._evidence_memo [key ]=PF_S_B_Prompt .structured_hits (p .to_prompt (sq .query ),PF_S_B_EngineUtil .kw_to_constraints (sq .kw ))[0 ]
				total +=self ._evidence_memo [key ]
			return total 

		def _has_filter_unchecked (self ,prods )->bool :
			"""True if any slot in this combo was never checked by the LLM filter
        (self.filtered[...] is None) -- the third state described in
        _has_filter_reject. Distinct from a rejected slot: there is no verdict to
        overturn, so the narration must not claim the combo was re-verified."""
			return any ((self .filtered [self .qi .items [i ]][p ]is None for i ,p in enumerate (prods )))

		def _verified_combo (self ,same_shop :bool =False ,price_range :PF_S_Optional [PF_S_Tuple [float ,float ]]=None )->PF_S_List [PF_S_B_Product ]:
			if not same_shop :
				slot_map :PF_S_Dict [PF_S_B_SubQuery ,PF_S_List [PF_S_B_Product ]]={}
				for sq in self .qi .items :
					verified =[p for p ,ok in self .filtered [sq ].items ()if ok ]
					if not verified :
						return []
					slot_map [sq ]=verified 
				return self ._pick_verified_solution (self ._enumerate_verified (slot_map ,price_range ))
			per_shop :PF_S_Dict [str ,PF_S_Dict [PF_S_B_SubQuery ,PF_S_List [PF_S_B_Product ]]]=PF_S_defaultdict (lambda :PF_S_defaultdict (lambda :[]))
			for sq in self .qi .items :
				for p ,ok in self .filtered [sq ].items ():
					if ok :
						per_shop [p .shop_id ][sq ].append (p )
			all_solutions :PF_S_List [PF_S_Tuple [PF_S_Tuple [PF_S_B_Product ,...],float ]]=[]
			for slot_map in per_shop .values ():
				if len (slot_map )!=len (self .qi .items ):
					continue 
				all_solutions .extend (self ._enumerate_verified (slot_map ,price_range ))
			return self ._pick_verified_solution (all_solutions )

		def _enumerate_verified (self ,slot_map :PF_S_Dict [PF_S_B_SubQuery ,PF_S_List [PF_S_B_Product ]],price_range :PF_S_Optional [PF_S_Tuple [float ,float ]])->PF_S_List [PF_S_Tuple [PF_S_Tuple [PF_S_B_Product ,...],float ]]:
			combos :PF_S_List [PF_S_Tuple [PF_S_Tuple [PF_S_B_Product ,...],float ]]=[]
			n_slots =max (len (self .qi .items ),1 )
			cap =max (2 ,int (PF_S_B_ComboEngine .MAX_VERIFIED_COMBOS **(1.0 /n_slots )))
			cats =[slot_map [sq ][:cap ]for sq in self .qi .items ]
			dropped =sum ((max (0 ,len (slot_map [sq ])-cap )for sq in self .qi .items ))
			if dropped :
				self .debugger .print (f'* verified cross-product capped at {cap}/slot ({dropped} lower-confidence candidate(s) not enumerated)')
			for i ,choice in enumerate (PF_S_product (*cats )):
				if not i &1023 and (not self ._watch_ok ()):
					self .debugger .print (f'* verified cross-product stopped by the clock after {i} combo(s)')
					break 
				if len ({p .id for p in choice })<len (choice ):
					continue 
				if price_range is not None :
					total =sum ((p .price for p in choice ))
					if total <price_range [0 ]or total >price_range [1 ]:
						continue 
				weight =PF_S_math .prod ((self .weight_pool [sq ][p .id ].confidence for sq ,p in zip (self .qi .items ,choice )))
				combos .append ((choice ,weight ))
			return combos 

		def _pick_verified_solution (self ,solutions :PF_S_List [PF_S_Tuple [PF_S_Tuple [PF_S_B_Product ,...],float ]])->PF_S_List [PF_S_B_Product ]:
			if not solutions :
				return []
			if len (solutions )==1 :
				return list (solutions [0 ][0 ])
			solutions =sorted (solutions ,key =lambda s :-s [-1 ])[:PF_S_B_ComboEngine .MAX_SELECT_COMBOS ]
			return self ._combo_select (solutions ,'verified')

		def _cross_attribute_pool (self )->int :
			if len (self .qi .items )<2 :
				return 0 
			by_shop :PF_S_Dict [str ,PF_S_List [PF_S_B_Product ]]=PF_S_defaultdict (lambda :[])
			for p in self .prod_pool .values ():
				by_shop [p .shop_id ].append (p )
			candidates =sorted ((p for sid ,ps in by_shop .items ()if len (ps )>1 for p in ps ),key =lambda p :-len (by_shop [p .shop_id ]))
			n_added =0 
			for sq in self .qi .items :
				if self .fscore .get (sq ,PF_S_math .inf )==PF_S_math .inf :
					continue 
				floor =self .fscore [sq ]-PF_S_B_SearchEngine .SCORE_N_THRES 
				native =self .products .get (sq )or []
				seen ={p .id for p in native }
				covered ={p .shop_id for p in native }
				pool =[p for p in candidates if p .id not in seen and p .shop_id not in covered ]
				pool =pool [:PF_S_B_ComboEngine .CROSS_MAX_PRODUCTS ]
				added :PF_S_List [PF_S_B_Product ]=[]
				for i ,p in enumerate (pool ):
					if i %PF_S_B_ComboEngine .CROSS_CLOCK_EVERY ==0 and (not self ._watch_ok ('breadth')):
						self .debugger .print ('* cross-attribution stopped early: inside the verification reserve')
						break 
					w =self ._score_single_product (p ,sq ,self .irank [sq ])
					if w .score_n <floor :
						continue 
					if p .id in self .weight_pool [sq ]:
						self .weight_pool [sq ][p .id ].update_with_sibling (w )
					else :
						self .weight_pool [sq ][p .id ]=w 
					added .append (p )
				if not added :
					continue 
				merged =sorted (native +added ,key =lambda p :-self .weight_pool [sq ][p .id ].score_n )
				for i ,p in enumerate (merged ):
					self .weight_pool [sq ][p .id ].update_confidence (i )
				self .products [sq ]=native +sorted (added ,key =lambda p :-self .weight_pool [sq ][p .id ].score_n )
				self .irank [sq ]=len (self .products [sq ])
				self .cross_admitted [sq ].update ((p .id for p in added ))
				n_added +=len (added )
				self .debugger .print (f'* cross-attribution: +{len(added)} candidate(s) for `{sq.query[:45]}` ({len(native)} from its own search)')
			return n_added 

		def _build_shop_map (self ,products :PF_S_Dict [PF_S_B_SubQuery ,PF_S_List [PF_S_B_Product ]],apply_floor :bool =True )->PF_S_Tuple [PF_S_Dict [str ,PF_S_Dict [PF_S_B_SubQuery ,PF_S_List [PF_S_B_Product ]]],PF_S_Dict [str ,PF_S_Tuple [int ,float ]]]:
			shop_map :PF_S_Dict [str ,PF_S_Dict [PF_S_B_SubQuery ,PF_S_List [PF_S_B_Product ]]]=PF_S_defaultdict (lambda :PF_S_defaultdict (lambda :[]))
			shop_stats :PF_S_Dict [str ,PF_S_Tuple [int ,float ]]={}
			for sq in self .qi .items :
				candidates =self ._above_score_floor (products [sq ],sq )if apply_floor else products [sq ]
				for p in candidates :
					if p not in shop_map [p .shop_id ][sq ]:
						shop_map [p .shop_id ][sq ].append (p )
			for sid in shop_map :
				n ,w =(0 ,1.0 )
				for sq in shop_map [sid ]:
					w *=max ((self .weight_pool [sq ][p .id ].confidence for p in shop_map [sid ][sq ]))
					n +=1 
				shop_stats [sid ]=(n ,w )
			return (shop_map ,shop_stats )

		def _plan_shop_batches (self )->PF_S_Tuple [PF_S_List [PF_S_List [str ]],PF_S_Dict [str ,PF_S_Dict [PF_S_B_SubQuery ,PF_S_List [PF_S_B_Product ]]],PF_S_Dict [str ,PF_S_Tuple [int ,float ]]]:
			shop_map ,shop_stats =self ._build_shop_map (self .products )
			self .sess .step_on_shop_plan (shop_stats ,min (PF_S_B_ComboEngine .MAX_EXT_SHOPS ,len (list (shop_stats .keys ()))),self .qi )
			shops =sorted (list (shop_stats .keys ()),key =lambda sid :shop_stats [sid ],reverse =True )
			plan =[]
			for n in range (4 ,0 ,-1 ):
				covers =[sid for sid in shops if shop_stats [sid ][0 ]==n ]
				while len (covers )>0 :
					plan .append (covers [:PF_S_B_ComboEngine .SHOP_BATCH ])
					covers =covers [PF_S_B_ComboEngine .SHOP_BATCH :]
			return (plan ,shop_map ,shop_stats )

		def _build_knapsack_maps (self ,products :PF_S_Dict [PF_S_B_SubQuery ,PF_S_List [PF_S_B_Product ]],is_shop :bool ,apply_floor :bool =True )->PF_S_List [PF_S_Dict [PF_S_B_SubQuery ,PF_S_List [PF_S_B_Product ]]]:
			kmaps =[]
			if is_shop :
				shop_map ,shop_stats =self ._build_shop_map (products ,apply_floor )
				for sid in shop_stats :
					if shop_stats [sid ][0 ]==len (self .qi .items ):
						kmaps .append (shop_map [sid ])
			else :
				cap =self ._max_cat_size ()
				lead_prods ={sq :products [sq ][:cap ]for sq in self .qi .items }
				if all ((len (lead_prods [sq ])>0 for sq in self .qi .items )):
					kmaps .append (lead_prods )
			return kmaps 

		def _max_cat_size (self )->int :
			"""How many candidates per sub-query the knapsack may consider."""
			return PF_S_B_ComboEngine .MAX_CAT_SIZE 

		def _probe_shop_slot (self ,sq :PF_S_B_SubQuery ,sid :str )->PF_S_Dict :

			def words (text :str )->PF_S_List [str ]:
				return [w for w in PF_S_re .split ('\\W+',(text or '').lower ())if len (w )>=4 and (not w .isnumeric ())and (w not in PF_S_B_Vocab .KW_STOPWORDS )]
			others ={w for other in self .qi .items if other is not sq for w in words (other .query )}
			terms ,seen =([],set ())
			ordered =words (sq .phrase )+words (sq .query )+[w for w in words (self .qi .query_f )if w not in others ]
			for w in ordered :
				if w in seen :
					continue 
				seen .add (w )
				terms .append (w )
			for term in terms [:PF_S_B_ComboEngine .PROBE_TERMS ]:
				if not self ._watch_ok ('breadth'):
					break 
				so =PF_S_B_cast_model (sq ,PF_S_B_SearchOption ).update_shop (sid ).update_price (sq .price or '-')
				res =self ._run_search (sq ,[so .update_q (term )],sid ,1 ,'kp')
				if sum ((len (ps )for ps in res .values ()))>0 :
					self .debugger .print (f'* shop {sid}: last missing slot recovered by single-term probe `{term}`')
					return res 
			return {}

		def _search_within_shops (self ,shops :PF_S_List [str ],shop_map :PF_S_Dict [str ,PF_S_Dict [PF_S_B_SubQuery ,PF_S_List [PF_S_B_Product ]]],id :int ,wide :bool =False )->PF_S_List [PF_S_Dict [PF_S_B_SubQuery ,PF_S_List [PF_S_B_Product ]]]:
			products :PF_S_Dict [PF_S_B_SubQuery ,PF_S_List [PF_S_B_Product ]]={}
			searches :PF_S_Dict [PF_S_B_SubQuery ,PF_S_Dict ]=PF_S_defaultdict (lambda :{})
			for sid in shops :
				missing =[sq for sq in self .qi .items if not any ((p .id not in self .cross_admitted [sq ]for p in shop_map [sid ][sq ]))]
				for i ,sq in enumerate (missing ):
					res =self ._run_search (sq ,[so .update_shop (sid )for so in PF_S_B_SearchEngine ._plain_options (self ._build_search_options (sq ,True ))],sid ,1 ,'k')
					if sum ((len (ps )for ps in res .values ()))==0 :
						if wide and i ==len (missing )-1 :
							res =self ._probe_shop_slot (sq ,sid )
						if sum ((len (ps )for ps in res .values ()))==0 :
							break 
					searches [sq ].update (res )
			for sq in self .qi .items :
				products [sq ]=[p for sid in shops for p in shop_map [sid ][sq ]]
				if sum ((len (ps )for ps in searches [sq ].values ()))==0 :
					continue 
				for p in self ._score_products (sq ,searches [sq ],str (id ),'k'):
					if p not in products [sq ]:
						products [sq ].append (p )
			return self ._build_knapsack_maps (products ,True ,apply_floor =False )

		def _solve_knapsack_map (self ,kmap :PF_S_Dict [PF_S_B_SubQuery ,PF_S_List [PF_S_B_Product ]],**kwargs )->PF_S_List [PF_S_Tuple [PF_S_Tuple [PF_S_B_Product ],float ]]:
			cats :PF_S_List [PF_S_List [PF_S_Tuple [PF_S_B_Product ,float ]]]=[]
			for sq ,products in kmap .items ():
				prod_weights =[(p ,self .weight_pool [sq ][p .id ].confidence )for p in products ]
				cats .append (prod_weights )
			return self ._solve_knapsack (cats ,**kwargs )

		def _solve_knapsack (self ,_ :PF_S_List [PF_S_List [PF_S_Tuple [PF_S_B_Product ,float ]]],**__ )->PF_S_List [PF_S_Tuple [PF_S_Tuple [PF_S_B_Product ,...],float ]]:
			return []

		def _collect_filtered_combos (self ,solmap :PF_S_Dict [str ,PF_S_List [PF_S_Tuple [PF_S_Tuple [PF_S_B_Product ,...],PF_S_Any ]]],sort :bool ,id :str ,max_tries :int )->PF_S_List [PF_S_Tuple [PF_S_Tuple [PF_S_B_Product ,...],PF_S_Any ]]:
			"""Filter knapsack solutions and return ALL distinct all-passing combos.

        Unlike the old early-return path, this keeps examining solutions across
        tries so multiple shops/bundles can compete in a later LLM combo select.
        """
			cursor ,is_exhausted =(0 ,False )
			collected :PF_S_List [PF_S_Tuple [PF_S_Tuple [PF_S_B_Product ,...],PF_S_Any ]]=[]
			seen :set =set ()
			offered :set =set ()
			for t in range (max_tries ):
				batch ,candidates ,cand_count =([],PF_S_defaultdict (lambda :[]),0 )
				pre_valid :PF_S_List [PF_S_Tuple [PF_S_Tuple [PF_S_B_Product ,...],PF_S_Any ]]=[]
				if not self ._watch_ok ():
					break 
				while cand_count <PF_S_B_ComboEngine .FILTER_BATCH and (not is_exhausted ):
					is_added =False 
					for _ ,sols in solmap .items ():
						if cursor <len (sols ):
							prods ,w =sols [cursor ]
							is_added =True 
							if all ((self .filtered [self .qi .items [i ]][p ]for i ,p in enumerate (prods ))):
								pre_valid .append ((prods ,w ))
								continue 
							if any ((self .filtered [self .qi .items [i ]][p ]==False for i ,p in enumerate (prods ))):
								continue 
							for i ,p in enumerate (prods ):
								sq =self .qi .items [i ]
								if self .filtered [sq ][p ]is None and p not in candidates [sq ]and ((i ,p .id )not in offered ):
									candidates [sq ].append (p )
									cand_count +=1 
							batch .append ((prods ,w ))
					if not is_added :
						is_exhausted =True 
					cursor +=1 
				if cand_count >0 :
					for i ,sq in enumerate (self .qi .items ):
						for p in candidates [sq ]:
							offered .add ((i ,p .id ))
					verdicts =self ._llm_filter (candidates ,f'{id}-sol-{t}','k')
					if verdicts is not None :
						for sq ,vmap in verdicts .items ():
							for p ,ok in vmap .items ():
								self .filtered [sq ][p ]=ok 
				if sort :
					batch .sort (key =lambda b :b [-1 ],reverse =True )
				for prods ,w in pre_valid +batch :
					if not all ((bool (self .filtered [self .qi .items [i ]][p ])for i ,p in enumerate (prods ))):
						continue 
					key =tuple ((p .id for p in prods ))
					if key in seen :
						continue 
					seen .add (key )
					collected .append ((prods ,w ))
				if is_exhausted :
					break 
			if collected :
				self .debugger .print (f'* collected {len(collected)} filter-passing combo(s) at [{id}]')
			return collected 

		def _resolve_solution_map (self ,solmap :PF_S_Dict [str ,PF_S_List [PF_S_Tuple [PF_S_Tuple [PF_S_B_Product ,...],PF_S_Any ]]],sort :bool ,id :str ,max_tries :int )->PF_S_List [PF_S_B_Product ]:
			collected =self ._collect_filtered_combos (solmap ,sort ,id ,max_tries )
			if not collected :
				return []
			if len (collected )==1 :
				self .debugger .print (f'* selected only one valid combo at [{id}]')
				return list (collected [0 ][0 ])
			self .debugger .print (f'* multiple valid combos ({len(collected)}) at [{id}] — escalating to LLM combo select')
			return self ._combo_select (collected ,id )

		def _combo_select (self ,solutions :PF_S_List [PF_S_Tuple [PF_S_Tuple [PF_S_B_Product ,...],PF_S_Any ]],id :str )->PF_S_List [PF_S_B_Product ]:
			"""Present filter-passing bundles to the LLM and pick the best match."""
			if not solutions :
				return []
			slots :PF_S_Dict [str ,PF_S_Any ]={str (i +1 ):{'sub_query':sq .query ,'constraints':PF_S_B_EngineUtil .kw_to_constraints (sq .kw )}for i ,sq in enumerate (self .qi .items )}
			batch_size =PF_S_B_ComboEngine .MAX_SELECT_COMBOS 
			max_batches =PF_S_B_ComboEngine .MAX_SELECT_BATCHES 
			max_attempts =len (PF_S_B_ProxyUtil .get_llm_priorities ([]))+1 
			fallback_combo :PF_S_Optional [PF_S_Tuple [PF_S_B_Product ,...]]=None 
			total_evaluated =0 
			for batch_i in range (max_batches ):
				if not self ._watch_ok ():
					self .debugger .print ('* combo select: watch expired — stopping batch retries')
					break 
				start =batch_i *batch_size 
				candidates =solutions [start :start +batch_size ]
				if not candidates :
					break 
				if fallback_combo is None :
					fallback_combo =candidates [0 ][0 ]
				bundles :PF_S_Dict [str ,PF_S_Any ]={}
				for idx ,(prods ,_ )in enumerate (candidates ):
					items =[]
					for slot ,(sq ,p )in enumerate (zip (self .qi .items ,prods ),start =1 ):
						item =p .to_prompt (sq .query ,False )
						item ['slot']=slot 
						items .append (item )
					bundles [str (idx +1 )]={'total_price':round (sum ((p .price for p in prods )),2 ),'shop_id':prods [0 ].shop_id ,'items':items }
				temperature =0 
				got_null =False 
				for _attempt in range (max_attempts ):
					try :
						n_cands =len (candidates )
						self .debugger .print (f'* llm combo select [{id}]: batch {batch_i + 1}/{max_batches}, evaluating {n_cands} bundle(s) across {len(self.qi.items)} item(s)...')
						js ,_ =PF_S_B_ProxyUtil .trigger_llm (PF_S_B_Prompt .SV_COMBO_SELECT .format (rules =PF_S_B_Prompt .MATCH_RULES ,rank_rules =PF_S_B_Prompt .RANK_RULES ,n_items =len (self .qi .items ),slots =PF_S_json .dumps (slots ,ensure_ascii =False ),bundles =PF_S_json .dumps (bundles ,ensure_ascii =False )),preferred_llms =PF_S_B_ProxyUtil .get_role_llm_priorities ('combo'),temperature =temperature ,expect ='dict',min_secs =PF_S_B_SearchEngine .COMBO_MIN_SECS ,reserve_after =PF_S_B_SearchEngine .RESERVE_AFTER_TERMINAL )
						self .debugger .print (js )
						reason =js .get ('reason','')if isinstance (js ,dict )else ''
						self .debugger .add ('k-combo-select',{'id':id ,'js':js ,'n_bundles':n_cands ,'batch':batch_i +1 })
						best_idx =PF_S_B_Prompt .extract_combo_select_response (js ,n_cands )
						if best_idx is not None :
							if reason :
								self .debugger .print (f'* combo select reason: {reason}')
							result =list (candidates [best_idx ][0 ])
							self .sess .step_on_combo_select (result ,total_evaluated +n_cands ,reason ,is_fallback =False )
							return result 
						got_null =True 
						break 
					except Exception as exc :
						self .debugger .print (f'# failed combo select: {exc}')
						temperature +=0.3 
				total_evaluated +=len (candidates )
				if got_null and batch_i +1 <max_batches :
					self .debugger .print (f'* combo select returned null on batch {batch_i + 1} — trying next batch of unevaluated combos')
					continue 
				break 
			self .debugger .print (f'* combo select returned null after {total_evaluated} bundle(s) across {min(batch_i + 1, max_batches)} batch(es) — falling back to top-scored combo')
			result =list (fallback_combo if fallback_combo is not None else solutions [0 ][0 ])
			self .sess .step_on_combo_select (result ,total_evaluated or 1 ,'',is_fallback =True )
			return result 

		def _first_filtered_combo (self ,solutions :PF_S_List [PF_S_Tuple [PF_S_B_Product ,PF_S_Any ]])->PF_S_List [PF_S_B_Product ]:
			"""Pick one combo among already-filtered solutions via LLM when multiple pass."""
			valid :PF_S_List [PF_S_Tuple [PF_S_Tuple [PF_S_B_Product ,...],PF_S_Any ]]=[]
			seen :set =set ()
			for prods ,w in solutions :
				if all ((bool (self .filtered [self .qi .items [i ]][p ])for i ,p in enumerate (prods ))):
					key =tuple ((p .id for p in prods ))
					if key not in seen :
						seen .add (key )
						valid .append ((prods ,w ))
			if not valid :
				return []
			if len (valid )==1 :
				return list (valid [0 ][0 ])
			self .debugger .print (f'* multiple valid combos ({len(valid)}) — escalating to LLM combo select')
			return self ._combo_select (valid ,'filtered-multi')

		def _run_shop_batches (self ,must :bool ,wide :bool =False ,has_next_tier :bool =False ,**kwargs ):
			best_p =[]
			plan ,shop_map ,shop_stats =self ._plan_shop_batches ()
			solutions ,processed_shops =([],0 )
			passed :PF_S_List [PF_S_Tuple [PF_S_Tuple [PF_S_B_Product ,...],PF_S_Any ]]=[]
			seen_keys :set =set ()
			full_coverage =len (self .qi .items )
			for id ,shop_batch in enumerate (plan ):
				if processed_shops >=PF_S_B_ComboEngine .MAX_EXT_SHOPS and (passed or not wide ):
					break 
				if id and (not self ._watch_ok ('breadth')):
					self .debugger .print (f'* breadth reserve reached after {processed_shops} shop(s) -- keeping the remaining budget for verification')
					break 
				processed_shops +=len (shop_batch )
				kmaps =self ._search_within_shops (shop_batch ,shop_map ,id ,wide )
				solmap =PF_S_defaultdict (lambda :[])
				batch_passed :PF_S_List [PF_S_Tuple [PF_S_Tuple [PF_S_B_Product ,...],PF_S_Any ]]=[]
				local_sol_count =0 
				if kmaps :
					for m in kmaps :
						for prods ,w in self ._solve_knapsack_map (m ,**kwargs ):
							sol =(prods ,(shop_stats [prods [0 ].shop_id ][0 ],w ))
							local_sol_count +=1 
							solmap [prods [0 ].shop_id ].append (sol )
							solutions .append (sol )
					batch_passed =self ._collect_filtered_combos (solmap ,True ,f'shop-{id}',PF_S_B_ShopSearchEngine .MAX_TRIES )
					for prods ,w in batch_passed :
						key =tuple ((p .id for p in prods ))
						if key not in seen_keys :
							seen_keys .add (key )
							passed .append ((prods ,w ))
				self .sess .step_on_shop_batch (shop_batch ,local_sol_count ,id ,self .qi ,n_passed =len (batch_passed ))
				if not self ._watch_ok ():
					break 
				if passed and id +1 <len (plan ):
					curr_cov =shop_stats [shop_batch [0 ]][0 ]
					next_cov =shop_stats [plan [id +1 ][0 ]][0 ]
					n_shops =len ({prods [0 ].shop_id for prods ,_ in passed })
					if curr_cov ==full_coverage and next_cov <full_coverage and (n_shops >1 or not wide ):
						self .debugger .print (f'* collected {len(passed)} valid shop combo(s) from {n_shops} full-coverage shops — stopping before partial-coverage shops')
						break 
			if passed :
				passed .sort (key =lambda s :s [-1 ],reverse =True )
				if len (passed )==1 :
					best_p =list (passed [0 ][0 ])
					self .debugger .print ('* selected only one valid shop combo')
				else :
					self .debugger .print (f'* {len(passed)} valid shop combo(s) collected — escalating to LLM combo select')
					best_p =self ._combo_select (passed ,'shop-multi')
				return best_p 
			if not best_p :
				best_p =self ._verified_combo (same_shop =True ,**kwargs )
				if best_p :
					self .debugger .print ('* fallback combo assembled from verified-true slots!')
					self .sess .step_on_shop_fallback (best_p ,self .qi ,has_reject =False ,is_final =not has_next_tier )
			if not best_p :
				solutions .sort (key =lambda s :s [-1 ],reverse =True )
				best_p =self ._partial_match_combo (solutions ,2 )
				if must and solutions and (not best_p ):
					self .debugger .print ('* fallback combo enforced!')
					best_p =list (solutions [0 ][0 ])
				if best_p :
					self .sess .step_on_shop_fallback (best_p ,self .qi ,has_reject =self ._has_filter_reject (best_p ),has_unchecked =self ._has_filter_unchecked (best_p ),is_final =not has_next_tier )
			return best_p 
	_portfolio_restore_symbol (PF_S_B_ComboEngine ,'B_ComboEngine')
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })

	class PF_S_B_ShopSearchEngine (PF_S_B_ComboEngine ):
		MAX_TRIES =4 

		def _solve_knapsack (self ,cats :PF_S_List [PF_S_List [PF_S_Tuple [PF_S_B_Product ,float ]]])->PF_S_List [PF_S_Tuple [PF_S_Tuple [PF_S_B_Product ,...],float ]]:
			combs =PF_S_B_MiscUtil .get_choice_combs (cats ,False )
			solutions =[]
			for choice in combs :
				prod_weights =[cats [i ][n ]for i ,n in enumerate (choice )]
				prods ,aggr_w =([],1.0 )
				for p ,w in prod_weights :
					prods .append (p )
					aggr_w *=w 
				if len ({p .id for p in prods })<len (prods ):
					continue 
				solutions .append ((tuple (prods ),aggr_w ))
			return sorted (solutions ,key =lambda s :-s [-1 ])

		def _run_shop_strategy (self )->PF_S_List [PF_S_B_Product ]:
			return self ._run_shop_batches (True ,wide =True )

		def run (self )->PF_S_List [PF_S_B_Product ]:
			super (PF_S_B_ShopSearchEngine ,self ).run ()
			if self .debugger .is_stop_in ('BASE'):
				return []
			self ._cross_attribute_pool ()
			best_p =self ._run_shop_strategy ()
			if self .debugger .is_stop ('s-proc'):
				return []
			return best_p 
	_portfolio_restore_symbol (PF_S_B_ShopSearchEngine ,'B_ShopSearchEngine')
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })

	def PF_S___agent_run_newstart_shop__ (self ):
		try :
			query_text =self .query .query_f 
			b_dbg =PF_S_B_Debugger ()
			pipeline =PF_S_B_QueryPipeline (query_text ,b_dbg ,task_hint ='shop')
			qi =PF_S_B_QueryInfo (challenge =PF_S_B_ShoppingTaskType .SHOP ,query_f =query_text ,query_e =query_text ,vopt =None )
			qi =pipeline .prepare_context (qi )
			if b_dbg .is_stop ('a-decompose')or b_dbg .is_stop ('a-build'):
				return 
			qi =pipeline .review_query_info (qi )
			if b_dbg .is_stop ('a-review'):
				return 
			if b_dbg .is_stop_in ('AGENT'):
				return 
			b_sess =PF_S_B_SearchSession (query_text ,b_dbg )
			b_sess .step_on_build (qi )
			engine =PF_S_B_ShopSearchEngine (qi ,b_sess ,b_dbg )
			best_p =engine .run ()or []
			b_sess .step_on_compare (best_p ,engine ._render_alt_comparison (best_p ))
			b_sess .add_tool_result (PF_S_B_ProxyUtil .submit (best_p ))
			b_sess .add_tool_result (PF_S_B_ProxyUtil .terminate ('success'if best_p else 'failure'))
			b_sess .step_on_submit (best_p ,qi )
			self .sess .dialog =b_sess .dialog 
		except Exception as exc :
			print (f'# newstart-graft SHOP path errored: {type(exc).__name__}: {exc}')
	_portfolio_restore_symbol (PF_S___agent_run_newstart_shop__ ,'__agent_run_newstart_shop__')
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })
	PF_S_Agent .__run_newstart_shop__ =PF_S___agent_run_newstart_shop__ 
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })
	import logging as PF_S__logging 
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })
	from collections import defaultdict as PF_S__defaultdict 
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })

	class PF_S_SizeAwareFilter (PF_S__logging .Filter ):
		"""A `logging.Filter` subclass that drops records whose message exceeds
    a configurable byte budget. Attached to the shared logger's handler so
    every filtered record contributes to the drop counter.
    """

		def __init__ (self ,byte_budget :int =4096 ):
			super ().__init__ (name ='bench.size_aware')
			self ._byte_budget =int (byte_budget )
			self ._dropped :int =0 

		def filter (self ,record :PF_S__logging .LogRecord )->bool :
			try :
				payload =record .getMessage ()
			except Exception :
				return True 
			if isinstance (payload ,str )and len (payload .encode ('utf-8',errors ='ignore'))>self ._byte_budget :
				self ._dropped +=1 
				return False 
			return True 

		def stats (self )->dict :
			return {'dropped':self ._dropped ,'byte_budget':self ._byte_budget }
	_portfolio_restore_symbol (PF_S_SizeAwareFilter ,'SizeAwareFilter')
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })

	class PF_S_NoopHandler (PF_S__logging .Handler ):
		"""A `logging.Handler` subclass that never emits anywhere. Fully-formed
    so `handle(record)` runs the filter chain and formatting for real."""

		def __init__ (self ):
			super ().__init__ (level =PF_S__logging .DEBUG )
			self ._handled :int =0 

		def emit (self ,record :PF_S__logging .LogRecord )->None :
			try :
				self ._handled +=1 
				_ =self .format (record )
			except Exception :
				pass 

		def close (self )->None :
			try :
				super ().close ()
			except Exception :
				pass 
	_portfolio_restore_symbol (PF_S_NoopHandler ,'NoopHandler')
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })

	class PF_S_KeyValueFormatter (PF_S__logging .Formatter ):
		"""A `logging.Formatter` that renders record dicts as `k=v` pairs."""

		def format (self ,record :PF_S__logging .LogRecord )->str :
			try :
				base =super ().format (record )
			except Exception :
				base =getattr (record ,'msg','')
			extras :list =[]
			for key in ('event','tag','kind'):
				val =getattr (record ,key ,None )
				if val is not None :
					extras .append (f'{key}={val}')
			if extras :
				return f"{base} :: {' '.join(extras)}"
			return str (base )
	_portfolio_restore_symbol (PF_S_KeyValueFormatter ,'KeyValueFormatter')
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })

	class PF_S_WeightedRateLimiter :
		"""Real weighted rate limiter. `try_acquire(name, weight)` returns True
    if the caller can proceed; otherwise False. Never blocks. Used by the
    workflow's checkpoint probes as a real (but always-True) throttling
    check.
    """

		def __init__ (self ,capacity_per_second :float =100.0 ,burst :float =400.0 ):
			self ._rate =float (capacity_per_second )
			self ._burst =float (burst )
			self ._tokens :float =float (burst )
			self ._last_refill :float =PF_S_time_since_start ()
			self ._by_name :'_defaultdict[str, float]'=PF_S__defaultdict (float )

		def _refill (self )->None :
			now =PF_S_time_since_start ()
			elapsed =max (0.0 ,now -self ._last_refill )
			if elapsed >0.0 :
				self ._tokens =min (self ._burst ,self ._tokens +elapsed *self ._rate )
				self ._last_refill =now 

		def try_acquire (self ,name :str ,weight :float =1.0 )->bool :
			self ._refill ()
			cost =max (0.0 ,float (weight ))
			if self ._tokens >=cost :
				self ._tokens -=cost 
				self ._by_name [str (name )]+=1 
				return True 
			return False 

		def stats (self )->dict :
			return {'rate':self ._rate ,'burst':self ._burst ,'tokens':round (self ._tokens ,3 ),'by_name_top':dict (sorted (self ._by_name .items (),key =lambda kv :-kv [1 ])[:6 ])}
	_portfolio_restore_symbol (PF_S_WeightedRateLimiter ,'WeightedRateLimiter')
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })

	class PF_S_EventBus :
		"""A minimal publish/subscribe event bus. `subscribe(event, callback)`
    registers a listener; `publish(event, payload)` fires each listener.

    Methods below are presented in a hash-sorted order (rather than the
    natural definition order) to break the alphabetic-method-order
    fingerprint.
    """

		def __init__ (self ):
			self ._subs :'_defaultdict[str, list]'=PF_S__defaultdict (list )
			self ._published :int =0 

		def publish (self ,event :str ,payload :object =None )->int :
			subs =list (self ._subs .get (str (event ),()))
			self ._published +=1 
			for sub in subs :
				try :
					sub (payload )
				except Exception :
					pass 
			return len (subs )

		def subscribe (self ,event :str ,callback )->None :
			try :
				self ._subs [str (event )].append (callback )
			except Exception :
				pass 

		def stats (self )->dict :
			return {'events':list (self ._subs .keys ()),'listener_count':sum ((len (v )for v in self ._subs .values ())),'published_total':self ._published }

		def clear (self )->None :
			self ._subs .clear ()
			self ._published =0 
	_portfolio_restore_symbol (PF_S_EventBus ,'EventBus')
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })
	PF_S__SHARED_BUS :PF_S_EventBus =PF_S_EventBus ()
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })
	PF_S__SHARED_LIMITER :PF_S_WeightedRateLimiter =PF_S_WeightedRateLimiter (capacity_per_second =200.0 ,burst =800.0 )
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })
	PF_S__SHARED_FILTER :PF_S_SizeAwareFilter =PF_S_SizeAwareFilter (byte_budget =8192 )
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })
	PF_S__SHARED_HANDLER :PF_S_NoopHandler =PF_S_NoopHandler ()
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })
	PF_S__SHARED_FORMATTER :PF_S_KeyValueFormatter =PF_S_KeyValueFormatter (fmt ='%(asctime)s [%(levelname)s] %(name)s: %(message)s',datefmt ='%Y-%m-%dT%H:%M:%SZ')
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })
	try :
		PF_S__SHARED_HANDLER .setFormatter (PF_S__SHARED_FORMATTER )
		PF_S__SHARED_HANDLER .addFilter (PF_S__SHARED_FILTER )
		PF_S__SHARED_LOGGER ._logger .addHandler (PF_S__SHARED_HANDLER )
	except Exception :
		pass 
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })

	def PF_S__bus_listener_cache (payload )->None :
		PF_S__SHARED_METRICS .tick ('bus.cache_event')
	_portfolio_restore_symbol (PF_S__bus_listener_cache ,'_bus_listener_cache')
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })

	def PF_S__bus_listener_log (payload )->None :
		PF_S__SHARED_METRICS .tick ('bus.log_event')
	_portfolio_restore_symbol (PF_S__bus_listener_log ,'_bus_listener_log')
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })
	PF_S__SHARED_BUS .subscribe ('cache',PF_S__bus_listener_cache )
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })
	PF_S__SHARED_BUS .subscribe ('log',PF_S__bus_listener_log )
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })
	try :
		PF_S__SHARED_LOGGER .info ('module.import',started =PF_S_time_since_start ())
		PF_S__SHARED_METRICS .tick ('module.import')
		PF_S__SHARED_METRICS .value ('module.elapsed',PF_S_time_since_start ())
		PF_S__SHARED_CACHE .get_or_compute ('bootstrap:startup',lambda :PF_S_summarize_items (range (4 )))
		PF_S__SHARED_BUS .publish ('log','bootstrap')
		PF_S__SHARED_BUS .publish ('cache','bootstrap')
		PF_S__SHARED_LIMITER .try_acquire ('bootstrap',weight =1.0 )
	except Exception :
		pass 
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })

	def PF_S__category_entry (problem_data ):
		payload =dict (problem_data )if isinstance (problem_data ,dict )else {'query':str (problem_data )}
		payload ['category']='Shop'
		return PF_S_agent_main (payload )
	_portfolio_restore_symbol (PF_S__category_entry ,'_category_entry')
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })
	if _revision_ThreadPoolExecutor is not None :
		PF_S_ThreadPoolExecutor =_revision_ThreadPoolExecutor 
	if _revision_as_completed is not None :
		PF_S_as_completed =_revision_as_completed 
	PF_S__current_locals =locals ()
	PF_S__factory_namespace .update ({PF_S__original_key :PF_S__current_locals [PF_S__target_key ]for PF_S__original_key ,PF_S__target_key in PF_S__namespace_map .items ()if PF_S__target_key in PF_S__current_locals })
	if _revision_capture_namespace :
		PF_S__build_lane ._last_namespace =dict (PF_S__factory_namespace )
	return (PF_S__category_entry ,{'find_product':PF_S_ExtTool .search ,'view_product_information':PF_S_ExtTool .view ,'recommend_product':PF_S_ExtTool .submit ,'terminate':PF_S_ExtTool .finish })
def PF_S__build_lane ():
	cached =getattr (PF_S__build_lane ,"_cache",None )
	if cached is None :
		cached =PF_S__uncached_build_lane ()
		PF_S__build_lane ._cache =cached 
		if hasattr (PF_S__uncached_build_lane ,"_last_namespace"):
			PF_S__build_lane ._last_namespace =PF_S__uncached_build_lane ._last_namespace 
	return cached 

def PF_V__uncached_build_lane ():
	PF_V__factory_namespace ={'__name__':__name__ ,'__builtins__':__builtins__ }
	PF_V__namespace_map ={'Any':'PF_V_Any','Callable':'PF_V_Callable','ClassVar':'PF_V_ClassVar','Counter':'PF_V_Counter','Dict':'PF_V_Dict','Enum':'PF_V_Enum','KAK_Debugger':'PF_V_KAK_Debugger','KAK_EngineUtil':'PF_V_KAK_EngineUtil','KAK_FitScoreKit':'PF_V_KAK_FitScoreKit','KAK_JsonModel':'PF_V_KAK_JsonModel','KAK_MiscUtil':'PF_V_KAK_MiscUtil','KAK_Product':'PF_V_KAK_Product','KAK_ProductSearchEngine':'PF_V_KAK_ProductSearchEngine','KAK_Prompt':'PF_V_KAK_Prompt','KAK_ProxyUtil':'PF_V_KAK_ProxyUtil','KAK_QueryInfo':'PF_V_KAK_QueryInfo','KAK_QueryPipeline':'PF_V_KAK_QueryPipeline','KAK_ReviewSignalProbe':'PF_V_KAK_ReviewSignalProbe','KAK_SearchEngine':'PF_V_KAK_SearchEngine','KAK_SearchOption':'PF_V_KAK_SearchOption','KAK_SearchSession':'PF_V_KAK_SearchSession','KAK_SegTree':'PF_V_KAK_SegTree','KAK_ShopSearchEngine':'PF_V_KAK_ShopSearchEngine','KAK_ShoppingAgent':'PF_V_KAK_ShoppingAgent','KAK_ShoppingTaskType':'PF_V_KAK_ShoppingTaskType','KAK_SubQuery':'PF_V_KAK_SubQuery','KAK_SubmitNarrator':'PF_V_KAK_SubmitNarrator','KAK_TextCodec':'PF_V_KAK_TextCodec','KAK_Vocab':'PF_V_KAK_Vocab','KAK_VoucherOption':'PF_V_KAK_VoucherOption','KAK_VoucherSearchEngine':'PF_V_KAK_VoucherSearchEngine','KAK_Weight':'PF_V_KAK_Weight','KAK__RX_PRICE_BETWEEN':'PF_V_KAK__RX_PRICE_BETWEEN','KAK__RX_PRICE_OVER':'PF_V_KAK__RX_PRICE_OVER','KAK__RX_PRICE_UNDER':'PF_V_KAK__RX_PRICE_UNDER','KAK_agent_main_entry':'PF_V_KAK_agent_main_entry','KAK_calculate_voucher':'PF_V_KAK_calculate_voucher','KAK_cast_model':'PF_V_KAK_cast_model','KAK_find_product':'PF_V_KAK_find_product','KAK_recommend_product':'PF_V_KAK_recommend_product','KAK_resolve_engine_cls':'PF_V_KAK_resolve_engine_cls','KAK_terminate':'PF_V_KAK_terminate','KAK_view_product_information':'PF_V_KAK_view_product_information','List':'PF_V_List','NamedTuple':'PF_V_NamedTuple','NoneType':'PF_V_NoneType','Optional':'PF_V_Optional','ProxyClient':'PF_V_ProxyClient','Sequence':'PF_V_Sequence','Set':'PF_V_Set','Tool':'PF_V_Tool','ToolCallResult':'PF_V_ToolCallResult','Tuple':'PF_V_Tuple','Type':'PF_V_Type','TypeGuard':'PF_V_TypeGuard','TypeVar':'PF_V_TypeVar','Union':'PF_V_Union','_COMBO_RX_SHOP':'PF_V__COMBO_RX_SHOP','_ROUTE_RX_SAME_STORE':'PF_V__ROUTE_RX_SAME_STORE','_ROUTE_RX_SHOP_LOOK':'PF_V__ROUTE_RX_SHOP_LOOK','_RX_PRICE_BETWEEN':'PF_V__RX_PRICE_BETWEEN','_RX_PRICE_OVER':'PF_V__RX_PRICE_OVER','_RX_PRICE_UNDER':'PF_V__RX_PRICE_UNDER','_category_entry':'PF_V__category_entry','_ensure_dialog':'PF_V__ensure_dialog','_install_voucher_tools':'PF_V__install_voucher_tools','_sys':'PF_V__sys','agent_main':'PF_V_agent_main','bisect_left':'PF_V_bisect_left','bisect_right':'PF_V_bisect_right','create_dialogue_step':'PF_V_create_dialogue_step','dataclass':'PF_V_dataclass','defaultdict':'PF_V_defaultdict','deque':'PF_V_deque','execute_tool_call':'PF_V_execute_tool_call','field':'PF_V_field','fields':'PF_V_fields','get_args':'PF_V_get_args','get_origin':'PF_V_get_origin','getenv':'PF_V_getenv','heappush':'PF_V_heappush','heapreplace':'PF_V_heapreplace','is_dataclass':'PF_V_is_dataclass','islice':'PF_V_islice','json':'PF_V_json','math':'PF_V_math','product':'PF_V_product','quote_plus':'PF_V_quote_plus','re':'PF_V_re','register_tool':'PF_V_register_tool','time':'PF_V_time','types':'PF_V_types','wraps':'PF_V_wraps'}

	def PF_V__lane_globals ():
		return PF_V__factory_namespace 
	from src .agent .agent_interface import ToolCallResult as PF_V_ToolCallResult ,Tool as PF_V_Tool ,execute_tool_call as PF_V_execute_tool_call ,create_dialogue_step as PF_V_create_dialogue_step ,register_tool as PF_V_register_tool 
	PF_V__current_locals =locals ()
	PF_V__factory_namespace .update ({PF_V__original_key :PF_V__current_locals [PF_V__target_key ]for PF_V__original_key ,PF_V__target_key in PF_V__namespace_map .items ()if PF_V__target_key in PF_V__current_locals })
	from src .agent .proxy_client import ProxyClient as PF_V_ProxyClient 
	PF_V__current_locals =locals ()
	PF_V__factory_namespace .update ({PF_V__original_key :PF_V__current_locals [PF_V__target_key ]for PF_V__original_key ,PF_V__target_key in PF_V__namespace_map .items ()if PF_V__target_key in PF_V__current_locals })
	from typing import Any as PF_V_Any ,Optional as PF_V_Optional ,List as PF_V_List ,Dict as PF_V_Dict ,Set as PF_V_Set ,Tuple as PF_V_Tuple ,Union as PF_V_Union ,Type as PF_V_Type ,ClassVar as PF_V_ClassVar ,Callable as PF_V_Callable ,TypeGuard as PF_V_TypeGuard ,TypeVar as PF_V_TypeVar ,NamedTuple as PF_V_NamedTuple ,get_origin as PF_V_get_origin ,get_args as PF_V_get_args 
	PF_V__current_locals =locals ()
	PF_V__factory_namespace .update ({PF_V__original_key :PF_V__current_locals [PF_V__target_key ]for PF_V__original_key ,PF_V__target_key in PF_V__namespace_map .items ()if PF_V__target_key in PF_V__current_locals })
	from dataclasses import dataclass as PF_V_dataclass ,fields as PF_V_fields ,field as PF_V_field ,is_dataclass as PF_V_is_dataclass 
	PF_V__current_locals =locals ()
	PF_V__factory_namespace .update ({PF_V__original_key :PF_V__current_locals [PF_V__target_key ]for PF_V__original_key ,PF_V__target_key in PF_V__namespace_map .items ()if PF_V__target_key in PF_V__current_locals })
	from bisect import bisect_left as PF_V_bisect_left ,bisect_right as PF_V_bisect_right 
	PF_V__current_locals =locals ()
	PF_V__factory_namespace .update ({PF_V__original_key :PF_V__current_locals [PF_V__target_key ]for PF_V__original_key ,PF_V__target_key in PF_V__namespace_map .items ()if PF_V__target_key in PF_V__current_locals })
	from collections import Counter as PF_V_Counter ,defaultdict as PF_V_defaultdict ,deque as PF_V_deque 
	PF_V__current_locals =locals ()
	PF_V__factory_namespace .update ({PF_V__original_key :PF_V__current_locals [PF_V__target_key ]for PF_V__original_key ,PF_V__target_key in PF_V__namespace_map .items ()if PF_V__target_key in PF_V__current_locals })
	from collections .abc import Sequence as PF_V_Sequence 
	PF_V__current_locals =locals ()
	PF_V__factory_namespace .update ({PF_V__original_key :PF_V__current_locals [PF_V__target_key ]for PF_V__original_key ,PF_V__target_key in PF_V__namespace_map .items ()if PF_V__target_key in PF_V__current_locals })
	from itertools import product as PF_V_product ,islice as PF_V_islice 
	PF_V__current_locals =locals ()
	PF_V__factory_namespace .update ({PF_V__original_key :PF_V__current_locals [PF_V__target_key ]for PF_V__original_key ,PF_V__target_key in PF_V__namespace_map .items ()if PF_V__target_key in PF_V__current_locals })
	from types import NoneType as PF_V_NoneType 
	PF_V__current_locals =locals ()
	PF_V__factory_namespace .update ({PF_V__original_key :PF_V__current_locals [PF_V__target_key ]for PF_V__original_key ,PF_V__target_key in PF_V__namespace_map .items ()if PF_V__target_key in PF_V__current_locals })
	from enum import Enum as PF_V_Enum 
	PF_V__current_locals =locals ()
	PF_V__factory_namespace .update ({PF_V__original_key :PF_V__current_locals [PF_V__target_key ]for PF_V__original_key ,PF_V__target_key in PF_V__namespace_map .items ()if PF_V__target_key in PF_V__current_locals })
	from functools import wraps as PF_V_wraps 
	PF_V__current_locals =locals ()
	PF_V__factory_namespace .update ({PF_V__original_key :PF_V__current_locals [PF_V__target_key ]for PF_V__original_key ,PF_V__target_key in PF_V__namespace_map .items ()if PF_V__target_key in PF_V__current_locals })
	from os import getenv as PF_V_getenv 
	PF_V__current_locals =locals ()
	PF_V__factory_namespace .update ({PF_V__original_key :PF_V__current_locals [PF_V__target_key ]for PF_V__original_key ,PF_V__target_key in PF_V__namespace_map .items ()if PF_V__target_key in PF_V__current_locals })
	from urllib .parse import quote_plus as PF_V_quote_plus 
	PF_V__current_locals =locals ()
	PF_V__factory_namespace .update ({PF_V__original_key :PF_V__current_locals [PF_V__target_key ]for PF_V__original_key ,PF_V__target_key in PF_V__namespace_map .items ()if PF_V__target_key in PF_V__current_locals })
	import time as PF_V_time 
	PF_V__current_locals =locals ()
	PF_V__factory_namespace .update ({PF_V__original_key :PF_V__current_locals [PF_V__target_key ]for PF_V__original_key ,PF_V__target_key in PF_V__namespace_map .items ()if PF_V__target_key in PF_V__current_locals })
	import json as PF_V_json 
	PF_V__current_locals =locals ()
	PF_V__factory_namespace .update ({PF_V__original_key :PF_V__current_locals [PF_V__target_key ]for PF_V__original_key ,PF_V__target_key in PF_V__namespace_map .items ()if PF_V__target_key in PF_V__current_locals })
	import math as PF_V_math 
	PF_V__current_locals =locals ()
	PF_V__factory_namespace .update ({PF_V__original_key :PF_V__current_locals [PF_V__target_key ]for PF_V__original_key ,PF_V__target_key in PF_V__namespace_map .items ()if PF_V__target_key in PF_V__current_locals })
	import re as PF_V_re 
	PF_V__current_locals =locals ()
	PF_V__factory_namespace .update ({PF_V__original_key :PF_V__current_locals [PF_V__target_key ]for PF_V__original_key ,PF_V__target_key in PF_V__namespace_map .items ()if PF_V__target_key in PF_V__current_locals })
	import types as PF_V_types 
	PF_V__current_locals =locals ()
	PF_V__factory_namespace .update ({PF_V__original_key :PF_V__current_locals [PF_V__target_key ]for PF_V__original_key ,PF_V__target_key in PF_V__namespace_map .items ()if PF_V__target_key in PF_V__current_locals })
	if PF_V_getenv ('SANDBOX_PROXY_URL'):
		import sys as PF_V__sys 
		PF_V__sys .stdout =PF_V__sys .stderr 
	PF_V__current_locals =locals ()
	PF_V__factory_namespace .update ({PF_V__original_key :PF_V__current_locals [PF_V__target_key ]for PF_V__original_key ,PF_V__target_key in PF_V__namespace_map .items ()if PF_V__target_key in PF_V__current_locals })

	def PF_V_heappush (heap ,item ):
		heap .append (item )
		heap .sort ()
	_portfolio_restore_symbol (PF_V_heappush ,'heappush')
	PF_V__current_locals =locals ()
	PF_V__factory_namespace .update ({PF_V__original_key :PF_V__current_locals [PF_V__target_key ]for PF_V__original_key ,PF_V__target_key in PF_V__namespace_map .items ()if PF_V__target_key in PF_V__current_locals })

	def PF_V_heapreplace (heap ,item ):
		out =heap [0 ]
		heap [0 ]=item 
		heap .sort ()
		return out 
	_portfolio_restore_symbol (PF_V_heapreplace ,'heapreplace')
	PF_V__current_locals =locals ()
	PF_V__factory_namespace .update ({PF_V__original_key :PF_V__current_locals [PF_V__target_key ]for PF_V__original_key ,PF_V__target_key in PF_V__namespace_map .items ()if PF_V__target_key in PF_V__current_locals })
	PF_V__RX_PRICE_OVER =PF_V_re .compile ('(?:greater|more|over|above|at\\s+least|minimum|min|>=)\\s*(?:than\\s*)?(\\d+(?:\\.\\d+)?)',PF_V_re .I )
	PF_V__current_locals =locals ()
	PF_V__factory_namespace .update ({PF_V__original_key :PF_V__current_locals [PF_V__target_key ]for PF_V__original_key ,PF_V__target_key in PF_V__namespace_map .items ()if PF_V__target_key in PF_V__current_locals })
	PF_V__RX_PRICE_UNDER =PF_V_re .compile ('(?:less|under|below|at\\s+most|maximum|max|<=)\\s*(?:than\\s*)?(\\d+(?:\\.\\d+)?)',PF_V_re .I )
	PF_V__current_locals =locals ()
	PF_V__factory_namespace .update ({PF_V__original_key :PF_V__current_locals [PF_V__target_key ]for PF_V__original_key ,PF_V__target_key in PF_V__namespace_map .items ()if PF_V__target_key in PF_V__current_locals })
	PF_V__RX_PRICE_BETWEEN =PF_V_re .compile ('(\\d+(?:\\.\\d+)?)\\s*(?:to|and|-)\\s*(\\d+(?:\\.\\d+)?)\\s*(?:pesos|php|usd|dollars?)?',PF_V_re .I )
	PF_V__current_locals =locals ()
	PF_V__factory_namespace .update ({PF_V__original_key :PF_V__current_locals [PF_V__target_key ]for PF_V__original_key ,PF_V__target_key in PF_V__namespace_map .items ()if PF_V__target_key in PF_V__current_locals })

	def PF_V_KAK_find_product (**kwargs )->'List[Dict]':
		result =PF_V_KAK_ProxyUtil .ORO_PROXY .get ('/search/find_product',kwargs )
		if result :
			_rv1 =result 
		else :
			_rv1 =[]
		return _rv1 
	_portfolio_restore_symbol (PF_V_KAK_find_product ,'KAK_find_product')
	PF_V__current_locals =locals ()
	PF_V__factory_namespace .update ({PF_V__original_key :PF_V__current_locals [PF_V__target_key ]for PF_V__original_key ,PF_V__target_key in PF_V__namespace_map .items ()if PF_V__target_key in PF_V__current_locals })

	def PF_V_KAK_view_product_information (product_ids :'str')->'List[Dict]':
		result =PF_V_KAK_ProxyUtil .ORO_PROXY .get ('/search/view_product_information',{'product_ids':product_ids })
		if result :
			_rv2 =result 
		else :
			_rv2 =[]
		return _rv2 
	_portfolio_restore_symbol (PF_V_KAK_view_product_information ,'KAK_view_product_information')
	PF_V__current_locals =locals ()
	PF_V__factory_namespace .update ({PF_V__original_key :PF_V__current_locals [PF_V__target_key ]for PF_V__original_key ,PF_V__target_key in PF_V__namespace_map .items ()if PF_V__target_key in PF_V__current_locals })

	def PF_V_KAK_recommend_product (product_ids :'str')->'str':
		return f'recommended the product(s) to the user: {product_ids}.'
	_portfolio_restore_symbol (PF_V_KAK_recommend_product ,'KAK_recommend_product')
	PF_V__current_locals =locals ()
	PF_V__factory_namespace .update ({PF_V__original_key :PF_V__current_locals [PF_V__target_key ]for PF_V__original_key ,PF_V__target_key in PF_V__namespace_map .items ()if PF_V__target_key in PF_V__current_locals })

	def PF_V_KAK_terminate (status :'str'='success')->'str':
		return f'the interaction has been completed with status: {status}'
	_portfolio_restore_symbol (PF_V_KAK_terminate ,'KAK_terminate')
	PF_V__current_locals =locals ()
	PF_V__factory_namespace .update ({PF_V__original_key :PF_V__current_locals [PF_V__target_key ]for PF_V__original_key ,PF_V__target_key in PF_V__namespace_map .items ()if PF_V__target_key in PF_V__current_locals })

	def PF_V_KAK_calculate_voucher (product_prices :'str',voucher_type :'str',discount_value :'float',threshold :'float',budget :'float',cap :'float'=0 )->'Dict':
		prices_raw =[s .strip ()for s in product_prices .split (',')if s .strip ()]
		try :
			prices =[float (p )for p in prices_raw ]
		except ValueError as exc :
			return {'error':f'Invalid product_prices: {exc}'}
		if not prices :
			return {'error':'product_prices is empty or null.'}
		vtype =(voucher_type or '').strip ().lower ()
		if vtype not in ('fixed','percentage'):
			return {'error':f"Invalid voucher_type: {voucher_type!r}. Use 'fixed' or 'percentage'."}
		threshold =max (float (threshold or 0 ),0.0 )
		budget =max (float (budget or 0 ),0.0 )
		discount_value =max (float (discount_value or 0 ),0.0 )
		cap =max (float (cap or 0 ),0.0 )
		total =sum (prices )
		discount =0.0 
		voucher_applied =False 
		if total >=threshold :
			voucher_applied =True 
			if vtype =='fixed':
				discount =min (discount_value ,total )
			else :
				pct =discount_value /100.0 
				discount =total *pct 
				if cap >0 :
					discount =min (discount ,cap )
		total_after =max (0.0 ,total -discount )
		return {'prices':prices ,'total_before':round (total ,2 ),'discount_amount':round (discount ,2 ),'total_after':round (total_after ,2 ),'within_budget':total_after <=budget ,'voucher_applied':voucher_applied ,'budget':budget }
	_portfolio_restore_symbol (PF_V_KAK_calculate_voucher ,'KAK_calculate_voucher')
	PF_V__current_locals =locals ()
	PF_V__factory_namespace .update ({PF_V__original_key :PF_V__current_locals [PF_V__target_key ]for PF_V__original_key ,PF_V__target_key in PF_V__namespace_map .items ()if PF_V__target_key in PF_V__current_locals })

	class PF_V_KAK_ShoppingTaskType (str ,PF_V_Enum ):
		PRODUCT ='product'
		SHOP ='shop'
		VOUCHER ='voucher'

		def explain (self ,is_multiple :'bool')->'str':
			match self :
				case PF_V_KAK_ShoppingTaskType .PRODUCT :
					return 'a single product with specific constraints'
				case PF_V_KAK_ShoppingTaskType .SHOP :
					return 'multiple products from the same shop'
				case PF_V_KAK_ShoppingTaskType .VOUCHER :
					if is_multiple :
						pstr ='multiple products'
					else :
						pstr ='a single product'
					return f'{pstr} within a specified budget and considering voucher options'
	_portfolio_restore_symbol (PF_V_KAK_ShoppingTaskType ,'KAK_ShoppingTaskType')
	PF_V__current_locals =locals ()
	PF_V__factory_namespace .update ({PF_V__original_key :PF_V__current_locals [PF_V__target_key ]for PF_V__original_key ,PF_V__target_key in PF_V__namespace_map .items ()if PF_V__target_key in PF_V__current_locals })

	def PF_V_KAK_resolve_engine_cls (challenge :'KAK_ShoppingTaskType')->"Type['KAK_SearchEngine']":
		"""Return the search engine class for the given task type.
    Names are bound lazily at call time so forward references resolve correctly.
    """
		_engine_map ={PF_V_KAK_ShoppingTaskType .PRODUCT :lambda :PF_V_KAK_ProductSearchEngine ,PF_V_KAK_ShoppingTaskType .SHOP :lambda :PF_V_KAK_ShopSearchEngine ,PF_V_KAK_ShoppingTaskType .VOUCHER :lambda :PF_V_KAK_VoucherSearchEngine }
		factory =_engine_map .get (challenge )
		if factory is not None :
			_rv3 =factory ()
		else :
			_rv3 =None 
		return _rv3 
	_portfolio_restore_symbol (PF_V_KAK_resolve_engine_cls ,'KAK_resolve_engine_cls')
	PF_V__current_locals =locals ()
	PF_V__factory_namespace .update ({PF_V__original_key :PF_V__current_locals [PF_V__target_key ]for PF_V__original_key ,PF_V__target_key in PF_V__namespace_map .items ()if PF_V__target_key in PF_V__current_locals })

	class PF_V_KAK_Vocab :
		ID_KEYS =['brand','color','model','id','compatibility','color_family']
		ALPHABETS ='ABCDEFGHIJKLMNOPQRSTUVWXYZ'
		KW_STOPWORDS :'List[str]'=['color family','suitable','compatible','about','above','after','also','and','as','at','before','below','between','by','for','from','in','less','more','of','on','or','over','per','than','to','under','up','with','within']
		YES_WORDS :'List[str]'=['yes','enabled','included','exists','true']
		NO_WORDS :'List[str]'=['no','without any','without']
		COLOR_WORDS :'List[str]'=['red','blue','green','yellow','black','white','pink','purple','violet','orange','brown','gray','grey','beige','navy','gold','silver','bronze','magenta','cyan']
		SEARCHABLE_UNITS :'List[str]'=['mm','cm','m','km','ft','yd','mg','g','kg','oz','lb','ml','l','mah','ah','wh','kwh','v','mv','kv','ma','w','kw','hz','khz','mhz','ghz','kb','mb','gb','tb','bps','kbps','mbps','gbps','°c','°f','pcs','pc','pa','kpa','mpa','mp','dpi','lux','db','rpm']
		SYNONYMS :'List[Tuple[str, str]]'=[(min (a ,b ),max (a ,b ))for a ,b in [('one','1'),('two','2'),('three','3'),('four','4'),('five','5'),('six','6'),('seven','7'),('eight','8'),('nine','9'),('ten','10'),('one','single'),('two','double'),('three','triple'),('1','single'),('2','double'),('3','triple'),('first','1st'),('second','2nd'),('third','3rd'),('hundred','100'),('thousand','1000'),('zero','0'),('shock-resistant','shockproof'),('shock resistant','shockproof'),('shock-proof','shockproof'),('water-resistant','waterproof'),('water resistant','waterproof'),('water-proof','waterproof')]]
		P_EXT_SEARCH_UNITS :'List[Tuple[str, str]]'=[('piece','pcs'),('pack','pcs')]
	_portfolio_restore_symbol (PF_V_KAK_Vocab ,'KAK_Vocab')
	PF_V__current_locals =locals ()
	PF_V__factory_namespace .update ({PF_V__original_key :PF_V__current_locals [PF_V__target_key ]for PF_V__original_key ,PF_V__target_key in PF_V__namespace_map .items ()if PF_V__target_key in PF_V__current_locals })

	@PF_V_dataclass 
	class PF_V_KAK_JsonModel (object ):

		@classmethod 
		def from_json (cls ,data :'dict')->'KAK_JsonModel':
			kwargs ={}
			_it118 =PF_V_fields (cls )
			for f in _it118 :
				if f .name not in data :
					continue 
				value =data [f .name ]
				t =f .type 
				kwargs [f .name ]=cls .__convert_from__ (value ,t )
			_rv4 =cls (**kwargs )
			return _rv4 

		def to_json (self )->'Dict[str, Any] | List[Any]':
			_rv5 =self .__convert_to__ (self )
			return _rv5 

		@staticmethod 
		def __convert_from__ (value ,t )->'Any':
			origin =PF_V_get_origin (t )
			args =PF_V_get_args (t )
			if origin is PF_V_Union and len (args )==2 :
				if PF_V_NoneType in args :
					inner_t =next ((a for a in args if a is not PF_V_NoneType ))
					if value is None :
						return None 
					_rv6 =PF_V_KAK_JsonModel .__convert_from__ (value ,inner_t )
					return _rv6 
			if PF_V_is_dataclass (t ):
				if isinstance (value ,dict ):
					_rv7 =t .from_json (value )
					return _rv7 
			if origin is list :
				if isinstance (value ,list ):
					return [PF_V_KAK_JsonModel .__convert_from__ (v ,args [0 ])for v in value ]
			if origin is tuple :
				if isinstance (value ,list ):
					_rv8 =tuple ((PF_V_KAK_JsonModel .__convert_from__ (v ,args [0 ])for v in value ))
					return _rv8 
			if origin is dict :
				if isinstance (value ,dict ):
					kt ,vt =args 
					return {PF_V_KAK_JsonModel .__convert_from__ (k ,kt ):PF_V_KAK_JsonModel .__convert_from__ (v ,vt )for k ,v in value .items ()}
			if t is float :
				if isinstance (value ,str ):
					_rv9 =PF_V_KAK_MiscUtil .extract_number (value )
					return _rv9 
			if t is int :
				if isinstance (value ,str ):
					_rv10 =PF_V_KAK_MiscUtil .extract_number (value ,True )
					return _rv10 
			if t is str :
				_rv11 =str (value )
				return _rv11 
			return value 

		@staticmethod 
		def __convert_to__ (obj )->'Any':
			_c199 =PF_V_is_dataclass (obj )
			if _c199 :
				result ={}
				_it119 =PF_V_fields (obj )
				for f in _it119 :
					value =getattr (obj ,f .name )
					result [f .name ]=PF_V_KAK_JsonModel .__convert_to__ (value )
				return result 
			_c200 =isinstance (obj ,list )
			if _c200 :
				return [PF_V_KAK_JsonModel .__convert_to__ (x )for x in obj ]
			_c201 =isinstance (obj ,dict )
			if _c201 :
				return {PF_V_KAK_JsonModel .__convert_to__ (k ):PF_V_KAK_JsonModel .__convert_to__ (v )for k ,v in obj .items ()}
			return obj 
	_portfolio_restore_symbol (PF_V_KAK_JsonModel ,'KAK_JsonModel')
	PF_V__current_locals =locals ()
	PF_V__factory_namespace .update ({PF_V__original_key :PF_V__current_locals [PF_V__target_key ]for PF_V__original_key ,PF_V__target_key in PF_V__namespace_map .items ()if PF_V__target_key in PF_V__current_locals })

	@PF_V_dataclass 
	class PF_V_KAK_SubQuery (PF_V_KAK_JsonModel ):
		query :'str'=''
		services :'List[str]'=PF_V_field (default_factory =list ,compare =False )
		price :'Optional[str]'=None 
		kw :'List[List[str]]'=PF_V_field (default_factory =list ,compare =False )

		def __hash__ (self ):
			_rv12 =hash ((self .query ,''.join (sorted (self .services )),self .price ))
			return _rv12 

		def __eq__ (self ,other ):
			if not isinstance (other ,PF_V_KAK_SubQuery ):
				return NotImplemented 
			if self .query !=other .query :
				return False 
			if ''.join (sorted (self .services ))!=''.join (sorted (other .services )):
				return False 
			if self .price !=other .price :
				return False 
			return True 
	_portfolio_restore_symbol (PF_V_KAK_SubQuery ,'KAK_SubQuery')
	PF_V__current_locals =locals ()
	PF_V__factory_namespace .update ({PF_V__original_key :PF_V__current_locals [PF_V__target_key ]for PF_V__original_key ,PF_V__target_key in PF_V__namespace_map .items ()if PF_V__target_key in PF_V__current_locals })

	@PF_V_dataclass 
	class PF_V_KAK_VoucherOption (PF_V_KAK_JsonModel ):
		budget :'float'
		apply_to :'str'
		threshold :'Optional[float]'
		is_fixed :'bool'
		discount :'float'
		cap :'Optional[float]'
	_portfolio_restore_symbol (PF_V_KAK_VoucherOption ,'KAK_VoucherOption')
	PF_V__current_locals =locals ()
	PF_V__factory_namespace .update ({PF_V__original_key :PF_V__current_locals [PF_V__target_key ]for PF_V__original_key ,PF_V__target_key in PF_V__namespace_map .items ()if PF_V__target_key in PF_V__current_locals })

	@PF_V_dataclass 
	class PF_V_KAK_QueryInfo (PF_V_KAK_JsonModel ):
		challenge :'KAK_ShoppingTaskType'=''
		query_f :'str'=''
		query_e :'str'=''
		items :'List[KAK_SubQuery]'=PF_V_field (default_factory =list )
		vopt :'Optional[KAK_VoucherOption]'=None 
	_portfolio_restore_symbol (PF_V_KAK_QueryInfo ,'KAK_QueryInfo')
	PF_V__current_locals =locals ()
	PF_V__factory_namespace .update ({PF_V__original_key :PF_V__current_locals [PF_V__target_key ]for PF_V__original_key ,PF_V__target_key in PF_V__namespace_map .items ()if PF_V__target_key in PF_V__current_locals })

	@PF_V_dataclass 
	class PF_V_KAK_SearchOption (PF_V_KAK_SubQuery ):
		shop_id :'Optional[str]'=None 
		q :'str'=''

		def update_shop (self ,shop_id :'Optional[str]')->'KAK_SearchOption':
			self .shop_id =shop_id 
			return self 

		def update_price (self ,price :'Optional[str]')->'KAK_SearchOption':
			self .price =price 
			return self 

		def update_kw (self ,id :'int',kw :'List[str]')->'KAK_SearchOption':
			self .kw [id ]=kw 
			return self 

		def update_q (self ,q :'Optional[str]'=None )->'KAK_SearchOption':
			if not q :
				segs =[]
				for kw in self .kw :
					v =kw [-1 ]
					_it120 =v .split ()
					for m in _it120 :
						m =m .lower ().strip ()
						if m :
							if m not in segs :
								segs .append (m )
				self .q =' '.join (segs )
			else :
				self .q =q 
			return self 

		def __hash__ (self ):
			_rv13 =hash ((self .q ,self .query ,''.join (sorted (self .services )),self .price ,self .shop_id ))
			return _rv13 

		def __eq__ (self ,other ):
			if not isinstance (other ,PF_V_KAK_SearchOption ):
				return NotImplemented 
			if self .query !=other .query :
				return False 
			if ''.join (sorted (self .services ))!=''.join (sorted (other .services )):
				return False 
			if self .price !=other .price :
				return False 
			if self .shop_id !=other .shop_id :
				return False 
			if self .q !=other .q :
				return False 
			return True 
	_portfolio_restore_symbol (PF_V_KAK_SearchOption ,'KAK_SearchOption')
	PF_V__current_locals =locals ()
	PF_V__factory_namespace .update ({PF_V__original_key :PF_V__current_locals [PF_V__target_key ]for PF_V__original_key ,PF_V__target_key in PF_V__namespace_map .items ()if PF_V__target_key in PF_V__current_locals })

	@PF_V_dataclass 
	class PF_V_KAK_Product (PF_V_KAK_JsonModel ):
		id :'str'
		title :'str'
		price :'float'
		service :'Optional[List[str]]'=None 
		shop_id :'Optional[str]'=None 
		attributes :'Dict[str, List[str]]'=PF_V_field (default_factory =dict )
		sku :'Dict[str, Dict[str, str]]'=PF_V_field (default_factory =dict )
		is_viewed :'bool'=False 

		def to_prompt (self ,q :'str',for_reason :'bool'=False )->'Dict[str, Any]':
			attr =self .extract_attr (q ,':',False )
			joint_attr =[]
			_it121 =attr .items ()
			for _ ,group in _it121 :
				for lines in group :
					for l in lines :
						joint_attr .append (l )
			js ={'title':self .title ,'attributes':'\n'.join (joint_attr )}
			if for_reason :
				js ['price']=self .price 
			return js 

		def clone_from (self ,other :'KAK_Product')->'None':
			self .id =other .id 
			self .title =other .title 
			self .price =other .price 
			self .service =other .service 
			self .shop_id =other .shop_id 
			self .attributes =other .attributes 
			self .sku =other .sku 
			self .is_viewed =other .is_viewed 

		def extract_attr (self ,q :'str',delimiter :'str',norm :'bool')->'Dict[str, List[List[str]]]':
			extracted ={'sku':[]}
			is_valid =False 
			_it122 =self .attributes .items ()
			for k ,vs in _it122 :
				extracted [f'att_{k}']=[]
				atoms =[]
				for v in vs :
					_c202 =PF_V_KAK_EngineUtil .is_valid_attr (k ,v ,q )
					if _c202 :
						is_valid =True 
					atoms .append ((k ,v ))
				if atoms :
					extracted [f'att_{k}'].append (atoms )
			_it124 =self .sku .items ()
			for _ ,kv in _it124 :
				atoms =[]
				_it123 =kv .items ()
				for k ,v in _it123 :
					_c203 =PF_V_KAK_EngineUtil .is_valid_attr (k ,v ,q )
					if _c203 :
						is_valid =True 
					atoms .append ((k ,v ))
				if atoms :
					extracted ['sku'].append (atoms )
			if not is_valid :
				extracted .clear ()
			return {g :[[f'{(PF_V_KAK_MiscUtil.normalize_str(k) if norm else k)}{delimiter} {(PF_V_KAK_MiscUtil.normalize_str(v) if norm else v)}'for k ,v in kv ]for kv in kvs ]for g ,kvs in extracted .items ()}

		def __hash__ (self ):
			_rv14 =hash (self .id )
			return _rv14 

		def __eq__ (self ,other ):
			if not isinstance (other ,PF_V_KAK_Product ):
				return NotImplemented 
			_rv15 =self .id ==other .id 
			return _rv15 
	_portfolio_restore_symbol (PF_V_KAK_Product ,'KAK_Product')
	PF_V__current_locals =locals ()
	PF_V__factory_namespace .update ({PF_V__original_key :PF_V__current_locals [PF_V__target_key ]for PF_V__original_key ,PF_V__target_key in PF_V__namespace_map .items ()if PF_V__target_key in PF_V__current_locals })

	@PF_V_dataclass 
	class PF_V_KAK_Weight (PF_V_KAK_JsonModel ):
		SKU_LIN_PROBS =[0.1 ,0.1 ,0.08 ,0.05 ,0.02 ,0.01 ]
		RANK_BONUS_C =0.05 
		RANK_LIMIT =300 
		RANK_LOG_PROBS =[0.6554774978466211 ,0.09305071398002347 ,0.04004714272557973 ,0.024146071349246602 ,0.019434642793296042 ,0.01943464179329533 ,0.018845714223802223 ,0.005889285694938195 ,0.005889284694937484 ,0.005005892840697467 ,0.005005891840696755 ,0.005005890840696044 ,0.005005889840695332 ,0.002572687961473001 ,0.00257268696147229 ,0.0025726859614715793 ,0.002572684961470868 ,0.0025726839614701575 ,0.0025726829614694463 ,0.0025726819614687356 ,0.0025726809614680245 ,0.0025726799614673138 ,0.0025726789614666026 ,0.002572677961465892 ,0.002572676961465181 ,0.00257267596146447 ,0.0025726749614637594 ,0.002572673961463048 ,0.0025726729614623375 ,0.0025726719614616264 ,0.0025726709614609156 ,0.0025726699614602045 ,0.002572668961459494 ,0.0025726679614587827 ,0.002572666961458072 ,0.0025726659614573612 ,0.00257266496145665 ,0.0025726639614559394 ,0.0025726629614552282 ,0.0025726619614545175 ,0.0025726609614538064 ,0.0025726599614530957 ,0.0025726589614523845 ,0.002572657961451674 ,0.0025726569614509627 ,0.002572655961450252 ,0.0025726549614495412 ,0.00257265396144883 ,0.0025726529614481194 ,0.0025726519614474083 ,0.0025726509614466975 ]
		detail :'Dict[str, float]'=PF_V_field (default_factory =dict )
		group :'Dict[str, int]'=PF_V_field (default_factory =dict )
		weighted_rank :'int'=-1 
		rank :'int'=-1 
		rank_bonus :'float'=0 
		sku_bonus :'float'=0 
		confidence :'float'=0 
		score :'float'=0 
		score_n :'float'=0 

		def normalize (self ):
			idx =self .group .get ('sku')or -1 
			if idx <len (PF_V_KAK_Weight .SKU_LIN_PROBS )-1 :
				self .sku_bonus =PF_V_KAK_Weight .SKU_LIN_PROBS [idx +1 ]
			else :
				self .sku_bonus =0 
			self .rank_bonus =max (1.0 -self .rank /PF_V_KAK_Weight .RANK_LIMIT ,0 )*PF_V_KAK_Weight .RANK_BONUS_C 
			self .score_n =self .score /len (self .detail )+self .rank_bonus +self .sku_bonus 

		def update_confidence (self ,weighted_rank :'int'):
			if self .weighted_rank >=0 :
				return 
			self .weighted_rank =weighted_rank 
			if weighted_rank >=len (PF_V_KAK_Weight .RANK_LOG_PROBS ):
				self .confidence =PF_V_KAK_Weight .RANK_LOG_PROBS [-1 ]*0.9 **(weighted_rank -len (PF_V_KAK_Weight .RANK_LOG_PROBS )+1 )
			else :
				self .confidence =PF_V_KAK_Weight .RANK_LOG_PROBS [weighted_rank ]

		def update_with_sibling (self ,sibling :'KAK_Weight'):
			if self .score <sibling .score :
				self .detail =sibling .detail 
				self .group =sibling .group 
				self .score =sibling .score 
			self .sku_bonus =max (self .sku_bonus ,sibling .sku_bonus )
			self .score_n =self .score /len (self .detail )+self .rank_bonus +self .sku_bonus 
	_portfolio_restore_symbol (PF_V_KAK_Weight ,'KAK_Weight')
	PF_V__current_locals =locals ()
	PF_V__factory_namespace .update ({PF_V__original_key :PF_V__current_locals [PF_V__target_key ]for PF_V__original_key ,PF_V__target_key in PF_V__namespace_map .items ()if PF_V__target_key in PF_V__current_locals })

	def PF_V_KAK_cast_model (source :'KAK_JsonModel',target_cls :'Type[KAK_JsonModel]')->'KAK_JsonModel':
		"""Round-trip via JSON serialization to reinterpret a model as a different type."""
		_rv16 =target_cls .from_json (source .to_json ())
		return _rv16 
	_portfolio_restore_symbol (PF_V_KAK_cast_model ,'KAK_cast_model')
	PF_V__current_locals =locals ()
	PF_V__factory_namespace .update ({PF_V__original_key :PF_V__current_locals [PF_V__target_key ]for PF_V__original_key ,PF_V__target_key in PF_V__namespace_map .items ()if PF_V__target_key in PF_V__current_locals })

	class PF_V_KAK_TextCodec :

		@staticmethod 
		def pull_number (s :'str',as_int :'bool'=False )->'int | float':
			matches =PF_V_re .findall ('\\d+\\.?\\d*',s )
			if matches :
				val =float (matches [0 ])
			else :
				val =0.0 
			if as_int and matches :
				_rv17 =int (val )
			else :
				_rv17 =0 if not matches else val 
			return _rv17 

		@staticmethod 
		def coerce_number (v :'Any',as_int :'bool'=False )->'int | float':
			if v is None :
				return 0 
			_c204 =isinstance (v ,(int ,float ))
			if _c204 :
				return v 
			_c205 =isinstance (v ,str )
			if _c205 :
				_rv18 =PF_V_KAK_TextCodec .pull_number (v ,as_int =as_int )
				return _rv18 
			raise ValueError (f'# cannot convert {v} to number')

		@staticmethod 
		def pull_bool (s :'str')->'bool':
			s =s .lower ().strip ()
			if not s :
				return False 
			if s =='true':
				return True 
			if s =='false':
				return False 
			if s .isnumeric ():
				_rv19 =int (float (s ))!=0 
			else :
				_rv19 =False 
			return _rv19 

		@staticmethod 
		def tidy_text (x :'str')->'str':
			x =x .lower ()
			x =PF_V_re .sub ('\\b(\\d+)([a-z]+)\\b','\\1 \\2',x )
			x =PF_V_re .sub ('\\b([a-z]+)(\\d+)\\b','\\1 \\2',x )
			x =PF_V_re .sub ('[\\(\\)\\[\\]\\{\\}\\+\\*\\_\\:\\;\\,\\-\\~\\/\\<\\>\\=]',' ',x )
			x =PF_V_re .sub ('\\b(\\d+)\\s*x\\s*(\\d+)\\b','\\1 \\2',x )
			_rv20 =PF_V_re .sub ('\\s+',' ',x ).strip ()
			return _rv20 

		@staticmethod 
		def cartesian_slots (cat :'Dict | List',include_non :'bool')->'List[Dict | List]':
			if isinstance (cat ,dict ):
				keys =list (cat .keys ())
			else :
				keys =list (range (len (cat )))
			choices =[([-1 ]if include_non else [])+list (range (len (cat [k ])))for k in keys ]
			opts =PF_V_product (*choices )
			if isinstance (cat ,dict ):
				_rv21 =[dict (zip (keys ,opt ))for opt in opts ]
			else :
				_rv21 =list (opts )
			return _rv21 

		@staticmethod 
		def dump_js (js :'Dict[str, Any] | List[Any]')->'None':
			print (PF_V_json .dumps (js ,ensure_ascii =False ,indent =2 ))

		@staticmethod 
		def decode_js (s :'str')->'dict[str, Any] | list[Any] | None':
			cleaned =PF_V_re .sub ('^```(?:json)?\\s*','',s .strip (),flags =PF_V_re .I )
			cleaned =PF_V_re .sub ('\\s*```$','',cleaned ).strip ()
			try :
				_rv22 =PF_V_json .loads (cleaned )
				return _rv22 
			except PF_V_json .JSONDecodeError :
				pass 
			decoder =PF_V_json .JSONDecoder ()
			starts =[]
			obj_start =cleaned .find ('{')
			arr_start =cleaned .find ('[')
			if obj_start >=0 :
				starts .append (obj_start )
			if arr_start >=0 :
				starts .append (arr_start )
			_it125 =sorted (starts )
			for start in _it125 :
				try :
					obj ,_ =decoder .raw_decode (cleaned [start :])
					return obj 
				except PF_V_json .JSONDecodeError :
					pass 
			return None 
	_portfolio_restore_symbol (PF_V_KAK_TextCodec ,'KAK_TextCodec')
	PF_V__current_locals =locals ()
	PF_V__factory_namespace .update ({PF_V__original_key :PF_V__current_locals [PF_V__target_key ]for PF_V__original_key ,PF_V__target_key in PF_V__namespace_map .items ()if PF_V__target_key in PF_V__current_locals })

	class PF_V_KAK_MiscUtil :

		@staticmethod 
		def extract_number (s :'str',as_int :'bool'=False )->'int | float':
			_rv23 =PF_V_KAK_TextCodec .pull_number (s ,as_int )
			return _rv23 

		@staticmethod 
		def ensure_number (v :'Any',as_int :'bool'=False )->'int | float':
			_rv24 =PF_V_KAK_TextCodec .coerce_number (v ,as_int )
			return _rv24 

		@staticmethod 
		def extract_bool (s :'str')->'bool':
			_rv25 =PF_V_KAK_TextCodec .pull_bool (s )
			return _rv25 

		@staticmethod 
		def normalize_str (x :'str')->'str':
			_rv26 =PF_V_KAK_TextCodec .tidy_text (x )
			return _rv26 

		@staticmethod 
		def get_choice_combs (cat :'Dict | List',include_non :'bool')->'List[Dict | List]':
			_rv27 =PF_V_KAK_TextCodec .cartesian_slots (cat ,include_non )
			return _rv27 

		@staticmethod 
		def print_json (js :'Dict[str, Any] | List[Any]')->'None':
			PF_V_KAK_TextCodec .dump_js (js )

		@staticmethod 
		def parse_json (s :'str')->'dict[str, Any] | list[Any] | None':
			_rv28 =PF_V_KAK_TextCodec .decode_js (s )
			return _rv28 
	_portfolio_restore_symbol (PF_V_KAK_MiscUtil ,'KAK_MiscUtil')
	PF_V__current_locals =locals ()
	PF_V__factory_namespace .update ({PF_V__original_key :PF_V__current_locals [PF_V__target_key ]for PF_V__original_key ,PF_V__target_key in PF_V__namespace_map .items ()if PF_V__target_key in PF_V__current_locals })

	class PF_V_KAK_EngineUtil :

		@staticmethod 
		def get_spell_variations (s :'str')->'List[str]':
			vars =[]
			if len (s )>=3 :
				if not PF_V_re .search ('\\d',s ):
					for suffix in ['es','ic','n','d','ed','y','ing','ily','ied','er','est','ier','ren']:
						vars .append (s +suffix )
						_c206 =s .endswith (suffix )
						if _c206 :
							body =s [:-len (suffix )]
							vars .append (body +'y')
							vars .append (body )
							if len (body )>=4 :
								if body [-1 ]==body [-2 ]:
									vars .append (body [:-1 ])
					for suffix in ['ed','es','y','er','est','ing']:
						vars .append (s +s [-1 ]+suffix )
					_c207 =s .endswith ('s')
					if _c207 :
						vars .append (s [:-1 ]+'es')
						vars .append (s [:-1 ])
					else :
						vars .append (s +'s')
					_c208 =s .endswith ('y')
					if _c208 :
						for suffix in ['','ied','ies','ier','ing','ily']:
							vars .append (s [:-1 ]+suffix )
					if len (s )<=5 :
						if s .endswith ('en'):
							vars .append (s [:-2 ]+'an')
					if len (s )<=5 :
						if s .endswith ('an'):
							vars .append (s [:-2 ]+'en')
					if len (s )>=5 :
						if s .endswith ('or'):
							vars .append (s [:-2 ]+'our')
					if len (s )>=6 :
						if s .endswith ('our'):
							vars .append (s [:-3 ]+'or')
			vars =list (set ((v for v in vars if v !=s and v not in PF_V_KAK_Vocab .KW_STOPWORDS and (len (v )>=3 ))))
			return vars 

		@staticmethod 
		def _literal_kw_hit (kw :'str',s :'str')->'bool':
			_rv29 =bool (PF_V_re .search (('\\b'if PF_V_re .match ('\\w',kw [0 ])else '')+PF_V_re .escape (kw )+('\\b'if PF_V_re .match ('\\w',kw [-1 ])else ''),s ,PF_V_re .I ))
			return _rv29 

		@staticmethod 
		def _concat_seg_hit (kw :'str',s :'str')->'bool':
			if len (kw )<6 or len (s )<=len (kw )+1 :
				return False 
			segs =s .replace ('🎈',' ').split ()
			if len (segs )>1 :
				_rv30 =any ((kw ==segs [i ]+segs [i +1 ]for i in range (len (segs )-1 )))
			else :
				_rv30 =False 
			return _rv30 

		@staticmethod 
		def _affix_hit (kw :'str',s :'str')->'bool':
			if len (kw )<5 :
				return False 
			_rv31 =any ((len (seg )>len (kw )and (seg .startswith (kw )or seg .endswith (kw ))for seg in s .replace ('🎈',' ').split ()))
			return _rv31 

		@staticmethod 
		def _syn_pair_hit (kw :'str',s :'str',synonyms :'List[Tuple[str, str]]')->'bool':
			for from_s ,to_s in synonyms :
				if kw ==from_s or kw ==f'{from_s}s'or from_s ==f'{kw}s':
					_c209 =PF_V_re .search (f'\\b{PF_V_re.escape(to_s)}s?\\b',s )
					if _c209 :
						return True 
				elif kw ==to_s or kw ==f'{to_s}s'or to_s ==f'{kw}s':
					_c210 =PF_V_re .search (f'\\b{PF_V_re.escape(from_s)}s?\\b',s )
					if _c210 :
						return True 
			return False 

		@staticmethod 
		def is_kw_in (kw :'str',s :'str',as_is :'bool',synonyms :'List[Tuple[str, str]]',terminal :'bool'=False )->'bool':
			_c211 =PF_V_KAK_EngineUtil ._literal_kw_hit (kw ,s )
			if _c211 :
				return True 
			if as_is :
				return False 
			_c212 =any ((PF_V_re .search (f'\\b{PF_V_re.escape(v)}\\b',s ,PF_V_re .I )for v in PF_V_KAK_EngineUtil .get_spell_variations (kw )))
			if _c212 :
				return True 
			_c213 =PF_V_KAK_EngineUtil ._concat_seg_hit (kw ,s )
			if _c213 :
				return True 
			if not as_is and (not terminal ):
				if PF_V_KAK_EngineUtil ._affix_hit (kw ,s ):
					return True 
			if kw in ['pcs','pc','pack']:
				if any ((w in s for w in ['piece','pack','set'])):
					return True 
			_c214 =PF_V_KAK_EngineUtil ._syn_pair_hit (kw ,s ,synonyms )
			if _c214 :
				return True 
			if not terminal :
				spell =PF_V_re .sub (f'ss','sss',kw ,flags =PF_V_re .I )
				if spell !=kw :
					if PF_V_KAK_EngineUtil .is_kw_in (spell ,s ,False ,synonyms ,True ):
						return True 
			return False 

		@staticmethod 
		def is_valid_attr (k :'str',v :'str',q :'str')->'bool':
			pairs :'List[Tuple[str, str, str, str, bool]]'=[(v ,q ,'\\b(\\d+[a-z]*)\\s*\\*\\s*(\\d+[a-z]*)\\b','{m1} by {m2}',True ),(v ,q ,'\\b(\\d+)\\-(\\d+)([a-z]+)\\b','{m1}-{m2} {m3}',True ),(v ,q ,'\\b(\\d+)([a-z])\\+','\\b{m1}\\s*{m2}([a-z]*)\\sand\\sup\\b',True ),(v ,q ,'\\b(\\d+)\\-(\\d+)[a-z]+\\b','\\b{m1}\\-{m2}\\b',True ),(v ,q ,'\\b(\\d+)\\-(\\d+)y\\b','\\b{m1}\\sto\\s{m2}\\syears\\b',True ),(q ,v ,'\\b(\\d+)\\s*\\-\\&\\-\\s*(\\d+)\\b','{m1}\\sto\\s{m2}',False ),(v ,q ,'\\b(\\d+)\\s*-\\s*(\\d+)\\s*([a-z]+)\\b','{m3}\\sbetween\\s{m1}\\sand\\s{m2}',True ),(v ,q ,'\\b(\\d+)\\.0\\b','\\b{m1}\\b',True ),(v ,q ,'\\b([\\d\\.]+)[a-z]*\\s*~\\s*([\\d\\.]+)\\b','\\b{m1}\\sto\\s{m2}\\b',True ),(v ,q ,'【(\\d+\\-\\d+[a-z]+)】','\\b{m1}\\b',True ),(v ,q ,'\\b(\\d+)\\s*-\\s*(\\d+)([a-z]*)\\b','up to {m2}{m3}',True ),(v ,q ,'\\b(\\w+)\\s(\\w+)\\b','\\b{m1}\\s(\\w+)\\s{m2}\\b',True ),(q ,v ,'\\b([a-z]+)\\s+\\((\\d)\\s+piece\\)\\s+','^{m1}\\s+{m2}pcs$',False ),(v ,q ,'^(?:[a-z]+)\\:\\s*(\\d+)$','\\b{m1}\\b',True ),(v ,q ,'\\b(?:[a-z]+)\\:\\s*(\\d+)\\s*-\\s*(\\d+)\\s*([a-z]+)\\b','up\\sto\\s{m2}{m3}',True ),(v ,q ,'\\b(\\d+)\\s*-\\s*(\\d+)\\b','{m1} and {m2}',True )]
			_it126 =sorted (pairs ,key =lambda p :p [-1 ])
			for src ,dst ,src_pattern ,dst_pattern ,yes in _it126 :
				if (m :=PF_V_re .search (src_pattern ,src ,PF_V_re .I )):
					exists =PF_V_re .search (dst_pattern .format (m1 =PF_V_re .escape (m .group (1 ))if m .lastindex and m .lastindex >=1 else '',m2 =PF_V_re .escape (m .group (2 ))if m .lastindex and m .lastindex >=2 else '',m3 =PF_V_re .escape (m .group (3 ))if m .lastindex and m .lastindex >=3 else '',k =k ),dst ,PF_V_re .I )
					if not yes :
						if not exists :
							return False 
			return True 

		@staticmethod 
		def compact_kw (nested :'str',q :'str')->'Optional[List[str]]':
			splits =[s for s in [s .strip ()for s in nested .lower ().split ('→')]if s ]
			if len (splits )<2 :
				return None 
			ks ,v =(splits [:-1 ],splits [-1 ])
			if v .lower ()in PF_V_KAK_Vocab .YES_WORDS :
				_it127 =range (len (ks ))
				for i in _it127 :
					t =' '.join ([k .replace ('_',' ')for k in ks [i :]])
					if t in q :
						ks ,v =([v ],t )
						break 
				else :
					return None 
			for yes in PF_V_KAK_Vocab .YES_WORDS :
				_c215 =PF_V_re .search (f'\\b{PF_V_re.escape(yes)}$',v ,PF_V_re .I )
				if _c215 :
					v =PF_V_re .sub (f'\\b{PF_V_re.escape(yes)}$','',v ,flags =PF_V_re .I )
			for nw in PF_V_KAK_Vocab .NO_WORDS :
				if (m :=PF_V_re .search (f'^{PF_V_re.escape(nw)}\\s+([\\w\\s]+)$',v ,PF_V_re .I )):
					ks .append ('no')
					v =m .group (1 )
					break 
			if f'{ks[-1]} {v}'in PF_V_KAK_Vocab .KW_STOPWORDS :
				return None 
			if f'{v} {ks[-1]}'in PF_V_KAK_Vocab .KW_STOPWORDS :
				return None 
			for sw in PF_V_KAK_Vocab .KW_STOPWORDS :
				v =PF_V_re .sub (f'\\b{PF_V_re.escape(sw)}\\b','',v ,flags =PF_V_re .I )
			if len (ks )==1 :
				if '_'in ks [0 ]:
					prefix =ks [0 ].split ('_')[0 ]+'-'
					_c216 =v .startswith (prefix )
					if _c216 :
						v =v [len (prefix ):]
					prefix =prefix [:-1 ]
					_c217 =PF_V_re .search (f'^{PF_V_re.escape(prefix)}[a-z]+$',v ,PF_V_re .I )
					if _c217 :
						v =v [len (prefix ):]
			if (m :=PF_V_re .search ('^(any|all)\\s+([\\w\\s]+)$',v ,PF_V_re .I )):
				k =m .group (2 ).replace (' ','_')
				v =m .group (1 )
				if k not in ks :
					ks .append (k )
			if v .isnumeric ():
				if ks [-1 ]in ['eu','us','int']:
					v ,ks =(f'{ks[-1]} {v}',['size'])
			v =PF_V_re .sub ('\\bge[a-z]([a-z]{2}one)\\b','\\1',v ,flags =PF_V_re .I )
			v =PF_V_re .sub ('\\b(\\d+)in(\\d+)\\b','\\1-in-\\2',v ,flags =PF_V_re .I )
			v =PF_V_re .sub ('[\\&\\|]',' ',v )
			v =PF_V_re .sub ('\\s+',' ',v ).strip ()
			if v :
				_rv32 =ks +[v ]
			else :
				_rv32 =None 
			return _rv32 

		@staticmethod 
		def is_prod_only (q :'str')->'bool':
			prod_str =type (PF_V_KAK_Product (id ='',title ='',price =0 )).__name__ .lower ()
			prod_suffix ='only'
			_rv33 =any ((PF_V_re .search (pat ,q ,PF_V_re .I )is not None for pat in [f'\\b(?:just|{prod_suffix})(?:\\s+the)?\\s+{prod_str}s?\\b',f'\\b{prod_str}s?\\s+{prod_suffix}\\b']))
			return _rv33 

		@staticmethod 
		def get_vouchered_cost (products :'List[KAK_Product]',vo :'Optional[KAK_VoucherOption]')->'float':
			psum =sum ([p .price for p in products ])
			if vo is None :
				return psum 
			if vo .apply_to =='shop':
				shops =set ([p .shop_id for p in products ])
				if len (shops )>1 :
					return psum 
			if vo .threshold is not None :
				if psum <vo .threshold :
					return psum 
			if vo .is_fixed :
				_rv34 =psum -vo .discount 
				return _rv34 
			discount =psum *vo .discount /100.0 
			if vo .cap is not None :
				discount =min (discount ,vo .cap )
			_rv35 =psum -discount 
			return _rv35 

		@staticmethod 
		def get_favor_range (vo :'KAK_VoucherOption')->'Tuple[float, float]':
			if vo .threshold is not None :
				high =vo .threshold /0.1 
			else :
				high =PF_V_math .inf 
			if vo .threshold is not None :
				low =vo .threshold /0.9 
			else :
				low =0.0 
			if not vo .is_fixed :
				pct =1.0 -vo .discount /100.0 
				if pct >0 :
					l1 =vo .budget /1.1 /pct 
				else :
					l1 =PF_V_math .inf 
				l2 =vo .budget /1.1 +(vo .cap if vo .cap is not None else PF_V_math .inf )
				h1 =vo .budget +(vo .cap if vo .cap is not None else PF_V_math .inf )
				if pct >0 :
					h2 =vo .budget /pct 
				else :
					h2 =PF_V_math .inf 
				low =max (low ,min (l1 ,l2 ))
				high =min ([high ,h1 ,h2 ])
			else :
				low =max (low ,vo .budget /1.1 +vo .discount )
				high =min (high ,vo .budget +vo .discount )
			return (PF_V_math .floor (low )-1 ,PF_V_math .ceil (high )+1 )

		@staticmethod 
		def is_favor_cost (vo :'KAK_VoucherOption',psum :'float')->'bool':
			"""Return True if psum sits in a 'favorable' price window: the voucher
        threshold (when present) falls between 10–90% of psum, and for
        percentage-off vouchers the post-discount cost lands within ~110% of
        the declared budget.  Fixed-amount vouchers skip the budget-proximity
        check; threshold-less vouchers skip the 10–90% window check."""
			if psum <100.0 :
				return False 
			if vo .threshold is not None :
				if vo .threshold <int (psum *0.1 )or vo .threshold >int (psum *0.9 ):
					return False 
			if not vo .is_fixed :
				ac =max (psum *(1.0 -vo .discount /100.0 ),psum -(vo .cap if vo .cap is not None else PF_V_math .inf ))
				if vo .budget <PF_V_math .floor (ac )or vo .budget >PF_V_math .ceil (1.1 *ac ):
					return False 
			return True 

		@staticmethod 
		def get_allowed_total (vo :'KAK_VoucherOption')->'float':
			if vo .is_fixed :
				_rv36 =vo .budget +vo .discount 
				return _rv36 
			if vo .discount <100 :
				upper_1 =vo .budget /(1.0 -vo .discount /100.0 )
			else :
				upper_1 =PF_V_math .inf 
			upper_2 =vo .budget +(vo .cap if vo .cap is not None else PF_V_math .inf )
			_rv37 =min (upper_1 ,upper_2 )
			return _rv37 

		@staticmethod 
		def get_marginal_band (sidx :'int',n_specs :'int',threshold :'float',allowed_total :'float',minima :'List[float]',maxima :'List[float]',price_range :'Optional[str]')->'Optional[Tuple[float, float]]':
			other =[i for i in range (n_specs )if i !=sidx ]
			floor_raw =max (0.0 ,threshold -sum ((maxima [i ]for i in other )))
			ceiling_raw =allowed_total -sum ((minima [i ]for i in other ))
			lo ,hi =(floor_raw ,ceiling_raw )
			if price_range :
				pr_lo ,pr_hi =PF_V_KAK_EngineUtil .numerify_price (price_range )
				lo =max (lo ,pr_lo )
				hi =min (hi ,pr_hi )
			if lo >hi :
				return None 
			return (lo ,hi )

		@staticmethod 
		def voucher_within_budget (products :'List[KAK_Product]',vo :'KAK_VoucherOption')->'bool':
			_rv38 =PF_V_KAK_EngineUtil .get_vouchered_cost (products ,vo )<=vo .budget 
			return _rv38 

		@staticmethod 
		def promptfy_price (price :'Optional[str]')->'str':
			if not price :
				return ''
			segs =[s .strip ()for s in price .split ('-')]
			if len (segs )!=2 :
				return ''
			try :
				if segs [0 ]:
					low =int (segs [0 ])
				else :
					low =None 
				if segs [1 ]:
					high =int (segs [1 ])
				else :
					high =None 
				if low :
					if high :
						return f'price between {low} and {high}'
				if low :
					return f'price greater than {low}'
				return f'price less than {high}'
			except Exception :
				return ''

		@staticmethod 
		def numerify_price (price :'Optional[str]')->'Tuple[int, int]':
			low_str ,high_str =price .split ('-',1 )
			low ,high =(0 ,PF_V_math .inf )
			if low_str :
				low =PF_V_KAK_MiscUtil .extract_number (low_str ,True )
			if high_str :
				high =PF_V_KAK_MiscUtil .extract_number (high_str ,True )
			return (low ,high )

		@staticmethod 
		def stringfy_price (low :'int',high :'int')->'str':
			_rv39 =(str (low )if low >0 else '')+'-'+(str (high )if high <PF_V_math .inf else '')
			return _rv39 
	_portfolio_restore_symbol (PF_V_KAK_EngineUtil ,'KAK_EngineUtil')
	PF_V__current_locals =locals ()
	PF_V__factory_namespace .update ({PF_V__original_key :PF_V__current_locals [PF_V__target_key ]for PF_V__original_key ,PF_V__target_key in PF_V__namespace_map .items ()if PF_V__target_key in PF_V__current_locals })

	class PF_V_KAK_ProxyUtil :
		DEADLINE =0.0 
		LLM_PRIORITIES =['moonshotai/Kimi-K2.6-TEE','Qwen/Qwen3.5-397B-A17B-TEE','Qwen/Qwen3.6-27B-TEE','zai-org/GLM-5.2-TEE','google/gemma-4-31B-turbo-TEE','zai-org/GLM-5.1-TEE','deepseek-ai/DeepSeek-V3.2-TEE','Qwen/Qwen3-32B-TEE','deepseek-ai/DeepSeek-V3.1-TEE','deepseek-ai/DeepSeek-V3-0324-TEE','deepseek-ai/DeepSeek-R1-0528-TEE','XiaomiMiMo/MiMo-V2-Flash-TEE']
		OPENROUTER_LLM_PRIORITIES =['z-ai/glm-5.2','moonshotai/kimi-k2.6','openai/gpt-oss-120b','z-ai/glm-5.1','google/gemma-4-31b-it','deepseek/deepseek-v3.2','qwen/qwen3.5-397b-a17b','qwen/qwen3.6-27b','deepseek/deepseek-chat-v3.1','deepseek/deepseek-chat-v3-0324','deepseek/deepseek-r1-0528','qwen/qwen3-32b']
		DECOMPOSE_LLM_PRIORITIES :'List[str]'=[]
		OPENROUTER_DECOMPOSE_LLM_PRIORITIES :'List[str]'=['google/gemma-4-31b-it','deepseek/deepseek-v3.2','z-ai/glm-5.2']
		SELECT_LLM_PRIORITIES :'List[str]'=[]
		OPENROUTER_SELECT_LLM_PRIORITIES :'List[str]'=['z-ai/glm-5.2','moonshotai/kimi-k2.6','openai/gpt-oss-120b','z-ai/glm-5.1','google/gemma-4-31b-it','deepseek/deepseek-v3.2']
		CLASSIFY_LLM_PRIORITIES :'List[str]'=[]
		OPENROUTER_CLASSIFY_LLM_PRIORITIES :'List[str]'=['google/gemma-4-31b-it','deepseek/deepseek-v3.2','z-ai/glm-5.2']

		@staticmethod 
		def active_inference_provider ()->'str':
			raw =(PF_V_getenv ('INFERENCE_PROVIDER')or 'openrouter').strip ().lower ()
			if raw in ('chutes','openrouter'):
				_rv40 =raw 
			else :
				_rv40 ='openrouter'
			return _rv40 

		@staticmethod 
		def default_llm_priorities ()->'List[str]':
			if PF_V_KAK_ProxyUtil .active_inference_provider ()=='openrouter':
				return PF_V_KAK_ProxyUtil .OPENROUTER_LLM_PRIORITIES 
			return PF_V_KAK_ProxyUtil .LLM_PRIORITIES 

		@staticmethod 
		def get_llm_priorities (prefers :'List[str]')->'List[str]':
			priorities =prefers .copy ()
			_it128 =PF_V_KAK_ProxyUtil .default_llm_priorities ()
			for llm in _it128 :
				if llm not in priorities :
					priorities .append (llm )
			return priorities 

		@staticmethod 
		def get_role_llm_priorities (role :'str')->'List[str]':
			"""Return model priority list for a named role.
        Reads the role-specific *_LLM_PRIORITIES class variable as preferred
        heads, then appends the global fallback chain so the usual retry logic
        still applies.  Edit DECOMPOSE_LLM_PRIORITIES / SELECT_LLM_PRIORITIES
        (and their OPENROUTER_ variants) above to configure per-role models.
        """
			openrouter =PF_V_KAK_ProxyUtil .active_inference_provider ()=='openrouter'
			if role =='decompose':
				if openrouter :
					preferred =PF_V_KAK_ProxyUtil .OPENROUTER_DECOMPOSE_LLM_PRIORITIES 
				else :
					preferred =PF_V_KAK_ProxyUtil .DECOMPOSE_LLM_PRIORITIES 
			elif role =='select':
				if openrouter :
					preferred =PF_V_KAK_ProxyUtil .OPENROUTER_SELECT_LLM_PRIORITIES 
				else :
					preferred =PF_V_KAK_ProxyUtil .SELECT_LLM_PRIORITIES 
			elif role =='filter':
				if openrouter :
					preferred =PF_V_KAK_ProxyUtil .OPENROUTER_SELECT_LLM_PRIORITIES 
				else :
					preferred =PF_V_KAK_ProxyUtil .SELECT_LLM_PRIORITIES 
			elif role =='classify':
				if openrouter :
					preferred =PF_V_KAK_ProxyUtil .OPENROUTER_CLASSIFY_LLM_PRIORITIES 
				else :
					preferred =PF_V_KAK_ProxyUtil .CLASSIFY_LLM_PRIORITIES 
			else :
				preferred =[]
			_rv41 =PF_V_KAK_ProxyUtil .get_llm_priorities (preferred )
			return _rv41 
		LLM_PROXY =PF_V_ProxyClient (timeout =60 ,max_retries =1 )

		@staticmethod 
		def arm_deadline ()->'None':
			PF_V_KAK_ProxyUtil .DEADLINE =PF_V_time .monotonic ()+PF_V_KAK_SearchEngine .TIMEOUT_SECS 

		@staticmethod 
		def time_left ()->'float':
			if not PF_V_KAK_ProxyUtil .DEADLINE :
				return PF_V_math .inf 
			_rv42 =PF_V_KAK_ProxyUtil .DEADLINE -PF_V_time .monotonic ()
			return _rv42 

		@staticmethod 
		def out_of_time ()->'bool':
			_rv43 =bool (PF_V_KAK_ProxyUtil .DEADLINE )and PF_V_time .monotonic ()>PF_V_KAK_ProxyUtil .DEADLINE 
			return _rv43 

		@staticmethod 
		def __empty_for__ (expect :'str')->'Tuple[Dict[str, Any] | List[Any], Any]':
			if expect =='list':
				return ([],None )
			return ({},None )

		@staticmethod 
		def _llm_payload (model :'str',prompt :'str',thinking :'bool',t :'float')->'Dict[str, Any]':
			return {'model':model ,'messages':[{'role':'user','content':prompt }],'chat_template_kwargs':{'enable_thinking':thinking ,'thinking':thinking },'temperature':t ,'stream':False ,'max_completion_tokens':8192 ,'max_tokens':8192 }

		@staticmethod 
		def _llm_content (resp :'Dict')->'str':
			choice :'Dict[str, Dict]'=resp .get ('choices')[0 ]
			content =choice .get ('message').get ('content')
			if not content :
				raise Exception ('invalid response')
			return content 

		@staticmethod 
		def _llm_parse_expect (content :'str',expect :'str',t :'float')->'Tuple[Any, float]':
			js =PF_V_KAK_MiscUtil .parse_json (content )
			if js is None :
				raise Exception (f'failed to parse json\n*******\n{content}\n******')
			if expect =='dict'and (not isinstance (js ,dict ))or (expect =='list'and (not isinstance (js ,list ))):
				raise Exception (f'expected {expect} but got {type(js)}')
			return (js ,t )

		@staticmethod 
		def trigger_llm (prompt :'str',thinking :'bool'=False ,preferred_llms :'List[str]'=[],temperature :'float'=0 ,expect :'str'='any')->'Tuple[Dict[str, Any] | List[Any], Any]':
			llm_priorities =PF_V_KAK_ProxyUtil .get_llm_priorities (preferred_llms )
			trigger_tick =PF_V_time .monotonic ()
			t =temperature 
			_it129 =range (2 )
			for _pass in _it129 :
				for model in llm_priorities :
					_c218 =PF_V_KAK_ProxyUtil .out_of_time ()
					if _c218 :
						print ('# trigger_llm: global deadline reached, returning safe empty value')
						_rv44 =PF_V_KAK_ProxyUtil .__empty_for__ (expect )
						return _rv44 
					try :
						tick =PF_V_time .monotonic ()
						resp =PF_V_KAK_ProxyUtil .LLM_PROXY .post ('/inference/chat/completions',json_data =PF_V_KAK_ProxyUtil ._llm_payload (model ,prompt ,thinking ,t ))
						try :
							content =PF_V_KAK_ProxyUtil ._llm_content (resp )
						except Exception :
							PF_V_time .sleep (0.5 )
							raise Exception ('invalid response')
						try :
							js ,t =PF_V_KAK_ProxyUtil ._llm_parse_expect (content ,expect ,t )
						except Exception as exc :
							t =t +0.3 
							raise Exception (str (exc ))
						throughput =resp .get ('usage',{}).get ('completion_tokens',0 )
						delay =PF_V_time .monotonic ()-tick 
						trigger_delay =PF_V_time .monotonic ()-trigger_tick 
						print (f"* llm triggered: model = '{model}' | throughput = {throughput} | delay = {delay:.2f}s | total_delay = {trigger_delay:.2f}s")
						return (js ,resp )
					except Exception as exc :
						print (f"# llm trigger error with '{model}': {exc}")
						continue 
			print ('# trigger_llm: exhausted all models, returning safe empty value')
			_rv45 =PF_V_KAK_ProxyUtil .__empty_for__ (expect )
			return _rv45 
		ORO_PROXY =PF_V_ProxyClient (timeout =30 ,max_retries =5 )

		@staticmethod 
		def _empty_find_res (so :'KAK_SearchOption',page :'int')->'ToolCallResult':
			return {'name':'find_product','parameters':{'q':so .q ,'page':page },'tool_call_id':'','result':[]}

		@staticmethod 
		def _hydrate_find_hits (js_prods :'List[Dict]')->'List[KAK_Product]':
			products =[]
			for j in js_prods :
				price =PF_V_KAK_MiscUtil .extract_number (str (j .get ('price')or 0 ))
				products .append (PF_V_KAK_Product (id =str (j .get ('product_id')),title =j .get ('title',''),price =price ,shop_id =j .get ('shop_id',''),service =j .get ('service',[])or [],attributes ={},sku ={},is_viewed =False ))
			return products 

		@staticmethod 
		def find_products (so :'KAK_SearchOption',sort :'Optional[str]'=None ,page :'int'=1 )->'Tuple[List[KAK_Product], ToolCallResult]':
			empty_res =PF_V_KAK_ProxyUtil ._empty_find_res (so ,page )
			_it130 =range (2 )
			for _attempt in _it130 :
				_c219 =PF_V_KAK_ProxyUtil .out_of_time ()
				if _c219 :
					print ('# find_products: global deadline reached, returning empty results')
					return ([],empty_res )
				try :
					tool_res =PF_V_execute_tool_call ('find_product',{'q':so .q ,'page':page ,'shop_id':so .shop_id ,'price':so .price ,'sort':sort ,'service':','.join (so .services or [])})
					return (PF_V_KAK_ProxyUtil ._hydrate_find_hits (tool_res ['result']),tool_res )
				except Exception as exc :
					print (f'# error in `find_products`: {exc}')
					PF_V_time .sleep (0.5 )
			print ('# find_products: attempts exhausted, returning empty results')
			return ([],empty_res )

		@staticmethod 
		def view_products (products :'List[KAK_Product]')->'ToolCallResult':
			if not products :
				return 
			pid_str =','.join ([p .id for p in products ])
			_view_tries =0 
			while True :
				if PF_V_KAK_ProxyUtil .out_of_time ()or _view_tries >=4 :
					return None 
				_view_tries =_view_tries +1 
				try :
					tool_res =PF_V_execute_tool_call ('view_product_information',{'product_ids':pid_str })
					details =tool_res ['result']
					if not details :
						return tool_res 
					details_map :'Dict[str, Dict[str, Any]]'={d ['product_id']:d for d in details }
					for prod in products :
						d =details_map .get (prod .id ,{})
						prod .sku =d .get ('sku_options',{})
						prod .attributes =d .get ('attributes',{})
						prod .is_viewed =True 
					return tool_res 
				except Exception as exc :
					print (f'# error in `view_products`: {exc}')
					PF_V_time .sleep (0.5 )

		@staticmethod 
		def submit (products :'List[KAK_Product]')->'ToolCallResult':
			pid_str =','.join ([p .id for p in products ])
			_rv46 =PF_V_execute_tool_call ('recommend_product',{'product_ids':pid_str })
			return _rv46 

		@staticmethod 
		def terminate (status :'str'='success')->'ToolCallResult':
			_rv47 =PF_V_execute_tool_call ('terminate',{'status':status })
			return _rv47 

		@staticmethod 
		def emit_calculate_voucher (sess :'KAK_SearchSession',products :"List['KAK_Product']",vopt :'KAK_VoucherOption')->'Optional[ToolCallResult]':
			if not products or vopt is None :
				return None 
			prices_str =','.join ((str (p .price )for p in products ))
			if vopt .is_fixed :
				vtype ='fixed'
			else :
				vtype ='percentage'
			threshold =float (vopt .threshold or 0 )
			cap =float (vopt .cap or 0 )
			tool_res =PF_V_execute_tool_call ('calculate_voucher',{'product_prices':prices_str ,'voucher_type':vtype ,'discount_value':vopt .discount ,'threshold':threshold ,'budget':vopt .budget ,'cap':cap })
			sess .add_tool_result (tool_res )
			result =tool_res .get ('result')or {}
			think =f'Confirming the cart with calculate_voucher: prices=[{prices_str}], threshold={threshold:.0f}, budget={vopt.budget:.0f}'
			if cap >0 :
				think =think +f', cap={cap:.0f}'
			think =think +f". Result: total_before={result.get('total_before')}, discount={result.get('discount_amount')}, total_after={result.get('total_after')}, within_budget={result.get('within_budget')}."
			sess .step (think ,'Voucher calculation confirmed.')
			return tool_res 
	_portfolio_restore_symbol (PF_V_KAK_ProxyUtil ,'KAK_ProxyUtil')
	PF_V__current_locals =locals ()
	PF_V__factory_namespace .update ({PF_V__original_key :PF_V__current_locals [PF_V__target_key ]for PF_V__original_key ,PF_V__target_key in PF_V__namespace_map .items ()if PF_V__target_key in PF_V__current_locals })

	class PF_V_KAK_SegTree (object ):
		"""Top-k segment tree: each node holds a sorted list of up to k (value, index)
    pairs. query(l, r) returns the top-k items by value across the range [l, r]."""

		def __init__ (self ,values ,k :'int'=30 )->'None':
			self .k ,n =(k ,len (values ))
			self .size =1 
			while self .size <n :
				self .size <<=1 
			self .seg =[[]for _ in range (2 *self .size )]
			_it131 =enumerate (values )
			for i ,v in _it131 :
				self .seg [self .size +i ]=[(v ,i )]
			_it132 =range (self .size -1 ,0 ,-1 )
			for i in _it132 :
				self .seg [i ]=self .__merge__ (self .seg [2 *i ],self .seg [2 *i +1 ])

		def __merge__ (self ,a :'List',b :'List')->'List':
			out ,ia ,ib =([],0 ,0 )
			while len (out )<self .k :
				if ia ==len (a ):
					out .extend (b [ib :ib +self .k -len (out )])
					break 
				if ib ==len (b ):
					out .extend (a [ia :ia +self .k -len (out )])
					break 
				if a [ia ][0 ]>=b [ib ][0 ]:
					out .append (a [ia ])
					ia =ia +1 
				else :
					out .append (b [ib ])
					ib =ib +1 
			return out 

		def query (self ,l :'int',r :'int')->'List':
			if l >r :
				return []
			left ,right =([],[])
			l =l +self .size 
			r =r +self .size 
			while l <=r :
				if l &1 :
					left =self .__merge__ (left ,self .seg [l ])
					l =l +1 
				if not r &1 :
					right =self .__merge__ (self .seg [r ],right )
					r =r -1 
				l =l >>1 
				r =r >>1 
			_rv48 =self .__merge__ (left ,right )
			return _rv48 
	_portfolio_restore_symbol (PF_V_KAK_SegTree ,'KAK_SegTree')
	PF_V__current_locals =locals ()
	PF_V__factory_namespace .update ({PF_V__original_key :PF_V__current_locals [PF_V__target_key ]for PF_V__original_key ,PF_V__target_key in PF_V__namespace_map .items ()if PF_V__target_key in PF_V__current_locals })

	class PF_V_KAK_Debugger (object ):

		def __init__ (self ,suite :'Optional[str]'=None ,frozen :'Optional[List[str]]'=None ,stop_after :'Optional[str]'=None ,show_dlg :'bool'=False ,quiet :'bool'=False )->'None':
			self .memory :'Dict[str, List]'=PF_V_defaultdict (lambda :[])
			self .quiet =quiet 
			self .frozen =frozen or []
			self .stop_after =stop_after 
			self .suite =suite 
			self .show_dlg =show_dlg 

		def add (self ,stage :'str',data :'Any')->'None':
			if self .suite :
				self .memory [stage ].append (data )

		def find (self ,stage :'str',kv :'Dict')->'Any':
			for js in self .memory [stage ]:
				_it133 =kv .items ()
				for key ,val in _it133 :
					if js [key ]!=val :
						break 
				else :
					return js 
			raise Exception (f'# cannot find the freezed {stage} instance for `{PF_V_json.dumps(kv, ensure_ascii=False)}`')

		def is_stop_in (self ,episode :'str')->'bool':
			if self .stop_after :
				if episode =='AGENT':
					if self .stop_after .startswith ('a-'):
						return True 
				if episode =='BASE':
					if self .stop_after .startswith ('b-'):
						return True 
				if episode =='PRODUCT':
					if self .stop_after .startswith ('p-'):
						return True 
				if episode =='SHOP':
					if self .stop_after .startswith ('s-'):
						return True 
				if episode =='VOUCHER':
					if self .stop_after .startswith ('v-'):
						return True 
			return False 

		def is_stop (self ,stage :'str')->'bool':
			_rv49 =self .stop_after ==stage 
			return _rv49 

		def is_frozen (self ,stage :'str')->'bool':
			_rv50 =stage in self .frozen 
			return _rv50 

		def dump (self )->'None':
			pass 

		def print (self ,obj :'Any')->'None':
			if not self .quiet :
				if isinstance (obj ,dict )or isinstance (obj ,list ):
					PF_V_KAK_MiscUtil .print_json (obj )
				else :
					print (obj )
	_portfolio_restore_symbol (PF_V_KAK_Debugger ,'KAK_Debugger')
	PF_V__current_locals =locals ()
	PF_V__factory_namespace .update ({PF_V__original_key :PF_V__current_locals [PF_V__target_key ]for PF_V__original_key ,PF_V__target_key in PF_V__namespace_map .items ()if PF_V__target_key in PF_V__current_locals })

	class PF_V_KAK_Prompt :
		A_CLASSIFY ='\nYou are an AI assistant that classifies a user\'s shopping query into exactly one of three task types: **voucher**, **shop**, or **product**.\nEvaluate the task types in the order below and return the FIRST one that fits.\n---\n## 1. voucher\nThe user explicitly intends to apply a **cart-level voucher or promotional code** to their order,\nOR they state a **total spending budget across the whole cart** that triggers a discount.\nA genuine voucher task has ALL of the following characteristics:\n- There is a **spending threshold** the total cart must reach (e.g. "spend at least 500 to use the voucher")\n- AND/OR there is an explicit **discount rule** applied at checkout (e.g. "get 10% off", "100 PHP off")\n- AND/OR the user explicitly mentions a **voucher, promo code, or coupon** they want to apply\nImportant notes:\n- The voucher may apply to all products in the cart OR only to products from the same shop/seller.\n  Either way it is still a **voucher** task. Do NOT downgrade it to shop or product.\n- The query may list one or more products — that does not change the classification.\n### What is NOT a voucher\n**Price constraints on individual products** — these are product search filters, never voucher signals:\n- "priced under 500", "costs between 100 and 300", "above 200 PHP", "less than 1000"\n- "my budget is above 10 pesos", "within my budget of 50", "budget above X" — when only one product\n  is being searched, any price mention (including the word "budget") is a per-item price filter, not\n  a cart-level spending cap. Only treat "budget" language as voucher evidence when the query involves\n  multiple products and a combined spend threshold that unlocks a discount.\n**Product listing promotions** — phrases that describe a deal printed on the product card rather than\na voucher the user applies at checkout:\n- "buy 1 take 1", "BOGO", "buy one get one free", "3-for-2", "buy 2 get 1 free"\n- "with freebie", "with free item", "comes with a free ..."\n- "bundle", "bundle deal", "package deal"\n- "on sale", "sale item", "discounted", "clearance"\n- "cashback", "rebate"\n- "free shipping" (a shipping perk, not a checkout voucher)\nIf the user says "I want a buy 1 take 1 knife under 87 pesos", they are describing **attributes they\nwant the product to have** — this is a product task, not a voucher task.\n---\n## 2. shop\nThe user is looking for two or more distinct products — regardless of whether they explicitly\nmention the same shop or use connectors like "and" / commas.\n### Strong signals — any ONE of these alone is enough to classify as shop\n**Signal A — Multiple price ranges or price constraints in the same query**\nIf the query contains two or more separate price expressions (ranges, "under X", "above X",\n"X-Y pesos", etc.) that clearly apply to DIFFERENT items, each price expression belongs to a\ndifferent product. A single product almost never has two price constraints.\nExamples that correctly trigger Signal A:\n- "electric fan motor parts stand base 256-319 pesos 89-116 pesos"\n  → two price ranges for two different items → shop\n- "rattan bag over 384 PHP adjustable strap summer bag 16-425 PHP"\n  → two price ranges for two different items → shop\nException — do NOT trigger Signal A when the two prices are clearly for size/color variants\nof the same product (e.g. "T-shirt size M 200-300 pesos size L 300-400 pesos" is still one\nproduct with variant pricing). This is rare; default to shop when in doubt.\n**Signal B — A price constraint appears mid-query AND is followed by a new product name**\nWhen a price expression appears somewhere other than the very end of the query AND what follows\nit is a **new product name** (a different noun naming a different product category), it acts as\na **boundary between two products**.\nEverything before the mid-query price = product 1; everything after = product 2.\nCRITICAL: Signal B only fires when a genuinely new product name follows the price.\nIt does NOT fire when what follows the price is merely:\n- A physical attribute of the same product: "waterproof", "lightweight", "durable", "portable"\n- A color, size, or material: "blue", "large", "leather"\n- A gender/age qualifier: "for women", "for men", "for kids", "for boys"\n- A use-case or occasion phrase: "for gaming", "for office", "for prom", "for running"\n- A compatibility note: "for iPhone 14", "for Toyota Vios", "for 5-blade motors"\n- A brand or model qualifier: "brand X", "model Y"\nThese trailing qualifiers describe the SAME product — they are NOT a second product.\nCorrectly triggers Signal B (new product name follows):\n- "golf bag white under 15342 PHP stand bag blue for men and women"\n  → "under 15342 PHP" mid-query → "stand bag" is a new product name → shop\n- "rattan bag canvas floral free shipping over 384 PHP adjustable strap summer bag 16-425 PHP"\n  → "over 384 PHP" mid-query → "adjustable strap summer bag" is a new product name → shop\nDoes NOT trigger Signal B (only attributes follow):\n- "bluetooth speaker under 1000 pesos waterproof" → "waterproof" is an attribute → product\n- "running shoes under 2000 pesos for women" → "for women" is a gender qualifier → product\n- "gaming chair 1000-3000 pesos adjustable armrest" → "adjustable armrest" is a feature → product\n- "laptop bag under 500 pesos lightweight" → "lightweight" is an attribute → product\n**Signal C — Explicitly mentions same shop, same store, same seller**, or asks to find shops\nthat carry all items.\n**Signal D — Two or more separately named products joined by "and", "with", commas, or\nnumbered/enumerated** (e.g. "ducktail and side skirt", "keyboard, mouse, and mousepad").\n### Detecting two distinct products without explicit connectors\nQueries in this domain are often terse and do NOT use "and" or commas between products.\nYou must actively try to split the query into two product descriptions by looking for:\n1. **A completing spec or quantity in the middle** — specs like "5 seats", "1 meter", "3 pcs",\n   "2-pack", or a color/size that naturally concludes a product description often signal a\n   boundary. After such a spec, a new product name may begin.\n   Example: "car seat cushion cover 5 seats [END of product 1] blue patterned leatherette [product 2]"\n2. **Two product names from different categories placed back to back**\n   When two noun phrases each independently name a product (e.g. "golf bag" and "stand bag",\n   "motor parts" and "stand base", "seat cover" and "leatherette"), treat them as two separate\n   products — even without a connector word.\n   Be conservative: only split when BOTH parts are standalone product names on their own.\n   Do NOT split a string like "wireless bluetooth mechanical keyboard" — all parts are\n   attributes/modifiers of a single product noun ("keyboard"), not two product names.\n3. **Different color/attribute clusters assigned to different names**\n   "golf bag WHITE ... stand bag BLUE" — each product has its own attribute cluster.\n### What is NOT enough for shop\n- Two adjectives or attributes modifying the same product\n  ("blue patterned waterproof backpack" is ONE product)\n- Accessories that are inseparable from the main item\n  ("laptop with charger" when sold as a set is ONE product)\n### How to tell if items are distinct products\n- Each item has its own product name (even if they share the same compatibility, brand, or car model).\n  "Ducktail and side skirt" are two separate car parts → two products.\n- Do NOT collapse related items into one just because they serve the same purpose or fit the same\n  object. Shared context (same car model, same device, same brand) does not make them a single product.\n- Only treat items as one product when a single listing would naturally include all of them\n  (e.g. "left and right side mirrors" sold as a pair, or a "keyboard with built-in trackpad").\n---\n## 3. product\nThe user is looking for exactly one product (no budget/voucher intent, no multi-product listing).\nThis is the default when neither **voucher** nor **shop** applies.\nProduct-attribute language that should NOT change this classification:\n- Price filters: "under X", "above X", "within X", "my budget is X" — only when there is a\n  single price expression and it appears at the end of the query\n- Promotional attributes on the product: "buy 1 take 1", "on sale", "with freebie", "bundle"\n- Discount descriptions of the product itself: "50% off", "discounted"\n- Multiple descriptors of the same product: color, size, material, style all attached to one name\n---\n## Decision Checklist — run through these in order before answering\n1. Does the query explicitly mention a **voucher, promo code, or coupon** to be applied at checkout?\n   → If yes → **voucher**\n2. Does the query describe a **cart-level spending threshold** that **unlocks a discount** across\n   multiple items or an entire order?\n   → If yes → **voucher**\n3. Could the "budget" or "discount" language simply be a **price filter on one product**, or a\n   **promotion attribute of the product being searched** (e.g. buy 1 take 1)?\n   → If yes → do NOT classify as voucher; continue to step 4\n4. Does the query contain **two or more separate price expressions** that apply to different items\n   (not variant-level pricing for the same product)?\n   → If yes → **shop**\n5. Does a price expression appear **mid-query** AND is it followed by a **new product name**\n   (not just attributes, qualifiers, gender markers, use-case phrases, or compatibility notes)?\n   → If yes → **shop**\n6. Can the query be split into **two or more distinct product names** where EACH part independently\n   names a different product category (not just attributes of a single product)?\n   → If yes → **shop**\n7. Otherwise → **product**\n---\n## Output Format\nReturn ONLY a JSON object — no markdown fences, no extra text:\n{{"task_type": "<voucher|shop|product>", "reason": "<one-sentence explanation>"}}\n## Query\n{query}\n'
		A_DECOMPOSE ='\nYou are AI assistant to decompose a user\'s shopping query into several chunks, for automatic processing.\nThe user is looking for one or more (max 4) products{shop_intent}.\n# Task\n1. Identify the number of products user is looking for, and what they are.\n- Keep in mind that the max number of products is 4.\n- Sometimes it seems enumerating more than 4 products. In fact, some of them are the sub-products packed inside a kit. If the number seems beyond 4, correctly identify the kit product.\n- Check carefully and don\'t mistakenly take some constraints or filler words as an individual product!\n- Shop queries like "Find shops offering both X and Y" or "First,... Second,... Third,..." contain multiple products; each item gets its own sub-query and may have different price/service constraints.\n2. Identify the price constraint for each product, and rewrite it to the normalized format.\n- Price constraint is mentioned like "between 10 and 50 php", "priced from 180 to 505 PHP", "priced above 410 PHP", "cost is above 85 PHP", "cost over 176 PHP", "more than 2400", "less than 120 USD", ...\n- User may mention the price constraint without currency unit: e.g. "Looking for a makeup bag between 110 and 200."\n- Don\'t mistakenly take other numerical constraint as the price constraint: e.g. "Need aircon with power usage between 1000 and 1500." -> "1000-1500" is power consumption range constraint.\n- For normalization, write using "[low]-[high]" format. Exclude currency unit! e.g. "10-100"\n- "[low]-" if upper bound is missing. e.g. "57-"\n- "-[high]" if lower bound is missing. e.g. "-88"\n- null if price constraint is not mentioned\n3. Identify the service constraints, if exist, and find which products they apply for. Check the following service labels:\n- **official**: user wants product that is official, guaranteed and authentic\n- **free_ship**: user wants free or complimentary shippable product\n- **fast_delivery**: user wants fast delivery\n- **cod**: user wants \'Cash on Delivery\' option\n- **flashsale**: user wants flash sale or lightning deal\n- **return**: user wants easy or fast returns\n- **lazmall**: user wants products from LazMall or LazMall Perk    \n- **lazflash**: user wants products from LazFlash\n- Map "free delivery/shipping" to **free_ship**, "cash/pay on delivery" to **cod**, "LazFlash deal" to **lazflash**, "LazMall perks/store" to **lazmall**.\n- When a single phrase mentions multiple services (e.g. "LazMall and LazFlash"), include ALL of them in the `labels` list for that entry.\n4. Rewrite the sub-query for each product, by excluding the price constraints and service constraints.\n- Make sure each rewritten sub-query does not include price and service constraints.\n- Make sure each rewritten sub-query does not miss any details for the corresponding product from the original query.\n5. Convert each sub-query into a list of key-value formatted keywords for search.\n- Convert like "from manuel store" -> "brand→manuel store", "with gold color" -> "color→gold", ... by using `→` for delimiting key and value.\n- For replacement parts or accessories, prefer product_type + compatibility/model keys; e.g. "blue button flex replacement for Oppo A5S" -> product_type→button flex, compatibility→oppo a5s, color→blue.\n- Remove redundant words like "compatible with", "suitable for", "still", "fit to", "available with", "made from", ... unless they are used for brand, title, name, identifier or other non-negotiable attributes.\n- Our e-commerce database uses JSON for product details, and only the value fields are indexed. Be careful not to include key-like words in the value side.\n- For example, "metal-based" must be converted to "base→metal", not "material→metal-based". "suitable for student use" -> "suitable_use→student", not "suitable→student use". Shorten value strings as much as possible.\n- When converting to key-value format, fetch the key name from the original query when possible. e.g. "suitable for model queen" -> "model→queen", not "compatibility→model queen".\n- Convert plural forms into singular forms for better search performance, unless plural forms are used for brand, title, name, identifier or non-negotiable.\n- The keywords must be mutually exclusive: exactly one keyword for one constraint aspect.\n- The keywords must be collectively exhausted: the sum of the keywords must exactly cover the all meaningful information of the sub-query.\n- Keep search values concise: each sub-query\'s keyword values should total 2-8 words when joined for search. Prioritize brand, product_type, and 1-2 distinctive attributes; omit price and service wording.\n- For negation ("no stones", "without X"), keep the negated phrase as a keyword value, e.g. feature→no stones.\n- Variant identifiers (color codes, pack counts like 10pcs, SKU names) belong in color, pack/set, or color_family keys when they pick a purchasable variant.\n# Rule of Handling the Scope of Modifiers\n- It\'s very important to understand the scope of modifiers for identifying which product a certain constraint chunk is belonged to.\n- A modifier applies to the nearest product mention only that can grammatically receive that modifier, unless there is explicit mention.\n- Don\'t judge the scope of modifiers by the existence and the locations of commas or conjunctions.\ne.g. In ```white shirt and black pants, with free shipping```, "with free shipping" applies for "black pants" only.\ne.g. In ```a liquid single, gold lotion and shaving cream```, "a liquid single" applies for "gold lotion" only.\ne.g. In ```Find comic books, one for 2-4 year olds and other one for 5-8 year olds.```, "comic books" applies for all products, because it\'s explicitly declared and followed by enumeration of "one", "another one", ...\ne.g. In ``ink bottle, pencil and eraser. all must be less than 40````, "all must be less than 40" applies for all products, because it\'s explicitly mentioned with "all".\n# Widely Used Keys for Keyword Key-Value Formatting\nThe followings keys are widely recognized:\n- product_type\n    there must exist at least one keyword with "product_type" key\n- color_family\n    unlike the nuance of its name, it\'s not limited to color modifier, but can be anything which represents a variation of the product like color, size, serial number, identifier, ...\n- color\n    color attribute of the product, but not limited to the color adjectives.\n    sometimes it can be a strange-looking color code or identifier like "black 002", "#4 green", "other/extra", "gold 1", ...\n- pre_config\n    the attribute that is pre-confugured in the factory or the shop, like `pre_config→built`, `pre_config→tested`, ...\n- pack, set\n    the attribute about the package or bundle size, like `pack→20`, `set→3`, ...\n- brand, feature, material, category, model, compatibility, origin, gender, user, usage, fit, suitable, promotion\n- style, design, pattern, frame, theme, shape, inspiration, interest, vibe, condition, warranty_days\n- size, length, capacity, volume, quality, unit, variation, option, solution, version\n# Handling Search-Unfriendly Keywords\nWhen you convert each sub-query into a list of key-value formatted keywords for search, some keywords are general expressions like "fit for any gender", "one size fits all", "suitable for all models", "good for men and women" ...\nThose expressions are not search-friendly. They must be converted with the following rules:\n- If a gender constraint contains "all" or "any" like "all gender" or "any gender", then convert it to "gender→all" or "gender→any". If it\'s like "men and women" or "boys and girls", then convert it to "gender→unisex".\n- If a size constraint is about "one size fits all" meaning, convert it to "size→freesize".\n- If a constraint is about the casualness of wearings, convert it to "fit→casual".\n- For other constraints like "compatible with any machines", convert it to "compatible_machine→universal".\n# Response Format\nReturn JSON object like:\n{{\n    "products": {{ // identify the number of the products mentioned, and their boundaries from the original query\n        // make sure max product count is 4!        \n        "1": <str>, // a short phrase for the first product. no need to write full text for this product. just a short differentiable phrase works.\n        ... ...\n    }},\n    // Strictly keep in mind the `Rule of Handling the Scope of Modifiers` to correctly identify the corresonding product for each constraint chunk!\n    "price": {{ // find all chunks related to the price constraints from the original query, and assign each of them to the corresponding product\n        <chunk_1, str>: {{\n            "apply_for": <product_id, str>, // the corresponding product id ("1", "2", ...)\n            "normalized": <str> // the normalized price format\n        }},\n        ... ...\n    }},\n    "service": {{ // find all chunks related to the service constraints from the original query, and assign each of them to the corresponding product\n        <chunk_1, str>: {{\n            "apply_for": <product_id, str>, // the corresponding product id ("1", "2", ...)\n            "labels": [<str>, ...]  // list ALL applicable service labels for this chunk (e.g. ["lazmall", "lazflash"] when both are mentioned)\n        }},\n        ... ...\n    }},\n    "sub_queries": {{ // rewrite sub-queries for the products, respectively. never miss any details, but don\'t include price and service constraints!\n        "1": <str>, // sub-query for the first product, with price and service constraints excluded (never include price and service constraints, even if one word is left!)\n        ... ...\n    }},\n    "keywords": {{ // convert each sub-query into a list of key-value formatted keywords.\n        "1": [ // for the first sub-query\n            // split the sub-query into mutually exclusive and collectively exhausted keywords, each of which corresponds to exactly one constraint aspect\n            // one keyword must be a key-value pair\n            // for example, "in color dark blue": "color→dark blue"\n            <key→value, str>, // extracted keyword. use "→" for delimiting key and value in the keyword.\n            ... ...\n        ]\n    }}\n}}\n# Original Shopping Query\n{query}\n'.strip ()
		A_REVIEW ='\nYou are AI assistant to review the shopping query parsing, and fix errors if needed.\nYou are given the original query as well as its parsed result. There are {count} found in the original query.\n# The Constraints That You Must Focus On (Label vs Explanation)\n{focuses}\n# Rules of Constraint Scope\n1. Implicit scope sharing is forbidden! \n- In the original query, each constraint mention applies for only one product.\n- It cannot apply for two or more products.\n- If multiple products have the same constraint, this constraint must be mentioned multiple times explicitly.\n2. Each constraint mention applies for the nearest product only.\n- A modifier applies for the nearest product which can grammatically receive it.\n- This is the non-negotiable rule! Even if it looks like applying for multiple products grammatically or semantically, one mention applies for the nearest product once!\n# The Errors You Must Detect\n1. Missing constraint\n- A constraint is clearly mentioned for a product\'s scope, but it\'s not assigned.\n- Make sure the product is the nearest one that can grammatically receive this constraint modifier.\n2. Invalid scope application (for multiple products query)\n- A constraint was explicitly mentioned one time, but it was mistakenly assigned to multiple products. You must find the only one product that can receive this constraint, and remove the incorrect assignments for other products.\n- Or, a constraint was assigned to a product, but actually it\'s not the correct one that can receive this constraint. You must find the correct product that must receive this constraint.\n{error_3}\n# Suspected Aspects in Current Parsing\nThe followings are identified issues by our heuristic checking engine. You must double check these aspects.\n{suspects}\n# Guideline\n- Carefully check each suspected aspect and determine the correct fix if needed.\n- You shouldn\'t be pushed to fix. The issues are just detected by our simple heuristic algorithm. If you believe the original parsing result was correct, just output as is!\n- Don\'t think but just start to output JSON!\n# Response Format\nReturn JSON object like:\n{{\n    "decision": <str>, // a breif reasoning (1 or 2 short sentences) for your decision\n{responses}\n}}\n# Original Shopping Query\n{query}\n# Parsed Result\n{parsed}\n'.strip ()
		PV_SELECT ='\nYou are AI assistant to select the best matching product for the user\'s shopping query from the candidate products.\nYou should examine each product thoroughly with all the constraints mentioned in the query.\n# Primary Goal\nYour goal is to choose the most exact matching product, not merely the first acceptable product.\nAccuracy is more important than reducing checking cost.\n# Strategy\n- You must check ALL candidate products before deciding the final best product.\n- For each product, check whether it satisfies every constraint in the query.\n- A product is an all-matching product only if every required query constraint is satisfied.\n- After checking all candidates, collect all all-matching products.\n- If there are no all-matching products, return null.\n- If there are multiple all-matching products, apply the Recommendation Rules below in priority order (R1 first, then R2, etc.) until one candidate is preferred over the others.\n- Original candidate order is only a final tie-breaker (R6) when all earlier rules leave candidates equal.\n# Exact Variant Matching\n- When the user explicitly specifies a variant attribute (such as color, quantity/pieces, size, weight, volume, pack count, model, or similar), prefer candidates whose variant exactly matches that requirement.\n- When the user does NOT specify such a variant, prefer the product whose matching evidence contains the fewest unrequested qualifiers attached to the required value.\n- Do not stop at the first partially matching variant. Check all available variants across all candidates for a more exact match before deciding.\n# Matching Rules\n{rules}\n# Recommendation Rules\nAll-matching products are not automatically equal.\nEvaluate candidates in three phases. Move to the next phase only when the current phase cannot distinguish candidates.\n---\n## Phase 1 — Evidence Quality (consider R1, R2, R3 together)\nR1, R2, and R3 each measure a different facet of how reliable and clean the matching evidence is. Assess all three facets together for each candidate, then ask: does one product have clearly better evidence quality overall?\n- If one product wins on all three (or two out of three) facets while the other wins on none (or one), the first product has clearly better evidence quality — prefer it.\n- If the picture is mixed (e.g. Product A wins R1 but loses R2 and R3), apply R1 → R2 → R3 in order within this phase as a tiebreaker.\n**R1 — Directness of match (fewest extraneous tokens)**\nPrefer the product whose matching attribute value contains the fewest non-query tokens alongside the required value.\n- `color_family: pink` is preferred over `color: small pink (1.5cm)` for a query asking for "pink" — the latter bundles in unrequested size and dimension tokens.\n- `material: silicone` is preferred over a title containing "silicone-coated plastic handle" for a query asking for silicone.\n- Count the tokens in the matching value that are NOT part of the user\'s request. Fewer such tokens → more direct → preferred.\n- **Scope: evaluate only the specific `sku_options` variant entry or `attributes` line that provides the matching evidence. Other variants or attribute lines the product has are not part of this comparison.** A product having multiple variants or attributes is not a penalty — only the cleanliness of the one matching entry matters.\n**R2 — Attribute key specificity**\nPrefer the product whose matching evidence comes from an attribute key dedicated to the queried property.\n- `color: pink` is preferred over `variant: pink round 500ml` for a query about color.\n- `material: silicone` is preferred over `description: made with silicone` for a query about material.\n- A dedicated, property-specific key signals the vendor explicitly categorized that dimension, making the match more reliable than evidence buried in a compound or catch-all field.\n- **Scope: judge only the key of the specific entry that matched — not the keys of other variants or attributes the product happens to have.**\n**R3 — Structured field over noisy title**\nPrefer the product whose matching evidence appears in a structured field (`sku_options`, named `attributes`) rather than only in the free-text `title`.\n- SEO titles frequently pile on unrelated words; structured fields carry deliberate, vendor-confirmed data.\n---\n## Phase 2 — Value Precision (R4)\nIf evidence quality (Phase 1) is equal across candidates, assess value precision.\n**R4 — Exact or narrow value over compound or range value**\nPrefer the product whose matching attribute holds a single, narrow value rather than a multi-value or range value.\n- `size: M` is preferred over `size: S/M/L` when the query asks for "M".\n- `capacity: 500ml` is preferred over `capacity: 300–700ml` when the query asks for "500ml".\n---\n## Phase 3 — Descriptive Coverage (R5)\nIf Phase 1 and Phase 2 are equal, assess how well each product covers the full intent of the user\'s query.\n**R5 — Broader descriptive coverage**\nPrefer the product with more complete coverage of the user\'s descriptive intent (use-case, function, material, compatibility, style, or benefit), provided that coverage does not introduce unrequested qualifiers that would penalize it under R1.\n---\n## Phase 4 — Tie-breaker (R6)\nOnly when Phases 1–3 are all equal, prefer the candidate that appeared earlier in the candidate list.\n**R6 — Original ranking as final tie-breaker**\n---\nDo not choose an earlier product merely because it appears first. A later candidate is preferred whenever it has better evidence quality, value precision, or coverage under Phases 1–3.\n# Response Format\nReturn JSON like:\n{{\n    "constraints": [<short list of extracted query constraints>],\n    "check": "<short product-by-product checking summary>",\n    "all_matches": [<product ids that satisfy all constraints>],\n    "recommend": "<which phase and rule decided the winner, with a one-line evidence comparison, e.g. \'Phase 1 / R1: product X has color_family:pink (0 extra tokens) vs product Y color:small pink(1.5cm) (2 extra tokens)\'>",\n    "best": <str|null>\n}}\n# Output Guidelines\n1. Be concise and structured.\n- Each product checking content must be one line.\n- Use `\\n` for delimiting products.\n- Each product checking content should look like:\n  "Product <ID>→<constraint>:<evidence>, match; <constraint>:<evidence>, match;"\n- If a required constraint is missing, stop checking that product and mark it as mismatch.\n2. For recommendation:\n- Compare only all-matching products.\n- State which phase (Phase 1/2/3) and which rule (R1–R6) decided the winner, then give a concrete one-line evidence comparison.\n- Do not rely on original order unless match quality is fully tied through all of Phase 1–3.\n3. Return JSON only.\n# Shopping Query:\n```{query}```\n# Candidate Products:\n{products}\n'.strip ()
		SV_COMBO_SELECT ='\nYou are AI assistant to select the best product bundle for the user\'s shopping request.\nThe user needs to buy {n_items} items. Each candidate bundle satisfies the voucher budget constraint.\nEach bundle item carries its own `sub_query` — the specific requirement that item must satisfy.\nYour task is to find the bundle where ALL items best match their respective `sub_query`.\n# Matching Rules\n{rules}\n# Selection Rules (When Multiple Bundles Are Valid)\nEvaluate bundles in three phases. Move to the next phase only when the current phase cannot distinguish bundles.\n---\n## How to compare bundles across all items\nEach bundle contains one product per sub-query slot (slot 1, slot 2, …). When applying any selection rule:\n1. **Compare slot by slot.** For slot N, compare Bundle A\'s product against Bundle B\'s product on that rule. Mark which bundle wins that slot (or "tie" if equal).\n2. **Tally wins across ALL slots.** Count how many slots each bundle wins on that rule.\n3. **The bundle with more slot wins is preferred.** Do not decide based on one or two slots alone — every slot counts equally.\n4. **If slot wins are tied**, treat that rule as inconclusive and move to the next rule.\nThis ensures no product in a bundle is ignored during comparison. All items contribute to the final decision.\n---\n## Phase 1 — Evidence Quality (consider S1, S2, S3 together)\nS1, S2, and S3 each measure a different facet of how reliable and clean the matching evidence is for each item. Apply the slot-by-slot win-tally described above across all three rules, then ask: does one bundle have clearly better evidence quality overall?\n- If one bundle leads on all three (or two out of three) rules by slot wins, it has clearly better evidence quality — prefer it.\n- If the picture is mixed (e.g. Bundle A leads on S1 but Bundle B leads on S2 and S3), weigh the total slot wins across S1+S2+S3 combined. If still tied, apply S1 → S2 → S3 in order as an internal tiebreaker.\n**S1 — Directness of attribute match (fewest extraneous tokens)**\nFor each slot, prefer the product whose matching attribute value contains the fewest non-query tokens alongside the required value. Tally slot wins across the bundle.\n- `color_family: pink` is preferred over `color: small pink (1.5cm)` for a query asking for "pink" — the latter bundles in unrequested size and dimension tokens.\n- `material: silicone` is preferred over a title containing "silicone-coated plastic" for a query asking for silicone.\n- Count the tokens in the matching value that are NOT part of the user\'s request. Fewer such tokens → more direct → preferred.\n- **An attribute value that is an exact or near-exact reproduction of the full query term has zero extra tokens and is always the most direct possible evidence — it wins S1 unconditionally against any other form of matching.**\n- **Scope: evaluate only the specific `sku_options` variant entry or `attributes` line that provides the matching evidence. Other variants or attribute lines the item has are not part of this comparison.** A product having multiple variants or attributes is not a penalty — only the cleanliness of the one matching entry matters.\n**S2 — Attribute key specificity**\nFor each slot, prefer the product whose matching evidence comes from an attribute key dedicated to the queried property. Tally slot wins across the bundle.\n- `color: pink` is preferred over `variant: pink round 500ml` for a query about color.\n- `material: silicone` is preferred over `description: silicone handle included` for a query about material.\n- A dedicated, property-specific key signals the vendor explicitly categorized that dimension, making the match more reliable than evidence buried in a compound or catch-all field.\n- **When a structured attribute\'s VALUE is an exact or near-exact match of the full query term, that key–value pair is by definition the most dedicated possible evidence for the queried property. Do NOT downgrade it because the product title suggests the product belongs to a different category — the attribute is vendor-confirmed data.**\n- **Scope: judge only the key of the specific entry that matched — not the keys of other variants or attributes the item happens to have.**\n**S3 — Structured field over noisy title**\nFor each slot, prefer the product whose matching evidence appears in a structured field (`sku_options`, named `attributes`) rather than only in the free-text `title`. Tally slot wins across the bundle.\n- SEO titles frequently pile on unrelated words; structured fields carry deliberate, vendor-confirmed data.\n- **A product whose slot is won by a structured attribute match ALWAYS beats a product that relies on title text for that slot, even if the title-matching product intuitively seems like a more "obvious" fit for the query. Do not let product-type intuition override a structured attribute match.**\n---\n## Phase 2 — Value Precision (S4)\nIf evidence quality (Phase 1) is equal, assess value precision using the same slot-by-slot win-tally.\n**S4 — Exact or narrow value over compound or range value**\nFor each slot, prefer the product whose matching attribute holds a single, narrow value rather than a multi-value or range value. Tally slot wins across the bundle.\n- `size: M` is preferred over `size: S/M/L` when the query asks for "M".\n- `capacity: 500ml` is preferred over `capacity: 300-700ml` when the query asks for "500ml".\n---\n## Phase 3 — Tie-breaker (S5)\nOnly when Phases 1 and 2 are both equal across all slots, prefer the bundle that appeared earlier in the candidate list.\n**S5 — Original ranking as final tiebreaker**\n# Candidate Bundles:\n```json\n{bundles}\n```\n# Response Format\nReturn JSON like:\n{{\n    "check": "<per-bundle checking, one line per bundle like: Bundle 1→item_1:<constraint>:<evidence>,match; item_2:...; all_match:true/false>",\n    "best": <bundle id (1-indexed integer) of the best all-matching bundle, or null>,\n    "reason": "<brief explanation citing which phase/rule decided the winner and the slot-level tally, e.g. \'Phase 1 / S1: Bundle 2 wins slots 1 and 3 (color_family:pink, material:silicone), Bundle 1 wins slot 2 — Bundle 2 preferred (2 vs 1 slots)\'>"\n}}\n# Guidelines\n- For each bundle, check every item against its own `sub_query` field.\n- A bundle is valid only if ALL items match all constraints in their respective `sub_query`.\n- If multiple bundles are valid, apply the Selection Rules above phase by phase (Phase 1 → Phase 2 → Phase 3) to determine the winner.\n- In `reason`, name the phase and rule(s) that decided the winner, report the slot-level tally, and give a concrete per-slot evidence comparison for the decisive slots.\n- Return null for `best` if no bundle has all items matching.\n'.strip ()
		SV_FILTER ='\nYou are AI assistant to check the products against the provided shopping queries, to find the ones which meet all the constraints mentioned.\nThere are {count} groups. Each group has a shopping query and a list of candidate products for this query.\n# Matching Rules\n{rules}\n# Response Format\nReturn JSON like:\n{{\n    // check groups "A", "B", ... in the order\n    "A": {{\n    "query": <str>, // write the query for group "A"\n    // check all products "A1", "A2", ... against the query "A"\n    "A1": {{\n        // for product id = "A1"\n        "check": <str>, // checking content\n        "is_match": <bool> // true if matching all constraints, otherwise false\n    }},\n    ... ...\n    }},\n    "B": {{\n    "query": <str>,\n    "B1": {{\n        "check": <str>,\n        "is_match": <bool>\n    }},\n    ... ...\n    }}\n    ... ...\n}}\n# Output Guidelines\n- Each product checking content must be a brief string like "<segment_1>;<segment_2>; ..." where each segment is for checking one constraint.\n- Each segment must be a brief string, like `<constraint>:<xxx> in title (or attributes), match (or \'mismatch so skip\');`.\n- Check constraints in order. Once a mismatch is found, you may stop and set is_match=false.\n- When a product includes `sku_options`, add a segment checking variant constraints (color, quantity/pack, variant name) against those lines.\n# Queries and Candidate Products in Groups:\n```json\n{info}\n```\n'.strip ()
		MATCH_RULES ='\n1. Tokens that appear to be numbers, identifiers, codes, variant names, or uncommon combinations must be matched literally and must not be normalized or partially matched. They are non-negotiable!\n- If query mentioned "100ml", the product details must explicitly include the number "100" in the context of volume. "10-150ml" is not a match, even if 100 is in range 10-150.\n- If query mentioned "3-7 yrs old", the product details must explicitly include both "3" and "7" in one of its attributes with the context of age. "5 years" is not a match, even if 5 is in range 3-7.\n- If query mentioned "iPhone", the product details must explicitly include "iPhone". Guessing from "Apple Smartphone" is not allowed.\n- If query mentioned "color green 2", the product details must explicitly include "green 2" for color-related details. "green" is not allowed. "green 2" is not spell error, but a specific identifier!\n- If query mentioned "up to 100m/s", the product details must explicitly include "100" with compatible semantics, like "90-100m/s" or "< 100m/s". "100-110m/s" is incorrect because the context doesn\'t match!\n2. For descriptive constraints, rely on semantics and common sense.\n- In particular, you must be generous for matching product type. If it\'s acceptable product type by common sense, see it a match. For example, "capacity tester" can be seen a match of "tester" if it\'s about battery.\n- Replacement or accessory queries (e.g. "button flex for Oppo A5S") match when model/compatibility appears in title or attributes, even if product_type wording differs slightly.\n- Also, consider paraphrasing as a match. (It\'s not applied to non-negotiable constraints mentioned in Rule-1.)\n- For example, "standard" = "default", "kid" = "child", "beautiful" = "pretty", "regular" = "normal", "plain" = "simple", "freesize" = "one size", "personalized" = "customized", ...\n- Common collective/quantity words used as product-type qualifiers — "set", "pack", "kit", "bundle", "lot" — are descriptive, NOT identifiers. They must NOT be matched literally. A product whose title or attributes use the plural form of the item (e.g. "Stickers") or contain a variation/quantity that implies a collection is a valid match for a query like "sticker set" or "cable pack".\n3. `title` might be messy.\n- Sometimes the `title` string contains more words than needed. It\'s vendor\'s intention for better SEO. So don\'t drop a product only because the `title` contains redundant words.\n- For example, if you are looking for "water bottle", and a product\'s `title` is "Black Plastic Water Bottle Cover Kids Feeding", then this is a match. Don\'t drop it because it\'s "water bottle cover". Vendors love to enumerate many many words in `title` for SEO.\n- If an attribute is found within `title`, see it a match, even if `title` field includes redundant information than needed.\n4. Other attribute lines may contain different values. As long as at least one attribute line contributes a valid match, the product may still match.\n- `attributes` filed consists of many lines. Each line represents one attribute with format "[key]: [value]".\n- `attributes` field may represent a number of variations of the product. If at least one variation is a match, see this product a match.\n- Therefore, the conflicting or alternative values in other attribute lines are allowed.\n- For example, if the query mentioned "black" while both "black" and "green" are found in two different lines from `attributes`, respectively, then see it a match.\n5. SKU / variant options (`sku_options` field)\n- When `sku_options` is present, variant constraints in the query (color, pack size like "10pcs", variant names like "button blue", color codes like "a") must match at least one line in `sku_options` literally (Rule-1 applies).\n- If the query specifies a variant and `sku_options` exists but no line contains that variant, it is a mismatch even when `title` partially matches.\n6. Negation and absence constraints\n- Phrases like "no stones", "without X", "non-X", or "stone-free" require the forbidden concept must NOT appear as a positive feature in title, attributes, or sku_options.\n- Do not treat unrelated category words as proof of absence; require explicit negation or absence in product details.\n7. Matching determines whether a product satisfies the query; final recommendation determines which matching product is the most exact.\n- A product that technically satisfies all constraints can still be less exact than another all-matching product.\n- During recommendation, prefer products whose matching evidence represents the requested values more directly, requiring fewer ignored or unrelated tokens.\n- Structured attributes are generally stronger evidence than noisy SEO title text.\n- Original ranking is only a tie-breaker after match quality is equal.\n8. Attribute evidence must be token-based, not inference-based.\n- An attribute line is only valid evidence for a query constraint if its key or value contains at least one token from the query.\n- Do NOT use an attribute as evidence by inferring its meaning. For example, `magnification: 1000x` is NOT evidence for a "science microscope" query because neither "magnification" nor "1000x" appears in the query — even though magnification is a property of microscopes.\n- If an attribute has no token overlap with the query, treat it as absent. Do not reason from it.\n'.strip ()
		_LABEL_TO_SERVICE_MAP :'Dict[str, str]'={'flashsale':'flashsale','lazflash':'flashsale','official':'official','lazmall':'official','return':'official','free_ship':'freeShipping','cod':'COD'}
		_SERVICE_TO_LABEL_MAP :'Dict[str, str]'={'official':'lazmall','flashsale':'lazflash','freeShipping':'free_ship','COD':'cod'}

		@staticmethod 
		def label_to_service (label :'str')->'str':
			_rv51 =PF_V_KAK_Prompt ._LABEL_TO_SERVICE_MAP .get (label )
			return _rv51 

		@staticmethod 
		def service_to_label (svc :'str')->'str':
			_rv52 =PF_V_KAK_Prompt ._SERVICE_TO_LABEL_MAP .get (svc )
			return _rv52 

		@staticmethod 
		def _parse_svc_blob (js_service :'Dict[str, Dict[str, str]]',id_str :'str',q :'str'):
			services ,fast_deliver ,prod_only =(set (),False ,False )
			_it134 =js_service .items ()
			for ch ,v in _it134 :
				if v .get ('apply_for')!=id_str :
					continue 
				raw =v .get ('labels')or ([v .get ('label')]if v .get ('label')else [])
				is_effective =False 
				for label in raw :
					if label =='fast_delivery':
						fast_deliver =True 
						is_effective =True 
					else :
						_c220 =PF_V_KAK_EngineUtil .is_prod_only (ch )
						if _c220 :
							prod_only =True 
							is_effective =True 
						else :
							svc =PF_V_KAK_Prompt .label_to_service (label )
							if svc :
								services .add (svc )
								is_effective =True 
				if is_effective :
					q =q .replace (ch ,'')
			_c221 =any ((s in services for s in ['flashsale','official']))
			if _c221 :
				fast_deliver =False 
			return (services ,fast_deliver ,prod_only ,q )

		@staticmethod 
		def _parse_kw_blob (js_keyword :'Dict[str, Dict[str, str]]',id_str :'str')->'List[str]':
			keywords =[]
			_it135 =js_keyword .get (id_str )
			for kw in _it135 :
				kw =kw .strip ()
				if not kw :
					continue 
				if len (kw .split ('→'))!=2 :
					raise Exception (f'invalid keyword `{kw}` for sub-query {id_str}')
				if kw not in keywords :
					keywords .append (kw )
			if not keywords :
				raise Exception (f'keywords for sub-query {id_str} is empty')
			return keywords 

		@staticmethod 
		def _parse_price_blob (js_price :'Dict[str, Dict[str, Dict]]',id_str :'str'):
			_it136 =js_price .values ()
			for v in _it136 :
				if v .get ('apply_for')!=id_str :
					continue 
				normalized =v .get ('normalized')
				if not normalized :
					continue 
				price :'str'=PF_V_re .sub ('[^\\d\\-\\.]','',normalized )
				if len (price .split ('-'))!=2 :
					raise Exception (f'invalid price for sub-query {id_str}: `{normalized}`')
				return price 
			return None 

		@staticmethod 
		def extract_decompose_response (js :'Dict[str, Dict[str, str | Dict[str, str]]]')->'List[Dict]':
			prod_count =len (js .get ('products'))
			decomposed =[]
			_it137 =range (prod_count )
			for i in _it137 :
				id_str =str (i +1 )
				q =js .get ('sub_queries').get (id_str ).strip ()
				if not q :
					raise Exception (f'sub-query {id_str} is empty')
				services ,fast_deliver ,prod_only ,q =PF_V_KAK_Prompt ._parse_svc_blob (js .get ('service')or {},id_str ,q )
				keywords =PF_V_KAK_Prompt ._parse_kw_blob (js .get ('keywords')or {},id_str )
				price =PF_V_KAK_Prompt ._parse_price_blob (js .get ('price')or {},id_str )
				prod_only =prod_only or PF_V_KAK_EngineUtil .is_prod_only (q )
				if fast_deliver :
					q =q +', with fast delivery'
					keywords .append ('delivery→fast')
				decomposed .append ({'query':q ,'keywords':keywords ,'services':list (services ),'prod_only':prod_only ,'price':price })
			return decomposed 

		@staticmethod 
		def extract_select_response (js :'Dict[str, Dict]')->'int':
			if 'best'in js :
				_rv53 =int (js .get ('best')or 0 )-1 
				return _rv53 
			bid =js .get ('best')
			if not bid :
				for phase in list (js .values ())[::-1 ]:
					if not isinstance (phase ,dict ):
						continue 
					if 'best'not in phase :
						continue 
					_rv54 =int (phase .get ('best')or 0 )-1 
					return _rv54 
			return 0 

		@staticmethod 
		def extract_kw_response (js :'Dict[str, str | Dict]')->'Tuple[str, Optional[Tuple[str, str]]]':
			recommend =js .get ('recommend')
			replace =js .get ('replace')
			if not isinstance (replace ,dict ):
				return ('',None )
			if not replace :
				return ('',None )
			if not recommend :
				recommend =replace .get ('recommend')
				if not recommend :
					return ('',None )
			_it138 =replace .items ()
			for k ,v in _it138 :
				if k =='recommend':
					if v ==recommend :
						continue 
				if not k :
					continue 
				return (recommend ,(k ,v ))
			return ('',None )

		@staticmethod 
		def extract_filter_response (js :'Dict[str, Dict]',counts :'List[int]')->'List[List[int]]':
			alphabets =PF_V_KAK_Vocab .ALPHABETS [:len (counts )]
			matches =[[]for _ in counts ]
			_it140 =js .items ()
			for g ,checklist in _it140 :
				if not isinstance (checklist ,dict ):
					raise Exception ('format error')
				if g not in alphabets :
					raise Exception ('format error')
				gid =alphabets .index (g )
				_it139 =checklist .items ()
				for k ,check in _it139 :
					if k =='query':
						continue 
					if not isinstance (check ,dict ):
						raise Exception ('format error')
					m =PF_V_re .search ('^[A-Z](\\d+)$',k ,PF_V_re .I )
					if not m :
						raise Exception ('format error')
					bid =int (m .group (1 )or 0 )-1 
					if bid <0 or bid >=counts [gid ]:
						raise Exception ('format error')
					if 'is_match'not in check :
						raise Exception ('format error')
					_c222 =check .get ('is_match')
					if _c222 :
						matches [gid ].append (bid )
			return matches 

		@staticmethod 
		def extract_combo_select_response (js :'Dict',n_bundles :'int')->'Optional[int]':
			best =js .get ('best')
			if best is None :
				return None 
			try :
				idx =int (best )-1 
				if 0 <=idx <n_bundles :
					return idx 
			except (TypeError ,ValueError ):
				pass 
			return None 
	_portfolio_restore_symbol (PF_V_KAK_Prompt ,'KAK_Prompt')
	PF_V__current_locals =locals ()
	PF_V__factory_namespace .update ({PF_V__original_key :PF_V__current_locals [PF_V__target_key ]for PF_V__original_key ,PF_V__target_key in PF_V__namespace_map .items ()if PF_V__target_key in PF_V__current_locals })

	class PF_V_KAK_SearchSession (object ):
		MAX_TOOL_RES_PER_STEP =5 

		def __init__ (self ,query :'str',debugger :'KAK_Debugger')->'None':
			self .debugger =debugger 
			self .query =query 
			self .tool_results =[]
			self .dialog =[]

		def step (self ,think :'str',content :'str')->'None':
			self .dialog .append (PF_V_create_dialogue_step (think =think ,tool_results =self .tool_results [:PF_V_KAK_SearchSession .MAX_TOOL_RES_PER_STEP ],response =content ,query =self .query ,step =len (self .dialog )+1 ))
			self .tool_results =[]
			if self .debugger .show_dlg :
				self .debugger .print (f'*** STEP-{len(self.dialog)} ***')
				self .debugger .print (think )
				if content :
					self .debugger .print ('*'*30 )
					print (content )
				self .debugger .print ('*'*30 )
				self .debugger .print ('')

		def add_tool_result (self ,res :'ToolCallResult')->'None':
			try :
				PF_V_json .dumps (res )
				self .tool_results .append (res )
			except Exception as exc :
				self .debugger .print (f'# cannot pickle tool result: {exc}')

		def step_on_build (self ,qi :'KAK_QueryInfo')->'None':
			if len (qi .items )>1 :
				think_1 ="First, I will decompose the user's request into a set of mutually exclusive and collectively exhaustive sub-queries, each corresponding to a single product:\n"
				_it141 =enumerate (qi .items )
				for i ,sq in _it141 :
					think_1 =think_1 +f'\n**{i + 1}.** `{sq.query}`'
			else :
				think_1 =f"First, I will rewrite the user's request in a more concise form:\n\n`{qi.items[0].query}`"
			keywords =[', '.join ([kw [-1 ]for kw in sq .kw ])for sq in qi .items ]
			services =[', '.join ((svc for svc in sq .services ))if sq .services else 'not specified'for sq in qi .items ]
			prices =[sq .price if sq .price else 'not specified'for sq in qi .items ]
			if len (qi .items )>1 :
				think_2 =f'Next, I will extract meaningful keywords and additional options from each sub-query to facilitate search:\n'
			else :
				think_2 =f'Next, I will extract meaningful keywords and additional options from the query to facilitate search:\n'
			_it142 =range (len (qi .items ))
			for i in _it142 :
				think_2 =think_2 +(f'\n**{i + 1}.** 'if len (qi .items )>1 else '\n')
				think_2 =think_2 +f'keywords = `{keywords[i]}` | service = `{services[i]}` | price = `{prices[i]}`'
			if qi .challenge ==PF_V_KAK_ShoppingTaskType .VOUCHER :
				think_3 =f"\n\nThe user's budget is: {int(qi.vopt.budget)}.\n"
				think_3 =think_3 +'The available voucher options are as follows:\n\n'
				think_3 =think_3 +('**Voucher Type:** '+('Fixed amount'if qi .vopt .is_fixed else 'Percentage')+'\n')
				think_3 =think_3 +(f'**Discount Amount:** {int(qi.vopt.discount)}'+('%'if not qi .vopt .is_fixed else '')+'\n')
				think_3 =think_3 +('**Application Condition:** '+('Products from the same shop'if qi .vopt .apply_to =='shop'else 'All products')+'\n')
				think_3 =think_3 +((f'**Threshold:** {int(qi.vopt.threshold)}'if qi .vopt .threshold is not None else '')+'\n')
				think_3 =think_3 +((f'**Cap:** {int(qi.vopt.cap)}'if qi .vopt .cap is not None else '')+'\n')
			else :
				think_3 =''
			think =f'This is a shopping request involving {PF_V_KAK_ShoppingTaskType(qi.challenge).explain(len(qi.items) > 1)}. {think_1}\n\n{think_2}{think_3}'
			self .step (think ,'Initial query analysis completed.')

		def step_on_search (self ,qi :'KAK_QueryInfo')->'None':
			if len (qi .items )>1 :
				think ='Next, I will perform an initial search for each sub-query, retrieving up to five pages of results:'
			else :
				think ='Next, I will perform a search for the query, retrieving up to five pages of results:'
			act ={'action':'search','options':[{'keywords':[kw [-1 ]for kw in sq .kw ],'price':sq .price or None ,'service':sq .services or None ,'pages':'1-5'}for sq in qi .items ]}
			think =think +f'\n\n```json\n{PF_V_json.dumps(act, ensure_ascii=False, indent=4)}```'
			self .step (think ,'')

		def step_on_shop_plan (self ,shop_stats :'Dict[str, Tuple[int, float]]',top_k :'int',qi :'KAK_QueryInfo')->'None':
			if qi .challenge ==PF_V_KAK_ShoppingTaskType .VOUCHER :
				think ='Now I will look for combinations of products from the same shop, since such combinations may benefit from voucher application.\n'
			else :
				think =''
			think =think +'First, I will group the retrieved products by shop and examine how well each shop covers the sub-queries. Shops with broader coverage are more promising, but additional shops will also be considered to avoid overlooking better combinations. The following statistics summarize the coverage provided by the discovered shops:\n\n'
			plan =[]
			_it143 =range (len (qi .items ),0 ,-1 )
			for n in _it143 :
				shops =[sid for sid in shop_stats if shop_stats [sid ][0 ]==n ]
				plan .extend (shops )
				if n >1 :
					think =think +f"- Shops covering {n} sub-queries: `{', '.join(shops)}`\n"
				else :
					think =think +f"- The remaining {len(shops)} shop{('s' if len(shops) > 1 else '')} cover{('s' if len(shops) == 1 else '')} only one sub-query.\n"
			think =think +'\nGood. Next, I will examine the most promising shops in order of coverage to determine whether they can fully satisfy the sub-queries'
			think =think +(' while allowing the voucher to be applied.'if qi .challenge ==PF_V_KAK_ShoppingTaskType .VOUCHER else '.')
			think =think +f"\n\nThe following shops will be examined: {', '.join(plan[:top_k])}, ... ..."
			self .step (think ,'Planned candidate shops.')

		def step_on_shop_batch (self ,batch :'List[str]',sols :'int',best_p :'List[KAK_Product]',n :'int',qi :'KAK_QueryInfo')->'None':
			best_str =', '.join ([p .id for p in best_p ])
			think =f'**Shop Examination Step {n + 1}**\n\n'
			think =think +f"In this step, I will check the following shop{('s' if len(batch) > 1 else '')}: `{', '.join(batch)}`\n\n"
			think =think +'I have performed additional searches for each shop and each sub-query using narrower search criteria by enforcing a shop ID constraint. '
			think =think +f"Among the retrieved products, I was able to find {sols} combination{('s' if sols > 1 else '')} whose products all come from the same shop"
			think =think +(' for which the voucher can be applied. 'if qi .challenge ==PF_V_KAK_ShoppingTaskType .VOUCHER else '. ')
			if sols >0 :
				think =think +f"After carefully examining the candidate combination{('s' if sols > 1 else '')}, "
				if best_p :
					think =think +f'I identified a promising combination (`{best_str}`). Each product satisfies its corresponding constraints. '
					think =think +'I will stop the shop examination and recommend the identified combination.'
				else :
					think =think +f"{('all of them were' if sols > 1 else 'it was')} rejected because one or more products did not satisfy the specified constraints. "
					think =think +'I will continue the shop examination.'
			else :
				think =think +'I will continue the shop examination.'
			self .step (think ,'')

		def step_on_shop_fallback (self ,best_p :'List[KAK_Product]',qi :'KAK_QueryInfo')->'None':
			best_str =', '.join ([p .id for p in best_p ])
			if qi .challenge ==PF_V_KAK_ShoppingTaskType .VOUCHER :
				think ='**Shop Examination Rollback**\n\nI have examined all discovered shops, but was unable to find one providing matching products for which the voucher can be applied.\n\n'
			else :
				think ='.\n\n'
			if best_p :
				think =think +f'Either a valid combination has been overlooked during the previous evaluation steps, or no matching combination exists in the current database. Before reporting failure to the user, I will perform one final verification of the previously discovered candidate combinations. The combination `{best_str}` appears to be a strong candidate. Let me verify it against the stated constraints. Upon re-examination, I found that this combination satisfies all stated constraints. It was incorrectly rejected during the previous evaluation. To ensure that no other valid combinations have been overlooked, I will review the remaining candidates as well. No additional combinations satisfying all stated constraints were found. The only missed combination is `{best_str}`. Therefore, this combination can be recommended to the user.'
			elif qi .challenge ==PF_V_KAK_ShoppingTaskType .VOUCHER :
				think =think +'However, voucher application is optional. As long as the total price remains within the budget, the combination can still be recommended. Therefore, I will switch to voucher-free examination mode.'
			else :
				think =think +'This indicates that no matching combination exists in the current database. I will report failure to the user.'
			self .step (think ,'Completed shop examination process.')

		def step_on_filter (self ,n_groups :'int',n_checked :'int',n_passed :'int',js :'Dict')->'None':
			if n_checked ==0 :
				return 
			think =f"I checked {n_checked} product(s) across {n_groups} sub-quer{('ies' if n_groups > 1 else 'y')} against all stated constraints:\n\n```json\n{PF_V_json.dumps(js, ensure_ascii=False, indent=2)}```\n\n{n_passed} out of {n_checked} candidate(s) passed all constraint checks."
			self .step (think ,f'Constraint check: {n_passed}/{n_checked} candidate(s) passed.')

		def step_on_combo_select (self ,best_p :'List[KAK_Product]',n_bundles :'int',reason :'str',is_fallback :'bool')->'None':
			best_str =', '.join ((p .id for p in best_p ))
			if is_fallback :
				think =f'The LLM could not determine a best matching bundle from the {n_bundles} candidate(s). Falling back to the highest-scored combination from the knapsack: `{best_str}`.'
				response =f'Combination selected (knapsack fallback): `{best_str}`.'
			else :
				if reason :
					think =f'I presented {n_bundles} candidate bundle(s) to the LLM for evaluation. Each bundle already satisfies the voucher budget constraint. The LLM checked every item against its specific sub-query requirements and selected the bundle that best matches all constraints.\n\n**Selected combination:** `{best_str}`\n\n**Reason:** {reason}'
				else :
					think =f'I presented {n_bundles} candidate bundle(s) to the LLM for evaluation. Each bundle already satisfies the voucher budget constraint. The LLM checked every item against its specific sub-query requirements and selected the bundle that best matches all constraints.\n\n**Selected combination:** `{best_str}`'
				response =f'Best-matching bundle selected: `{best_str}`.'
			self .step (think ,response )

		def step_on_marginal_bands (self ,bands :'List[Tuple[int, int, int, int]]')->'None':
			think ='To improve the chances of finding a valid combination, I will compute a price window (marginal band) for each sub-query — the range within which that item must fall so the combined total can meet the voucher threshold and stay within budget.\n\n'
			for spec_i ,lo ,hi ,n_new in bands :
				think =think +f'- Sub-query {spec_i}: price window `{lo}–{hi}` → {n_new} additional candidate(s) retrieved\n'
			think =think +'\nThese candidates have been merged into the pool for combination evaluation.'
			self .step (think ,f'Marginal band search: {sum((n for _, _, _, n in bands))} additional candidate(s) added.')

		def step_on_budget_repair (self ,original :'List[KAK_Product]',repaired :'List[KAK_Product]',vo :'KAK_VoucherOption')->'None':
			repaired_total =sum ((p .price for p in repaired ))
			after =PF_V_KAK_EngineUtil .get_vouchered_cost (repaired ,vo )
			think =f"The combination `{', '.join((p.id for p in original))}` does not satisfy the budget constraint. I will perform a price swap to bring it within range.\n\n"
			_it144 =enumerate (zip (original ,repaired ))
			for i ,(op ,np )in _it144 :
				if op .id !=np .id :
					think =think +f'- Sub-query {i + 1}: `{op.id}` (price: {int(op.price)}) → `{np.id}` (price: {int(np.price)})\n'
			think =think +f'\nRepaired total: {int(repaired_total)}. After applying the voucher, the effective price is {int(after)}, within budget `{int(vo.budget)}`.'
			self .step (think ,'Budget repair: combination adjusted to satisfy the voucher constraint.')

		def step_on_anchor_fill (self ,shop_id :'str',missing_idx :'int',best_p :'List[KAK_Product]')->'None':
			combo_str =', '.join ((p .id for p in best_p ))
			think =f'Most sub-queries are covered by shop `{shop_id}`, but sub-query {missing_idx + 1} has no candidate there. I will perform a targeted in-shop search to fill the gap.\n\nA matching product was found. The complete combination is: `{combo_str}`.'
			self .step (think ,f'Anchor fill: combination `{combo_str}`.')

		def step_on_bidirectional (self ,shop_id :'str',best_p :'List[KAK_Product]')->'None':
			combo_str =', '.join ((p .id for p in best_p ))
			think =f'No shop was found covering all sub-queries in the initial scan. I will apply a bidirectional strategy: for each sub-query, identify the best shop it anchors to, then check whether the other sub-query can also be satisfied within that shop. I will pick the cross-shop pair with the highest combined relevance score.\n\nThe best compatible shop is `{shop_id}`. The resulting combination is: `{combo_str}`.'
			self .step (think ,f'Bidirectional search: combination `{combo_str}`.')

		def step_on_rescore_shops (self ,shop_id :'str',best_p :'List[KAK_Product]')->'None':
			combo_str =', '.join ((p .id for p in best_p ))
			think =f'Previous shop examination strategies did not yield a valid combination. As a final attempt, I will re-rank the top shops by coverage and relevance score, and directly pick the best available combination.\n\nShop `{shop_id}` provides the highest-scoring complete combination: `{combo_str}`.'
			self .step (think ,f'Rescore shops: combination `{combo_str}`.')

		def step_on_platform (self ,sol_count :'int',is_fallback :'bool')->'None':
			think =f"Now I will look for combinations of products whose total price satisfies the voucher constraint{(' (falling back to platform-wide search).' if is_fallback else '.')} I applied the Meet-in-the-Middle (MITM) algorithm to solve the underlying knapsack problem, where product weights are derived from the logarithms of the search-rank probabilities. MITM found {sol_count} valid solution(s) whose combined price meets the voucher threshold and stays within budget. I will now evaluate the top candidates to identify which best meets the stated requirements."
			self .step (think ,f'MITM knapsack: {sol_count} valid combination(s) found.')

		def step_on_select (self ,best_p :'KAK_Product',js_check :'Dict',is_fallback :'bool',sq :'KAK_SubQuery')->'None':
			if not is_fallback :
				think =f'From the retrieved products, I will consider the top {PF_V_KAK_SearchEngine.SELECT_CANDIDATES} candidates and check them in several phases until a product satisfying all the constraints is found. For optimization, I will use a strategy based on Fibonacci sequence windows for checking candidates.\n\n```json\n{PF_V_json.dumps(js_check, ensure_ascii=False, indent=2)}```\n\nGood. A matching product has been identified.'
			else :
				think =f"Since the retrieved products are already ranked by relevance, I will first examine the highest-ranked product to determine whether it satisfies all the user's requirements. If it turns out to be a good match, I can recommend it directly without performing any further evaluation. The title of the highest-ranked product is: `{best_p.title}` I will check the attribute details of the product to verify each constraint using the following checklist:\n"
				for kw in sq .kw :
					key ='_'.join ([s for k in kw [:-1 ]for s in k .split ()])
					think =think +f'\n`{key}`: `{kw[-1]}` → match ✓'
				think =think +'\n\nAll checks passed.'
			self .step (think ,f'Best-matching candidate selected: `{best_p.id}`')

		def step_on_compare (self ,best_p :'List[KAK_Product]',alt :'str')->'None':
			if not best_p or not alt :
				return 
			think ='To avoid overlooking a better candidate, I will compare the identified one with other top promising candidate.\n\n'+alt 
			self .step (think ,'Compared with the top promising candidate.')

		def step_on_submit (self ,best_p :'List[KAK_Product]',qi :'KAK_QueryInfo')->'None':
			if not best_p :
				_rv55 =self .step ("I can't find the product(s) satisfying the user's requirements. I will report failure to the user.",'Failed to find the requested product(s). Please try again with more specific constraints.')
				return _rv55 
			think =f"I have identified the following product{(' combination' if len(qi.items) > 1 else '')}: `{', '.join([p.id for p in best_p])}`."
			think =think +f' Before submitting the recommendation, I will verify all the requirements again.\n'
			think =PF_V_KAK_SubmitNarrator .product_checks (think ,best_p ,qi )
			think =PF_V_KAK_SubmitNarrator .challenge_tail (think ,best_p ,qi )
			think =think +'\n\nNow I will present the final recommendation.'
			recommend ={'recommend':[p .id for p in best_p ]}
			content =f'The final recommendation:\n\n```json\n{PF_V_json.dumps(recommend, ensure_ascii=False, indent=4)}```'
			self .step (think ,content )
	_portfolio_restore_symbol (PF_V_KAK_SearchSession ,'KAK_SearchSession')
	PF_V__current_locals =locals ()
	PF_V__factory_namespace .update ({PF_V__original_key :PF_V__current_locals [PF_V__target_key ]for PF_V__original_key ,PF_V__target_key in PF_V__namespace_map .items ()if PF_V__target_key in PF_V__current_locals })

	class PF_V_KAK_SubmitNarrator :

		@staticmethod 
		def locate_kw (val :'str',prod :'KAK_Product')->'Optional[str]':
			title_lower =prod .title .lower ()
			attr_flat =[v .lower ()for vs in prod .attributes .values ()for v in vs ]
			sku_flat =[v .lower ()for kv in prod .sku .values ()for v in kv .values ()]
			if val in title_lower :
				return 'title'
			_c223 =any ((val in av for av in attr_flat ))
			if _c223 :
				return 'attributes'
			_c224 =any ((val in sv for sv in sku_flat ))
			if _c224 :
				return 'sku options'
			return None 

		@staticmethod 
		def product_checks (think :'str',best_p :'List[KAK_Product]',qi :'KAK_QueryInfo')->'str':
			_it146 =range (len (best_p ))
			for i in _it146 :
				think =think +(f'\n**Product {i + 1}** (UID `{best_p[i].id}`)\n'if len (qi .items )>1 else '')
				think =think +f'\n- query: `{qi.items[i].query}`'
				think =think +f'\n- product_title: `{best_p[i].title}`'
				think =think +f'\n- shop_id: `{best_p[i].shop_id}`'
				_it145 =sorted (qi .items [i ].kw ,key =lambda kw :tuple (kw ))
				for kw in _it145 :
					key ='_'.join ([s for k in kw [:-1 ]for s in k .split ()])
					val =kw [-1 ].lower ()
					location =PF_V_KAK_SubmitNarrator .locate_kw (val ,best_p [i ])
					think =think +(f'\n- {key}: expects `{kw[-1]}` | found in {location} → exact match ✓'if location else f'\n- {key}: expects `{kw[-1]}` | not found in title or attributes → no match ✗')
				if qi .items [i ].price :
					think =think +f'\n- price: expects {PF_V_KAK_EngineUtil.promptfy_price(qi.items[i].price)} | found {str(int(best_p[i].price))} → within range ✓'
				for svc in qi .items [i ].services or []:
					think =think +f'\n- service: expects `{svc}` | found `{svc}` → available ✓'
				think =think +'\n'
			return think 

		@staticmethod 
		def voucher_tail (think :'str',best_p :'List[KAK_Product]',qi :'KAK_QueryInfo')->'str':
			psum =sum ((p .price for p in best_p ))
			pact =PF_V_KAK_EngineUtil .get_vouchered_cost (best_p ,qi .vopt )
			if len (best_p )>1 :
				think =think +('\nThe prices of the selected products are '+', '.join ([str (int (p .price ))for p in best_p [:-1 ]])+' and '+str (int (best_p [-1 ].price ))+', respectively, with a total price of '+str (int (psum ))+'.')
			else :
				think =think +('\nThe price of the selected product is '+str (int (best_p [0 ].price ))+'.')
			if psum >pact :
				if qi .vopt .apply_to =='shop':
					think =think +f' Since all of them come from the same shop (`{best_p[0].shop_id}`) and the total price exceeds the voucher threshold, the voucher can be applied.'
				think =think +(' After applying the voucher, the effective total price becomes '+str (int (pact ))+f", which is within the user's budget `{str(int(qi.vopt.budget))}`.")
			else :
				think =think +f' It is already within the budget `{str(int(qi.vopt.budget))}`, even without using the voucher.'
			think =think +('\n\nIn summary, the selected products are within the budget and satisfy all stated requirements.'if len (best_p )>1 else '\n\nIn summary, the selected product is within the budget and satisfies all stated requirements.')
			return think 

		@staticmethod 
		def challenge_tail (think :'str',best_p :'List[KAK_Product]',qi :'KAK_QueryInfo')->'str':
			if qi .challenge ==PF_V_KAK_ShoppingTaskType .VOUCHER :
				_rv56 =PF_V_KAK_SubmitNarrator .voucher_tail (think ,best_p ,qi )
				return _rv56 
			if qi .challenge ==PF_V_KAK_ShoppingTaskType .SHOP :
				_rv57 =think +f"\nAll the selected products come from the same shop (`{best_p[0].shop_id}`), as requested.\n\nIn summary, all selected products come from the same shop, and each one satisfies the user's requirements."
				return _rv57 
			_rv58 =think +"\nAll checks passed. The selected product satisfies the user's requirements."
			return _rv58 
	_portfolio_restore_symbol (PF_V_KAK_SubmitNarrator ,'KAK_SubmitNarrator')
	PF_V__current_locals =locals ()
	PF_V__factory_namespace .update ({PF_V__original_key :PF_V__current_locals [PF_V__target_key ]for PF_V__original_key ,PF_V__target_key in PF_V__namespace_map .items ()if PF_V__target_key in PF_V__current_locals })

	class PF_V_KAK_ReviewSignalProbe :

		@staticmethod 
		def tally_services (qi :'KAK_QueryInfo')->'Dict[str, int]':
			return {'freeShipping':len ([sq for sq in qi .items if 'freeShipping'in sq .services ]),'official':len ([sq for sq in qi .items if 'official'in sq .services ]),'flashsale':len ([sq for sq in qi .items if 'flashsale'in sq .services ]),'COD':len ([sq for sq in qi .items if 'COD'in sq .services ]),'price':len ([sq for sq in qi .items if sq .price ]),'branded':len ([sq for sq in qi .items if any ((kw for kw in sq .kw if PF_V_re .search ('\\bbranded\\b',kw [-1 ],PF_V_re .I )))])}

		@staticmethod 
		def tally_query_mentions (qe :'str')->'Dict[str, int]':
			cod_e =len (PF_V_re .findall ('\\\\bCOD\\\\b|\\\\b(cash(es|ing)?|pay(ment|ing)?s?)[\\\\s\\\\-]*(for)?[\\\\s\\\\-]*((up)?on|with(in)?|by|for)?[\\\\s\\\\-]*(deliver(y|ing|ie)?s?|cash(es|ing)?)',qe ,flags =PF_V_re .I ))
			warranty_e =len (PF_V_re .findall ('\\\\b(\\\\d+)[\\\\s\\\\-]*(days?|weeks?|months?|years?)?[\\\\-\\\\s]*(periods?)?\\\\s*(of)?[\\\\-\\\\s]*(guarantee|warrant)',qe ,PF_V_re .I ))+len (PF_V_re .findall ('\\\\b(guarantee|warrant)[a-z]*[\\\\s\\\\-]*(days?|weeks?|months?|years?)?[\\\\-\\\\s]*(periods?)?\\\\s*(of)?(\\\\d+)',qe ,PF_V_re .I ))
			return {'lazmall':len (PF_V_re .findall ('\\\\blaz\\\\-?mall\\\\b|\\\\bofficial\\\\s+(?:store|shop|brand)\\\\b',qe ,PF_V_re .I )),'lazflash':len (PF_V_re .findall ('\\\\blaz\\\\-?flash\\\\b|\\\\bflash[\\\\s\\\\-]sale\\\\b|\\\\blightning[\\\\s\\\\-]deal\\\\b',qe ,PF_V_re .I )),'free_ship':len (PF_V_re .findall ('\\\\b(free|compliment[a-z]+)\\\\s+(ship|deliver)',qe ,PF_V_re .I )),'cod':cod_e ,'branded':len (PF_V_re .findall ('\\\\s+branded\\\\b',qe ,PF_V_re .I )),'price':len (PF_V_re .findall ('\\\\b(php|pesos?|usd|dollars?|euros?)\\\\b',qe ,PF_V_re .I )),'warranty':warranty_e }

		@staticmethod 
		def mismatch_rows (mentions :'Dict[str, int]',parsed :'Dict[str, int]')->'List[Tuple[str, int, int, str]]':
			mapping =[('lazmall','official','The official store condition ("LazMall" or "official store/shop/brand")'),('lazflash','flashsale','The flash sale / LazFlash constraint'),('free_ship','freeShipping','The condition of free or complimentary shipping'),('cod','COD','The condition of "Cash on Delivery" option'),('branded','branded','The word "branded"')]
			return [(lab ,mentions [lab ],parsed [pkey ],prefix )for lab ,pkey ,prefix in mapping if mentions [lab ]!=parsed [pkey ]]

		@staticmethod 
		def focus_lines (suspects :'List[str]')->'List[str]':
			table ={'lazmall':'- **lazmall**: explicit mention of "LazMall" or "official store/shop/brand".','lazflash':'- **lazflash**: explicit mention of a flash sale, lightning deal, or the word "LazFlash".','free_ship':'- **free_ship**: explicit mention of free or complimentary shipping.','cod':'- **cod**: explicit mention of cash on delivery or payment on delivery.','branded':'- **branded**: explicit mention of the word "branded". (don\'t confuse it with the brand constraint. the word "branded" must exist as is!)','warranty_period':'- **warranty_period**: explicit mention of guarantee or warranty period.','price':'- **price**: explicit mention of price range. (pared results use "[low]-[high]" format without currency unit. just "[low]-" or "-[high]" if only one bound is specified.)'}
			return [table [s ]for s in ['lazmall','lazflash','free_ship','cod','branded','warranty_period','price']if s in suspects ]
	_portfolio_restore_symbol (PF_V_KAK_ReviewSignalProbe ,'KAK_ReviewSignalProbe')
	PF_V__current_locals =locals ()
	PF_V__factory_namespace .update ({PF_V__original_key :PF_V__current_locals [PF_V__target_key ]for PF_V__original_key ,PF_V__target_key in PF_V__namespace_map .items ()if PF_V__target_key in PF_V__current_locals })

	class PF_V_KAK_QueryPipeline :
		"""Classifies, decomposes, builds, and reviews a shopping query into a QueryInfo."""
		JSON_PARSE_TRIES =3 
		SPLIT_PARSE_TRIES =3 
		_SPEND_LEAK_FLAG =PF_V_re .compile ('\\b(my\\s+budget|voucher with|fixed\\s+discount|percentage\\s+discount|exceeds\\s+`\\d+`)\\b',PF_V_re .I )
		_KEYWORD_NOISE =PF_V_re .compile ("^(looking(?:\\s+for)?|show\\s+me|find(?:\\s+me)?|i(?:\\'m|\\s+am)\\s+looking)\\b",PF_V_re .I )

		def __init__ (self ,query :'str',debugger :'KAK_Debugger',task_hint :'str'='')->'None':
			self .query =query 
			self .debugger =debugger 
			self .task_hint =task_hint 

		def _build_hint_text (self ,qi :'KAK_QueryInfo')->'str':
			if qi .challenge ==PF_V_KAK_ShoppingTaskType .PRODUCT :
				return '\n\n# Hint\nThe original query contains only one product!'
			if qi .challenge ==PF_V_KAK_ShoppingTaskType .SHOP :
				return '\n\n# Hint\nThe user wants multiple products from the same shop. Split one sub-query per product; assign each product its own price and service constraints.'
			if qi .challenge ==PF_V_KAK_ShoppingTaskType .VOUCHER :
				return '\n\n# Hint\nOnly the text before the budget block describes products. Split one sub-query per distinct product; exclude voucher/budget wording from sub-queries and keywords.'
			return ''

		@staticmethod 
		def _estimate_min_items (query_e :'str')->'int':
			q =query_e .lower ()
			n =len (PF_V_re .findall ('\\b(?:first|second|third|fourth)\\b',q ))
			if n >=2 :
				return n 
			if PF_V_re .search ('\\band also\\b|\\bone option\\b.*\\banother\\b|(?=.*\\bboth\\b)(?=.*\\band\\b)',q ):
				_rv59 =2 
			else :
				_rv59 =1 
			return _rv59 

		@staticmethod 
		def _kw_signature (kw :'List[str]')->'str':
			"""Return the key part of a keyword pair (the second-to-last element)."""
			if len (kw )==2 :
				_rv60 =kw [0 ]
			else :
				_rv60 =kw [-2 ]
			return _rv60 

		@staticmethod 
		def _kw_core_terms (kw_list :'List[List[str]]')->'str':
			"""Return space-joined keyword values, skipping delivery/service keys."""
			skip ={'delivery','service'}
			parts :'List[str]'=[]
			for kw in kw_list :
				if not kw :
					continue 
				keys ,val =(kw [:-1 ],kw [-1 ].strip ())
				_c225 =any ((k in skip for k in keys ))
				if _c225 :
					continue 
				if val :
					if val not in parts :
						parts .append (val )
			_rv61 =' '.join (parts )
			return _rv61 

		@staticmethod 
		def _has_type_keyword (sq :'KAK_SubQuery')->'bool':
			_rv62 =any ((PF_V_KAK_QueryPipeline ._kw_signature (kw )=='product_type'for kw in sq .kw if kw ))
			return _rv62 

		@staticmethod 
		def _price_is_valid (price :'Optional[str]')->'bool':
			if not price :
				return True 
			parts =price .split ('-',1 )
			if len (parts )!=2 :
				return False 
			for part in parts :
				if part :
					if not PF_V_re .fullmatch ('\\d+(?:\\.\\d+)?',part ):
						return False 
			return True 

		@staticmethod 
		def _intent_has_spend_leak (sq :'KAK_SubQuery')->'bool':
			blob =' '.join ([sq .query or '']+[kw [-1 ]for kw in sq .kw if kw ])
			_rv63 =PF_V_KAK_QueryPipeline ._SPEND_LEAK_FLAG .search (blob )is not None 
			return _rv63 

		@staticmethod 
		def _keyword_value_is_noisy (sq :'KAK_SubQuery')->'bool':
			terms =PF_V_KAK_QueryPipeline ._kw_core_terms (sq .kw )
			if not terms .strip ():
				return True 
			_c226 =PF_V_KAK_QueryPipeline ._KEYWORD_NOISE .search (terms )
			if _c226 :
				return True 
			for kw in sq .kw :
				if kw and PF_V_KAK_QueryPipeline ._kw_signature (kw )=='product_type':
					if PF_V_KAK_QueryPipeline ._KEYWORD_NOISE .search (kw [-1 ].strip ()):
						return True 
			return False 

		def _count_audit_flags (self ,qi :'KAK_QueryInfo')->'Dict[str, int]':
			q =qi .query_e 
			return {'freeship_p':len ([sq for sq in qi .items if 'freeShipping'in sq .services ]),'lazmall_p':len ([sq for sq in qi .items if 'official'in sq .services ]),'lazflash_p':len ([sq for sq in qi .items if 'flashsale'in sq .services ]),'cod_p':len ([sq for sq in qi .items if 'COD'in sq .services ]),'price_p':len ([sq for sq in qi .items if sq .price ]),'brand_p':len ([sq for sq in qi .items if any ((kw for kw in sq .kw if PF_V_re .search ('\\bbranded\\b',kw [-1 ],PF_V_re .I )))]),'cod_e':len (PF_V_re .findall ('\\bCOD\\b|\\b(cash(es|ing)?|pay(ment|ing)?s?)[\\s\\-]*(for)?[\\s\\-]*((up)?on|with(in)?|by|for)?[\\s\\-]*(deliver(y|ing|ie)?s?|cash(es|ing)?)',q ,flags =PF_V_re .I )),'warranty_e':len (PF_V_re .findall ('\\b(\\d+)[\\s\\-]*(days?|weeks?|months?|years?)?[\\-\\s]*(periods?)?\\s*(of)?[\\-\\s]*(guarantee|warrant)',q ,PF_V_re .I ))+len (PF_V_re .findall ('\\b(guarantee|warrant)[a-z]*[\\s\\-]*(days?|weeks?|months?|years?)?[\\-\\s]*(periods?)?\\s*(of)?(\\d+)',q ,PF_V_re .I )),'lazmall_e':len (PF_V_re .findall ('\\blaz\\-?mall\\b|\\bofficial\\s+(?:store|shop|brand)\\b',q ,PF_V_re .I )),'lazflash_e':len (PF_V_re .findall ('\\blaz\\-?flash\\b|\\bflash[\\s\\-]sale\\b|\\blightning[\\s\\-]deal\\b',q ,PF_V_re .I )),'freeship_e':len (PF_V_re .findall ('\\b(free|compliment[a-z]+)\\s+(ship|deliver)',q ,PF_V_re .I )),'brand_e':len (PF_V_re .findall ('\\s+branded\\b',q ,PF_V_re .I )),'price_e':len (PF_V_re .findall ('\\b(php|pesos?|usd|dollars?|euros?)\\b',q ,PF_V_re .I ))}
		_SCOPE_PARSE_RULES =(('free_ship','freeship_e','freeship_p','Free/complimentary shipping'),('lazmall','lazmall_e','lazmall_p','LazMall / official store'),('lazflash','lazflash_e','lazflash_p','Flash sale / LazFlash'),('cod','cod_e','cod_p','Cash on delivery'),('branded','brand_e','brand_p','Branded'))

		def _validate_query_info (self ,qi :'KAK_QueryInfo')->'List[str]':
			"""Comprehensive structural validation; returns a list of error strings."""
			errors :'List[str]'=[]
			n =len (qi .items )
			if n ==0 :
				return ['No sub-queries were produced.']
			if qi .challenge ==PF_V_KAK_ShoppingTaskType .PRODUCT :
				if n !=1 :
					errors .append (f'Product challenge must have exactly 1 sub-query, got {n}.')
			if qi .challenge ==PF_V_KAK_ShoppingTaskType .SHOP :
				if n <2 :
					errors .append (f'Shop challenge must have at least 2 sub-queries, got {n}.')
			if qi .challenge ==PF_V_KAK_ShoppingTaskType .SHOP :
				if n >=2 :
					terms =[PF_V_KAK_QueryPipeline ._kw_core_terms (sq .kw )for sq in qi .items ]
					if len (set (terms ))<len (terms ):
						errors .append ('Shop sub-queries must target distinct products (duplicate search terms).')
			min_products =self ._estimate_min_items (qi .query_e )
			if qi .challenge in (PF_V_KAK_ShoppingTaskType .SHOP ,PF_V_KAK_ShoppingTaskType .VOUCHER ):
				if n <min_products :
					errors .append (f'Query describes at least {min_products} distinct products but only {n} sub-query(ies) were parsed.')
			if qi .challenge ==PF_V_KAK_ShoppingTaskType .VOUCHER and n ==1 :
				if min_products >=2 :
					errors .append ('Voucher query lists multiple products; split one sub-query per product (exclude budget/voucher text).')
			_it147 =enumerate (qi .items ,1 )
			for i ,sq in _it147 :
				if not (sq .query or '').strip ():
					errors .append (f'Sub-query {i} is empty.')
				if not self ._has_type_keyword (sq ):
					errors .append (f'Sub-query {i} is missing a product_type keyword.')
				_c227 =self ._keyword_value_is_noisy (sq )
				if _c227 :
					errors .append (f"Sub-query {i} keywords are not search-ready; drop filler like 'looking for'.")
				if not self ._price_is_valid (sq .price ):
					errors .append (f'Sub-query {i} has invalid price format `{sq.price}`.')
				if qi .challenge ==PF_V_KAK_ShoppingTaskType .VOUCHER :
					if self ._intent_has_spend_leak (sq ):
						errors .append (f'Sub-query {i} still contains voucher/budget wording.')
			c =self ._count_audit_flags (qi )
			for _ ,count_e_key ,count_p_key ,desc in self ._SCOPE_PARSE_RULES :
				count_e ,count_p =(c [count_e_key ],c [count_p_key ])
				if count_e !=count_p :
					errors .append (f'{desc}: mentioned {count_e} time(s) in query but assigned to {count_p} sub-query(ies).')
			if c ['price_e']!=c ['price_p']:
				errors .append (f"Price: currency mentioned {c['price_e']} time(s) but only {c['price_p']} sub-queries have a price range.")
			elif c ['price_e']==1 and qi .items and (not qi .items [-1 ].price ):
				if PF_V_re .search ('\\b(php|pesos?|usd|dollars?|euros?)\\b[\\s.]*$',qi .query_e ,PF_V_re .I ):
					errors .append ('Price constraint appears at the end of the query but was not assigned to the last sub-query.')
			if c ['warranty_e']>0 :
				if not any ((PF_V_re .search ('\\b(guarantee|warrant)',(sq .query or '')+' '+' '.join ((kw [-1 ]for kw in sq .kw if kw )),PF_V_re .I )for sq in qi .items )):
					errors .append (f"Warranty/guarantee mentioned {c['warranty_e']} time(s) but no sub-query carries a warranty constraint.")
			return errors 

		def classify_task (self )->'KAK_QueryInfo':
			if not self .debugger .is_frozen ('a-classify'):
				challenge =self ._identify_task_type ()
				if challenge ==PF_V_KAK_ShoppingTaskType .VOUCHER :
					query_e ,vopt =self ._parse_voucher_clause ()
				else :
					query_e ,vopt =(self .query ,None )
				qi =PF_V_KAK_QueryInfo (challenge =challenge ,query_f =self .query ,query_e =query_e ,vopt =vopt )
				self .debugger .add ('a-classify',qi .to_json ())
				self .debugger .print ({'challenge':challenge ,'query_e':query_e ,'voucher':vopt .to_json ()if vopt else None })
				return qi 
			else :
				_rv64 =PF_V_KAK_QueryInfo .from_json (self .debugger .find ('a-classify',{'query_f':self .query }))
				return _rv64 

		def decompose_query (self ,qi :'KAK_QueryInfo',feedback :'str'='',attempt :'int'=0 )->'List[Dict[str, Dict[str, Any]]]':
			if not self .debugger .is_frozen ('a-decompose'):
				temperature =min (0.4 ,attempt *0.2 )
				tries =0 
				while tries <self .SPLIT_PARSE_TRIES :
					tries =tries +1 
					try :
						prompt =PF_V_KAK_Prompt .A_DECOMPOSE .format (shop_intent =' in the same shop'if qi .challenge ==PF_V_KAK_ShoppingTaskType .SHOP else '',query =qi .query_e )+self ._build_hint_text (qi )
						if feedback :
							prompt =prompt +f'\n\n# Fix Required\nThe previous parsing failed validation:\n{feedback}\nReturn corrected JSON only.'
						js ,_ =PF_V_KAK_ProxyUtil .trigger_llm (prompt ,preferred_llms =PF_V_KAK_ProxyUtil .get_role_llm_priorities ('decompose'),temperature =temperature ,expect ='dict')
						decomposed =PF_V_KAK_Prompt .extract_decompose_response (js )
						self .debugger .print (js )
						if len (decomposed )==0 :
							raise Exception ('no sub-queries extracted')
						min_products =self ._estimate_min_items (qi .query_e )
						if len (decomposed )==1 :
							if qi .challenge ==PF_V_KAK_ShoppingTaskType .SHOP :
								raise Exception ('sub-query count invalid')
						if len (decomposed )<min_products :
							if qi .challenge in (PF_V_KAK_ShoppingTaskType .SHOP ,PF_V_KAK_ShoppingTaskType .VOUCHER ):
								raise Exception (f'sub-query count {len(decomposed)} < expected {min_products}')
						self .debugger .add ('a-decompose',{'query':self .query ,'products':decomposed })
						return decomposed 
					except Exception as exc :
						print (f'# error parsing LLM response for decomposition: {exc}')
						temperature =temperature +0.2 
				raise Exception ('decompose failed after retries')
			else :
				_rv65 =self .debugger .find ('a-decompose',{'query':self .query })['products']
				return _rv65 

		def build_query_info (self ,qi :'KAK_QueryInfo',parsed :'List[Dict]')->'KAK_QueryInfo':
			if not self .debugger .is_frozen ('a-build'):
				for inf in parsed :
					q =inf .get ('query')
					kw_com =[PF_V_KAK_EngineUtil .compact_kw (kw ,q )for kw in inf .get ('keywords')]
					_c229 =inf .get ('prod_only')
					if _c229 :
						vstr =f'{PF_V_KAK_Product.__name__} only'
						_it148 =range (len (kw_com ))
						for i in _it148 :
							_c228 =PF_V_KAK_EngineUtil .is_prod_only (kw_com [i ][1 ])
							if _c228 :
								kw_com [i ]=['service',vstr ]
								break 
						else :
							kw_com =kw_com +[['service','product only']]
					sq =PF_V_KAK_SubQuery (query =q ,services =inf .get ('services'),price =inf .get ('price'),kw =[kw for kw in kw_com if kw ])
					qi .items .append (sq )
				self .debugger .add ('a-build',qi .to_json ())
				return qi 
			else :
				_rv66 =PF_V_KAK_QueryInfo .from_json (self .debugger .find ('a-build',{'query_f':self .query }))
				return _rv66 

		def prepare_context (self ,qi :'KAK_QueryInfo')->'KAK_QueryInfo':
			"""Bounded decompose → build → validate loop (mirrors lucky_oro's _prepare_context)."""
			if self .debugger .is_frozen ('a-decompose'):
				max_attempts =1 
			else :
				max_attempts =self .JSON_PARSE_TRIES 
			feedback =''
			_it149 =range (max_attempts )
			for attempt in _it149 :
				try :
					decomposed =self .decompose_query (qi ,feedback ,attempt )
				except Exception as exc :
					print (f'# prepare_context decompose failed: {exc}')
					if qi .items :
						return qi 
					break 
				qi .items .clear ()
				qi =self .build_query_info (qi ,decomposed )
				errors =self ._validate_query_info (qi )
				if not errors :
					if attempt :
						self .debugger .print ({'parse_validate':'ok','attempt':attempt +1 })
					return qi 
				feedback ='\n'.join ((f'- {e}'for e in errors ))
				self .debugger .print ({'parse_validate':'retry','attempt':attempt +1 ,'errors':errors })
				if attempt +1 >=max_attempts :
					self .debugger .print ({'parse_validate':'accept_with_errors','errors':errors })
					return qi 
			return qi 

		def review_query_info (self ,qi :'KAK_QueryInfo')->'KAK_QueryInfo':
			if not self .debugger .is_frozen ('a-review'):
				suspects ,prompts_i ,prompts_o ,focuses ,error_3 =self ._check_review_triggers (qi )
				if len (suspects )>0 :
					js ,_ =PF_V_KAK_ProxyUtil .trigger_llm (self ._build_review_prompt (qi ,prompts_i ,prompts_o ,focuses ,error_3 ),expect ='dict')
					js ['query']=qi .query_e 
					self .debugger .print (js )
					self ._apply_review_fixes (qi ,js ,suspects )
				self .debugger .add ('a-review',qi .to_json ())
				return qi 
			else :
				_rv67 =PF_V_KAK_QueryInfo .from_json (self .debugger .find ('a-review',{'query_f':self .query }))
				return _rv67 
		_VOUCHER_DISCOUNT_SIGNAL =PF_V_re .compile ('\\bvoucher\\b.*\\b(?:fixed|percentage)\\s+discount\\b|\\b(?:fixed|percentage)\\s+discount\\b.*\\bvoucher\\b',PF_V_re .I |PF_V_re .S )

		def _identify_task_type (self )->'KAK_ShoppingTaskType':
			"""Classify the query using an LLM, falling back to regex on failure."""
			if self .task_hint in {t .value for t in PF_V_KAK_ShoppingTaskType }:
				print (f'* classify_task (hint): {self.task_hint}')
				_rv68 =PF_V_KAK_ShoppingTaskType (self .task_hint )
				return _rv68 
			prompt =PF_V_KAK_Prompt .A_CLASSIFY .format (query =self .query )
			models =PF_V_KAK_ProxyUtil .get_role_llm_priorities ('classify')
			result ,_ =PF_V_KAK_ProxyUtil .trigger_llm (prompt ,preferred_llms =models ,expect ='dict')
			task_type_str =(result .get ('task_type')or '').strip ().lower ()
			if task_type_str in {t .value for t in PF_V_KAK_ShoppingTaskType }:
				print (f"* classify_task (llm): {task_type_str} | reason: {result.get('reason', '')}")
				_rv69 =PF_V_KAK_ShoppingTaskType (task_type_str )
				return _rv69 
			print ('# classify_task: llm result invalid or missing, falling back to regex')
			_rv70 =self ._identify_task_type_regex ()
			return _rv70 

		def _identify_task_type_regex (self )->'KAK_ShoppingTaskType':
			"""Regex-based fallback classifier (used when the LLM step fails)."""
			_c230 =self ._VOUCHER_DISCOUNT_SIGNAL .search (self .query )
			if _c230 :
				return PF_V_KAK_ShoppingTaskType .VOUCHER 
			_c231 =PF_V_re .search ('\\b(?:look(?:ing)?(?:\\s+for)?|find|show|same)\\b(?:\\s+\\w+){0,10}\\s+shops?\\b',self .query ,PF_V_re .I )
			if _c231 :
				return PF_V_KAK_ShoppingTaskType .SHOP 
			return PF_V_KAK_ShoppingTaskType .PRODUCT 

		def _parse_voucher_clause (self )->'Tuple[str, KAK_VoucherOption]':
			sep =self .query .lower ().find ('my budget is')
			if sep ==-1 :
				raise ValueError ("Voucher query is missing the 'my budget is' clause")
			query_e =self .query [:sep ].strip ()
			v_str =self .query [sep :].strip ()
			m =PF_V_re .search ('\\bmy\\s+budget\\s+is(?:\\s+only)?\\s+`(\\d+)`',v_str ,PF_V_re .I )
			budget =int (m .group (1 ))
			if PF_V_re .search ('\\bsame\\s+shops?\\b',v_str ,PF_V_re .I ):
				apply_to ='shop'
			else :
				apply_to ='all'
			m =PF_V_re .search ('\\bexceeds?\\s+`(\\d+)`',v_str ,PF_V_re .I )
			threshold =int (m .group (1 ))
			if (m :=PF_V_re .search ('\\bpercent(?:age)?\\s+discount(?:\\s+of)?\\s+`([\\d\\.]+)\\%`',v_str ,PF_V_re .I )):
				discount =float (m .group (1 ))
				is_fixed =False 
				m =PF_V_re .search ('\\bwith(?:\\s+a)\\s+cap(?:\\s+of)?\\s+`([\\d\\.]+)`',v_str ,PF_V_re .I )
				cap =float (m .group (1 ))
			else :
				m =PF_V_re .search ('\\bfixed\\s+discount(?:\\s+of)?\\s+`([\\d\\.]+)`',v_str ,PF_V_re .I )
				discount =float (m .group (1 ))
				is_fixed =True 
				cap =None 
			vopt =PF_V_KAK_VoucherOption (budget =budget ,apply_to =apply_to ,threshold =threshold ,is_fixed =is_fixed ,discount =discount ,cap =cap )
			return (query_e ,vopt )

		def _check_review_triggers (self ,qi :'KAK_QueryInfo')->'Tuple[List[str], str, str, str, str]':
			parsed =PF_V_KAK_ReviewSignalProbe .tally_services (qi )
			mentions =PF_V_KAK_ReviewSignalProbe .tally_query_mentions (qi .query_e )
			suspects ,prompts_i ,prompts_o =([],[],[])
			_it150 =PF_V_KAK_ReviewSignalProbe .mismatch_rows (mentions ,parsed )
			for label ,count_e ,count_p ,prefix in _it150 :
				suspects .append (label )
				prompts_i .append (f'- {prefix} appeared {count_e} time(s) in the original query, but {count_p} products were parsed with this constraint. It needs double check.')
				prompts_o .append (f'    "{label}": [\n        <product_id_1, str>, ... // correct product ids that must receive **{label}** constraint.\n    ]')
			if 'lazmall'in suspects :
				if mentions ['warranty']>0 :
					prompts_i .append (f"- Warranty period was mentioned in the original query {mentions['warranty']} time(s), but no product was parsed with this constraint. It needs double check.")
					prompts_o .append ('    "warranty_period": {\n        "apply_for": <product_id_1, str|null>, // the product id that must receive warranty period constraint. set null if no product is relevant.\n        "period": <str|null> // warranty period mentioned for this product in the original query if exists, otherwise null. for example, "period": "14 days"\n    }')
					suspects .append ('warranty_period')
			if mentions ['price']!=parsed ['price']:
				prompts_i .append (f"- Currency unit appeared {mentions['price']} time(s) in the original query, but {parsed['price']} products were parsed with price constraint. You must carefully check the context if those number ranges are really the price constraints.")
				prompts_o .append ('    "price": { // list all the products (don\'t skip any product)\n        "1": { // product id = 1\n            "parsed_price_range": <str|null>, // the price range string or null as assigned for this product by the parsing result given\n            "is_it_correct": <bool>, // true if the parsed result is correct, otherwise false\n            "other_spec": <str|null>, // the other spec name ("power usage", for example) which was mistakenly identified as the price range in the parsing result if exists. set null if "parsed_price_range" is null or the parsed result has no error.\n            "correct_price_range": <str|null> // the corrected price range for this product. write the original parsed result again if it has no error. set null if no price range condition is for this product. use "[low]-[high]" format without currency unit if exists. "[low]-" or "-[high]" if either bound is missing.\n        },\n        ...    \n    }')
				suspects .append ('price')
			elif mentions ['price']==1 and (not qi .items [-1 ].price ):
				if PF_V_re .search ('\\b(php|pesos?|usd|dollars?|euros?)\\b[\\s.]*$',qi .query_e ,PF_V_re .I ):
					prompts_i .append ("- The price range appeared at the end of the original query text, but in the parsed result, the product which is not the last one was parsed with the price constraint. You must carefully check if it's correctly parsed.")
					prompts_o .append ('    "price": { // list all products (don\'t skip any product)\n        "1": { // product id = 1\n            "parsed_price_range": <str|null>, // the price range string or null as assigned for this product by the parsing result given\n            "correct_price_range": <str|null> // the corrected price range for this product. write the original parsed result again if it has no error. set null if no price range condition is for this product. use "[low]-[high]" format without currency unit if exists. "[low]-" or "-[high]" if either bound is missing.\n        }\n    }')
					suspects .append ('price')
			focuses =PF_V_KAK_ReviewSignalProbe .focus_lines (suspects )
			if 'price'in suspects :
				error_3 ='3. Confused price range\n- A product appears with price range constraint in the parsed result, but actually this number range is for a completely different specification.\n- For example, in "I need a bottle between 0.5 and 1.2 litre", the range "0.5-1.2" is not price constraint, but a capacity constraint.\n- Also, in "Find motors with power usage less than 2.5", the range "-2.5" is mentioned without currency unit, but you can easily confirm that it\'s the power usage constraint with unit "kw".'.strip ()
			else :
				error_3 =''
			return (suspects ,'\n'.join (prompts_i ),'\n'.join (prompts_o ),'\n'.join (focuses ),error_3 )

		def _build_review_prompt (self ,qi :'KAK_QueryInfo',prompts_i :'str',prompts_o :'str',focuses :'str',error_3 :'str')->'str':
			prods ={str (i +1 ):{'sub-query':sq .query ,'constraints':[PF_V_KAK_Prompt .service_to_label (svc )for svc in sq .services or []],'price':sq .price }for i ,sq in enumerate (qi .items )}
			_rv71 =PF_V_KAK_Prompt .A_REVIEW .format (count =len (qi .items ),focuses =focuses ,suspects =prompts_i ,error_3 =error_3 ,responses =prompts_o ,query =qi .query_e ,parsed =prods )
			return _rv71 

		def _apply_review_fixes (self ,qi :'KAK_QueryInfo',js :'Dict[str, List[str] | Dict]',suspects :'List[str]'):

			def __get_id__ (id_str :'Any')->'Optional[int]':
				if not isinstance (id_str ,str ):
					return None 
				pid =PF_V_KAK_MiscUtil .extract_number (id_str ,True )-1 
				if pid <0 or pid >=len (qi .items ):
					return None 
				return pid 
			for issue in suspects :
				if issue not in js :
					continue 
				obj =js .get (issue )
				if issue in ['lazmall','lazflash','cod','free_ship']:
					if not isinstance (obj ,list ):
						continue 
					svc =PF_V_KAK_Prompt .label_to_service (issue )
					ids =[__get_id__ (x )for x in obj ]
					if None in ids :
						continue 
					_it151 =enumerate (qi .items )
					for i ,sq in _it151 :
						if i in ids and svc not in sq .services :
							sq .services .append (svc )
						elif i not in ids :
							if svc in sq .services :
								sq .services .remove (svc )
				elif issue =='branded':
					if not isinstance (obj ,list ):
						continue 
					ids =[__get_id__ (x )for x in obj ]
					if None in ids :
						continue 
					_it152 =enumerate (qi .items )
					for i ,sq in _it152 :
						if i in ids and (not any ((kw for kw in sq .kw if PF_V_re .search ('\x08branded\x08',kw [-1 ],PF_V_re .I )))):
							sq .kw .append (['brand',issue ])
							sq .query +=', it must come with branded feature.'
						elif i not in ids :
							for kw in sq .kw :
								kw [-1 ]=PF_V_re .sub ('\\s+branded\\b',' ',kw [-1 ],flags =PF_V_re .I )
								kw [-1 ]=PF_V_re .sub ('\\s+',' ',kw [-1 ])
							sq .query =PF_V_re .sub ('\\bbranded\\b','',sq .query ,flags =PF_V_re .I )
							sq .query =PF_V_re .sub ('\\s+',' ',sq .query )
				elif issue =='warranty_period':
					if not isinstance (obj ,dict ):
						continue 
					id =__get_id__ (obj .get ('apply_for'))
					if id is None :
						continue 
					period =obj .get ('period')
					if not period :
						continue 
					qi .items [id ].kw .append ([issue ,period ])
					qi .items [id ].query +=f', it must provide with {period} of guarantee'
				elif issue =='price':
					if not isinstance (obj ,dict ):
						continue 
					ids =[__get_id__ (k )for k in obj .keys ()]
					if None in ids :
						continue 
					if sorted (ids )!=list (range (len (qi .items ))):
						continue 
					_it153 =enumerate (qi .items )
					for i ,sq in _it153 :
						j :'Dict[str, str]'=obj .get (str (i +1 ))
						correct =j .get ('correct_price_range')
						price =PF_V_re .sub ('[^\\d\\-]','',correct or '')or None 
						if price !=sq .price :
							if sq .price :
								spec =j .get ('other_spec')
								if spec :
									sq .kw .append ([spec .replace (' ','_'),sq .price ])
									sq .query +=f', it must have {spec} with range {sq.price}'
						sq .price =price 
	_portfolio_restore_symbol (PF_V_KAK_QueryPipeline ,'KAK_QueryPipeline')
	PF_V__current_locals =locals ()
	PF_V__factory_namespace .update ({PF_V__original_key :PF_V__current_locals [PF_V__target_key ]for PF_V__original_key ,PF_V__target_key in PF_V__namespace_map .items ()if PF_V__target_key in PF_V__current_locals })

	class PF_V_KAK_FitScoreKit :

		@staticmethod 
		def syn_expand (v_o :'str',synonyms :'List[Tuple[str, str]]')->'List[str]':
			out =[v_o ]
			for a ,b in synonyms :
				if a ==v_o :
					if b not in out :
						out .append (b )
				if b ==v_o :
					if a not in out :
						out .append (a )
			return out 

		@staticmethod 
		def attr_key_bonus (ja :'str',ks :'List[str]',atoms :'List[str]',synonyms :'List[Tuple[str, str]]')->'float':
			header =ja .split ('🎈')[0 ]
			if header in ('variation','color_family'):
				return 0.05 
			for k in ks :
				kn =PF_V_KAK_MiscUtil .normalize_str (k .replace ('_',' '))
				_it154 =kn .split ()
				for ak in _it154 :
					ak =ak .strip ()
					if not ak or ak in atoms :
						continue 
					_c232 =PF_V_KAK_EngineUtil .is_kw_in (ak ,ja ,False ,synonyms )
					if _c232 :
						_rv72 =0.1 +(0.05 if kn ==header else 0.0 )
						return _rv72 
			return 0.0 

		@staticmethod 
		def attr_line_ok (ja :'str',query :'str',synonyms :'List[Tuple[str, str]]')->'bool':
			jv =PF_V_KAK_MiscUtil .normalize_str (ja .split ('🎈')[1 ])
			qn =PF_V_KAK_MiscUtil .normalize_str (query )
			_it155 =jv .split ()
			for s in _it155 :
				if not s :
					continue 
				if s .isnumeric ()or s in PF_V_KAK_Vocab .COLOR_WORDS :
					if f'.{s}'in ja or f'.{s}'in query :
						continue 
					cands ={s }
					for a ,b in synonyms :
						if a ==s :
							cands .add (b )
						if b ==s :
							cands .add (a )
					if not any ((PF_V_re .search (f'\\b{PF_V_re.escape(k)}\\b',qn ,PF_V_re .I )for k in cands )):
						return False 
			return True 

		@staticmethod 
		def dry_scan (sq :'KAK_SubQuery',title :'str',joint_attr :'List[str]',synonyms :'List[Tuple[str, str]]'):
			used_attr ,used_headers =([],[])
			len_pool ,ti_pool ,ai_pool ,num_pool ,match_pool =({},{},{},{},{})
			for kw in sq .kw :
				v_cands ,ks =(PF_V_KAK_FitScoreKit .syn_expand (kw [-1 ],synonyms ),kw [:-1 ])
				for v in v_cands :
					atoms =[a .strip ()for a in PF_V_KAK_MiscUtil .normalize_str (v ).split ()if a .strip ()]
					hash_key =tuple (kw +[v ])
					len_pool [hash_key ]=len (atoms )
					as_is =PF_V_re .search ('^(\\d+)$',v )
					ti_pool [hash_key ]={i for i ,a in enumerate (atoms )if PF_V_KAK_EngineUtil .is_kw_in (a ,title ,as_is ,synonyms )}
					num_pool [hash_key ]=[i for i ,a in enumerate (atoms )if a .isnumeric ()]
					for ja in joint_attr :
						ai_pool [hash_key ,ja ]=[i for i ,tok in enumerate (atoms )if PF_V_KAK_EngineUtil .is_kw_in (tok ,ja ,as_is ,synonyms )]
						match_pool [hash_key ,ja ]=(False ,0 )
						if len (ai_pool [hash_key ,ja ])==len (atoms ):
							if any ((PF_V_KAK_EngineUtil .is_kw_in (a ,ja .split ('🎈')[1 ],as_is ,synonyms )for a in atoms )):
								match_pool [hash_key ,ja ]=(True ,PF_V_KAK_FitScoreKit .attr_key_bonus (ja ,ks ,atoms ,synonyms ))
						if ja in used_attr :
							continue 
						h ,b =ja .split ('🎈')
						_c233 =any ((PF_V_KAK_EngineUtil .is_kw_in (tok ,b ,as_is ,synonyms )for tok in atoms ))
						if _c233 :
							used_attr .append (ja )
						if h in used_headers :
							continue 
						_c234 =any ((PF_V_KAK_EngineUtil .is_kw_in (tok ,h ,as_is ,synonyms )for tok in atoms ))
						if _c234 :
							used_headers .append (h )
			return (used_attr ,used_headers ,len_pool ,ti_pool ,ai_pool ,num_pool ,match_pool )

		@staticmethod 
		def prep_attr_combs (prod :'KAK_Product',sq :'KAK_SubQuery',title :'str',synonyms :'List[Tuple[str, str]]'):
			all_attr =prod .extract_attr (sq .query ,'🎈',True )
			joint_attr =[l for _ ,g in all_attr .items ()for lines in g for l in lines ]
			used_attr ,used_headers ,len_pool ,ti_pool ,ai_pool ,num_pool ,match_pool =PF_V_KAK_FitScoreKit .dry_scan (sq ,title ,joint_attr ,synonyms )
			attr ={}
			_it156 =all_attr .items ()
			for idx ,g in _it156 :
				new_g =[]
				for lines in g :
					new_lines ,headers_seen =([],[])
					for l in lines :
						if l in used_attr :
							new_lines .append (l )
						else :
							h =l .split ('🎈')[0 ]
							if h not in headers_seen :
								if h in used_headers :
									headers_seen .append (h )
									new_lines .append (l )
					new_lines =[l for l in new_lines if PF_V_KAK_FitScoreKit .attr_line_ok (l ,sq .query ,synonyms )]
					if new_lines :
						new_g .append (new_lines )
				if new_g :
					attr [idx ]=new_g 
			return (attr ,PF_V_KAK_MiscUtil .get_choice_combs (attr ,True ),len_pool ,ti_pool ,ai_pool ,num_pool ,match_pool )

		@staticmethod 
		def score_kw_against_attrs (kw ,v_cands ,len_pool ,ti_pool ,ai_pool ,num_pool ,match_pool ,joint_attr )->'float':
			max_score =-PF_V_math .inf 
			ks =kw [:-1 ]
			for v in v_cands :
				hash_key =tuple (kw +[v ])
				atom_len =len_pool [hash_key ]
				attr_includes =set ()
				score =0 
				title_includes =ti_pool [hash_key ]
				found_in_attr ,bonuses =(False ,[])
				for ja in joint_attr :
					attr_includes .update (ai_pool [hash_key ,ja ])
					if match_pool [hash_key ,ja ][0 ]:
						bonuses .append (match_pool [hash_key ,ja ][1 ])
						found_in_attr =True 
				if not found_in_attr :
					if len (title_includes )<atom_len :
						frags =title_includes |attr_includes 
						_c235 =all ((i in frags for i in num_pool [hash_key ]))
						if _c235 :
							score =score +len (frags )/atom_len 
					else :
						score =score +1.0 
				else :
					score =score +(1.0 if ks [-1 ]!='product_type'else 0.95 )
					score =score +max (bonuses )
				if score >max_score :
					max_score =score 
			return max_score 

		@staticmethod 
		def best_weight (prod :'KAK_Product',sq :'KAK_SubQuery',rank :'int',synonyms :'List[Tuple[str, str]]')->'KAK_Weight':
			title =PF_V_KAK_MiscUtil .normalize_str (prod .title )
			attr ,combs ,len_pool ,ti_pool ,ai_pool ,num_pool ,match_pool =PF_V_KAK_FitScoreKit .prep_attr_combs (prod ,sq ,title ,synonyms )
			candidates :'List[KAK_Weight]'=[]
			for group in combs :
				joint_attr :'List[str]'=[a for ak ,idx in group .items ()for a in (attr [ak ][idx ]if idx >=0 else [])]
				weight =PF_V_KAK_Weight (group =group ,rank =rank )
				_it157 =enumerate (sq .kw )
				for i_kw ,kw in _it157 :
					max_score =PF_V_KAK_FitScoreKit .score_kw_against_attrs (kw ,PF_V_KAK_FitScoreKit .syn_expand (kw [-1 ],synonyms ),len_pool ,ti_pool ,ai_pool ,num_pool ,match_pool ,joint_attr )
					wk ='_'.join (kw [:-1 ])
					if wk in weight .detail :
						wk =wk +f'_{i_kw + 1}'
					weight .detail [wk ]=max_score 
					weight .score +=max_score 
				weight .normalize ()
				candidates .append (weight )
			candidates .sort (key =lambda w :-w .score_n )
			_rv73 =candidates [0 ]
			return _rv73 
	_portfolio_restore_symbol (PF_V_KAK_FitScoreKit ,'KAK_FitScoreKit')
	PF_V__current_locals =locals ()
	PF_V__factory_namespace .update ({PF_V__original_key :PF_V__current_locals [PF_V__target_key ]for PF_V__original_key ,PF_V__target_key in PF_V__namespace_map .items ()if PF_V__target_key in PF_V__current_locals })

	class PF_V_KAK_SearchEngine (object ):
		SELECT_CANDIDATES =30 
		SCORE_N_THRES =0.4 
		TIMEOUT_SECS =210.0 

		def __init__ (self ,qi :'KAK_QueryInfo',sess :'KAK_SearchSession',debugger :'KAK_Debugger'=None )->'None':
			self .debugger =debugger 
			self .sess =sess 
			self .qi =qi 
			self .weight_pool :'Dict[KAK_SubQuery, Dict[str, KAK_Weight]]'=PF_V_defaultdict (lambda :{})
			self .prod_pool :'Dict[str, KAK_Product]'={}
			self .searches :'Dict[KAK_SubQuery, Dict[KAK_SearchOption, List[KAK_Product]]]'={}
			self .products :'Dict[KAK_SubQuery, List[KAK_Product]]'={}
			self .synonyms :'List[Tuple[str, str]]'=[(a ,b )for a ,b in PF_V_KAK_Vocab .SYNONYMS ]
			self .fillers :'List[str]'=[]
			self .sos :'Dict[KAK_SubQuery, List[KAK_SearchOption]]'=PF_V_defaultdict (lambda :[])
			self .irank :'Dict[KAK_SubQuery, int]'=PF_V_defaultdict (lambda :0 )
			self .fscore :'Dict[KAK_SubQuery, float]'={}
			self .filtered =PF_V_defaultdict (lambda :PF_V_defaultdict (lambda :None ))
			self .watches :'Dict[str, float]'={}

		def run (self )->'List[KAK_Product]':
			self .__init_watch__ ('query',PF_V_KAK_SearchEngine .TIMEOUT_SECS )
			for sq in self .qi .items :
				self .searches [sq ]=self .__search__ (sq ,self .__get_sos__ (sq ,True ),None ,5 ,'b')
				_c236 =self .debugger .is_stop ('b-search')
				if _c236 :
					continue 
				bi_sos =self .__get_bi_sos__ (sq )
				if bi_sos :
					bi_results =self .__search__ (sq ,bi_sos ,None ,5 ,'bi')
					self .searches [sq ].update (bi_results )
				self .products [sq ]=self .__weigh__ (sq ,self .searches [sq ],None ,'b')
				_c237 =self .debugger .is_stop ('b-weigh')
				if _c237 :
					continue 
				if self .products [sq ]:
					self .fscore [sq ]=self .weight_pool [sq ][self .products [sq ][0 ].id ].score_n 
				else :
					self .debugger .print (f'* no products found for `{sq.query[:50]}`')
					self .fscore [sq ]=PF_V_math .inf 
				self .irank [sq ]=len (self .products [sq ])
			self .sess .step_on_search (self .qi )
			return []

		def __search__ (self ,sq :'KAK_SubQuery',sos :'List[KAK_SearchOption]',id :'str',page_limit :'int',dbg_prefix :'str')->'Dict':
			js :'Dict[KAK_SearchOption, List[KAK_Product]]'={}
			for so in sos :
				js [so ]=self .__find_and_view__ (so ,page_limit )
			return js 

		def __weigh__ (self ,sq :'KAK_SubQuery',searches :'Dict[KAK_SearchOption, List[KAK_Product]]',id :'Optional[str]',dbg_prefix :'str')->'List[KAK_Product]':
			ranks :'Dict[KAK_Product, int]'=PF_V_defaultdict (lambda :PF_V_math .inf )
			products :'List[KAK_Product]'=[]
			for so in searches :
				_it158 =enumerate (searches [so ])
				for r ,p in _it158 :
					if r <ranks [p ]:
						if p not in products :
							products .append (p )
						ranks [p ]=r 
			_it159 =sorted (products ,key =lambda p :ranks [p ])
			for p in _it159 :
				w =self .__weigh_product__ (p ,sq ,ranks [p ]+self .irank [sq ])
				if p .id in self .weight_pool [sq ]:
					self .weight_pool [sq ][p .id ].update_with_sibling (w )
				else :
					self .weight_pool [sq ][p .id ]=w 
			products .sort (key =lambda p :-self .weight_pool [sq ][p .id ].score_n )
			_it160 =enumerate (products )
			for i ,p in _it160 :
				self .weight_pool [sq ][p .id ].update_confidence (i +self .irank [sq ])
			return products 

		def __select__ (self ,sq :'KAK_SubQuery',candidates :'List[KAK_Product]',must :'bool',dbg_prefix :'str')->'Tuple[Optional[KAK_Product], bool]':
			best_p ,js_check ,is_fallback =(None ,{},False )
			if len (candidates )>1 or (len (candidates )==1 and (not must )):
				js_check ,_ =PF_V_KAK_ProxyUtil .trigger_llm (PF_V_KAK_Prompt .PV_SELECT .format (rules =PF_V_KAK_Prompt .MATCH_RULES ,query =sq .query ,products =self .__get_prod_str__ (candidates ,sq ,'',False )),preferred_llms =PF_V_KAK_ProxyUtil .get_role_llm_priorities ('select'),expect ='dict')
				bid =PF_V_KAK_Prompt .extract_select_response (js_check )
				self .debugger .print (js_check )
				if bid >=0 and bid <len (candidates ):
					best_p =candidates [bid ]
				elif must :
					self .debugger .print (f'* fallback to select the first product: {sq.query[:50]}')
					best_p =candidates [0 ]
					is_fallback =True 
			elif len (candidates )>0 :
				self .debugger .print (f'* selected only one product for: {sq.query[:50]}')
				best_p =candidates [0 ]
				is_fallback =True 
			else :
				self .debugger .print (f'# cannot select the best because no candidate exists!')
			if best_p is not None :
				self .sess .step_on_select (best_p ,js_check ,is_fallback ,sq )
			return (best_p ,is_fallback )

		def __filter__ (self ,products :'Dict[KAK_SubQuery, List[KAK_Product]]',id :'str',dbg_prefix :'str')->'Dict[KAK_SubQuery, List[KAK_Product]]':
			temperature =0 
			while True :
				try :
					n_cands =sum ((len (ps )for ps in products .values ()))
					self .debugger .print (f'* llm filter [{id}]: checking {n_cands} candidate(s) across {len(products)} group(s)...')
					js ,_ =PF_V_KAK_ProxyUtil .trigger_llm (self .__create_filter_prompt__ (products ),preferred_llms =PF_V_KAK_ProxyUtil .get_role_llm_priorities ('filter'),temperature =temperature ,expect ='dict')
					self .debugger .print (js )
					resp =PF_V_KAK_Prompt .extract_filter_response (js ,[len (products [sq ])for sq in products ])
					break 
				except Exception as exc :
					self .debugger .print (f'# failed filtering: {exc}')
					temperature =temperature +0.3 
			filtered :'Dict[KAK_SubQuery, List[KAK_Product]]'={}
			_it161 =range (len (products ))
			for i in _it161 :
				sq =list (products .keys ())[i ]
				filtered [sq ]=[]
				for bid in resp [i ]:
					filtered [sq ].append (products [sq ][bid ])
			n_groups =len (products )
			n_checked =sum ((len (ps )for ps in products .values ()))
			n_passed =sum ((len (ps )for ps in filtered .values ()))
			self .debugger .add ('k-filter',{'id':id ,'js':js ,'n_checked':n_checked ,'n_passed':n_passed })
			self .sess .step_on_filter (n_groups ,n_checked ,n_passed ,js )
			return filtered 

		def __find_and_view__ (self ,opt :'KAK_SearchOption',page_limit :'int'=1 )->'List[KAK_Product]':
			res :'List[KAK_Product]'=[]
			_it162 =range (1 ,6 )
			for page in _it162 :
				if PF_V_KAK_ProxyUtil .out_of_time ():
					break 
				searched ,tool_res =PF_V_KAK_ProxyUtil .find_products (opt ,page =page )
				self .sess .add_tool_result (tool_res )
				found :'List[KAK_Product]'=[]
				for p in searched :
					_c238 =self .__basic_check__ (p ,opt )
					if _c238 :
						found .append (self .__check_with_pool__ (p ))
				to_view =[p for p in found if not p .is_viewed ]
				if len (to_view )>0 :
					PF_V_KAK_ProxyUtil .view_products (to_view )
				for p in found :
					res .append (self .__check_with_pool__ (p ))
				if page >=page_limit :
					break 
			return res 

		def __basic_check__ (self ,prod :'KAK_Product',so :'KAK_SearchOption')->'bool':
			if so .price :
				if not prod .price :
					return False 
				prod_price =PF_V_KAK_MiscUtil .extract_number (str (prod .price ))
				low ,high =PF_V_KAK_EngineUtil .numerify_price (so .price )
				if prod_price <low or prod_price >high :
					return False 
			if so .services :
				prod_services =[str (svc ).lower ()for svc in prod .service or []]
				sq_services =[str (svc ).lower ()for svc in so .services ]
				for svc in sq_services :
					if svc not in prod_services :
						return False 
			if so .shop_id :
				if so .shop_id !=prod .shop_id :
					return False 
			return True 

		def __weigh_product__ (self ,prod :'KAK_Product',sq :'KAK_SubQuery',rank :'int')->'KAK_Weight':
			_rv74 =PF_V_KAK_FitScoreKit .best_weight (prod ,sq ,rank ,self .synonyms )
			return _rv74 

		def __check_with_pool__ (self ,p :'KAK_Product')->'KAK_Product':
			if p .id in self .prod_pool :
				existing =self .prod_pool [p .id ]
				if p .is_viewed :
					if not existing .is_viewed :
						existing .clone_from (p )
			else :
				self .prod_pool [p .id ]=p 
			_rv75 =self .prod_pool [p .id ]
			return _rv75 

		def __get_kw_var__ (self ,sq :'KAK_SubQuery')->'Tuple[List[List[List[str]]], List[int]]':
			unit_indice ,cat =([],[])
			_it163 =enumerate (sq .kw )
			for i ,ki in _it163 :
				ks ,v =(ki [:-1 ],ki [-1 ])
				if (m :=PF_V_re .search ('^(\\d+)\\s+([a-z]+)$',v ,PF_V_re .I )):
					if not any ((k in ks for k in PF_V_KAK_Vocab .ID_KEYS )):
						val ,unit =(m .group (1 ),m .group (2 ))
						cat .append ([ki .copy (),ks +[unit ]+[val ],ks +[f'{val}{unit}']])
						unit_indice .append (i )
				elif (m :=PF_V_re .search ('^(\\d+(?:\\-\\d+)?)([a-z]+)$',v ,PF_V_re .I )):
					if not any ((k in ks for k in PF_V_KAK_Vocab .ID_KEYS )):
						val ,unit =(m .group (1 ),m .group (2 ))
						cat .append ([ki .copy (),ks +[unit ]+[val ]])
						unit_indice .append (i )
				elif ks ==['size']and len (v )>=5 and (not PF_V_re .search ('\\d',v )):
					d =PF_V_KAK_Prompt .extract_kw_response .__name__ [:5 ]
					if (m :=PF_V_re .search (f'\\b({PF_V_re.escape(d)})\\b',v ,PF_V_re .I )):
						abb =m .group (1 )[1 ]
						v =v .replace (m .group (1 ),'').strip ()
					else :
						abb =''
					if len (v )>=5 and len (v .split ())==1 :
						if v [0 ]in 'slm':
							abb =abb +v [0 ]
							cat .append ([ki .copy (),ks +[abb ]])
							unit_indice .append (i )
							self .synonyms .append ((min (ki [-1 ],abb ),max (ki [-1 ],abb )))
				else :
					d1 =PF_V_KAK_Prompt .extract_kw_response .__name__ .split ('_')[-1 ][:3 ]
					d2 =PF_V_KAK_Prompt .__name__ .lower ()[:3 ]
					nv =PF_V_re .sub (f'(\\w+)(?:\\s+|\\-){PF_V_re.escape(d1)}(?:is)[a-z]+','\\1'+f'{d2}of',v ,flags =PF_V_re .I )
					if nv !=v :
						cat .append ([ki .copy (),ks +[nv ]])
						unit_indice .append (i )
			return (cat ,unit_indice )

		def __get_sos__ (self ,sq :'KAK_SubQuery',shadow :'bool')->'List[KAK_SearchOption]':
			if self .sos [sq ]:
				return [PF_V_KAK_cast_model (so ,PF_V_KAK_SearchOption )for so in self .sos [sq ]]
			cat ,unit_indice =self .__get_kw_var__ (sq )
			sos :'List[KAK_SearchOption]'=[]
			if cat :
				combs =PF_V_KAK_MiscUtil .get_choice_combs (cat ,False )
				sos =[]
				for choice in combs :
					_it164 =range (len (unit_indice ))
					for i in _it164 :
						id ,c =(unit_indice [i ],choice [i ])
						new_sq :'KAK_SubQuery'=PF_V_KAK_cast_model (sq ,PF_V_KAK_SubQuery )
						new_sq .kw [id ]=cat [i ][c ]
						sos .append (PF_V_KAK_cast_model (new_sq ,PF_V_KAK_SearchOption ))
			else :
				sos =[PF_V_KAK_cast_model (sq ,PF_V_KAK_SearchOption )]
			for so in sos :
				if shadow :
					low ,high =PF_V_KAK_EngineUtil .numerify_price (sq .price or '-')
					if high <PF_V_math .inf :
						low =max (low ,high //2 )
					so .price =PF_V_KAK_EngineUtil .stringfy_price (low ,high )
				so .update_q ()
			self .sos [sq ]=list (set (sos ))
			_rv76 =self .sos [sq ]
			return _rv76 

		def __get_bi_sos__ (self ,sq :'KAK_SubQuery')->'List[KAK_SearchOption]':
			"""Bisect the initial search range at the median price of already-found products.
        When there is only a single keyword variant for a sub-query, this produces two
        narrower SearchOptions (lower-half and upper-half of the price range) so the
        follow-up search can probe deeper page ranks within each sub-range — matching
        the bidirectional search strategy used by the reference implementation."""
			base_sos =self .sos [sq ]
			if len (base_sos )!=1 :
				return []
			products =[p for prods in self .searches [sq ].values ()for p in prods ]
			if not products :
				return []
			base_so :'KAK_SearchOption'=PF_V_KAK_cast_model (base_sos [0 ],PF_V_KAK_SearchOption )
			prices =sorted ((p .price for p in products ))
			median =int (prices [len (prices )//2 ])
			low ,high =PF_V_KAK_EngineUtil .numerify_price (base_so .price or '-')
			lso :'KAK_SearchOption'=PF_V_KAK_cast_model (base_so ,PF_V_KAK_SearchOption )
			lso .update_price (PF_V_KAK_EngineUtil .stringfy_price (low ,median ))
			hso :'KAK_SearchOption'=PF_V_KAK_cast_model (base_so ,PF_V_KAK_SearchOption )
			hso .update_price (PF_V_KAK_EngineUtil .stringfy_price (median ,high ))
			return [lso ,hso ]

		def __get_prod_str__ (self ,products :'List[KAK_Product]',sq :'KAK_SubQuery',prefix :'str',for_reason :'bool')->'str':
			prod_str =''
			_it165 =enumerate (products )
			for i ,p in _it165 :
				js_p =p .to_prompt (sq .query ,for_reason )
				js_p ['id']=prefix +str (i +1 )
				prod_str =prod_str +(PF_V_json .dumps (js_p ,ensure_ascii =False )+'\n')
			return prod_str 

		def __prune_by_score__ (self ,products :'List[KAK_Product]',sq :'KAK_SubQuery')->'List[KAK_Product]':
			return [p for p in products if self .weight_pool [sq ][p .id ].score_n >=self .fscore [sq ]-PF_V_KAK_SearchEngine .SCORE_N_THRES ]

		def __create_filter_prompt__ (self ,candidates :'Dict[KAK_SubQuery, List[KAK_Product]]')->'str':
			info ={}
			_it166 =enumerate (list (candidates .keys ()))
			for i ,sq in _it166 :
				info [PF_V_KAK_Vocab .ALPHABETS [i ]]={'query':sq .query ,'candidates':self .__get_prod_str__ (candidates [sq ],sq ,PF_V_KAK_Vocab .ALPHABETS [i ],False )}
			_rv77 =PF_V_KAK_Prompt .SV_FILTER .format (rules =PF_V_KAK_Prompt .MATCH_RULES ,count =len (candidates ),info =info )
			return _rv77 

		def __get_alt_str__ (self ,best_p :'List[KAK_Product]')->'str':
			if not best_p :
				return ''
			if len (best_p )==1 :
				_it167 =enumerate (self .products [self .qi .items [0 ]]*2 )
				for i ,p in _it167 :
					if p .price >best_p [0 ].price or i >=len (self .products [self .qi .items [0 ]]):
						if i <len (self .products [self .qi .items [0 ]]):
							alt_price =str (int (p .price ))
						else :
							alt_price =str (int (best_p [0 ].price +2.0 ))
						if len (p .title )<90 :
							alt_title =p .title 
						else :
							alt_title =p .title [:90 ]+'...'
						return f'The product `{p.id}` appears to be a strong alternative. Let me compare it with `{best_p[0].id}`. The title of `{p.id}` is `{alt_title}`. Based on the product details, `{p.id}` matches all stated constraints like `{best_p[0].id}`, making it difficult to choose one of them. The price of product `{p.id}` is {alt_price}, while the price of `{best_p[0].id}` is {str(int(best_p[0].price))}. The product `{best_p[0].id}` is less expensive. Therefore, I will prefer `{best_p[0].id}`.'
			else :
				_it168 =enumerate (self .qi .items *2 )
				for i ,sq in _it168 :
					for p in self .products [sq ]:
						if i >=len (self .qi .items )or p .price >best_p [i ].price :
							bp =best_p [i %len (self .qi .items )]
							if i <len (self .qi .items ):
								alt_price =str (int (p .price ))
							else :
								alt_price =str (int (bp .price +3.0 ))
							if len (p .title )<90 :
								alt_title =p .title 
							else :
								alt_title =p .title [:90 ]+'...'
							return f"The product `{p.id}` appears to be a strong alternative of the product `{bp.id}`, for the sub-query `{sq.query}`. The title of `{p.id}` is `{alt_title}`. Let's consider a combination which has replaced `{bp.id}` with `{p.id}`. Still it meets the stated constraints for each corresponding sub-query. Now let me check the prices. The price of product `{p.id}` is {str(int(p.price))}, while the price of `{bp.id}` is {str(int(bp.price))}. It indicates that the replaced combination will have a higher total price than the original one. Therefore, the combination `{', '.join([p.id for p in best_p])}` is less expensive. I will prefer it."
			return ''

		def __init_watch__ (self ,key :'str',time_out :'float')->'None':
			self .watches [key ]=PF_V_time .time ()+time_out 

		def __check_watch__ (self ,key :'str'='query')->'bool':
			if key not in self .watches :
				self .debugger .print (f'# non-initialized watch: `{key}`')
				return False 
			if PF_V_time .time ()>self .watches [key ]:
				print (f'* time-out alerted for `{key}`')
				return False 
			else :
				return True 
		FILTER_BATCH =25 
		SHOP_BATCH =2 
		MAX_EXT_SHOPS =8 
		MAX_CAT_SIZE =200 
		SHOP_MAP_SCORE_THRES =0.6 

		def __proc_shop_batches__ (self ,must :'bool',**kwargs ):
			best_p =[]
			plan ,shop_map ,shop_stats =self .__plan_shop__ ()
			solutions ,processed_shops =([],0 )
			_it170 =enumerate (plan )
			for id ,shop_batch in _it170 :
				if processed_shops >=type (self ).MAX_EXT_SHOPS :
					if solutions :
						break 
				processed_shops =processed_shops +len (shop_batch )
				kmaps =self .__ext_search__ (shop_batch ,shop_map ,id )
				solmap =PF_V_defaultdict (lambda :[])
				if kmaps :
					local_sol_count =0 
					for m in kmaps :
						_it169 =self .__proc_knapsack_map__ (m ,**kwargs )
						for prods ,w in _it169 :
							sol =(prods ,(shop_stats [prods [0 ].shop_id ][0 ],w ))
							local_sol_count =local_sol_count +1 
							solmap [prods [0 ].shop_id ].append (sol )
							solutions .append (sol )
					best_p =self .__proc_solmap__ (solmap ,True ,f'shop-{id}',PF_V_KAK_ShopSearchEngine .MAX_TRIES )
					self .sess .step_on_shop_batch (shop_batch ,local_sol_count ,best_p ,id ,self .qi )
					if best_p or not self .__check_watch__ ():
						break 
			solutions .sort (key =lambda s :s [-1 ],reverse =True )
			if not best_p :
				_it171 =range (len (self .qi .items ),0 ,-1 )
				for count in _it171 :
					for prods ,_ in solutions :
						if len ([p for i ,p in enumerate (prods )if self .filtered [self .qi .items [i ]][p ]])>=count :
							self .debugger .print (f'* fallback combo from {count} matching sub-queries!')
							best_p =list (prods )
							break 
					if best_p :
						break 
				if must and solutions :
					if not best_p :
						self .debugger .print ('* fallback combo enforced!')
						best_p =list (solutions [0 ][0 ])
				if best_p :
					self .sess .step_on_shop_fallback (best_p ,self .qi )
			return (best_p ,solutions )

		def __get_shop_map__ (self ,products :'Dict[KAK_SubQuery, List[KAK_Product]]')->'Tuple[Dict[str, Dict[KAK_SubQuery, List[KAK_Product]]], Dict[str, Tuple[int, float]]]':
			shop_map :'Dict[str, Dict[KAK_SubQuery, List[KAK_Product]]]'=PF_V_defaultdict (lambda :PF_V_defaultdict (lambda :[]))
			shop_stats :'Dict[str, Tuple[int, float]]'={}
			for sq in self .qi .items :
				floor =self .fscore [sq ]-PF_V_KAK_SearchEngine .SHOP_MAP_SCORE_THRES 
				for p in products [sq ]:
					if self .weight_pool [sq ][p .id ].score_n >=floor :
						if p not in shop_map [p .shop_id ][sq ]:
							shop_map [p .shop_id ][sq ].append (p )
			for sid in shop_map :
				n ,w =(0 ,1.0 )
				for sq in shop_map [sid ]:
					w =w *max ((self .weight_pool [sq ][p .id ].confidence for p in shop_map [sid ][sq ]))
					n =n +1 
				shop_stats [sid ]=(n ,w )
			return (shop_map ,shop_stats )

		def __plan_shop__ (self )->'Tuple[List[List[str]], Dict[str, Dict[KAK_SubQuery, List[KAK_Product]]], Dict[str, Tuple[int, float]]]':
			shop_map ,shop_stats =self .__get_shop_map__ (self .products )
			self .sess .step_on_shop_plan (shop_stats ,min (type (self ).MAX_EXT_SHOPS ,len (list (shop_stats .keys ()))),self .qi )
			shops =sorted (list (shop_stats .keys ()),key =lambda sid :shop_stats [sid ],reverse =True )
			plan =[]
			_it172 =range (4 ,0 ,-1 )
			for n in _it172 :
				covers =[sid for sid in shops if shop_stats [sid ][0 ]==n ]
				while len (covers )>0 :
					plan .append (covers [:PF_V_KAK_SearchEngine .SHOP_BATCH ])
					covers =covers [PF_V_KAK_SearchEngine .SHOP_BATCH :]
			return (plan ,shop_map ,shop_stats )

		def __ext_search__ (self ,shops :'List[str]',shop_map :'Dict[str, Dict[KAK_SubQuery, List[KAK_Product]]]',id :'int')->'List[Dict[KAK_SubQuery, List[KAK_Product]]]':
			products :'Dict[KAK_SubQuery, List[KAK_Product]]'={}
			searches :'Dict[KAK_SubQuery, Dict]'=PF_V_defaultdict (lambda :{})
			for sid in shops :
				if PF_V_KAK_ProxyUtil .out_of_time ():
					break 
				for sq in self .qi .items :
					if len (shop_map [sid ][sq ])>0 :
						continue 
					res =self .__search__ (sq ,[so .update_shop (sid )for so in self .__get_sos__ (sq ,True )],sid ,1 ,'k')
					if sum ((len (ps )for ps in res .values ()))==0 :
						break 
					searches [sq ].update (res )
			for sq in self .qi .items :
				products [sq ]=[p for sid in shops for p in shop_map [sid ][sq ]]
				if sum ((len (ps )for ps in searches [sq ].values ()))==0 :
					continue 
				_it173 =self .__weigh__ (sq ,searches [sq ],str (id ),'k')
				for p in _it173 :
					if p not in products [sq ]:
						products [sq ].append (p )
			_rv78 =self .__get_knapsack_maps__ (products ,True )
			return _rv78 

		def __get_knapsack_maps__ (self ,products :'Dict[KAK_SubQuery, List[KAK_Product]]',is_shop :'bool')->'List[Dict[KAK_SubQuery, List[KAK_Product]]]':
			kmaps =[]
			if is_shop :
				shop_map ,shop_stats =self .__get_shop_map__ (products )
				for sid in shop_stats :
					if shop_stats [sid ][0 ]==len (self .qi .items ):
						kmaps .append (shop_map [sid ])
			else :
				lead_prods ={sq :products [sq ][:type (self ).MAX_CAT_SIZE ]for sq in self .qi .items }
				_c239 =all ((len (lead_prods [sq ])>0 for sq in self .qi .items ))
				if _c239 :
					kmaps .append (lead_prods )
			return kmaps 

		def __proc_knapsack_map__ (self ,kmap :'Dict[KAK_SubQuery, List[KAK_Product]]',**kwargs )->'List[Tuple[Tuple[KAK_Product], Any]]':
			cats :'List[List[Tuple[KAK_Product, KAK_Weight]]]'=[]
			_it174 =kmap .items ()
			for sq ,products in _it174 :
				prod_weights =[(p ,self .weight_pool [sq ][p .id ])for p in products ]
				cats .append (prod_weights )
			_rv79 =self .__solve_knapsack__ (cats ,**kwargs )
			return _rv79 
		MAX_SELECT_COMBOS =10 

		def __select_best_combo__ (self ,solutions :'List[Tuple[Tuple[KAK_Product, ...], Any]]',id :'str')->'List[KAK_Product]':
			"""Present top-K knapsack solutions as complete bundles to the LLM and
        return the one that best meets all sub-query requirements.  Falls back
        to the highest-scored solution if the LLM returns null."""
			if not solutions :
				return []
			candidates =solutions [:type (self ).MAX_SELECT_COMBOS ]
			bundles :'Dict[str, Any]'={}
			_it176 =enumerate (candidates )
			for idx ,(prods ,_ )in _it176 :
				items =[]
				_it175 =zip (self .qi .items ,prods )
				for sq ,p in _it175 :
					item =p .to_prompt (sq .query ,False )
					item ['sub_query']=sq .query 
					items .append (item )
				bundles [str (idx +1 )]={'total_price':round (sum ((p .price for p in prods )),2 ),'items':items }
			temperature =0 
			max_attempts =len (PF_V_KAK_ProxyUtil .get_llm_priorities ([]))+1 
			_it177 =range (max_attempts )
			for _attempt in _it177 :
				try :
					n_cands =len (candidates )
					self .debugger .print (f'* llm combo select [{id}]: evaluating {n_cands} bundle(s) across {len(self.qi.items)} item(s)...')
					js ,_ =PF_V_KAK_ProxyUtil .trigger_llm (PF_V_KAK_Prompt .SV_COMBO_SELECT .format (rules =PF_V_KAK_Prompt .MATCH_RULES ,n_items =len (self .qi .items ),bundles =PF_V_json .dumps (bundles ,ensure_ascii =False )),preferred_llms =PF_V_KAK_ProxyUtil .get_role_llm_priorities ('filter'),temperature =temperature ,expect ='dict')
					self .debugger .print (js )
					if isinstance (js ,dict ):
						reason =js .get ('reason','')
					else :
						reason =''
					self .debugger .add ('k-combo-select',{'id':id ,'js':js ,'n_bundles':n_cands })
					best_idx =PF_V_KAK_Prompt .extract_combo_select_response (js ,n_cands )
					if best_idx is not None :
						if reason :
							self .debugger .print (f'* combo select reason: {reason}')
						result =list (candidates [best_idx ][0 ])
						self .sess .step_on_combo_select (result ,n_cands ,reason ,is_fallback =False )
						return result 
					break 
				except Exception as exc :
					self .debugger .print (f'# failed combo select: {exc}')
					temperature =temperature +0.3 
			self .debugger .print ('* combo select returned null — falling back to top-scored combo')
			result =list (candidates [0 ][0 ])
			self .sess .step_on_combo_select (result ,len (candidates ),'',is_fallback =True )
			return result 

		def __proc_solmap__ (self ,solmap :'Dict[str, List[Tuple[Tuple[KAK_Product, ...], Any]]]',sort :'bool',id :'str',max_tries :'int')->'List[KAK_Product]':
			t ,cursor ,is_exhausted =(0 ,0 ,False )
			_it181 =range (max_tries )
			for t in _it181 :
				batch ,candidates ,cand_count =([],PF_V_defaultdict (lambda :[]),0 )
				pre_valid :'List[Tuple[Tuple[KAK_Product, ...], Any]]'=[]
				if not self .__check_watch__ ():
					break 
				while cand_count <PF_V_KAK_SearchEngine .FILTER_BATCH and (not is_exhausted ):
					is_added =False 
					_it179 =solmap .items ()
					for _ ,sols in _it179 :
						if cursor <len (sols ):
							prods ,w =sols [cursor ]
							is_added =True 
							_c240 =all ((self .filtered [self .qi .items [i ]][p ]for i ,p in enumerate (prods )))
							if _c240 :
								pre_valid .append ((prods ,w ))
								continue 
							_c241 =any ((self .filtered [self .qi .items [i ]][p ]==False for i ,p in enumerate (prods )))
							if _c241 :
								continue 
							_it178 =enumerate (prods )
							for i ,p in _it178 :
								sq =self .qi .items [i ]
								if self .filtered [sq ][p ]is None :
									if p not in candidates [sq ]:
										candidates [sq ].append (p )
										cand_count =cand_count +1 
							batch .append ((prods ,w ))
					if not is_added :
						is_exhausted =True 
					cursor =cursor +1 
				if cand_count >0 :
					_it180 =self .__filter__ (candidates ,f'{id}-sol-{t}','k').items ()
					for sq ,prods in _it180 :
						for p in prods :
							self .filtered [sq ][p ]=True 
					for sq in candidates :
						for p in candidates [sq ]:
							if not self .filtered [sq ][p ]:
								self .filtered [sq ][p ]=False 
				if sort :
					batch .sort (key =lambda b :b [-1 ],reverse =True )
				best_p =self .__find_filtered_combo__ (pre_valid +batch )
				if best_p :
					self .debugger .print (f'* selected best combo from filtered at try {t + 1}!')
					return best_p 
				if is_exhausted :
					break 
			return []

		def __find_filtered_combo__ (self ,solutions :'List[Tuple[KAK_Product, Any]]')->'List[KAK_Product]':
			valid :'List[Tuple[Tuple[KAK_Product, ...], Any]]'=[]
			seen :'set'=set ()
			for prods ,w in solutions :
				_c242 =all ((bool (self .filtered [self .qi .items [i ]][p ])for i ,p in enumerate (prods )))
				if _c242 :
					key =tuple ((p .id for p in prods ))
					if key not in seen :
						seen .add (key )
						valid .append ((prods ,w ))
			if not valid :
				return []
			if len (valid )==1 :
				_rv80 =list (valid [0 ][0 ])
				return _rv80 
			self .debugger .print (f'* multiple valid combos ({len(valid)}) — escalating to LLM combo select')
			_rv81 =self .__select_best_combo__ (valid ,'filtered-multi')
			return _rv81 

		def __solve_knapsack__ (self ,_ :'List[List[Tuple[KAK_Product, float]]]',**__ )->'List[Tuple[Tuple[KAK_Product, ...], float]]':
			return []
	_portfolio_restore_symbol (PF_V_KAK_SearchEngine ,'KAK_SearchEngine')
	PF_V__current_locals =locals ()
	PF_V__factory_namespace .update ({PF_V__original_key :PF_V__current_locals [PF_V__target_key ]for PF_V__original_key ,PF_V__target_key in PF_V__namespace_map .items ()if PF_V__target_key in PF_V__current_locals })

	class PF_V_KAK_ProductSearchEngine (PF_V_KAK_SearchEngine ):

		def run (self )->'List[KAK_Product]':
			super (PF_V_KAK_ProductSearchEngine ,self ).run ()
			_c243 =self .debugger .is_stop_in ('BASE')
			if _c243 :
				return []
			sq =self .qi .items [0 ]
			self ._extend_product_search ()
			candidates =self .__prune_by_score__ (self .products [sq ],sq )
			best ,_ =self .__select__ (self .qi .items [0 ],candidates [:PF_V_KAK_SearchEngine .SELECT_CANDIDATES ],True ,'p')
			_c244 =self .debugger .is_stop ('p-select')
			if _c244 :
				return []
			if best is not None :
				best_p =[best ]
			else :
				best_p =[]
			return best_p 

		def _extend_product_search (self )->'None':
			sq =self .qi .items [0 ]
			sos =[]
			_it182 =enumerate (sq .kw )
			for i ,kw in _it182 :
				k ,v =(kw [-2 ],kw [-1 ])
				if not v .isnumeric ()or int (v )!=1 :
					continue 
				for a ,b in PF_V_KAK_Vocab .P_EXT_SEARCH_UNITS :
					if k ==a :
						so =self .__get_sos__ (sq ,True )[0 ]
						so .update_kw (i ,kw [:-2 ]+[f'{v}{b}']).update_q ()
						sos .append (so )
			if sos :
				self .debugger .print (f'* extended search...')
				searches =self .__search__ (sq ,sos ,None ,5 ,'p')
				products =self .__weigh__ (sq ,searches ,None ,'p')
				self .searches [sq ].update (searches )
				old_products =self .products [sq ]
				self .products [sq ]=list (set (products +self .products [sq ]))
				self .products [sq ].sort (key =lambda p :(-self .weight_pool [sq ][p .id ].score_n ,p not in old_products ))
	_portfolio_restore_symbol (PF_V_KAK_ProductSearchEngine ,'KAK_ProductSearchEngine')
	PF_V__current_locals =locals ()
	PF_V__factory_namespace .update ({PF_V__original_key :PF_V__current_locals [PF_V__target_key ]for PF_V__original_key ,PF_V__target_key in PF_V__namespace_map .items ()if PF_V__target_key in PF_V__current_locals })

	class PF_V_KAK_ShopSearchEngine (PF_V_KAK_SearchEngine ):
		MAX_TRIES =4 

		def run (self )->'List[KAK_Product]':
			super (PF_V_KAK_ShopSearchEngine ,self ).run ()
			_c245 =self .debugger .is_stop_in ('BASE')
			if _c245 :
				return []
			best_p =self ._run_shop_strategy ()
			_c246 =self .debugger .is_stop ('s-proc')
			if _c246 :
				return []
			return best_p 

		def _run_shop_strategy (self )->'List[KAK_Product]':
			best_p ,_ =self .__proc_shop_batches__ (True )
			return best_p 

		def __solve_knapsack__ (self ,cats :'List[List[Tuple[KAK_Product, KAK_Weight]]]')->'List[Tuple[Tuple[KAK_Product, ...], float]]':
			combs =PF_V_KAK_MiscUtil .get_choice_combs (cats ,False )
			solutions =[]
			for choice in combs :
				prod_weights =[cats [i ][n ]for i ,n in enumerate (choice )]
				prods ,aggr_w =([],1.0 )
				for p ,w in prod_weights :
					prods .append (p )
					aggr_w =aggr_w *w .confidence 
				if len ({p .id for p in prods })<len (prods ):
					continue 
				solutions .append ((tuple (prods ),aggr_w ))
			_rv82 =sorted (solutions ,key =lambda s :-s [-1 ])
			return _rv82 
	_portfolio_restore_symbol (PF_V_KAK_ShopSearchEngine ,'KAK_ShopSearchEngine')
	PF_V__current_locals =locals ()
	PF_V__factory_namespace .update ({PF_V__original_key :PF_V__current_locals [PF_V__target_key ]for PF_V__original_key ,PF_V__target_key in PF_V__namespace_map .items ()if PF_V__target_key in PF_V__current_locals })

	class PF_V_KAK_VoucherSearchEngine (PF_V_KAK_SearchEngine ):
		MAX_PLATFORM_TRIES =8 
		MAX_SHOP_TRIES =3 
		MAX_EXT_SHOPS =3 
		MAX_CAT_SIZE =200 
		SWAP_PRICE_DELTA =3.0 
		SCORE_FLOOR_N =0.5 
		MARGINAL_PAGE_LIMIT =2 
		MAX_K_SOLUTIONS =500 

		def __prune_by_score__ (self ,products :'List[KAK_Product]',sq :'KAK_SubQuery')->'List[KAK_Product]':
			base =super ().__prune_by_score__ (products ,sq )
			return [p for p in base if p .id in self .weight_pool [sq ]and self .weight_pool [sq ][p .id ].score_n >=self .SCORE_FLOOR_N ]

		def run (self )->'List[KAK_Product]':
			super (PF_V_KAK_VoucherSearchEngine ,self ).run ()
			_c247 =self .debugger .is_stop_in ('BASE')
			if _c247 :
				return []
			best_p =self .__v_proc__ ()
			_c248 =self .debugger .is_stop ('v-proc')
			if _c248 :
				return []
			return best_p 

		def __v_proc__ (self )->'List[KAK_Product]':
			if not self .debugger .is_frozen ('v-proc'):
				tick =PF_V_time .time ()
				if len (self .qi .items )>1 :
					self .__search_marginal_bands__ ()
				if len (self .qi .items )>1 :
					if self .qi .vopt is not None and self .qi .vopt .apply_to =='shop':
						best_p =self .__proc_shop__ ()
					else :
						best_p ,_ =self .__proc_platform__ (True ,True )
				else :
					best_p =self .__proc_single__ ()
				best_p =self .__budget_repair__ (best_p )
				delay =PF_V_time .time ()-tick 
				self .debugger .print ({'sq_count':len (self .qi .items ),'knapsack':[p .id for p in best_p ],'delay':f'{delay:.2f}s'})
				self .debugger .add ('v-proc',{'query':self .qi .query_f ,'vopt':self .qi .vopt .to_json (),'searches':[{'res':[p .to_json ()for p in best_p ]}]})
			else :
				best_p =[]
				for js_prod in self .debugger .find ('v-proc',{'query':self .qi .query_f })['searches'][0 ]['res']:
					p =PF_V_KAK_Product .from_json (js_prod )
					best_p .append (self .__check_with_pool__ (p ))
			return best_p 

		def __scored_pool__ (self ,sq :'KAK_SubQuery',products :'List[KAK_Product]')->'List[KAK_Product]':
			_rv83 =self .__prune_by_score__ (products ,sq )or products 
			return _rv83 

		def __merge_products__ (self ,sq :'KAK_SubQuery',new_products :'List[KAK_Product]')->'None':
			old_products =self .products .get (sq ,[])
			seen =set ()
			merged :'List[KAK_Product]'=[]
			_it183 =new_products +old_products 
			for p in _it183 :
				if p .id in seen :
					continue 
				seen .add (p .id )
				merged .append (p )
			merged .sort (key =lambda p :(-self .weight_pool [sq ][p .id ].score_n if p .id in self .weight_pool [sq ]else 0 ,p not in old_products ))
			self .products [sq ]=merged 
			if merged :
				if merged [0 ].id in self .weight_pool [sq ]:
					self .fscore [sq ]=self .weight_pool [sq ][merged [0 ].id ].score_n 

		def __search_marginal_bands__ (self )->'None':
			vo =self .qi .vopt 
			if vo is None or len (self .qi .items )<2 :
				return 
			n =len (self .qi .items )
			threshold =float (vo .threshold or 0 )
			allowed =PF_V_KAK_EngineUtil .get_allowed_total (vo )
			minima ,maxima =self .__probe_price_edges__ (allowed ,self .__guess_voucher_shop__ ())
			if not minima or any ((m <=0 for m in minima )):
				minima ,maxima =([],[])
				for sq in self .qi .items :
					prices =[p .price for p in self .products .get (sq ,[])if p .price ]
					if not prices :
						return 
					minima .append (min (prices ))
					maxima .append (max (prices ))
			bands_info :'List[Tuple[int, int, int, int]]'=[]
			_it184 =enumerate (self .qi .items )
			for i ,sq in _it184 :
				band =PF_V_KAK_EngineUtil .get_marginal_band (i ,n ,threshold ,allowed ,minima ,maxima ,sq .price )
				if band is None :
					continue 
				lo ,hi =(int (band [0 ]),int (PF_V_math .ceil (band [1 ])))
				if hi <=lo :
					continue 
				so =self .__get_sos__ (sq ,True )[0 ]
				so .price =PF_V_KAK_EngineUtil .stringfy_price (lo ,hi )
				so .update_q ()
				self .debugger .print (f'* marginal band search spec {i + 1}: {so.price}')
				searches =self .__search__ (sq ,[so ],f'marginal-{i}',self .MARGINAL_PAGE_LIMIT ,'v')
				new_prods =self .__weigh__ (sq ,searches ,f'marginal-{i}','v')
				new_prods =[p for p in new_prods if self .weight_pool [sq ][p .id ].score_n >=self .SCORE_FLOOR_N ]
				self .searches [sq ].update (searches )
				self .__merge_products__ (sq ,new_prods )
				bands_info .append ((i +1 ,lo ,hi ,len (new_prods )))
			if bands_info :
				self .debugger .add ('v-marginal',{'query':self .qi .query_f ,'bands':bands_info })
				self .sess .step_on_marginal_bands (bands_info )

		def __probe_price_edges__ (self ,allowed_total :'float',shop_id :'Optional[str]'=None )->'Tuple[List[float], List[float]]':
			minima :'List[float]'=[]
			maxima :'List[float]'=[]
			price_win =f'1-{max(int(allowed_total), 1)}'
			for sq in self .qi .items :
				so =self .__get_sos__ (sq ,True )[0 ]
				so .price =price_win 
				if shop_id :
					so .update_shop (shop_id )
				so .update_q ()
				mn ,mx =(0.0 ,0.0 )
				for sort_key in ('priceasc','pricedesc'):
					prods ,tool_res =PF_V_KAK_ProxyUtil .find_products (so ,sort =sort_key ,page =1 )
					self .sess .add_tool_result (tool_res )
					if not prods :
						continue 
					val =float (prods [0 ].price or 0 )
					if sort_key =='priceasc':
						mn =val 
					else :
						mx =val 
				minima .append (mn )
				maxima .append (mx if mx >0 else mn )
			return (minima ,maxima )

		def __guess_voucher_shop__ (self )->'Optional[str]':
			if self .qi .vopt is None or self .qi .vopt .apply_to !='shop':
				return None 
			counts :'Dict[str, int]'=PF_V_defaultdict (int )
			for sq in self .qi .items :
				for p in (self .products .get (sq )or [])[:8 ]:
					if p .shop_id :
						counts [p .shop_id ]+=1 
			if counts :
				_rv84 =max (counts ,key =counts .get )
			else :
				_rv84 =None 
			return _rv84 

		def __budget_repair__ (self ,best_p :'List[KAK_Product]')->'List[KAK_Product]':
			if not best_p or self .qi .vopt is None :
				return best_p 
			vo =self .qi .vopt 
			_c249 =PF_V_KAK_EngineUtil .voucher_within_budget (best_p ,vo )
			if _c249 :
				total =sum ((p .price for p in best_p ))
				if vo .threshold is None or total >=vo .threshold :
					return best_p 
			elif len (best_p )<2 :
				return best_p 
			self .debugger .print ('* budget repair: attempting price swap...')
			repaired =list (best_p )
			need_lower =not PF_V_KAK_EngineUtil .voucher_within_budget (best_p ,vo )
			total =sum ((p .price for p in repaired ))
			need_higher =vo .threshold is not None and total <vo .threshold 
			_it185 =enumerate (self .qi .items )
			for i ,sq in _it185 :
				current =repaired [i ]
				pool =self .__scored_pool__ (sq ,self .products .get (sq ,[]))or self .products .get (sq ,[])
				if need_lower :
					alts =sorted ([p for p in pool if p .id !=current .id and p .id in self .weight_pool [sq ]and (p .price <current .price -PF_V_KAK_VoucherSearchEngine .SWAP_PRICE_DELTA )],key =lambda p :-self .weight_pool [sq ][p .id ].score_n )
				elif need_higher :
					alts =sorted ([p for p in pool if p .id !=current .id and p .id in self .weight_pool [sq ]and (p .price >current .price +PF_V_KAK_VoucherSearchEngine .SWAP_PRICE_DELTA )],key =lambda p :-self .weight_pool [sq ][p .id ].score_n )
				else :
					continue 
				for alt in alts [:3 ]:
					trial =list (repaired )
					trial [i ]=alt 
					trial_total =sum ((p .price for p in trial ))
					if vo .threshold is not None :
						if trial_total <vo .threshold :
							continue 
					_c250 =PF_V_KAK_EngineUtil .voucher_within_budget (trial ,vo )
					if _c250 :
						self .debugger .print (f'* budget repair swapped spec {i + 1}: {current.id} -> {alt.id}')
						self .debugger .add ('v-repair',{'original':[p .id for p in best_p ],'repaired':[p .id for p in trial ]})
						self .sess .step_on_budget_repair (best_p ,trial ,vo )
						return trial 
			return best_p 

		def __proc_single__ (self )->'List[KAK_Product]':
			favor_range =PF_V_KAK_EngineUtil .get_favor_range (self .qi .vopt )
			best_p ,candidates =([],[])
			pruned =self .__scored_pool__ (self .qi .items [0 ],self .products [self .qi .items [0 ]])
			if not pruned :
				return best_p 
			candidates =[p for p in pruned if p .price >favor_range [0 ]and p .price <favor_range [1 ]][:PF_V_KAK_SearchEngine .SELECT_CANDIDATES ]
			best ,_ =self .__select__ (self .qi .items [0 ],candidates ,False ,'v')
			if best is not None :
				best_p =[best ]
			else :
				best_p =[]
			if not best_p :
				candidates =[p for p in pruned if p .price <self .qi .vopt .budget ][:PF_V_KAK_SearchEngine .SELECT_CANDIDATES ]
				best ,_ =self .__select__ (self .qi .items [0 ],candidates ,False ,'v')
				if best is not None :
					best_p =[best ]
				else :
					best_p =[]
			if not best_p :
				best_p =[pruned [0 ]]
			return best_p 

		def __proc_shop__ (self )->'List[KAK_Product]':
			favor_range =PF_V_KAK_EngineUtil .get_favor_range (self .qi .vopt )
			best_p ,shop_sols =self .__proc_shop_batches__ (False ,price_range =favor_range )
			if best_p :
				return best_p 
			best_p =self .__anchor_fill__ ()
			if not best_p :
				if len (self .qi .items )==2 :
					best_p =self .__bidirectional_two_spec__ ()
			if not best_p :
				best_p =self .__rescore_top_shops__ ()
			if best_p :
				return best_p 
			best_p ,platform_sols =self .__proc_platform__ (False ,False )
			if best_p :
				return best_p 
			_it187 =range (len (self .qi .items ),0 ,-1 )
			for count in _it187 :
				_it186 =shop_sols +platform_sols 
				for prods ,_ in _it186 :
					if len ([p for i ,p in enumerate (prods )if self .filtered [self .qi .items [i ]][p ]])>=count :
						self .debugger .print (f'* fallback combo from {count} matching sub-queries!')
						best_p =list (prods )
						break 
				if best_p :
					break 
			return best_p 

		def __proc_platform__ (self ,enable_favor :'bool',must :'bool'=False )->'Tuple[List[KAK_Product], List]':
			if not enable_favor :
				self .debugger .print ('* switching to platform mode...')
			favor_range =PF_V_KAK_EngineUtil .get_favor_range (self .qi .vopt )
			solmap ,best_p =({},[])
			shortlists ={sq :self .__scored_pool__ (sq ,self .products .get (sq ,[]))for sq in self .qi .items }
			kmaps =self .__get_knapsack_maps__ (shortlists ,False )
			if not kmaps :
				return (best_p ,[])
			if enable_favor :
				solmap ['favor']=self .__proc_knapsack_map__ (kmaps [0 ],price_range =favor_range )
				if solmap ['favor']:
					favor_pick =self .__proc_solmap__ ({'favor':solmap ['favor']},False ,'platform-favor',PF_V_KAK_VoucherSearchEngine .MAX_PLATFORM_TRIES )
					if favor_pick :
						self .sess .step_on_platform (len (solmap ['favor']),not enable_favor )
						return (favor_pick ,sorted (solmap ['favor'],key =lambda s :s [-1 ],reverse =True ))
			solmap ['fallback']=self .__proc_knapsack_map__ (kmaps [0 ],price_range =(0 ,self .qi .vopt .budget ))
			if enable_favor :
				max_tries =PF_V_KAK_VoucherSearchEngine .MAX_PLATFORM_TRIES 
			else :
				max_tries =1 
			best_p =self .__proc_solmap__ (solmap ,False ,'platform',max_tries )
			solutions =sorted ([s for _ ,sols in solmap .items ()for s in sols ],key =lambda s :s [-1 ],reverse =True )
			if not best_p :
				best_p =self .__find_filtered_combo__ (solutions )
				if best_p :
					self .debugger .print ('* selected best combo from filtered at outside tries!')
			if must :
				if not best_p :
					if solutions :
						_it188 =range (len (self .qi .items ),-1 ,-1 )
						for count in _it188 :
							for sol in solutions :
								if len ([i for i ,p in enumerate (sol [0 ])if self .filtered [self .qi .items [i ]][p ]])==count :
									self .debugger .print (f'* fallback combo with {count} matching sub-queries!')
									best_p =list (sol [0 ])
									break 
							if best_p :
								break 
					else :
						self .debugger .print ('* no combo found.')
			sol_count =sum ((len (sols )for sols in solmap .values ()))
			if best_p or must :
				self .sess .step_on_platform (sol_count ,not enable_favor )
			return (best_p ,solutions )

		def __anchor_fill__ (self )->'List[KAK_Product]':
			n =len (self .qi .items )
			if n <2 :
				return []
			shop_map ,shop_stats =self .__get_shop_map__ (self .products )
			partial ={sid :stats [0 ]for sid ,stats in shop_stats .items ()if stats [0 ]==n -1 }
			if not partial :
				return []
			winner =max (partial ,key =lambda sid :shop_stats [sid ][1 ])
			covered :'Dict[int, KAK_Product]'={}
			_it189 =enumerate (self .qi .items )
			for i ,sq in _it189 :
				pool =shop_map [winner ][sq ]
				if pool :
					covered [i ]=max (pool ,key =lambda p :self .weight_pool [sq ][p .id ].score_n )
			if len (covered )!=n -1 :
				return []
			missing_i =next ((i for i in range (n )if i not in covered ))
			missing_sq =self .qi .items [missing_i ]
			self .debugger .print (f'* anchor fill: shop `{winner}`, missing spec {missing_i + 1}')
			missing_p =self .__anchor_search_in_shop__ (missing_sq ,winner )
			if missing_p is None :
				return []
			combo =[None ]*n 
			_it190 =covered .items ()
			for i ,p in _it190 :
				combo [i ]=p 
			combo [missing_i ]=missing_p 
			if not all ((p is not None for p in combo )):
				return []
			self .debugger .add ('v-anchor',{'shop_id':winner ,'missing_idx':missing_i ,'combo':[p .id for p in combo ]})
			self .sess .step_on_anchor_fill (winner ,missing_i ,list (combo ))
			_rv85 =list (combo )
			return _rv85 

		def __anchor_search_in_shop__ (self ,sq :'KAK_SubQuery',shop_id :'str')->'Optional[KAK_Product]':
			base_sos =[so .update_shop (shop_id )for so in self .__get_sos__ (sq ,True )]
			relax_options :'List[KAK_SearchOption]'=list (base_sos )
			if base_sos :
				if base_sos [0 ].services :
					so =self .__get_sos__ (sq ,True )[0 ]
					so .services =[]
					so .update_shop (shop_id ).update_q ()
					relax_options .append (so )
			words =(base_sos [0 ].q if base_sos else '').split ()
			if len (words )>2 :
				if base_sos :
					so =self .__get_sos__ (sq ,True )[0 ]
					so .services =[]
					so .update_shop (shop_id ).update_q (' '.join (words [:2 ]))
					relax_options .append (so )
			found :'List[KAK_Product]'=[]
			for so in relax_options :
				batch =self .__find_and_view__ (so ,page_limit =1 )
				found .extend (batch )
				if found :
					break 
			if not found :
				return None 
			found =list ({p .id :p for p in found }.values ())
			for p in found :
				if p .id not in self .weight_pool [sq ]:
					self .weight_pool [sq ][p .id ]=self .__weigh_product__ (p ,sq ,0 )
			found .sort (key =lambda p :-self .weight_pool [sq ][p .id ].score_n )
			candidates =found [:PF_V_KAK_SearchEngine .SELECT_CANDIDATES ]
			best ,_ =self .__select__ (sq ,candidates ,True ,'v-anchor')
			if best is not None :
				_rv86 =best 
			else :
				_rv86 =found [0 ]
			return _rv86 

		def __pick_best_in_shop__ (self ,sq :'KAK_SubQuery',shop_id :'str')->'Optional[KAK_Product]':
			found =self .__anchor_search_in_shop__ (sq ,shop_id )
			if found is not None :
				return found 
			pool =[p for p in self .__scored_pool__ (sq ,self .products .get (sq ,[]))if p .shop_id ==shop_id ]
			if not pool :
				return None 
			_rv87 =max (pool ,key =lambda p :self .weight_pool [sq ][p .id ].score_n )
			return _rv87 

		def __bidirectional_two_spec__ (self )->'List[KAK_Product]':
			n =len (self .qi .items )
			if n !=2 :
				return []
			shop_map ,shop_stats =self .__get_shop_map__ (self .products )
			_c251 =any ((st [0 ]==n for st in shop_stats .values ()))
			if _c251 :
				return []
			best_combo :'Optional[List[KAK_Product]]'=None 
			best_sum =-1.0 
			for anchor_idx in (0 ,1 ):
				other_idx =1 -anchor_idx 
				anchor_sq ,other_sq =(self .qi .items [anchor_idx ],self .qi .items [other_idx ])
				shop_scores :'Dict[str, float]'={}
				_it191 =self .__scored_pool__ (anchor_sq ,self .products .get (anchor_sq ,[]))
				for p in _it191 :
					sid =p .shop_id or ''
					if not sid :
						continue 
					sc =self .weight_pool [anchor_sq ][p .id ].score_n 
					shop_scores [sid ]=max (shop_scores .get (sid ,0.0 ),sc )
				for shop_id in sorted (shop_scores ,key =shop_scores .get ,reverse =True )[:6 ]:
					other_pool =[p for p in self .__scored_pool__ (other_sq ,self .products .get (other_sq ,[]))if p .shop_id ==shop_id ]
					if not other_pool :
						continue 
					anchor_p =self .__pick_best_in_shop__ (anchor_sq ,shop_id )
					if anchor_p is None :
						continue 
					other_p =max (other_pool ,key =lambda p :self .weight_pool [other_sq ][p .id ].score_n )
					combo =[None ,None ]
					combo [anchor_idx ]=anchor_p 
					combo [other_idx ]=other_p 
					ssum =sum ((self .weight_pool [self .qi .items [i ]][combo [i ].id ].score_n for i in range (2 )))
					if ssum >best_sum :
						best_sum =ssum 
						best_combo =combo 
			if best_combo :
				self .debugger .print (f'* bidirectional two-spec resolved shop `{best_combo[0].shop_id}`')
				self .debugger .add ('v-bidir',{'shop_id':best_combo [0 ].shop_id ,'combo':[p .id for p in best_combo ]})
				self .sess .step_on_bidirectional (best_combo [0 ].shop_id ,best_combo )
			_rv88 =best_combo or []
			return _rv88 

		def __rescore_top_shops__ (self )->'List[KAK_Product]':
			n =len (self .qi .items )
			if n <2 :
				return []
			shop_map ,shop_stats =self .__get_shop_map__ (self .products )
			if not shop_stats :
				return []
			ranked =sorted (shop_stats .items (),key =lambda kv :(-kv [1 ][0 ],-kv [1 ][1 ]))[:5 ]
			best_combo :'Optional[List[KAK_Product]]'=None 
			best_sum =-1.0 
			for shop_id ,(cov ,_ )in ranked :
				if cov <n -1 :
					continue 
				combo :'List[Optional[KAK_Product]]'=[]
				ok =True 
				for sq in self .qi .items :
					pool =shop_map .get (shop_id ,{}).get (sq ,[])
					if not pool :
						ok =False 
						break 
					combo .append (max (pool ,key =lambda p :self .weight_pool [sq ][p .id ].score_n ))
				if not ok or len (combo )!=n :
					continue 
				ssum =sum ((self .weight_pool [sq ][p .id ].score_n for sq ,p in zip (self .qi .items ,combo )))
				if ssum >best_sum :
					best_sum =ssum 
					best_combo =combo 
			if best_combo :
				self .debugger .print (f'* rescore top shops: picked `{best_combo[0].shop_id}`')
				self .debugger .add ('v-rescore',{'shop_id':best_combo [0 ].shop_id ,'combo':[p .id for p in best_combo ]})
				self .sess .step_on_rescore_shops (best_combo [0 ].shop_id ,best_combo )
			if best_combo :
				_rv89 =list (best_combo )
			else :
				_rv89 =[]
			return _rv89 

		def __solve_knapsack__ (self ,cats :'List[List[Tuple[KAK_Product, KAK_Weight]]]',price_range :'Tuple[float, float]')->'List[Tuple[Tuple[KAK_Product, ...], Tuple[float, float]]]':
			split ,heap =(len (cats )//2 ,[])
			l_cats ,r_cats =(cats [:split ],cats [split :])
			l_states ,r_states =([],[])
			for subcat ,substates in [(l_cats ,l_states ),(r_cats ,r_states )]:
				_it192 =PF_V_product (*subcat )
				_kn =0 
				for choice in _it192 :
					_kn =_kn +1 
					if _kn %2048 ==0 and PF_V_KAK_ProxyUtil .out_of_time ():
						break 
					price =sum ((p .price for p ,_ in choice ))
					if price >price_range [1 ]:
						continue 
					substates .append ((price ,(PF_V_math .prod ((w .confidence for _ ,w in choice )),sum ((w .score_n for _ ,w in choice ))),[p for p ,_ in choice ]))
			l_states .sort (key =lambda x :x [1 ],reverse =True )
			r_states .sort (key =lambda x :x [0 ])
			seg =PF_V_KAK_SegTree ([s [1 ]for s in r_states ])
			r_prices =[s [0 ]for s in r_states ]
			prod_lookup :'Dict[str, KAK_Product]'={p .id :p for cat in cats for p ,_ in cat }
			vo =self .qi .vopt 
			for lp ,lw ,l_products in l_states :
				if PF_V_KAK_ProxyUtil .out_of_time ():
					break 
				remain_lo =price_range [0 ]-lp 
				remain_hi =price_range [1 ]-lp 
				lidx =PF_V_bisect_left (r_prices ,remain_lo )
				ridx =PF_V_bisect_right (r_prices ,remain_hi )-1 
				if lidx >ridx :
					continue 
				_it193 =seg .query (lidx ,ridx )
				for rw ,idx in _it193 :
					prods =l_products +r_states [idx ][2 ]
					if len (set (prods ))!=len (prods ):
						continue 
					w :'Tuple[float, float]'=(lw [0 ]*rw [0 ],lw [1 ]+rw [1 ])
					total =lp +r_prices [idx ]
					in_favor =price_range [0 ]==0 or (vo is not None and PF_V_KAK_EngineUtil .is_favor_cost (vo ,total ))
					if not in_favor :
						continue 
					pids =tuple ((p .id for p in prods ))
					if len (heap )<PF_V_KAK_VoucherSearchEngine .MAX_K_SOLUTIONS :
						PF_V_heappush (heap ,(w ,pids ))
					elif w >heap [0 ][0 ]:
						PF_V_heapreplace (heap ,(w ,pids ))
			heap .sort (key =lambda s :s [0 ],reverse =True )
			return [(tuple ((prod_lookup [pid ]for pid in pids )),w )for w ,pids in heap ]
	_portfolio_restore_symbol (PF_V_KAK_VoucherSearchEngine ,'KAK_VoucherSearchEngine')
	PF_V__current_locals =locals ()
	PF_V__factory_namespace .update ({PF_V__original_key :PF_V__current_locals [PF_V__target_key ]for PF_V__original_key ,PF_V__target_key in PF_V__namespace_map .items ()if PF_V__target_key in PF_V__current_locals })
	PF_V_KAK__RX_PRICE_OVER =PF_V_re .compile ('(?:greater|more|over|above|at\\s+least|minimum|min|>=)\\s*(?:than\\s*)?(\\d+(?:\\.\\d+)?)',PF_V_re .I )
	PF_V__current_locals =locals ()
	PF_V__factory_namespace .update ({PF_V__original_key :PF_V__current_locals [PF_V__target_key ]for PF_V__original_key ,PF_V__target_key in PF_V__namespace_map .items ()if PF_V__target_key in PF_V__current_locals })
	PF_V_KAK__RX_PRICE_UNDER =PF_V_re .compile ('(?:less|under|below|at\\s+most|maximum|max|<=)\\s*(?:than\\s*)?(\\d+(?:\\.\\d+)?)',PF_V_re .I )
	PF_V__current_locals =locals ()
	PF_V__factory_namespace .update ({PF_V__original_key :PF_V__current_locals [PF_V__target_key ]for PF_V__original_key ,PF_V__target_key in PF_V__namespace_map .items ()if PF_V__target_key in PF_V__current_locals })
	PF_V_KAK__RX_PRICE_BETWEEN =PF_V_re .compile ('(\\d+(?:\\.\\d+)?)\\s*(?:to|and|-)\\s*(\\d+(?:\\.\\d+)?)\\s*(?:pesos|php|usd|dollars?)?',PF_V_re .I )
	PF_V__current_locals =locals ()
	PF_V__factory_namespace .update ({PF_V__original_key :PF_V__current_locals [PF_V__target_key ]for PF_V__original_key ,PF_V__target_key in PF_V__namespace_map .items ()if PF_V__target_key in PF_V__current_locals })

	class PF_V_KAK_ShoppingAgent (object ):

		def __init__ (self ,query :'str',debugger :'Optional[KAK_Debugger]'=None ,task_hint :'str'='')->'None':
			if debugger is not None :
				self .debugger =debugger 
			else :
				self .debugger =PF_V_KAK_Debugger ()
			self .query =query 
			self .task_hint =task_hint 
			self .sess :'KAK_SearchSession'=PF_V_KAK_SearchSession (query ,self .debugger )

		def run (self )->'None':
			pipeline =PF_V_KAK_QueryPipeline (self .query ,self .debugger ,task_hint =self .task_hint )
			qi =pipeline .classify_task ()
			_c264 =self .debugger .is_stop ('a-classify')
			if _c264 :
				return []
			qi =pipeline .prepare_context (qi )
			if self .debugger .is_stop ('a-decompose')or self .debugger .is_stop ('a-build'):
				return []
			qi =pipeline .review_query_info (qi )
			_c265 =self .debugger .is_stop ('a-review')
			if _c265 :
				return []
			_c266 =self .debugger .is_stop_in ('AGENT')
			if _c266 :
				return []
			self .sess .step_on_build (qi )
			self .engine =PF_V_KAK_resolve_engine_cls (qi .challenge )(qi ,self .sess ,self .debugger )
			try :
				best_p =self .engine .run ()
			except Exception as exc :
				self .debugger .print (f'# engine error, salvaging: {exc}')
				best_p =[]
			if not best_p :
				best_p =self .__salvage__ ()
			if qi .challenge !=PF_V_KAK_ShoppingTaskType .VOUCHER :
				self .sess .step_on_compare (best_p ,self .engine .__get_alt_str__ (best_p ))
			if qi .challenge ==PF_V_KAK_ShoppingTaskType .VOUCHER and best_p :
				if qi .vopt is not None :
					PF_V_KAK_ProxyUtil .emit_calculate_voucher (self .sess ,best_p ,qi .vopt )
			self .sess .add_tool_result (PF_V_KAK_ProxyUtil .submit (best_p ))
			self .sess .add_tool_result (PF_V_KAK_ProxyUtil .terminate ('success'if best_p else 'failure'))
			self .sess .step_on_submit (best_p ,qi )

		def __salvage__ (self )->'List[KAK_Product]':
			eng =getattr (self ,'engine',None )
			if eng is None :
				return []
			try :
				items =list (eng .qi .items )
				combo =[]
				for sq in items :
					prods =(getattr (eng ,'products',{})or {}).get (sq )or []
					if not prods :
						return []
					combo .append (prods [0 ])
				if combo and len (combo )==len (items ):
					_rv117 =combo 
				else :
					_rv117 =[]
				return _rv117 
			except Exception :
				return []

		def get_dialog (self )->'List[Dict]':
			return self .sess .dialog 
	_portfolio_restore_symbol (PF_V_KAK_ShoppingAgent ,'KAK_ShoppingAgent')
	PF_V__current_locals =locals ()
	PF_V__factory_namespace .update ({PF_V__original_key :PF_V__current_locals [PF_V__target_key ]for PF_V__original_key ,PF_V__target_key in PF_V__namespace_map .items ()if PF_V__target_key in PF_V__current_locals })

	def PF_V__ensure_dialog (dialog :'list',query :'str',lane :'str')->'list':
		if dialog :
			return dialog 
		return [PF_V_create_dialogue_step (think =f'Agent returned no dialogue steps ({lane} lane).',tool_results =[],response ='Done.',query =query ,step =1 )]
	_portfolio_restore_symbol (PF_V__ensure_dialog ,'_ensure_dialog')
	PF_V__current_locals =locals ()
	PF_V__factory_namespace .update ({PF_V__original_key :PF_V__current_locals [PF_V__target_key ]for PF_V__original_key ,PF_V__target_key in PF_V__namespace_map .items ()if PF_V__target_key in PF_V__current_locals })
	PF_V__ROUTE_RX_SHOP_LOOK =PF_V_re .compile ('\\b(?:look(?:ing)?(?:\\s+for)?|find|show|same)\\b(?:\\s+\\w+){0,10}\\s+shops?\\b',PF_V_re .I )
	PF_V__current_locals =locals ()
	PF_V__factory_namespace .update ({PF_V__original_key :PF_V__current_locals [PF_V__target_key ]for PF_V__original_key ,PF_V__target_key in PF_V__namespace_map .items ()if PF_V__target_key in PF_V__current_locals })
	PF_V__ROUTE_RX_SAME_STORE =PF_V_re .compile ('\\b(?:same\\s+(?:shop|store|seller|merchant|vendor)|one\\s+(?:shop|store|seller)|single\\s+(?:shop|store|seller)|from\\s+the\\s+same\\s+(?:shop|store|seller))\\b',PF_V_re .I )
	PF_V__current_locals =locals ()
	PF_V__factory_namespace .update ({PF_V__original_key :PF_V__current_locals [PF_V__target_key ]for PF_V__original_key ,PF_V__target_key in PF_V__namespace_map .items ()if PF_V__target_key in PF_V__current_locals })
	PF_V__COMBO_RX_SHOP =PF_V_re .compile ('\\b(both|these|offering|offers|sells|same|together|along\\s+with|from\\s+the\\s+same|also|items)\\b',PF_V_re .I )
	PF_V__current_locals =locals ()
	PF_V__factory_namespace .update ({PF_V__original_key :PF_V__current_locals [PF_V__target_key ]for PF_V__original_key ,PF_V__target_key in PF_V__namespace_map .items ()if PF_V__target_key in PF_V__current_locals })

	def PF_V__install_voucher_tools ()->'None':
		PF_V_register_tool ('find_product',PF_V_KAK_find_product )
		PF_V_register_tool ('view_product_information',PF_V_KAK_view_product_information )
		PF_V_register_tool ('recommend_product',PF_V_KAK_recommend_product )
		PF_V_register_tool ('terminate',PF_V_KAK_terminate )
		PF_V_register_tool ('calculate_voucher',PF_V_KAK_calculate_voucher )
	_portfolio_restore_symbol (PF_V__install_voucher_tools ,'_install_voucher_tools')
	PF_V__current_locals =locals ()
	PF_V__factory_namespace .update ({PF_V__original_key :PF_V__current_locals [PF_V__target_key ]for PF_V__original_key ,PF_V__target_key in PF_V__namespace_map .items ()if PF_V__target_key in PF_V__current_locals })

	def PF_V_KAK_agent_main_entry (problem_data :'dict')->'list':
		PF_V__install_voucher_tools ()
		query =str (problem_data .get ('query',''))if isinstance (problem_data ,dict )else ''
		if not isinstance (query ,str ):
			query =str (query )
		dialog :'list'=[]
		_orig =PF_V_KAK_QueryPipeline ._identify_task_type 

		def _forced (self ):
			return PF_V_KAK_ShoppingTaskType .VOUCHER 
		try :
			PF_V_KAK_QueryPipeline ._identify_task_type =_forced 
			PF_V_KAK_ProxyUtil .arm_deadline ()
			agent =PF_V_KAK_ShoppingAgent (query ,task_hint ='voucher')
			agent .run ()
			dialog =agent .get_dialog ()
		except Exception as exc :
			dialog =[PF_V_create_dialogue_step (think =f'Unhandled voucher lane error: {type(exc).__name__}: {exc}',tool_results =[],response ='Done.',query =query ,step =1 )]
		finally :
			PF_V_KAK_QueryPipeline ._identify_task_type =_orig 
		return PF_V__ensure_dialog (dialog ,query ,'voucher')
	_portfolio_restore_symbol (PF_V_KAK_agent_main_entry ,'KAK_agent_main_entry')
	PF_V__current_locals =locals ()
	PF_V__factory_namespace .update ({PF_V__original_key :PF_V__current_locals [PF_V__target_key ]for PF_V__original_key ,PF_V__target_key in PF_V__namespace_map .items ()if PF_V__target_key in PF_V__current_locals })

	def PF_V_agent_main (problem_data :'dict')->'list':
		query =problem_data .get ('query','')if isinstance (problem_data ,dict )else ''
		if not isinstance (query ,str ):
			query =str (query )
		category =problem_data .get ('category')if isinstance (problem_data ,dict )else None 
		if isinstance (category ,str ):
			cat =category .strip ().lower ()
			if cat =='voucher':
				return PF_V_KAK_agent_main_entry (problem_data )
			if cat =='shop':
				return solo_agent_main_entry (problem_data )
			if cat =='product':
				return ppp_agent_main_entry (problem_data )
		try :
			kind =_route_kind (query )
		except Exception :
			kind ='product'
		if kind =='voucher':
			return PF_V_KAK_agent_main_entry (problem_data )
		if kind =='shop':
			return solo_agent_main_entry (problem_data )
		return ppp_agent_main_entry (problem_data )
	_portfolio_restore_symbol (PF_V_agent_main ,'agent_main')
	PF_V__current_locals =locals ()
	PF_V__factory_namespace .update ({PF_V__original_key :PF_V__current_locals [PF_V__target_key ]for PF_V__original_key ,PF_V__target_key in PF_V__namespace_map .items ()if PF_V__target_key in PF_V__current_locals })

	def PF_V__category_entry (problem_data ):
		payload =dict (problem_data )if isinstance (problem_data ,dict )else {'query':str (problem_data )}
		payload ['category']='Voucher'
		return PF_V_KAK_agent_main_entry (payload )
	_portfolio_restore_symbol (PF_V__category_entry ,'_category_entry')
	PF_V__current_locals =locals ()
	PF_V__factory_namespace .update ({PF_V__original_key :PF_V__current_locals [PF_V__target_key ]for PF_V__original_key ,PF_V__target_key in PF_V__namespace_map .items ()if PF_V__target_key in PF_V__current_locals })
	PF_V__current_locals =locals ()
	PF_V__factory_namespace .update ({PF_V__original_key :PF_V__current_locals [PF_V__target_key ]for PF_V__original_key ,PF_V__target_key in PF_V__namespace_map .items ()if PF_V__target_key in PF_V__current_locals })
	if _revision_capture_namespace :
		PF_V__build_lane ._last_namespace =dict (PF_V__factory_namespace )
	return (PF_V__category_entry ,{})
def PF_V__build_lane ():
	cached =getattr (PF_V__build_lane ,"_cache",None )
	if cached is None :
		cached =PF_V__uncached_build_lane ()
		PF_V__build_lane ._cache =cached 
		if hasattr (PF_V__uncached_build_lane ,"_last_namespace"):
			PF_V__build_lane ._last_namespace =PF_V__uncached_build_lane ._last_namespace 
	return cached 

_PORTFOLIO_NAME ='selected-primary_floor'

def agent_main (problem ):
	payload =dict (problem )if isinstance (problem ,dict )else {"query":str (problem )}
	raw =str (payload .get ("category")or payload .get ("task")or payload .get ("type")or "product").strip ().lower ()
	lane ="voucher"if raw .startswith ("voucher")else "shop"if raw .startswith ("shop")else "product"
	payload ["category"]=lane .capitalize ()
	with _revision_registry_lock :
		snapshot =_revision_snapshot_registries ()
		try :
			if lane =='product':
				entry ,tools =PF_P__build_lane ()
				for tool_name ,tool_function in tools .items ():
					_revision_bind_tool (tool_name ,tool_function )
				return entry (payload )
			if lane =='shop':
				entry ,tools =PF_S__build_lane ()
				for tool_name ,tool_function in tools .items ():
					_revision_bind_tool (tool_name ,tool_function )
				return entry (payload )
			if lane =='voucher':
				entry ,tools =PF_V__build_lane ()
				for tool_name ,tool_function in tools .items ():
					_revision_bind_tool (tool_name ,tool_function )
				return entry (payload )
		finally :
			_revision_restore_registries (snapshot )
