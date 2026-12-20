"""Run the original comparison driver with separate output and the specified source."""
from pathlib import Path
import runpy,sys
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here))
from bounded import base,trial
if __name__=='__main__':
    sys.path.insert(0,str(here.parents[1]/'v38'))
    base.OUT=here
    base.trial=trial
    assert sys.argv[1:] in (['U'],['W'],['K'])
    runpy.run_path(str(here.parent/'inherited.py'),run_name='__main__')
