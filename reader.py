"""Reads a police report and a bail order with Patram, cross-checks with a second model, and gives every field a value and a status.
The accept / check this / not readable rules for station, year and sections are core/pipeline.py, exactly as evaluated."""
import sys, os, re, json, collections, difflib, subprocess, threading
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, 'core')]
import gonogo as G, fuse as F, pipeline as P
FIR_TASKS = ['pick2', 'top', 'action', 'topz', 'actz', 'pick', 'stamp', 'extract', 'topcopy', 'actcopy', 'copy']; ORDER_TASKS = ['order', 'ordercopy']; EXACT_TASKS = ['exact_top', 'exact_act']
class Saved:
    """Answers the two models gave earlier on a GPU. Used when this computer has none."""
    live = False
    def __init__(self, path): self.data = json.load(open(path)) if os.path.exists(path) else dict(meta={}, answers={})
    def has(self, doc): return doc in self.data['answers']
    def can(self, doc, task): return task in self.data['answers'][doc]['patram']
    def ask(self, model, doc, task): return self.data['answers'][doc][model][task]
class Live:
    """One process per model: Patram needs an older transformers release than the second model does."""
    live = True
    def __init__(self, bits=0):
        self.w, self.lock, self.info = {}, {'patram': threading.Lock(), 'qwen': threading.Lock()}, {}
        for m in ('patram', 'qwen'):    # Patram first, so the second model fits in the memory that is left
            env = dict(os.environ, BITS=str(bits)); old = os.environ.get('PATRAM_PYTHONPATH')
            if m == 'patram' and old: env['PYTHONPATH'] = old
            if bits: env['CUDA_VISIBLE_DEVICES'] = '0' if m == 'patram' else '1'
            self.w[m] = subprocess.Popen([sys.executable, os.path.join(HERE, 'worker.py'), m], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, env=env); self.info[m] = self.line(m); print(m, 'ready', self.info[m], flush=True)
    def line(self, m):
        s = self.w[m].stdout.readline()
        if not s: raise RuntimeError(f'the {m} process stopped; see the messages above')
        return json.loads(s)
    def ask(self, model, doc, task):
        with self.lock[model]:
            p = self.w[model]; p.stdin.write(json.dumps(dict(path=doc, task=task)) + '\n'); p.stdin.flush(); return self.line(model)
    def close(self):
        for p in self.w.values(): p.stdin.close(); p.wait()
class Notes:
    """Remembers every answer for one page, so nothing is asked twice."""
    def __init__(self, src, doc, progress=lambda: None): self.src, self.doc, self.a, self.progress, self.lock = src, doc, collections.defaultdict(dict), progress, threading.Lock()
    def get(self, m, t):
        if t not in self.a[m]:
            r = self.src.ask(m, self.doc, t)
            if r.get('error'): raise RuntimeError(f"{m} could not answer '{t}': {r['error']}")
            self.a[m][t] = r; self.progress()
        return self.a[m][t]['output']
    def fetch(self, plan):
        err = []
        def go(m, ts):
            try: [self.get(m, t) for t in ts]
            except Exception as e: err.append(e)
        th = [threading.Thread(target=go, args=x) for x in plan.items()]; [t.start() for t in th]; [t.join() for t in th]
        if err: raise err[0]
def plain(t): return re.sub(r'</?[a-z][^<>]*>|[_…]+|\.{2,}', ' ', str(t or ''))
def fircase(t):
    m = re.search(r'F\s?\.?\s?I\s?\.?\s?R\s?\.?\s*N[o0]\s?\.?\s*[:.]?\s*(\d{1,5})', plain(t)); return m[1].lstrip('0') if m else None
def cell(value, status, why): return dict(value=value, status=status, why=why)
# ---------- brackets and the new law. This sits on top of the evaluated rules and never changes a value those rules read without a bracket. ----------
CLAUSE = re.compile(r'(?<![\w(])(\d{1,3})\s?(?:([A-I])(?![A-Za-z])|\(\s?([A-I])\s?\))?((?:\s?\(\s?(?:\d{1,2}|[a-z]{1,3})\s?\))*)')
def exact(text):
    """Section numbers exactly as written, with sub-sections: '3/5(1)' -> ['3', '5(1)']."""
    t = re.sub(r'\b(19|20)\d\d\b', ' ', str(text or '') if not isinstance(text, list) else '/'.join(map(str, text))); out = []
    for m in CLAUSE.finditer(t):
        s = m[1].lstrip('0') + (m[2] or m[3] or '') + re.sub(r'\s', '', m[4] or '')
        if m[1].strip('0') and s not in out: out.append(s)
    return out[:16]
