"""One command, every result in the write-up. No GPU needed: it scores the saved readings.
  python evaluate_all.py          a few seconds on a laptop
  python evaluate_all.py --read   reads our own made-up pages again on this machine's GPUs first (several hours on 2 x T4)
The 146 real reports are scored from saved readings with everything except the scored fields removed, because the pages name real people."""
import json, os, subprocess, sys, statistics
H = os.path.dirname(os.path.abspath(__file__)); B = os.path.join(H, 'benchmark'); env = dict(os.environ, PYTHONPATH=os.pathsep.join([H, os.path.join(H, 'core')]), PYTHONDONTWRITEBYTECODE='1'); PRICE = os.environ.get('GPU_PRICE', '60')
def run(title, *a, cwd=H):
    print('\n' + '=' * 100 + f'\n{title}\n' + '=' * 100, flush=True)
    if subprocess.run([sys.executable, *a], cwd=cwd, env=env).returncode: sys.exit(f'FAILED: {title}')
own = [('own', 'OWN PAGES 1: 20 reports + 20 orders, script-font handwriting'), ('hand', 'OWN PAGES 2: 10 reports + 10 orders, real handwriting placed on blank forms'), ('new', 'OWN PAGES 3: 10 reports + 10 orders with sub-sections and the new criminal law (BNS)')]
if '--read' in sys.argv:
    for s, t in own: run('READING ' + t, 'app.py', '--batch', '--samples', s)
run('PUBLIC BENCHMARK A: 146 real handwritten police reports, every reader compared (frozen on 24 Dec, scored once)', 'final_score.py', 'audit_test.json', 'loc_test/run/fir.json', 'patram=out_t1p', 'qwen=out_t1q', 'glm=out_t1q', 'tesseract=out_t1q', cwd=B)
run('PUBLIC BENCHMARK B: the same 146 reports with the FIR number (case_no), then checked against bail orders', 'bench146.py', '-v', cwd=B)
for s, t in own:
    if not os.path.exists(f'{H}/{s}/answers.json'): continue
    if s == 'hand':
        env['STRUCK'] = '0'; run(t + ' (AS FIRST SCORED)', 'evaluate.py', '--set', s, '-v', '--price', PRICE); env['STRUCK'] = '1'; t += ' (with the crossed-out rule, added after seeing page hand10)'
    run(t, 'evaluate.py', '--set', s, '-v', '--price', PRICE)
if os.path.exists(f'{H}/hand/answers_4.json'): run('COMPRESSION, whole pipeline: OWN PAGES 2 again with Patram at 4-bit', 'evaluate.py', '--set', 'hand', '-v', '--price', PRICE, '--saved', 'answers_4.json')
if os.path.exists(f'{H}/hand/answers_0.json'): run('COMPRESSION, whole pipeline: OWN PAGES 2 again with Patram at full size', 'evaluate.py', '--set', 'hand', '-v', '--price', PRICE, '--saved', 'answers_0.json')
p = f'{B}/compression.json'
if os.path.exists(p): run('COMPRESSION: accuracy, speed and memory of Patram at full size, 8-bit and 4-bit', 'compress_score.py', cwd=B)
print(f'\nCost uses Rs {PRICE} an hour: two T4 cards at Rs 30 each, before tax, E2E Networks list price on 28 Dec 2026. Set GPU_PRICE (rupees an hour) to change it.')
