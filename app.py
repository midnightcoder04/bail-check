"""Bail Check: reads a police report and a bail order, and lists what could hold up release.
  python app.py                      open the demo with saved readings (no GPU needed)
  python app.py --live               read new pages on this computer's GPUs
  python app.py --pages report.jpg order.jpg     read two pages and print the result (GPU)
  python app.py --batch              read every sample on the GPUs and save the answers
  options: --bits 8|4|0 (Patram's size; 8 fits two 16 GB cards beside the second model, 0 is full size and needs more memory)   --port 8765   --samples DIR   --out FILE"""
import sys, os, re, io, json, time, base64, argparse, tempfile, threading, uuid, mimetypes
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import reader as R, release as L
LIMIT = 30_000_000
class App:
    def __init__(self, src, samples): self.src, self.samples, self.jobs, self.tmp = src, samples, {}, tempfile.TemporaryDirectory(prefix='bailcheck-'); self.saved = R.Saved(os.path.join(samples, 'answers.json')); self.cases = json.load(open(os.path.join(samples, 'cases.json')))
    def info(self):
        return dict(live=self.src is not None, meta=self.saved.data['meta'], stations=sorted(R.F.ALIAS), cases=[{k: c[k] for k in ('id', 'title', 'about', 'fir', 'order')} | dict(tag='Mistake in the order' if c.get('fault') else 'Hard to read' if None in c['truth']['fir'].values() else 'No mistake', ready=self.src is not None or (self.saved.has(c['fir']) and self.saved.has(c['order']))) for c in self.cases])
    def keep(self, job, doc, url):
        """Uploaded pages stay in a temporary folder that is deleted when the server stops."""
        from PIL import Image; raw = base64.b64decode(url.split(',', 1)[1])
        if raw[:4] == b'%PDF':
            import pypdfium2; im = pypdfium2.PdfDocument(raw)[0].render(scale=2.2).to_pil()
        else: from PIL import ImageOps; im = ImageOps.exif_transpose(Image.open(io.BytesIO(raw)))
        im = im.convert('RGB'); im.thumbnail((R.G.MAXSIDE, R.G.MAXSIDE)); p = os.path.join(self.tmp.name, f'{job}_{doc}.png'); im.save(p); return p
    def start(self, d):
        job = uuid.uuid4().hex[:12]; j = self.jobs[job] = dict(state='reading', done=0, total=0, began=time.time())
        if 'case' in d:
            c = next(x for x in self.cases if x['id'] == d['case']); saved = self.saved.has(c['fir']) and self.saved.has(c['order'])
            if not saved and not self.src: raise ValueError('This sample has not been read yet.')
            src = self.saved if saved else self.src; docs = {k: c[k] if saved else os.path.join(self.samples, c[k]) for k in ('fir', 'order')}; j['images'] = {k: f'/samples/{c[k]}' for k in docs}
        else:
            if not self.src: raise ValueError('Reading new pages needs a GPU. Start the app with --live on a GPU machine.')
            src = self.src; docs = {k: self.keep(job, k, d[k]) for k in ('fir', 'order') if d.get(k)}; j['images'] = {k: f'/uploads/{job}_{k}.png' for k in docs}
            if 'fir' not in docs: raise ValueError('Add a page of the police report first.')
        j['saved'] = not src.live; j['total'] = 2 * len(R.FIR_TASKS + (R.EXACT_TASKS if src.live else [])) + (3 if 'order' in docs else 0); listed = d.get('listed', True)
        def tick(): j['done'] += 1
        def work():
            try:
                fir = R.read_fir(src, docs['fir'], listed, tick); order = R.read_order(src, docs['order'], listed, tick) if 'order' in docs else None
                for x in (fir, order):
                    if x: x['reads'] = {m: len(t) for m, t in x.pop('answers').items()}
                j.update(fir=fir, order=order, state='done', took=round(time.time() - j['began'], 1), **self.judge(dict(fir=fir['fields'], order=order and order['fields'], law=fir['law'])))
                if order and order['law'] and order['law'] != fir['law']: fir['notes'].append(f"The police report seems to be under {fir['law']} but the bail order says {order['law']}. Check which law applies.".replace('other', 'another Act'))
            except Exception as e: j.update(state='failed', error=str(e)[:300])
        threading.Thread(target=work, daemon=True).start(); return dict(job=job)
    def judge(self, d): return dict(law=L.explain(d['fir']['sections']['value'], d.get('law') or ('BNS' if d.get('newlaw') else 'IPC')), release=L.check(d['fir'], d['order'], d.get('law') or 'IPC') if d.get('order') else None)
