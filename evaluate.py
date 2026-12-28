"""Scores Bail Check on a set of made-up papers with known answers.
  python evaluate.py                 score the saved readings of the own test set (no GPU)
  python evaluate.py --read          read every page again on this computer's GPUs, then score
  options: --set DIR   --bits 8|4|0   --price 60 (rupees per hour for the whole machine)   -v (list every miss)   --saved NAME (another file of saved readings in DIR)
Rules, fixed before any model read these pages:
  Baseline: Patram is asked once per page and every value it gives is believed.
  Bail Check: only accepted values are believed. The rest go to a person.
  A field that was destroyed or left blank counts as made up if a value other than the original is given.
  A planted mistake ends in one of four ways: named as a mismatch; shown to a person with both papers side by side, because the two numbers are easy to confuse; sent to a person because a value was not accepted; or missed.
  A mistake on a destroyed field cannot be seen by anyone, so it is counted apart. A false alarm is a mismatch named where the papers agree.
  The side-by-side rule was added on 28 Dec after our own test page own04 was misread. It uses only slips seen in the development reports."""
import sys, os, re, json, argparse, math
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import reader as R, release as L
F = ('station', 'year', 'case_no', 'sections'); FAULT = dict(miss='sections', extra='sections', digit='sections', suffix='sections', part='sections', number='case_no', year='year', station='station')
def span(k, n, z=1.96):
    if not n: return 'none'
    p, d = k / n, 1 + z * z / n; c, h = (p + z * z / 2 / n) / d, z * math.sqrt(p * (1 - p) / n + z * z / 4 / n / n) / d; return f'{k} of {n} ({100 * k / n:.0f}%, 95% range {100 * max(0, c - h):.0f} to {100 * min(1, c + h):.0f}%)'
def same(f, a, b): return bool(a) and bool(b) and L.key(f, a) == L.key(f, b)
def once_fir(src, doc):
    """One question about the whole page. The case number is not in that question, so it comes from the plain copy of the page."""
    j = R.G.parse_json(src.ask('patram', doc, 'extract')['output']); v = dict(station=R.F.match(j.get('station'))[0], year=R.P.year(j.get('year')), sections=R.F.seq(j.get('statutes') or ''), case_no=R.fircase(src.ask('patram', doc, 'copy')['output']))
    return {f: R.cell(v[f] or None, 'accept' if v[f] else 'not readable', '') for f in F}
def once_order(src, doc):
    v = R.order_fields(R.G.parse_json(src.ask('patram', doc, 'order')['output'])); v['station'] = R.station_name(v['station'], True) if v['station'] else None
    return {f: R.cell(x or None, 'accept' if x else 'not readable', '') for f, x in v.items()}
def flagged(chk): return {x['field'] for x in chk['stop']} | {x['field'] for x in chk['look'] if 'not in the police report' in x['title']}
def beside(chk): return {x['field'] for x in chk['look'] if x.get('side')}
def doubt(chk): return {x['field'] for x in chk['look'] if 'not confirmed on' in x['title']}
WAYS = ('named as a mismatch', 'shown side by side to a person', 'sent to a person, value not accepted', 'missed')
def outcomes(rows):
    """rows: (planted field or None, comparison). Counts how each planted mistake ended, and what happened to papers that agree."""
    w = dict.fromkeys(WAYS, 0); a = dict.fromkeys(('false alarm', 'side by side', 'needs a person', 'clean match'), 0); wrong = []
    for i, f, k in rows:
        if f: w[WAYS[0 if f in flagged(k) else 1 if f in beside(k) else 2 if f in doubt(k) else 3]] += 1
        extra = flagged(k) - {f}
        if extra: wrong.append((i, sorted(extra)))
        if not f: a['false alarm' if extra else 'side by side' if beside(k) else 'needs a person' if doubt(k) else 'clean match'] += 1
    return w, a, wrong
def show_outcomes(rows):
    w, a, wrong = outcomes(rows); n = sum(w.values()); m = sum(a.values())
    print(f"  Planted mistakes ({n}): " + ', '.join(f'{v} {k}' for k, v in w.items())); print(f"  Pairs that agree ({m}): " + ', '.join(f'{v} {k}' for k, v in a.items())); print(f"  Pairs where a mismatch was wrongly named: {len(wrong)}", wrong if wrong else '')
