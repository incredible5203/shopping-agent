"""Temporary option to retain authority for exact, explicitly requested surface descriptions."""
from hashlib import sha256
from pathlib import Path
import runpy

HERE=Path(__file__).resolve().parent
FORK=HERE.parents[1]
P=runpy.run_path(str(HERE.parent/"v35-plan/choice-Codex.py"))
C=runpy.run_path(str(HERE/"baseline-Codex.py"))
PIN="23d3b69d3d40f4635cc930311aa3dcdbd2da040fdaea69484d8dcd3b4849700e"
LAYOUT="792000bd1fd2346b432aacfafb674119655720ff5a8226e3933a051a61f413e4"
SITE=r"ordinal or re.fullmatch(r'[\w-]+(?: [\w-]+){0,2}',hits[0])"
PROCESSES="weathered|distressed|antiqued|sandblasted|waxed|oiled"
SUBSTRATE="wood|stone|metal|steel|slate|ceramic|glass|marble|pine|oak|walnut|bamboo|cork"
ANY_PROCESS="("+P["FINISH"]+"|"+PROCESSES+")"
CORE=ANY_PROCESS+" ((natural|solid|reclaimed|engineered) )?("+SUBSTRATE+")( veneer| laminate| grain| finish)?"

def control():
    frozen=FORK/"agent_v35.py"
    raw=C["control"]().encode()
    assert len(raw)==899314 and sha256(raw).hexdigest()==PIN
    if frozen.exists():
        assert raw==frozen.read_bytes()
    return raw.decode()

def room(text):
    source=C["compact"](text)
    assert len(source.encode())==897475 and sha256(source.encode()).hexdigest()==LAYOUT
    return source

def modify(text,gate):
    assert text.count(SITE)==1
    return text.replace(SITE,"ordinal or "+gate+" and re.fullmatch(r'(?:i (?:prefer|like|want) )?'+re.escape(hits[0])+r'(?:,? please)?[.! ]*',answer.strip(),re.I) or "+SITE.removeprefix("ordinal or "))

def physical(text,part=""):
    return modify(text,"explicit and key=='finish' and "+part+f"re.fullmatch(r'{CORE}',hits[0],re.I)")

def apply(text):
    return physical(text)

def variants(text):
    compact=room(text)
    assert compact.count(P["FINISH"])==1
    extended=compact.replace(P["FINISH"],P["FINISH"]+"|"+PROCESSES)
    wide=extended.replace(SITE,SITE.replace("{0,2}","{0,3}"))
    return dict(v35=text,room=compact,physical=apply(compact),
                short=physical(compact,"len(hits[0].split())<4 and "),
                long=physical(compact,"len(hits[0].split())==4 and "),
                wide=wide,any_label=modify(compact,"True"))