def handler(app, hosts):
    class H(BaseHTTPRequestHandler):
        def log_message(self, *a): pass
        def send(self, code, body, kind='application/json'):
            b = body if isinstance(body, bytes) else json.dumps(body, ensure_ascii=False).encode(); self.send_response(code); self.send_header('Content-Type', kind); self.send_header('Content-Length', str(len(b))); self.send_header('Cache-Control', 'no-store'); self.send_header('X-Content-Type-Options', 'nosniff'); self.end_headers(); self.wfile.write(b)
        def allowed(self):      # only pages served by this app may talk to it
            h = (self.headers.get('Host') or '').rsplit(':', 1)[0]; o = self.headers.get('Origin'); return h in hosts and (not o or re.sub(r'^https?://', '', o).rsplit(':', 1)[0] in hosts)
        def file(self, root, name):
            p = os.path.join(root, os.path.basename(name)); return self.send(200, open(p, 'rb').read(), mimetypes.guess_type(p)[0] or 'application/octet-stream') if os.path.isfile(p) else self.send(404, dict(error='Not found'))
        def do_GET(self):
            if not self.allowed(): return self.send(403, dict(error='Not allowed'))
            p = self.path.split('?')[0]
            if p == '/': return self.file(os.path.join(HERE, 'static'), 'index.html')
            if p == '/api/info': return self.send(200, app.info())
            if p.startswith('/api/job/'): j = app.jobs.get(p.split('/')[-1]); return self.send(200, {k: v for k, v in j.items() if k != 'began'}) if j else self.send(404, dict(error='Not found'))
            if p.startswith('/samples/') and p.endswith('.jpg'): return self.file(app.samples, p)
            if p.startswith('/uploads/'): return self.file(app.tmp.name, p)
            self.send(404, dict(error='Not found'))
        def do_POST(self):
            if not self.allowed(): return self.send(403, dict(error='Not allowed'))
            try:
                n = int(self.headers.get('Content-Length') or 0)
                if n > LIMIT: return self.send(413, dict(error='These files are too large. Keep each page under 10 MB.'))
                d = json.loads(self.rfile.read(n)); fn = {'/api/read': app.start, '/api/check': app.judge}.get(self.path); self.send(200, fn(d)) if fn else self.send(404, dict(error='Not found'))
            except ValueError as e: self.send(400, dict(error=str(e)[:200]))
            except Exception as e: self.send(400, dict(error=f'Could not read that file ({type(e).__name__}).'))
    return H
def batch(src, samples, out, meta):
    cases = json.load(open(os.path.join(samples, 'cases.json'))); ans, t0 = {}, time.time()
    for c in cases:
        for k, fn in (('fir', R.read_fir), ('order', R.read_order)):
            if k not in c or os.environ.get('ONLY', k) != k: continue
            t = time.time(); r = fn(src, os.path.join(samples, c[k])); ans[c[k]] = {m: dict(a) for m, a in r['answers'].items()}; ans[c[k]]['wall'] = round(time.time() - t, 1)
            print('READ', c[k], f'{time.time() - t:.0f}s', json.dumps({f: (v['value'], v['status']) for f, v in r['fields'].items()}), flush=True); json.dump(dict(meta=dict(meta, date=time.strftime('%d %b %Y')), answers=ans), open(out, 'w'), indent=1, ensure_ascii=False)
    print('READ finished in', round(time.time() - t0), 's', flush=True)
def one(src, pages):
    """Reads one report, and its bail order if given, and prints what the app would show."""
    f = R.read_fir(src, pages[0], os.environ.get('LISTED', '1') == '1'); o = R.read_order(src, pages[1], os.environ.get('LISTED', '1') == '1') if len(pages) > 1 else None
    for name, d in (('POLICE REPORT', f), ('BAIL ORDER', o)):
        if d: print(f'\n{name}'); [print(f"  {k:9} {L.show(v['value'] or '-'):32} {v['status']:13} {v['why']}") for k, v in d['fields'].items()]; [print('  note:', n) for n in d['notes']]
    if o: c = L.check(f['fields'], o['fields'], f['law']); print('\nRESULT:', dict(stop='the papers do not match', look='some details need checking first', match='the papers match')[c['verdict']]); [print('  -', x['title']) for x in c['stop'] + c['look']]
def main():
    a = argparse.ArgumentParser(); a.add_argument('--live', action='store_true'); a.add_argument('--batch', action='store_true'); a.add_argument('--bits', type=int, default=8, choices=(0, 4, 8)); a.add_argument('--port', type=int, default=8765); a.add_argument('--samples', default=os.path.join(HERE, 'samples')); a.add_argument('--out'); a.add_argument('--pages', nargs='+', metavar='FILE'); a = a.parse_args()
    src = R.Live(a.bits) if a.live or a.batch or a.pages else None
    if a.pages: one(src, a.pages); src.close(); return
    if a.batch:
        import torch; meta = dict(gpu=f'{torch.cuda.device_count()} x {torch.cuda.get_device_name(0)}', bits=a.bits or 16, patram='Patram1.5-7B'); 
        try: batch(src, a.samples, a.out or os.path.join(a.samples, 'answers.json'), meta)
        finally: src.close()
        return
    app = App(src, a.samples); ThreadingHTTPServer.request_queue_size = 128; s = ThreadingHTTPServer(('127.0.0.1', a.port), handler(app, {'localhost', '127.0.0.1'})); print(f'Bail Check is running at http://localhost:{a.port}', flush=True); s.serve_forever()
if __name__ == '__main__': main()