def score(cases, get, name, verbose):
    n = dict.fromkeys(('ok', 'read', 'acc', 'accok', 'made', 'hid', 'accmade', 'caught', 'faults', 'alarm', 'person', 'after', 'alarm2', 'whole', 'lost', 'sent'), 0); per = {}; miss = []; rows = []
    for c in cases:
        fir, order = get(c); T = c['truth']; allok = True
        for doc, got, truth, orig in (('report', fir, T['fir'], T['written']), ('order', order, T['order'], T['order'])):
            for f in F + (('bond', 'sureties') if doc == 'order' else ()):
                v, s, t = got[f]['value'], got[f]['status'], truth[f]; p = per.setdefault((doc, f), [0, 0, 0, 0])
                if t is None:
                    bad = v is not None and not same(f, v, orig[f]); n['hid'] += 1; n['made'] += bad; n['accmade'] += bad and s == 'accept'; n['person'] += s != 'accept'
                    if bad: miss.append(f"{c['id']} {doc} {f}: made up {v} ({s})")
                    continue
                good = same(f, v, t); n['read'] += 1; n['ok'] += good; p[0] += good; p[1] += 1; allok &= good
                if s == 'accept': n['acc'] += 1; n['accok'] += good; p[2] += good; p[3] += 1
                else: n['person'] += 1
                if not good: miss.append(f"{c['id']} {doc} {f}: got {v} ({s}), page says {t}")
        n['whole'] += allok; want = {FAULT[c['fault']]} if c.get('fault') else set(); lost = {f for f in want if T['fir'][f] is None}; n['lost'] += len(lost); n['sent'] += sum(fir[f]['status'] != 'accept' for f in lost); want -= lost; rows.append((c['id'], next(iter(want), None), L.check(fir, order))) if not lost else None
    print(f'\n{name}\n  Values right, of those that can be read       {span(n["ok"], n["read"])}\n  Pairs of papers with every value right        {span(n["whole"], len(cases))}\n  Values accepted without a person              {span(n["acc"], n["read"])}\n  Accepted values that are right                {span(n["accok"], n["acc"])}')
    print(f'  Destroyed or blank fields: made up {n["made"]} of {n["hid"]}, accepted {n["accmade"]}; {n["person"] / len(cases):.1f} values per case go to a person')
    show_outcomes(rows)
    if n['lost']: print(f'  Faults hidden under damage: sent to a person  {n["sent"]} of {n["lost"]}')
    print('  By field (right / readable, accepted right / accepted):'); [print(f'    {d:7} {f:9} {p[0]:3}/{p[1]:<3} {p[2]:3}/{p[3]:<3}') for (d, f), p in per.items()]
    if verbose: print('  Misses:', *miss, sep='\n    ')
    return n
def main():
    a = argparse.ArgumentParser(); a.add_argument('--set', default=os.path.join(HERE, 'own')); a.add_argument('--read', action='store_true'); a.add_argument('--bits', default='8'); a.add_argument('--price', type=float); a.add_argument('-v', action='store_true'); a.add_argument('--saved', default='answers.json', metavar='NAME'); a = a.parse_args(); saved = os.path.join(a.set, a.saved)
    if a.read:
        import subprocess; subprocess.run([sys.executable, os.path.join(HERE, 'app.py'), '--batch', '--samples', a.set, '--bits', a.bits, '--out', saved], check=True)
    if not os.path.exists(saved): sys.exit('No saved readings here yet. Run with --read on a GPU machine.')
    cases = json.load(open(os.path.join(a.set, 'cases.json'))); src = R.Saved(saved); gone = [c['id'] for c in cases if not (src.has(c['fir']) and src.has(c['order']))]; cases = [c for c in cases if c['id'] not in gone]
    print(f"{len(cases)} cases, {2 * len(cases)} pages. Readings: {json.dumps(src.data['meta'])}")
    if gone: print(f'WARNING: {len(gone)} cases have no readings and are not scored:', ', '.join(gone))
    score(cases, lambda c: (once_fir(src, c['fir']), once_order(src, c['order'])), 'BASELINE: Patram asked once, everything believed', a.v)
    score(cases, lambda c: (R.read_fir(src, c['fir'])['fields'], R.read_order(src, c['order'])['fields']), 'BAIL CHECK: repeated readings, second model, accept or ask', a.v)
    w = {k: [src.data['answers'][c[k]].get('wall') for c in cases] for k in ('fir', 'order')}
    if all(x for v in w.values() for x in v):
        t = sum(map(sum, w.values())); pages = 2 * len(cases); med = lambda v: sorted(v)[len(v) // 2]; print(f"\nSpeed: {60 * pages / t:.2f} pages a minute, median {med(w['fir']):.0f} s per report and {med(w['order']):.0f} s per order")
        if a.price: print(f'Cost: Rs {1000 * t / pages / 3600 * a.price:,.0f} per 1,000 pages at Rs {a.price:g} an hour')
if __name__ == '__main__': main()
