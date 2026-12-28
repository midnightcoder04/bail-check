"""python tests/test_app.py   (needs no GPU)"""
import json, os, sys, subprocess, tempfile, threading, time, urllib.request, urllib.error
here = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(here, '..')); tmp = tempfile.mkdtemp(); subprocess.run([sys.executable, os.path.join(here, 'standin.py'), tmp], check=True)
import app as A, reader as R, release as L
from http.server import ThreadingHTTPServer
ap = A.App(None, tmp); s = ThreadingHTTPServer(('127.0.0.1', 0), A.handler(ap, {'localhost', '127.0.0.1'})); threading.Thread(target=s.serve_forever, daemon=True).start(); base = f'http://127.0.0.1:{s.server_port}'
def call(path, body=None, **h):
    try: r = urllib.request.urlopen(urllib.request.Request(base + path, json.dumps(body).encode() if body is not None else None, h)); return r.status, r.read()
    except urllib.error.HTTPError as e: return e.code, e.read()
def read(c):
    j = json.loads(call('/api/read', dict(case=c))[1])['job']
    for _ in range(200):
        r = json.loads(call('/api/job/' + j)[1])
        if r['state'] != 'reading': return r
        time.sleep(.02)
W = {c['id']: read(c['id']) for c in ap.cases}
for c in ap.cases:
    r = W[c['id']]; assert r['state'] == 'done', r
    for d in ('fir', 'order'):
        for f, v in c['truth'][d].items():
            if f == 'conditions': assert r['order']['conditions'] == v; continue
            x = r[d]['fields'][f]; assert (x['value'], x['status']) == ((v, 'accept') if v is not None else (None, 'not readable')), (c['id'], d, f, x, v)
