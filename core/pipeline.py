"""The police-report reader: Patram reads, Qwen3.5-4B cross-checks, plain code decides accept / check this / not readable.
This file, fuse.py, section_prior.json and the prompts in gonogo.py/abst.py are frozen before the final test."""
import re, collections
import gonogo as G, fuse as F
TOP, BOT = ('top', 'topcopy', 'copyT', 'topz'), ('action', 'actcopy', 'copyA', 'actz')
W = {'patram': dict(action=1, actcopy=1, top=.6, topcopy=.7, copyA=1, copyT=.7)}
W['qwen'] = W['glm'] = {**W['patram'], 'actz': 1, 'topz': .5}      # best weights found for each model on the development reports
def refuses(t): return bool(re.search(r"(?i)\bI (don.?t|do not) know|cannot (be )?read|can.?t (be )?read|unreadable|illegible|not (visible|readable|legible)", t or ''))
def year(v): return (re.findall(r'(?:19|20)\d\d', str(v or '')) or [''])[0]
def read(o):
    """o(task) -> one model's raw answer. Returns that model's reading of every field."""
    J = lambda t: G.parse_json(o(t)); q = lambda t: F.seq(J(t).get('statutes') or '')
    s = dict(action=q('action'), top=q('top'), topz=q('topz'), actz=q('actz'), topcopy=F.seq(F.span(o('topcopy'), 'top')), actcopy=F.seq(F.span(o('actcopy'), 'act')), copyT=F.seq(F.span(o('copy'), 'top')), copyA=F.seq(F.span(o('copy'), 'act')))
    st, share = F.station(J('pick2'), J('pick'), J('stamp'), [F.ps_span(o('topcopy')), F.ps_span(o('copy')), J('top').get('station'), J('extract').get('station')])
    ys = collections.Counter(y for y in [year(J('top').get('year')), year(J('extract').get('year'))] + [year((re.findall(r'Year(.{0,40})', o(t), re.S) or [''])[0]) for t in ('topcopy', 'copy')] if y)
    return dict(src=s, station=st, share=share, years=ys, year=ys.most_common(1)[0][0] if ys else None)
def sections(r, w): return F.fuse([(x, r['src'][k]) for k, x in w.items()])[0]
def twice(r, p): return bool(p) and all(any(set(p) <= set(r['src'][k]) for k in ks) for ks in (TOP, BOT))    # same list in item 2 and again in item 13
def decide(op, oq=None):
    """op, oq: raw answers of Patram and of the cross-checking model. Returns {field: (value, status, why)}."""
    p = read(op); q = read(oq) if oq else None; out = {}
    s = sections(p, W['patram']); t = twice(p, s); a = bool(q and s) and set(sections(q, W['qwen'])) == set(s)
    out['sections'] = (s, t or a, 'both places' if t else 'second model agrees' if a else 'not confirmed')
    a = bool(q and p['station']) and q['station'] == p['station']
    out['station'] = (p['station'], a if q else p['share'] >= .8, 'second model agrees' if a else 'not confirmed')
    n = p['years'].get(p['year'], 0); a = bool(q and p['year']) and q['year'] == p['year']
    out['year'] = (p['year'], n >= 3 or a, 'three readings' if n >= 3 else 'second model agrees' if a else 'not confirmed')
    return {f: (v, 'accept' if ok else 'not readable' if refuses(op('ask_' + f)) or not v else 'check this', why) for f, (v, ok, why) in out.items()}
