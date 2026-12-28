"""Made-up cases with bracketed sub-sections and the new criminal law (BNS). newdev/ was used while writing the code; new/ is only for testing it.
Handwriting is drawn with script fonts. usage: make_new.py"""
import os, json, random, zlib
import make_samples as M, make_own as O
BNS = ('BNS', 'Bharatiya Nyaya Sanhita, 2023'); UP = ('UP Act', 'UP Act 3 of 2021'); NDPS = ('NDPS', 'NDPS Act, 1985'); IPC = ('IPC', 'Indian Penal Code')
DEV = [('Lake Town', BNS, 2025, '318(4)/3(5)', {}, None), ('Airport', BNS, 2024, '303(2)', dict(sections=['303']), 'part'), ('Baguiati', IPC, 2021, '420/120B', {}, None)]
STORY = ('Rajarhat', UP, 2023, '3/5(1)', dict(sections=['3', '5']), 'part')
TEST = [('Eco Park', BNS, 2025, '303(2)/317(2)', {}, None), ('Baguiati', BNS, 2024, '115(2)/126(2)/351(2)/3(5)', dict(sections=['115(2)', '126(2)', '3(5)']), 'miss'), ('Electronics Complex', BNS, 2025, '318(4)/316(2)', dict(sections=['318', '316(2)']), 'part'),
        ('Rajarhat', BNS, 2024, '281/125(a)', {}, None), ('Women', BNS, 2025, '85/115(2)', dict(sections=['85']), 'miss'), ('Lake Town', BNS, 2026, '305/331(4)', dict(case_no='swap'), 'number'),
        ('Airport', NDPS, 2022, '8(c)/21(b)', dict(sections=['8(c)', '21']), 'part'), ('Bidhannagar South', UP, 2022, '3/5(1)', dict(sections=['3', '5']), 'part'), ('Cyber-Crime', IPC, 2021, '419/420', {}, None), ('Bidhannagar North', IPC, 2019, '498A/406', dict(sections=['498', '406']), 'part')]
def build(id, p, look):
    st, (act, full), year, secs, change, fault = p; r = random.Random(id); no = str(r.choice([137, 246, 358, 429, 516, 682, 749, 863, 194, 275, 318, 527])); n = r.sample(O.FIRST, 5); ch = dict(change, act=full, bond=r.choice([5000, 10000, 20000]), sureties=r.choice([1, 2]))
    if ch.get('case_no'): ch['case_no'] = no[0] + no[2] + no[1]
    c = M.case(id, st, O.WRITTEN[st], str(year), no, f'{r.randint(10, 28)}/{r.randint(7, 11):02d}/{str(year)[2:]}', secs.split('/'), list(M.HAND)[zlib.crc32(id.encode()) % 6], r.choice(['blue', 'black']), look, (f'{n[0]} Specimen', f'{n[1]} Specimen', f'{n[2]} Example', f'{n[3]} Example', f'SI {n[4][0]}. Sample'), 'Specimen Market', 'One mobile phone', id, fault or 'none', ch)
    return dict(c, act=act, fault=fault, **(dict(small=26) if len(secs) > 14 else {}))
def save(out, cases):
    os.makedirs(out, exist_ok=True); F = ('station', 'year', 'case_no', 'sections'); meta = []
    for c in cases:
        s = zlib.crc32(c['id'].encode()); o = c['order']; M.finish(M.fir(c), c['look'], s).save(f"{out}/{c['id']}_fir.jpg", quality=90); M.finish(M.order(o), o['look'], s + 1).save(f"{out}/{c['id']}_order.jpg", quality=90)
        meta.append(dict(id=c['id'], title=c['title'], about=c['about'], fir=f"{c['id']}_fir.jpg", order=f"{c['id']}_order.jpg", fault=c['fault'], law=c['act'], truth=dict(fir={k: c[k] for k in F}, written={k: c[k] for k in F}, order={k: o[k] for k in F + ('bond', 'sureties', 'conditions')})))
    json.dump(meta, open(f'{out}/cases.json', 'w'), indent=1); print(out, len(meta), 'cases')
if __name__ == '__main__':
    h = os.path.dirname(os.path.abspath(__file__)); L = ['scan', 'photo', 'copy']
    story = dict(build('case7', STORY, 'scan'), title='A sub-section left out', about='The report says 5(1). The order says only 5.', hand='bradley', ink='blue')
    save(f'{h}/newdev', [build(f'nd{i}', p, L[i % 3]) for i, p in enumerate(DEV, 1)] + [story]); save(f'{h}/new', [build(f'new{i:02d}', p, L[i % 3]) for i, p in enumerate(TEST, 1)])
