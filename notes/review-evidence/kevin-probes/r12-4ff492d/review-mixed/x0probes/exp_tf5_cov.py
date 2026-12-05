"""Isolates the coverage gate on TF5: public query minus the ' around 12599 PHP,' money clause
(money handling is Wesley's known area). Four worlds: search query text vs empty query,
real response shape vs injected complete/total/returned flags."""
import io, contextlib
SRC = open(__file__.replace('exp_tf5_cov.py', 'exp_tf5.py')).read().split('run(False); run(True)')[0]
for search_query in ('gaming monitor', ''):
    ns = {'__name__': 'tf5cov'}
    exec(compile(SRC.replace("{'query': 'gaming monitor'}", repr({'query': search_query})), 'exp_tf5_cov', 'exec'), ns)
    ns['POLICY']['query'] = ns['POLICY']['query'].replace(' around 12599 PHP,', '')
    for complete in (False, True):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            ns['run'](complete)
        print('search query=%-16r ' % search_query + buf.getvalue().strip().replace('\n', '\n' + ' ' * 31))
