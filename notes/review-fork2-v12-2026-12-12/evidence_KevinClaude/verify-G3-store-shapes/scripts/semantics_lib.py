import re
PID = re.compile(r'^p-[0-9a-f]{12}$')

def req_lines(tool, args):
    a = args or {}
    out = []
    for k, v in a.items():
        if isinstance(v, list):
            for x in v:
                if isinstance(x, dict):
                    pid = next((y for y in x.values() if isinstance(y, str) and PID.match(y)), None)
                    q = next((y for kk, y in x.items() if isinstance(y, (int, float)) and not isinstance(y, bool)), None)
                    out.append((pid, q, None))
    if not out:
        pid = next((y for y in a.values() if isinstance(y, str) and PID.match(y)), None)
        q = next((y for kk, y in a.items() if isinstance(y, (int, float)) and not isinstance(y, bool)), None)
        op = next((y for kk, y in a.items() if isinstance(y, str) and not PID.match(y)), None)
        if pid:
            out.append((pid, q, op))
    return out

def lines_of(obs):
    if not isinstance(obs, dict):
        return None
    for k, v in obs.items():
        if isinstance(v, list) and (not v or isinstance(v[0], dict)):
            d = {}
            for x in v:
                pid = next((y for y in x.values() if isinstance(y, str) and PID.match(y)), None)
                q = next((y for kk, y in x.items() if isinstance(y, int) and not isinstance(y, bool) and re.search(r'amount|count|number|qty|pieces|total', kk) and not re.search(r'price|charge|cost|fee', kk)), None)
                if pid: d[pid] = q
            return d
    pid = next((y for y in obs.values() if isinstance(y, str) and PID.match(y)), None)
    q = next((y for kk, y in obs.items() if isinstance(y, int) and not isinstance(y, bool)), None)
    if pid is not None and q is not None:
        return {'__single__': (pid, q)}
    return None
