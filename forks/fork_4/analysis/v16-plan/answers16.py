"""Change the reply, holding the offered item, display and order request fixed."""
from pathlib import Path
import json
import sys
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
import displays16 as h

PROPOSAL='The green bowl costs 26 GBP. Would you like it?'
ANSWERS={
    'accept':None,
    'red':'No, I need a red bowl.',
    'pause':'Please wait until Friday.',
    'veto':'No, please leave that bowl on the shelf.',
    'condition':'Only if the total is below 20 GBP.',
    'replace':'Choose the purple one instead.',
    'cancel':'Please cancel this order.',
}
if __name__=='__main__':
    with patch.dict(h.CASES,{k:(PROPOSAL,True,v) for k,v in ANSWERS.items()},clear=True):
        print(json.dumps(h.run(),sort_keys=True,indent=2))
