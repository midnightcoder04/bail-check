"""Handwritten test cases: makes 10 blank report forms, the list of what a person writes for each, and the matching bail orders.
The writing is done on plain paper, photographed, and placed onto the blank forms digitally.
usage: make_forms.py [out_dir]"""
import sys, os, json, zlib
import make_samples as M
# station key, as written, year, number, date, sections, exactly how to write them, name, accused, place, property, fault on the order, special instruction
ROWS = [
 ('Baguiati', 'Baguiati', '2019', '247', '14/05/19', '420 406', '420/406', 'Asha Specimen', 'Kamal Example', 'Specimen Market', 'Rs. 12,000', None, None),
 ('Lake Town', 'Lake Town', '2021', '86', '03/09/21', '341 323 506 34', '341/323/506/34', 'Bikash Specimen', 'Omar Example', 'Specimen Lake Road', 'Nil', dict(sections=['341', '323', '34']), None),
 ('Bidhannagar South', 'BDN(S)', '2018', '513', '27/02/18', '379 411', '379, 411', 'Tania Specimen', 'Debu Example', 'Block D, Specimen Park', 'One mobile phone', None, None),
 ('Airport', 'Airport', '2022', '174', '19/07/22', '419 420 120B', '419/420/120B', 'Hasan Specimen', 'Indra Example', 'Specimen Travels', 'Rs. 30,000', dict(case_no='147'), 'Write this one fast, as if you were in a hurry.'),
 ('Electronics Complex', 'EC', '2020', '392', '08/11/20', '380 457', '457/380', 'Leela Specimen', 'Subir Example', 'Specimen Tower', 'One laptop', dict(sections=['380']), None),
 ('Rajarhat', 'Rajarhat', '2017', '65', '22/01/17', '279 338 427', '279/338/427', 'Manik Specimen', 'Pallab Example', 'Specimen Road crossing', 'One damaged bicycle', dict(year='2016'), 'On line 5, start with a wrong number, cross it out, then write the line correctly after it.'),
 ('Bidhannagar North', 'BDN(N)', '2023', '738', '30/04/23', '498A 406', '498A/406', 'Rekha Specimen', 'Uday Example', 'Specimen Housing', 'Gold chain', None, None),
 ('Eco Park', 'Eco Park', '2019', '429', '11/08/19', '325 34', '325/34', 'Faisal Specimen', 'Gita Example', 'Specimen Gate 2', 'Nil', dict(sections=['325']), 'Write this one fast, as if you were in a hurry.'),
 ('Cyber-Crime', 'Cyber Crime', '2021', '158', '06/12/21', '420 468', '420/468', 'Nasrin Specimen', 'Bimal Example', 'Specimen Bank', 'Rs. 48,500', None, 'This one has no year. That is on purpose.'),
 ('Baguiati', 'Baguiati', '2022', '903', '25/03/22', '384 506', '384/506', 'Jaya Specimen', 'Arun Example', 'Specimen School gate', 'Rs. 5,000', None, 'After writing lines 5 and 6, scribble over both until nobody could read them.')]
def lines(n, r):
    """The lines a person writes on sheet n, top to bottom."""
    L = [('police station', r[1]), ('year', r[2]), ('FIR number', r[3]), ('date', r[4]), ('sections', r[6]), ('sections again', r[6] + ' IPC'), ('complainant', r[7]), ('accused', r[8])]
    if n == 9: L.pop(1)
    return L + ([('district', '24 Pgs (N)'), ('sub-division', 'BDN'), ('act', 'IPC')] if n == 1 else [])
if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), 'forms'); [os.makedirs(f'{out}/{x}', exist_ok=True) for x in ('orders', 'blank')]; meta, F = [], ('station', 'year', 'case_no', 'sections')
    for n, r in enumerate(ROWS, 1):
        c = M.case(f'hand{n:02d}', r[0], r[1], r[2], r[3], r[4], r[5].split(), 'bradley', 'blue', 'scan', (r[7], '', r[8], 'Mohan Example', ''), r[9], r[10], '', '', dict(dict(bond=5000 + 1000 * n, sureties=1 + n % 2), **(r[11] or {})), stamp=False, tag=f'   Form {n}'); o = c['order']
        M.BLANK = True; M.fir(c).save(f"{out}/blank/{c['id']}.png"); M.BLANK = False; M.finish(M.order(o), ['scan', 'photo', 'copy'][n % 3], zlib.crc32(c['id'].encode())).save(f"{out}/orders/{c['id']}_order.jpg", quality=90)
        hid = {9: ['year'], 10: ['sections']}.get(n, []); fault = next((k for k in (r[11] or {})), None)
        meta.append(dict(id=c['id'], title=c['id'], about='Handwritten test case', fir=f"{c['id']}_fir.jpg", order=f"{c['id']}_order.jpg", fault={'sections': 'miss', 'case_no': 'number'}.get(fault, fault), special=r[12],
                         truth=dict(fir={k: None if k in hid else c[k] for k in F}, written={k: c[k] for k in F}, order={k: o[k] for k in F + ('bond', 'sureties', 'conditions')})))
    t = '# What to write\n\nOne sheet of plain paper per number. One line per item, in this order.\n'
    for n, r in enumerate(ROWS, 1): t += f'\n## Sheet {n}\n\n' + (f'**{r[12]}**\n\n' if r[12] else '') + ''.join(f'{i}. {v}\n' for i, (k, v) in enumerate(lines(n, r), 1))
    open(f'{out}/what_to_write.md', 'w').write(t); json.dump(meta, open(f'{out}/cases.json', 'w'), indent=1); print(len(ROWS), 'forms')
