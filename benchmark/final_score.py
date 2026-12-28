"""Final test: one command, every number. usage: final_score.py <labels.json> <fir.json> <system=dir[,dir..]>...
Labels are my own reading of each page, made before any model output existed. Method and prompts: see freeze.txt."""
import sys, json, math, collections, statistics
import gonogo as G, fuse as F, pipeline as P
def load(args):
    R = collections.defaultdict(dict); S = collections.defaultdict(lambda: collections.defaultdict(dict)); err = collections.Counter()
    for a in args:
        s, ds = a.split('=')
        for d in ds.split(','):
            for r in map(json.loads, open(f'{d}/run/raw_{s}.jsonl')):
                i, t = r['id'], r['task']
                if '|' in i:
                    i, c, _ = i.split('|')
                    if c != 'intact' or not t.startswith('ask_'): continue
                R[s][i, t] = r['output']; S[s][i][t] = r['seconds']; err[s] += bool(r['error'])
    return R, S, err
def wilson(k, n, z=1.96):
    if not n: return (0, 0)
    p = k / n; c = p + z*z/2/n; h = z*math.sqrt(p*(1-p)/n + z*z/4/n/n); return round(100*(c-h)/(1+z*z/n)), round(100*(c+h)/(1+z*z/n))
def pct(k, n): lo, hi = wilson(k, n); return f'{k}/{n} = {100*k/max(n,1):.0f}% [{lo}-{hi}]'
def main(lab, fir, *args):
    A = json.load(open(lab)); X = [x for x in json.load(open(fir)) if not A.get(x['source'], {}).get('exclude')]; R, S, err = load(args); res = {}
    def gold(x, f): a = A[x['source']]; return a.get(f) or x['gold'][f][0].strip()
    def ok(f, v, x):
        a = A[x['source']]; o = set(a['other'])
        return set(v or []) - o == set(a['ipc']) - o if f == 'sections' else (v or '').lower() == gold(x, f).lower()
    raw = lambda s, i: (lambda t: R[s].get((i, t), ''))
    def report(name, D):   # D: id -> {field: (value, status, why)}
        print(f'\n{name}'); res[name] = D
        for f in ('sections', 'station', 'year'):
            r = [(D[x['id']][f], ok(f, D[x['id']][f][0], x)) for x in X]; a = [g for (v, st, w), g in r if st == 'accept']
            print(f"  {f:9} right {pct(sum(g for _, g in r), len(r)):24} | accepted {len(a):3}, right {pct(sum(a), len(a)):24} | wrong but accepted {len(a)-sum(a)} | not readable {sum(d[1]=='not readable' for d, _ in r)}")
        a = [all(ok(f, v[0], x) for f, v in D[x['id']].items()) for x in X if all(v[1] == 'accept' for v in D[x['id']].values())]
        w = [all(ok(f, v[0], x) for f, v in D[x['id']].items()) for x in X]
        print(f"  whole report right {pct(sum(w), len(w))} | accepted without a person {pct(len(a), len(X))}, of these all right {pct(sum(a), len(a))}")
    print('reports', len(X), '| failed answers', dict(err))
    y = lambda j: P.year(j.get('year'))
    for s in R:
        if s == 'tesseract': continue
        if any(t == 'extract' for _, t in R[s]):   # the plain way: one question about the whole page, believe everything
            D = {}
            for x in X:
                j = G.parse_json(raw(s, x['id'])('extract')); st, _ = F.match(j.get('station')); D[x['id']] = dict(sections=(F.seq(j.get('statutes') or ''), 'accept', ''), station=(st, 'accept', ''), year=(y(j), 'accept', ''))
            report(f'{s}: one question, accept everything', D)
    RD = {s: {x['id']: P.read(raw(s, x['id'])) for x in X} for s in R}; WT = lambda s: P.W.get(s, P.W['patram'])
    fused = {s: {i: P.sections(r, WT(s)) for i, r in RD[s].items()} for s in RD}
    for s in R:   # repeated readings, no second model
        D = {i: dict(sections=(fused[s][i], 'accept' if P.twice(r, fused[s][i]) else 'check this', ''), station=(r['station'], 'accept' if r['share'] >= .8 else 'check this', ''), year=(r['year'], 'accept' if r['years'].get(r['year'], 0) >= 3 else 'check this', '')) for i, r in RD[s].items()}
        report(f'{s}: repeated readings', D)
    def pair(a, b):
        D = {}
        for i, r in RD[a].items():
            q = RD[b][i]; v = fused[a][i]; t = P.twice(r, v) or bool(v) and set(fused[b][i]) == set(v); yo = r['years'].get(r['year'], 0) >= 3 or r['year'] and r['year'] == q['year']
            D[i] = dict(sections=(v, 'accept' if t else 'check this', ''), station=(r['station'], 'accept' if r['station'] and r['station'] == q['station'] else 'check this', ''), year=(r['year'], 'accept' if yo else 'check this', ''))
        return D
    if 'patram' in R and 'qwen' in R:
        report('OUR METHOD: patram, cross-checked by qwen (frozen)', {x['id']: P.decide(raw('patram', x['id']), raw('qwen', x['id'])) for x in X})
        a, b = [pair('patram', 'qwen')[x['id']] for x in X], [res['OUR METHOD: patram, cross-checked by qwen (frozen)'][x['id']] for x in X]
        assert all(p[f][0] == q[f][0] and (p[f][1] == 'accept') == (q[f][1] == 'accept') for p, q in zip(a, b) for f in p), 'pair() and decide() differ'
    for a, b in (('patram', 'glm'), ('qwen', 'glm'), ('qwen', 'patram')):
        if a in R and b in R: report(f'{a}, cross-checked by {b}', pair(a, b))
    if 'patram' in R:
        for o in [s for s in R if s != 'patram']:
            p = [ok('sections', fused['patram'][x['id']], x) for x in X]; q = [ok('sections', fused[o][x['id']], x) for x in X]; m, n = sum(a > b for a, b in zip(p, q)), sum(b > a for a, b in zip(p, q))
            pv = min(1, 2 * sum(math.comb(m + n, k) for k in range(min(m, n) + 1)) / 2 ** (m + n)); print(f'\nsections, patram vs {o}: only patram right {m}, only {o} right {n}, p = {pv:.3g}')
    for s in S: v = [sum(t.values()) for t in S[s].values()]; print(f'{s}: median {statistics.median(v):.0f} s of reading per report')
    return X, res, ok
if __name__ == '__main__':
    X, res, ok = main(*[a for a in sys.argv[1:] if a != '-v'])
    if '-v' in sys.argv:
        n = 'OUR METHOD: patram, cross-checked by qwen (frozen)'
        for x in X:
            for f, (v, st, w) in res[n][x['id']].items():
                if not ok(f, v, x): print(x['id'], f, st, '| read', v, )