def base(s): return re.sub(r'\(.*', '', s)
def lawname(t):
    t = re.sub(r'[^A-Za-z]', '', str(t or '')).upper()
    return None if len(t) < 2 or t in ('NULL', 'NONE') else 'BNS' if 'BNS' in t or 'NYAYA' in t else 'IPC' if re.search('IPC|1PC|INDIANPENAL|^PC$', t) else 'other'
def brackets(n, out):
    """Adds sub-sections to the report's section list, and reads the list directly when the Act is not the IPC."""
    J = {(m, t): G.parse_json(n.get(m, t)) for m in ('patram', 'qwen') for t in EXACT_TASKS}; law = collections.Counter(x for x in (lawname(j.get('act')) for j in J.values()) if x); law = law.most_common(1)[0][0] if law else None
    L = {k: exact(j.get('sections')) for k, j in J.items()}; s = out['sections']; key = lambda x: tuple(sorted(x)); top, act = L['patram', 'exact_top'], L['patram', 'exact_act']
    if law in ('BNS', 'other'):
        c = collections.Counter(key(x) for x in L.values() if x); v = next((x for x in L.values() if x and key(x) == c.most_common(1)[0][0]), []) if c else []
        ok = bool(v) and key(top) == key(act) == key(v) and key(v) in (key(L['qwen', 'exact_top']), key(L['qwen', 'exact_act']))
        out['sections'] = cell(v or None, 'accept' if ok else 'check this' if v else 'not readable', 'Same list in item 2 and item 13, and in the second model' if ok else WHY['not confirmed'] if v else 'Patram says it cannot read this')
    elif s['value']:
        new, sure = [], True
        for x in s['value']:
            w = [y for l in L.values() for y in l if base(y) == x]; b = collections.Counter(w).most_common(1)[0][0] if any('(' in y for y in w) else x; sure &= b == x and not any('(' in y for y in w) or all(y == b for y in w); new.append(b)
        if not sure and s['status'] == 'accept': s = cell(new, 'check this', 'A sub-section in brackets was not read the same way each time')
        out['sections'] = dict(s, value=new)
    return law
STRUCK = os.environ.get('STRUCK', '1') != '0'      # added 28 Dec after our handwritten page hand10; set STRUCK=0 for the behaviour first scored
def struck(n):
    """How many of Patram's answers mark the section numbers themselves as illegible or crossed out."""
    mark = re.compile(r'illegib|<del>|<s>|<strike>', re.I); J = lambda t: G.parse_json(n.get('patram', t)); k = [str(J(t).get('statutes') or '') for t in ('top', 'topz', 'action', 'actz')] + [str(J(t).get('sections') or '') for t in EXACT_TASKS if t in n.a['patram']]
    act = re.search(r"offence.{0,8}?u\s*[/\\|]?\s*[s'’]+l?\s*[:.]?(.*?)(?:regist|investig|directed|$)", n.get('patram', 'actcopy') or '', re.S | re.I); return sum(bool(mark.search(x)) for x in k + [act[1] if act else ''])
