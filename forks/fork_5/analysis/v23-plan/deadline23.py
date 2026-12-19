"""Additional decision record for approval delays and changes in exposed items."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial23 import *
import terms23

if __name__=='__main__':
    assert __debug__ and Path.cwd()==ROOT
    for arm in sys.argv[1:]:
        if arm=='--record':continue
        d=terms23.pressure(variant(arm))
        assert len(d)==480
        check('data/'+arm+'/deadline.json.xz',d,'--record' in sys.argv)
        print(arm,Counter(v['result'] for v in d.values()),flush=True)
        if arm!='v22':
            before=get('v22','deadline')
            print(arm,'transitions',Counter((before[k]['result'],v['result']) for k,v in d.items() if before[k]['result']!=v['result']),flush=True)