v = lambda c: (W[c]['release']['verdict'], [x['title'] for x in W[c]['release']['stop']], [x['field'] for x in W[c]['release']['look']])
assert v('case1') == ('stop', ['Section 411 left out of the bail order'], []) and '411' in W['case1']['release']['letter']
assert v('case2') == ('match', [], []) and W['case2']['release']['letter'] is None
assert v('case3') == ('stop', ['FIR number does not match'], []) and 'as 136. The FIR gives it as 163' in W['case3']['release']['letter']
assert v('case4') == ('look', [], ['sections']) and W['case4']['law'] == []
assert v('case5') == ('look', [], ['year']); assert v('case6')[1] == ['Section 471 left out of the bail order']
# what the screen needs: a tag for every example, and every reading behind each value
assert {c['tag'] for c in json.loads(call('/api/info')[1])['cases']} == {'Mistake in the order', 'Hard to read', 'No mistake'}
t = W['case1']; assert t['fir']['reads']['patram'] >= 11 and all(set(t[d]['trace']) >= {'station', 'year', 'case_no', 'sections'} for d in ('fir', 'order'))
assert [(x['who'], x['where'], x['said'][0][0]) for x in t['fir']['trace']['sections']] == [(w, i, '379, 411, 34') for w in ('Patram', 'Second model') for i in ('item 2', 'item 13')]
assert all(x['said'] == [] for x in W['case4']['fir']['trace']['sections'])
# a person's confirmation changes the result; an unconfirmed value never does
f, o = W['case4']['fir']['fields'], W['case4']['order']['fields']; f['sections'] = dict(value=['341', '323', '506', '34'], status='check this', why=''); assert json.loads(call('/api/check', dict(fir=f, order=o))[1])['release']['verdict'] == 'look'
f['sections']['status'] = 'confirmed'; assert json.loads(call('/api/check', dict(fir=f, order=o))[1])['release']['verdict'] == 'match'
f['sections']['value'] = ['341', '323', '506', '34', '379']; assert json.loads(call('/api/check', dict(fir=f, order=o))[1])['release']['stop'][0]['miss'] == ['379']
# readings that disagree are never accepted
base_ans = ap.saved.data['answers']['case1_order.jpg']; bad = json.loads(json.dumps(base_ans)); q = json.loads(bad['qwen']['order']['output']); q['case_no'] = '241'; bad['qwen']['order']['output'] = json.dumps(q); ap.saved.data['answers']['x'] = bad
assert R.read_order(ap.saved, 'x')['fields']['case_no']['status'] == 'check this'
# the court's own case number is never taken for the FIR number
g = lambda t: R.order_text(t)['case_no']; assert g('G.R. Case No. 1364 of 2011 arising out of Lake Town P.S. Case No. 86 of 2021') == '86' and g('FIR No. 86/2021, Case No. 1364 of 2021') == '86' and g('G.R. Case No. 1364 of 2011') is None and g('Bail Application No. 697/2021') is None
gr = json.loads(json.dumps(base_ans).replace('P.S. Case No.', 'P.S., G.R. Case No.')); ap.saved.data['answers']['g'] = gr; x = R.read_order(ap.saved, 'g')['fields']['case_no']; assert x['value'] and x['status'] == 'check this' and 'own case number' in x['why'], x
# outside the tested police district the station is never accepted
assert R.read_fir(ap.saved, 'case1_fir.jpg', listed=False)['fields']['station']['status'] == 'check this'
# a report under the new law is flagged, not explained with the old one
new = json.loads(json.dumps(ap.saved.data['answers']['case1_fir.jpg']).replace('2019', '2025')); ap.saved.data['answers']['n'] = new; r = R.read_fir(ap.saved, 'n'); assert r['newlaw'] and r['fields']['sections']['status'] == 'check this' and all('punishment' not in x for x in ap.judge(dict(fir=r['fields'], newlaw=True))['law'])
# the server only serves its own files, to its own page
assert call('/samples/..%2fapp.py')[0] == 404 and call('/samples/cases.json')[0] == 404 and call('/../app.py')[0] == 404 and call('/uploads/../../etc/passwd')[0] == 404
assert call('/api/info', None, Host='evil.example')[0] == 403 and call('/api/read', dict(case='case1'), Origin='https://evil.example')[0] == 403
assert call('/api/read', dict(fir='data:image/png;base64,AAAA'))[0] == 400 and call('/api/read', dict(case='nope'))[0] == 400
print('all app tests pass')
# sub-sections in brackets, lookalike numbers and the new law
C = lambda v, s='accept': dict(value=v, status=s, why=''); B = dict(station=C('Airport'), year=C('2021'), case_no=C('163'), sections=C(['3', '5(1)']))
k = lambda **x: L.check({**B, **{a: b for a, b in x.items() if a != 'order'}}, {**B, **x['order']})
assert R.exact('3/5(1)') == ['3', '5(1)'] and R.exact('115 (2) / 125(a), 120(B)') == ['115(2)', '125(a)', '120B']
r = k(order=dict(sections=C(['3', '5']))); assert r['verdict'] == 'look' and r['look'][0]['side'] and r['letter'] is None
r = k(sections=C(['3', '5(1)'], 'confirmed'), order=dict(sections=C(['3', '5']))); assert r['verdict'] == 'stop' and 'gives section 5 IPC. The FIR gives it as 5(1)' in r['letter'] and not r['look']
r = k(sections=C(['498', '406', '34']), order=dict(sections=C(['498A', '34']))); assert r['stop'][0]['miss'] == ['406'] and r['look'][0]['side']      # the error found on our own test page own04
assert k(order=dict(case_no=C('136')))['verdict'] == 'stop' and k(order=dict(case_no=C('168')))['verdict'] == 'stop' and k(order=dict(case_no=C('103')))['look'][0]['side'] and k(order=dict(case_no=C('162')))['look'][0]['side']
assert k(order=dict(sections=C(['3', '5(1)'])))['verdict'] == 'match'
assert L.explain(['318(4)'], 'BNS')[0]['old'] == '420' and L.explain(['5(1)'], 'other')[0]['meaning'] is None
print('all comparison tests pass')
