from pathlib import Path
import importlib.util
_ORIGINAL=importlib.util.spec_from_file_location
_BASE=Path('/work/_tensor/oro/private/oro/implementations/multi_optimizer')
_OVERLAY=Path('/tmp/oro-common-floor-overlay/implementations/multi_optimizer')
def _spec(name,location,*args,**kwargs):
 p=Path(location) if location is not None else None
 if p is not None and p.parent==_BASE and p.name in ('agent.py','alternate.py'):location=_OVERLAY/p.name
 return _ORIGINAL(name,location,*args,**kwargs)
importlib.util.spec_from_file_location=_spec