WHY = {'both places': 'Same list read in item 2 and item 13', 'second model agrees': 'Two models read the same thing', 'three readings': 'Read the same way at least three times', 'not confirmed': 'The readings did not agree'}
def read_fir(src, doc, listed=True, progress=lambda: None):
    n = Notes(src, doc, progress); more = EXACT_TASKS if src.live or getattr(src, 'can', lambda *a: False)(doc, 'exact_top') else []; n.fetch({'patram': FIR_TASKS + more, 'qwen': FIR_TASKS + more}); p, q = (lambda t: n.get('patram', t)), (lambda t: n.get('qwen', t)); out = {}
    for f, (v, s, why) in P.decide(p, q).items(): out[f] = cell(v or None, s, WHY[why] if s != 'not readable' else 'Patram says it cannot read this')
    if not listed:      # outside the police district the station list was built for: show what is written, never accept it unseen
        w = str(G.parse_json(p('top')).get('station') or '').strip(); out['station'] = cell(w or None, 'check this' if w else 'not readable', 'This station is not on the tested list')
    c = collections.Counter(x for x in (fircase(f(t)) for f in (p, q) for t in ('topcopy', 'copy')) if x); by = [{fircase(f(t)) for t in ('topcopy', 'copy')} - {None} for f in (p, q)]
    if c:
        v, k = c.most_common(1)[0]; ok = all(b == {v} for b in by); out['case_no'] = cell(v, 'accept' if ok else 'check this', 'Every reading agrees' if ok else WHY['not confirmed'])
    else: out['case_no'] = cell(None, 'not readable', 'No number found')
    r = P.read(p); tops = [tuple(sorted(set(r['src'][k]))) for k in ('top', 'topcopy', 'topz') if r['src'][k]]; bots = [tuple(sorted(set(r['src'][k]))) for k in ('action', 'actcopy', 'actz') if r['src'][k]]; notes = []
    if tops and bots:
        (a, na), (b, nb) = collections.Counter(tops).most_common(1)[0], collections.Counter(bots).most_common(1)[0]
        if na >= 2 and nb >= 2 and a != b: notes.append(f"Item 2 seems to say {', '.join(a)} but item 13 seems to say {', '.join(b)}. Look at both.")
    head = re.sub('[^a-z]', '', (plain(p('topcopy')) + plain(p('copy'))).lower())
    if 'informationreport' not in head and 'firstinformation' not in head: notes.append('This page does not look like a First Information Report, so treat every value with care.')
    law = brackets(n, out) if more else None; y = int(out['year']['value'] or 0); newlaw = law == 'BNS' or law is None and (y >= 2025 or (y == 2024 and bool(re.search(r'\bB\s?\.?\s?N\s?\.?\s?S\b', plain(p('topcopy')) + plain(p('copy'))))))
    if newlaw:          # the Indian Penal Code was replaced on 1 July 2024; the section rules here were only tested on the old numbers
        notes.append('This report uses the new criminal law (BNS). The tool has only been tested on a few made-up pages of this kind, so read the sections yourself too.')
        if out['sections']['status'] == 'accept' and not more: out['sections'].update(status='check this', why='New law, not tested')
    if STRUCK and struck(n) >= 2: out['sections'] = cell(None, 'not readable', 'Patram marks these numbers as crossed out or illegible')
    return dict(fields=out, trace=trace_fir(n.a, law), notes=notes, newlaw=newlaw, law=law or ('BNS' if newlaw else 'IPC'), seconds={m: round(sum(x['seconds'] for x in a.values()), 1) for m, a in n.a.items()}, answers=n.a)
def tally(who, where, xs):
    """One line for the screen: what a model read in one place, and how often."""
    c = collections.Counter(', '.join(x) if isinstance(x, (list, tuple)) else str(x) for x in xs if x); return dict(who=who, where=where, said=[[v, k] for v, k in c.most_common()], total=len(xs))
def trace_fir(a, law):
    """Every reading behind each value on the police report, for showing to a person. It decides nothing."""
    out = {f: [] for f in ('station', 'case_no', 'year', 'sections')}; 
    def name(v):
        v = re.sub(r'\s+', ' ', str(v or '')).strip(); v = (re.split(r'P\.?\s?S\b\.?', v)[-1].strip(' :.') if 'Dist' in v else v) or None
        return None if not v or v.lower() in ('null', 'none', 'not readable') else F.match(v)[0] or v
    for m, who in (('patram', 'Patram'), ('qwen', 'Second model')):
        o = lambda t: a[m].get(t, {}).get('output', ''); J = lambda t: G.parse_json(o(t)); r = P.read(o); e = {t: exact(J(t).get('sections')) for t in EXACT_TASKS if t in a[m]}
        out['station'] += [tally(who, 'line 1', [name(x) for x in (J('pick2').get('station'), J('pick').get('station'), J('top').get('station'), J('extract').get('station'), F.ps_span(o('topcopy')), F.ps_span(o('copy')))])] + ([tally(who, 'round stamp', [name(J('stamp').get('stamp'))])] if name(J('stamp').get('stamp')) else [])
        out['case_no'].append(tally(who, 'line 1', [fircase(o('topcopy')), fircase(o('copy'))])); out['year'].append(tally(who, 'line 1', [P.year(J('top').get('year')), P.year(J('extract').get('year'))] + [P.year((re.findall(r'Year(.{0,40})', o(t), re.S) or [''])[0]) for t in ('topcopy', 'copy')]))
        for where, ks, x in (('item 2', P.TOP, 'exact_top'), ('item 13', P.BOT, 'exact_act')): out['sections'].append(tally(who, where, ([] if law in ('BNS', 'other') and e else [r['src'][k] for k in ks]) + ([e[x]] if x in e and (law in ('BNS', 'other') or any('(' in y for y in e[x])) else [])))
    return out
NUM = {'one': 1, 'two': 2, 'three': 3, 'four': 4}
def number(v):
    s = str(v if v is not None else '').lower().replace(',', ''); m = re.search(r'\d+', s); return int(m[0]) if m else next((n for w, n in NUM.items() if re.search(rf'\b{w}\b', s)), None)
