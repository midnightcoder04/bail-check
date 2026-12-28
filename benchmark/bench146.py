"""146 real police reports, end to end. Prints every headline number.
  python bench146.py [-v]
Report readings: full-size Patram (saved 24 Dec). Order readings: 8-bit Patram, as in the app. Method and rules: see freeze.txt."""
import json, os, sys, math, collections
H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(H, 'demo')] if os.path.isdir(os.path.join(H, 'demo')) else [H]
import evaluate as E; R, L = E.R, E.L
def load(p=None):
    A = {m: {(r['id'], r['task']): dict(output=r['output'], seconds=r['seconds']) for r in map(json.loads, open(f'{H}/{d}/run/raw_{m}.jsonl'))} for m, d in (('patram', 'out_t1p'), ('qwen', 'out_t1q'))}
    class S:
        live = False
        def can(s, *a): return False
        def ask(s, m, d, t): return A[m].get((d, t)) or dict(output='', seconds=0)
    return S()
F = ('station', 'year', 'case_no', 'sections')
def main(src, orders, cases, v):
    drop = lambda x: [s for s in x or [] if int(E.re.match(r'\d+', s)[0]) > 9]      # one-digit sections of other Acts (Dowry Act 3 and 4) are outside what the report reader covers
    for c in cases:
        for d in ('fir', 'order'): c['truth'][d]['sections'] = drop(c['truth'][d]['sections'])
    ours = {c['id']: R.read_fir(src, c['id']) for c in cases}; once = {c['id']: E.once_fir(src, c['id']) for c in cases}; A = json.load(open(f'{H}/audit_test.json')); X = {x['id']: x['source'] for x in json.load(open(f'{H}/loc_test/run/fir.json'))}
    other = {i: set(A[s]['other']) for i, s in X.items()}
    def ok(i, f, v, t): return set(v or []) - other[i] == set(t) - other[i] if f == 'sections' else E.same(f, v, t)
    out = {}
    for name, D in (('Patram asked once', once), ('Bail Check', {i: r['fields'] for i, r in ours.items()})):
        print(f'\n{name}: {len(cases)} real reports'); whole = {}
        for f in F:
            g = {c['id']: ok(c['id'], f, D[c['id']][f]['value'], c['truth']['fir'][f]) for c in cases}; a = [i for i in g if D[i][f]['status'] == 'accept']
            print(f"  {f:9} right {E.span(sum(g.values()), len(g)):42} accepted {len(a):3}, right {sum(g[i] for i in a)}"); [whole.setdefault(i, []).append(x) for i, x in g.items()]
            if v and name != 'Patram asked once': print('     wrong:', [(i, D[i][f]['value'], D[i][f]['status']) for i in g if not g[i]])
        for lab, k in (('station, year, sections', (0, 1, 3)), ('all four fields', (0, 1, 2, 3))):
            w = {i: all(x[j] for j in k) for i, x in whole.items()}; a = [i for i in w if all(D[i][F[j]]['status'] == 'accept' for j in k)]
            print(f"  whole report, {lab:24} right {E.span(sum(w.values()), len(w)):42} accepted {len(a)}, right {sum(w[i] for i in a)}, wrong {len(a) - sum(w[i] for i in a)}, to a person {len(w) - len(a)}"); out[name, lab] = w
    for lab in ('station, year, sections', 'all four fields'):
        p, q = out['Bail Check', lab], out['Patram asked once', lab]; m, n = sum(p[i] and not q[i] for i in p), sum(q[i] and not p[i] for i in p); print(f'\nwhole report, {lab}: only Bail Check right {m}, only asked once right {n}, p = {min(1, 2 * sum(math.comb(m + n, k) for k in range(min(m, n) + 1)) / 2 ** (m + n)):.2g}')
    if not orders: return
    print('\nFULL CHECK: each real report against a made-up bail order, half with a planted mistake'); per = collections.defaultdict(collections.Counter)
    get = {c['id']: R.read_order(orders, c['order']) for c in cases}; g = [(E.same(f, get[c['id']]['fields'][f]['value'], c['truth']['order'][f]), get[c['id']]['fields'][f]['status']) for c in cases for f in F]
    print(f"  order values right {E.span(sum(a for a, _ in g), len(g))}, accepted {sum(s == 'accept' for _, s in g)}, right {sum(a for a, s in g if s == 'accept')}")
    for name, rep, ordr in (('Patram asked once', once, {c['id']: E.once_order(orders, c['order']) for c in cases}), ('Bail Check', {i: r['fields'] for i, r in ours.items()}, {i: r['fields'] for i, r in get.items()})):
        rows = [(c['id'], E.FAULT[c['fault']] if c['fault'] else None, L.check(rep[c['id']], ordr[c['id']])) for c in cases]; print(f'\n {name}'); E.show_outcomes(rows)
        for c, (i, f, k) in zip(cases, rows):
            if f: per[name, c['fault']][E.WAYS[0 if f in E.flagged(k) else 1 if f in E.beside(k) else 2 if f in E.doubt(k) else 3]] += 1
        if v: [print('   ', k, dict(n)) for k, n in per.items() if k[0] == name]; print('    missed:', [(i, c['fault'], {f: (rep[i][f]['value'], ordr[i][f]['value'], c['truth']['fir'][f]) for f in [f]}) for c, (i, f, k) in zip(cases, rows) if f and not (f in E.flagged(k) | E.beside(k) | E.doubt(k))])
if __name__ == '__main__':
    O = next(d for d in (f'{H}/demo/orders146', f'{H}/orders146') if os.path.isdir(d)); p = f'{O}/answers.json'; cases = json.load(open(f'{O}/cases.json')); main(load(), R.Saved(p) if os.path.exists(p) else None, cases, '-v' in sys.argv)
