import sys; sys.dont_write_bytecode=True
sys.path.insert(0,'/work/_tensor/oro/private/oro/forks/fork_2/analysis/tools')
import g1_race_measures as G
calls = [
 {'tool_name':'stash_to_basket','args':{'item_id_code':'p-0bc26d081d24','units':0},'observation':{'running_total':0,'selection':[]}},
 {'tool_name':'stash_to_basket','args':{'item_id_code':'p-20f52b8eec46','units':1},'observation':{'running_total':760,'selection':[{'fee':760,'item_pieces':1,'ref_ref':'p-20f52b8eec46','title':'x'}]}},
]
for c in calls:
    print(repr(G.cart_of(c)))
print(G.O.M.cart_lines({'running_total':0,'selection':[]}))
