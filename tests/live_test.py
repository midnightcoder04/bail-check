"""Uploads pages to the running app the way the browser does, and saves what comes back. Needs a GPU.
usage: live_test.py OUT.json   (starts app.py --live itself)"""
import base64, io, json, os, subprocess, sys, time, urllib.request
from PIL import Image
H = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); P = 8790; B = f'http://127.0.0.1:{P}'; bits = os.environ.get('BC_BITS', '8').split(',')[0]
p = subprocess.Popen([sys.executable, 'app.py', '--live', '--bits', bits, '--port', str(P)], cwd=H)
def call(path, body=None): return json.loads(urllib.request.urlopen(urllib.request.Request(B + path, json.dumps(body).encode() if body else None), timeout=60).read())
def url(path, kind='jpeg'):
    raw = open(path, 'rb').read()
    if kind == 'pdf': b = io.BytesIO(); Image.open(path).convert('RGB').save(b, 'PDF'); raw = b.getvalue()
    return f'data:{"application/pdf" if kind == "pdf" else "image/jpeg"};base64,' + base64.b64encode(raw).decode()
for _ in range(240):
    try: info = call('/api/info'); break
    except Exception: assert p.poll() is None, 'the app stopped'; time.sleep(5)
out = []; h = lambda n: os.path.join(H, n)
for name, body in (('photo report + order', dict(fir=url(h('hand/hand03_fir.jpg')), order=url(h('hand/hand03_order.jpg')))), ('PDF report, no order', dict(fir=url(h('hand/hand05_fir.jpg'), 'pdf'))), ('wrong page: an order sent as the report', dict(fir=url(h('hand/hand02_order.jpg')))), ('somewhere else', dict(fir=url(h('hand/hand08_fir.jpg')), listed=False))):
    j = call('/api/read', body)['job']
    while (r := call('/api/job/' + j))['state'] == 'reading': time.sleep(1)
    out.append(dict(name=name, **r)); print('READ live', name, r['state'], r.get('took'), r.get('error', ''), json.dumps({k: (v['value'], v['status']) for k, v in r['fir']['fields'].items()}) if 'fir' in r else '', (r.get('release') or {}).get('verdict'), r.get('fir', {}).get('notes'), flush=True)
json.dump(dict(live=info['live'], runs=out), open(sys.argv[1], 'w'), indent=1); p.terminate()
