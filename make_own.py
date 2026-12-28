"""Makes the 40-page own test set: 20 made-up police reports and 20 bail orders, with the right answers.
Handwriting is drawn with script fonts, letter by letter. It is not real handwriting. Every person and case is invented.
usage: make_own.py [out_dir]"""
import sys, os, json, random, zlib
import make_samples as M
WRITTEN = {'Airport': 'Airport', 'Baguiati': 'Baguiati', 'Bidhannagar North': 'BDN(N)', 'Bidhannagar South': 'BDN(S)', 'Cyber-Crime': 'Cyber Crime', 'Eco Park': 'Eco Park', 'Electronics Complex': 'EC', 'Lake Town': 'Lake Town', 'NSCBI Airport': 'NSCBI Airport', 'Rajarhat': 'Rajarhat', 'Women': 'Women'}
FIRST = 'Asha Bikash Chandana Debu Elina Faisal Gita Hasan Indra Jaya Kamal Leela Manik Nasrin Omar Pallab Rekha Subir Tania Uday'.split()
PLACES = ['Specimen Market', 'Specimen Bus Stand', 'Block D, Specimen Housing', 'Specimen Lake Road', 'Specimen School gate']; PROPS = ['One mobile phone', 'One bicycle', 'Cash Rs. 3,500', 'Nil', 'One laptop, one bag']
# station, sections, fault on the order, damage on the report. Damage: (kind, boxes, fields that can no longer be read anywhere on the page)
PLAN = [
 ('Airport', '420/406', None, None), ('Baguiati', '341/323/506/34', 'miss', None), ('Bidhannagar North', '379', None, None), ('Bidhannagar South', '498A/406/34', 'miss', None),
 ('Cyber-Crime', '419/420/467/468', 'number', None), ('Eco Park', '279/304A', None, None), ('Electronics Complex', '380/454', 'miss', None), ('Lake Town', '147/148/149/323/427', 'miss', None),
 ('NSCBI Airport', '420/120B', 'number', None), ('Rajarhat', '448/323/354', 'year', None), ('Women', '498A/323/506', None, None), ('Airport', '392/411', 'extra', None),
 ('Baguiati', '302/201/34', 'miss', None), ('Eco Park', '457/380', 'number', None),
 ('Lake Town', '341/325/34', None, ('smudge', ['top_sections', 'bottom_sections'], ['sections'])), ('Rajarhat', '406/420/477A', 'miss', ('smudge', ['top_sections', 'bottom_sections'], ['sections'])), ('Bidhannagar North', '188/269/270', None, ('blank', ['top_sections', 'bottom_sections'], ['sections'])),
 ('Bidhannagar South', '279/337/427', None, ('smudge', ['year'], ['year'])), ('Electronics Complex', '384/506', 'miss', ('blank', ['year'], ['year'])), ('Baguiati', '363/365', 'station', ('smudge', ['top_sections'], []))]
def build(i, plan):
    st, secs, fault, harm = plan; id = f'own{i:02d}'; r = random.Random(f'own-set-1-{i}'); secs = secs.split('/'); year = str(r.randint(2016, 2023)); no = str(r.randint(21, 989)); n = r.sample(FIRST, 5)
    while no == no[::-1] or no[-1] == no[-2] or no.endswith('0'): no = str(r.randint(21, 989))
    o = dict(bond=r.choice([2000, 5000, 10000, 15000, 20000, 25000]), sureties=r.choice([1, 2]), look=r.choice(['scan', 'photo', 'copy']))
    if fault == 'miss': gone = r.choice(secs); o['sections'] = [s for s in secs if s != gone]
    if fault == 'extra': o['sections'] = secs + ['34']
    if fault == 'number': o['case_no'] = no[:-2] + no[-1] + no[-2]
    if fault == 'year': o['year'] = str(int(year) - 1)
    if fault == 'station': o['station'] = 'Rajarhat'
    c = M.case(id, st, WRITTEN[st], year, no, f'{r.randint(1, 28):02d}/{r.randint(1, 11):02d}/{year[2:]}', secs, 'savoye' if harm and 'year' in harm[1] else list(M.HAND)[i % 6],   # a narrow hand, so the stain covers the whole year
               r.choice(['blue', 'black']), ['scan', 'photo', 'copy'][i % 3],
               (f'{n[0]} Specimen', f'{n[1]} Specimen', f'{n[2]} Example', f'{n[3]} Example', f'SI {n[4][0]}. Sample'), r.choice(PLACES), r.choice(PROPS), id, fault or 'none', o)
    c.update(fault=fault, harm=harm, seed=zlib.crc32(id.encode())); return c
if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), 'own'); os.makedirs(out, exist_ok=True); meta = []; F = ('station', 'year', 'case_no', 'sections')
    for i, p in enumerate(PLAN, 1):
        c = build(i, p); o = c['order']; im = M.fir(c); h = c['harm']
        if h: im = M.damage(im, h[0], h[1], c['seed'])
        M.finish(im, c['look'], c['seed']).save(f"{out}/{c['id']}_fir.jpg", quality=90); M.finish(M.order(o), o['look'], c['seed'] + 1).save(f"{out}/{c['id']}_order.jpg", quality=90)
        meta.append(dict(id=c['id'], title=c['id'], about='Made-up test case', fir=f"{c['id']}_fir.jpg", order=f"{c['id']}_order.jpg", fault=c['fault'], hand=c['hand'], look=[c['look'], o['look']], harm=h and dict(kind=h[0], places=h[1]),
                         truth=dict(fir={k: None if h and k in h[2] else c[k] for k in F}, written={k: c[k] for k in F}, order={k: o[k] for k in F + ('bond', 'sureties', 'conditions')})))
    json.dump(meta, open(f'{out}/cases.json', 'w'), indent=1); print(len(meta), 'cases,', 2 * len(meta), 'pages')
