from a2_realistic import *
import types
first='Okay, the green model, buy it.'
for name,target in TARGETS:
    mod=h.load(target)
    cls=mod.OptimizerEpisode if name=='M0' else mod.BasketFrontierAgent
    meth='withdraw_unowned_arguments' if name=='M0' else 'resolve_open_arguments'
    orig=getattr(cls,meth)
    def wrapped(self,rev,orig=orig,name=name):
        res=orig(self,rev)
        st=self.table if name=='M0' else self.state
        print(f'[{name}] {meth} -> {res}; pending:',[ {k:p.get(k) for k in ('target','clause','detail','source','argument_scope','open_arguments','material_dependency','material_cell')} for p in st.pending])
        return res
    setattr(cls,meth,wrapped)
    # run with this module: h.run loads the module fresh, so patch via env: use h.load hook
    orig_load=h.load
    h.load=lambda agent,mod=mod:mod
    w,r=runcase(target,first,'Colour must be green.',b_from_start=False)
    h.load=orig_load
    print(f'[{name}] buys={w.purchases} stop={stops(r)[-2:]}')
