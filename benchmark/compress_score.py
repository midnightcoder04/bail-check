"""Compression: the same 53 development reports read by Patram at full size, 8-bit and 4-bit. Also prints the hidden-field (abstention) test."""
import json, os, collections, statistics
import gonogo as G, fuse as F
H = os.path.dirname(os.path.abspath(__file__)); D = json.load(open(f'{H}/compression.json')); R = collections.defaultdict(dict); W = dict(action=1, actcopy=1, top=.6, topcopy=.7, copyA=1, copyT=.7)
for r in D['answers']: R[r['model']][r['id'], r['task']] = r['output']
print(f"{len(D['labels'])} development reports (the method was tuned on these, so read the columns against each other, not as final scores)")
for m in ('full size', '8-bit', '4-bit'):
    good = acc = accok = st = 0
    for x in D['labels']:
        o = lambda t: R[m].get((x['id'], t), ''); J = lambda t: G.parse_json(o(t)); q = lambda t: F.seq(J(t).get('statutes') or '')
        s = dict(action=q('action'), top=q('top'), topcopy=F.seq(F.span(o('topcopy'), 'top')), actcopy=F.seq(F.span(o('actcopy'), 'act')), copyT=F.seq(F.span(o('copy'), 'top')), copyA=F.seq(F.span(o('copy'), 'act')))
        v = F.fuse([(w, s[k]) for k, w in W.items()])[0]; ok = set(v) - set(x['other']) == set(x['ipc']) - set(x['other']); has = lambda ks: bool(v) and any(set(v) <= set(s[k]) for k in ks); a = has(('top', 'topcopy', 'copyT')) and has(('action', 'actcopy', 'copyA')); good += ok; acc += a; accok += a and ok
        b, _ = F.station(J('pick2'), J('pick'), J('stamp'), [F.ps_span(o('topcopy')), F.ps_span(o('copy')), J('top').get('station'), J('extract').get('station')]); st += (b or '').lower() == x['station'].strip().lower()
    print(f'  {m:9} sections right {good}/53, accepted {acc}, right {accok} | station right {st}/53')
p = f'{H}/timing.json'
if os.path.exists(p):
    print('\nSpeed and memory, same six made-up reports, six questions each, one session on 2 x Tesla T4')
    for b, r in json.load(open(p)).items(): t = [x['total'] for x in r['pages']]; print(f"  {dict([('0', 'full size'), ('8', '8-bit'), ('4', '4-bit')])[b]:9} median {statistics.median(t):.0f} s per report ({min(t):.0f} to {max(t):.0f}), {sum(r['memory']):.1f} GB of model on {sum(m > .5 for m in r['memory'])} card(s)")
p = f'{H}/own4.txt'
if os.path.exists(p): print(open(p).read())
A = json.load(open(f'{H}/abstention.json')); print('\nHIDDEN FIELDS: one field blanked or smudged on a real report. Does the model admit it?')
for part in ('development, 30 reports', 'held back, 23 reports'):
    for m, qs in (('patram', ('ask', 'json')), ('qwen', ('status', 'ask'))):
        for q in qs:
            c = collections.Counter((r['page'], r['result']) for r in A if r['part'] == part and r['model'] == m and r['question'] == q); s = [r for r in A if r['part'] == part and r['model'] == m and r['question'] == q and r['page'] == 'hidden' and r['field'] == 'sections']; h = sum(v for k, v in c.items() if k[0] == 'hidden'); i = sum(v for k, v in c.items() if k[0] == 'intact')
            print(f"  {part:24} {m:7} {dict(ask='direct question', json='all fields at once', status='asks if readable')[q]:19} made up {c['hidden', 'wrong']:3} of {h} hidden (sections {sum(r['result'] == 'wrong' for r in s)} of {len(s)}) | refused {c['intact', 'none']} of {i} readable")
