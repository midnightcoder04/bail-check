"""Times full-size, 8-bit and 4-bit Patram on the same made-up reports, one after the other, in one session."""
import json, os, subprocess, sys, time
R = {}; docs = [f'own/own{i:02d}_fir.jpg' for i in (1, 5, 9, 11, 13, 14)]; tasks = ['top', 'action', 'topz', 'actz', 'topcopy', 'actcopy']
for bits in ('0', '8', '4'):
    env = dict(os.environ, BITS=bits, PYTHONPATH=os.environ['PATRAM_PYTHONPATH']); env.update({'CUDA_VISIBLE_DEVICES': '0'} if bits != '0' else {})
    p = subprocess.Popen([sys.executable, 'worker.py', 'patram'], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, env=env); head = json.loads(p.stdout.readline()); T = []
    for d in ['own/own02_fir.jpg'] + docs:      # the first page only warms the card up
        s = {}
        for t in tasks: p.stdin.write(json.dumps(dict(path=d, task=t)) + '\n'); p.stdin.flush(); r = json.loads(p.stdout.readline()); assert not r.get('error'), r; s[t] = r['seconds']
        T.append(dict(doc=d, seconds=s, total=round(sum(s.values()), 1)))
    p.stdin.close(); p.wait(); R[bits] = dict(memory=head['memory'], pages=T[1:]); print('READ timing bits', bits, head, [x['total'] for x in T], flush=True)
json.dump(R, open('/kaggle/working/timing.json', 'w'), indent=1)
