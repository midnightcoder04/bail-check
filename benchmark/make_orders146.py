"""One made-up bail order for each of the 146 real test reports, using the report's true station, year, case number and sections. Half carry a planted mistake.
Names on the orders are invented. The orders name real case numbers, so the images stay private; only the readings are shared.
usage: make_orders146.py"""
import json, os, random, re, sys, zlib, collections; sys.path.insert(0, 'demo')
import make_samples as M, make_own as O, reader as R
A = json.load(open('audit_test.json')); X = json.load(open('loc_test/run/fir.json')); out = 'demo/orders146'; os.makedirs(out, exist_ok=True); r = random.Random('orders-146-v1')
def number(s): t = re.split(r'\s+PS', s, maxsplit=1)[1]; m = re.match(r'(\d+)-\d\d(?:\(\d\))?__', t) or re.search(r'-(\d{1,5})-(?:20)?\d\d(?:-|__)', t); return m[1].lstrip('0')
ids = [x['id'] for x in X]; bad = set(r.sample(ids, 73)); meta = []; kinds = collections.Counter(); wheel = ['miss', 'miss', 'number', 'digit', 'miss', 'year', 'extra', 'station', 'suffix']; n = 0
def near(d): return r.choice([c for c in '123456789' if c != d])
for x in X:
    a = A[x['source']]; T = dict(station=a['station'], year=a['year'], case_no=number(x['source']), sections=list(a['ipc']) + [o for o in a['other'] if o not in a['ipc']]); o = dict(T, sections=list(T['sections'])); f = None
    if x['id'] in bad:
        f = wheel[n % len(wheel)]; n += 1; S = o['sections']; suf = [s for s in S if s[-1].isalpha()]
        if f == 'suffix' and not suf: f = 'digit'
        if f == 'miss' and len(S) < 2: f = 'digit'
        if f == 'miss': S.remove(r.choice(S))
        if f == 'suffix': s = r.choice(suf); S[S.index(s)] = s[:-1]
        if f == 'extra': S.append(r.choice([s for s in ('34', '506', '427', '120B') if s not in S]))
        if f == 'digit':
            while True:     # a typing slip that still gives a real section number
                s = r.choice(S); i = r.randrange(len(re.match(r'\d+', s)[0])); t = s[:i] + near(s[i]) + s[i + 1:]
                if R.F.valid(t) and t not in S: S[S.index(s)] = t; break
        if f == 'number':
            c = o['case_no']; sw = [c[:i] + c[i + 1] + c[i] + c[i + 2:] for i in range(len(c) - 1) if c[i] != c[i + 1] and not (i == 0 and c[1] == '0')]; o['case_no'] = r.choice(sw) if sw else c + near('0')
        if f == 'year': o['year'] = str(int(o['year']) - 1)
        if f == 'station': o['station'] = r.choice([s for s in O.WRITTEN if s != o['station']])
        kinds[f] += 1
    q = r.sample(O.FIRST, 2); y = o['year']
    od = dict(court='IN THE COURT OF THE JUDICIAL MAGISTRATE, SPECIMEN COURT', app=f'{r.randint(100, 2900)}/{y}', **o, date=f'{r.randint(1, 28):02d}/{r.randint(1, 11):02d}/{y[2:]}', accused=f'{q[0]} Example', father=f'{q[1]} Example', dated=f'{r.randint(1, 28):02d}/12/{y}', bond=r.choice([2000, 5000, 10000, 20000]), sureties=r.choice([1, 2]), conditions=M.COND[:3])
    look = r.choice(['scan', 'photo', 'copy']); M.finish(M.order(od), look, zlib.crc32(x['id'].encode())).save(f"{out}/{x['id']}_order.jpg", quality=88)
    meta.append(dict(id=x['id'], fault=f, look=look, order=f"{x['id']}_order.jpg", truth=dict(fir=T, order={k: od[k] for k in ('station', 'year', 'case_no', 'sections', 'bond', 'sureties')})))
json.dump(meta, open(f'{out}/cases.json', 'w'), indent=0); print(len(meta), 'orders', dict(kinds), 'other acts:', sum(bool(A[x['source']]['other']) for x in X))