def order_fields(d, whole=False):
    st = str(d.get('station') or '').strip(); y = P.year(d.get('year')); c = re.search(r'\d+', str(d.get('case_no') or ''))
    q = d.get('statutes') or ''; e = exact(q); full = whole or any('(' in x for x in e)      # sub-sections or another Act: keep the list exactly as printed
    return dict(station=st or None, case_no=c[0].lstrip('0') if c else None, year=y or None, sections=(e if full else F.seq(q)) or None, bond=number(d.get('bond')), sureties=number(d.get('sureties')))
# A court gives a matter its own case number (G.R., Sessions, Bail Application). Only a number labelled as the police station's is the FIR number.
FIRNO = r'(?:\bP\s?\.?\s?S\s?\.?\s*Case|\bPolice\s+Station\s+Case|\bF\s?\.?\s?I\s?\.?\s?R\s?\.?|\bCrime)\s*No\s?\.?\s*:?\s*(\d+)'
def firnos(t): return {x.lstrip('0') for x in re.findall(FIRNO, re.sub(r'\s+', ' ', plain(t)), re.I)}
def order_text(t, whole=False):
    t = re.sub(r'\s+', ' ', plain(t)); g = lambda p, k=1: (lambda m: m[k] if m else None)(re.search(p, t, re.I)); case = FIRNO + r'\s*(?:of|/)\s*(\d{4})'
    return order_fields(dict(station=g(r'Ref\w*\s*[:.]?\s*(.{3,40}?)\s*P\s?\.?\s?S\b'), case_no=g(case), year=g(case, 2), statutes=g(r'under\s+sections?\s*(?:\(s\))?\s*(.{2,90}?)\s*(?:of the|I\s?\.?\s?P)'), bond=g(r'bond of Rs\s?\.?\s*([\d,]+)'), sureties=g(r'(\w+)\s+suret')), whole)
def station_name(v, listed):
    k = F.match(v)[0] if listed else None; return k or (re.sub(r'\s*(police station|p\.?\s?s\.?)$', '', v, flags=re.I) if v else None)
def read_order(src, doc, listed=True, progress=lambda: None):
    n = Notes(src, doc, progress); n.fetch({'patram': ORDER_TASKS, 'qwen': ['order']}); j = G.parse_json(n.get('patram', 'order')); law = lawname((re.search(r'under\s+sections?.{2,110}?of the\s+(.{3,50})', re.sub(r'\s+', ' ', plain(n.get('patram', 'ordercopy'))), re.I) or [0, ''])[1]); whole = law in ('BNS', 'other')
    a, b, c = order_fields(j, whole), order_text(n.get('patram', 'ordercopy'), whole), order_fields(G.parse_json(n.get('qwen', 'order')), whole); out = {}
    k = lambda f, v: None if v is None else tuple(sorted(set(v))) if f == 'sections' else station_name(v, listed).lower() if f == 'station' else v
    for f, v in a.items():
        same = [w for w, x in (('its full copy of the page', b), ('the second model', c)) if v is not None and k(f, x[f]) == k(f, v)]; other = [x[f] for x in (b, c) if x[f] is not None and k(f, x[f]) != k(f, v)]
        v = station_name(v, listed) if f == 'station' else v
        if v is None: out[f] = cell(None, 'check this' if other else 'not readable', 'The readings did not agree' if other else 'Not found on the order')
        else: out[f] = cell(v, 'accept' if same and not other else 'check this', f"Same in {' and '.join(same)}" if same and not other else WHY['not confirmed'])
    if out['case_no']['value'] and out['case_no']['value'] not in firnos(n.get('patram', 'ordercopy')): out['case_no'].update(status='check this', why="The order does not clearly call this the FIR or P.S. case number, so it could be the court's own case number")
    nm = lambda f, v: station_name(v, listed) if f == 'station' else v; trace = {f: [tally('Patram', 'asked for this detail', [nm(f, a[f])]), tally('Patram', 'copied from the whole page', [nm(f, b[f])]), tally('Second model', 'asked for this detail', [nm(f, c[f])])] for f in a}
    cond = j.get('conditions'); cond = [str(x) for x in cond if x] if isinstance(cond, list) else [str(cond)] if cond else []
    return dict(fields=out, trace=trace, conditions=cond, notes=[], law=law, seconds={m: round(sum(x['seconds'] for x in z.values()), 1) for m, z in n.a.items()}, answers=n.a)
