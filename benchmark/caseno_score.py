"""Secondary field: the case number, scored against the number in the dataset's own file names.
usage: caseno_score.py <fir.json> patram=<dir> qwen=<dir>"""
import json, sys, re, collections; sys.path.insert(0, 'demo'); import reader as R
SKIP = {'fir48', 'fir52'} if 'dev' in sys.argv else set(); D = dict(a.split('=') for a in sys.argv[2:] if '=' in a)
A = {m: {(r['id'], r['task']): r for r in map(json.loads, open(f'{d}/run/raw_{m}.jsonl'))} for m, d in D.items()}
def truth(s):
    t = re.split(r'\s+PS', s, maxsplit=1)[1]; m = re.match(r'(\d+)-\d\d(?:\(\d\))?__', t) or re.search(r'-(\d{1,5})-(?:20)?\d\d(?:-|__)', t); return m[1].lstrip('0') if m else None
class S:
    def ask(s, m, d, t): return A[m].get((d, t)) or dict(output='', seconds=0)
c = collections.Counter(); bad = []
for x in json.load(open(sys.argv[1])):
    g = truth(x['source'])
    if x['id'] in SKIP: continue
    if not g: c['no number in file name'] += 1; continue
    f = R.read_fir(S(), x['id'])['fields']['case_no']; ok = f['value'] == g; c['reports'] += 1; c['right'] += ok; c['accepted'] += f['status'] == 'accept'; c['accepted and right'] += ok and f['status'] == 'accept'
    if f['status'] == 'accept' and not ok: bad.append((x['id'], f['value'], g))
print(dict(c), 'accepted but wrong:', bad)
