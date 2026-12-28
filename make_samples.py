"""Makes the made-up police reports and bail orders used in the demo. No real person or case appears in them.
usage: make_samples.py [out_dir]"""
import sys, os, json, math, random, zlib
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops
import numpy as np
S = '/System/Library/Fonts/Supplemental/'
HAND = dict(bradley=(S + 'Bradley Hand Bold.ttf', 40), noteworthy=('/System/Library/Fonts/Noteworthy.ttc', 38), chancery=(S + 'Apple Chancery.ttf', 38), savoye=(S + 'Savoye LET.ttc', 50), snell=(S + 'SnellRoundhand.ttc', 42), brush=(S + 'Brush Script.ttf', 42))
def sans(z, b=False): return ImageFont.truetype(S + ('Arial Bold.ttf' if b else 'Arial.ttf'), z)
def serif(z, b=False): return ImageFont.truetype(S + ('Times New Roman Bold.ttf' if b else 'Times New Roman.ttf'), z)
W, H = 1240, 1990
INK = {'blue': (28, 44, 122), 'black': (34, 34, 40)}

BLANK = False   # True leaves out all handwriting, for forms a person fills in
def write(im, xy, text, hand, ink, rng, size=None):
    """Letter by letter, so size, slope and baseline wander the way a hurried hand does."""
    if BLANK: return xy[0]
    path, z = HAND[hand]; z = size or z; x, y = xy; slope = rng.uniform(-.02, .02); x0 = x
    for ch in text:
        f = ImageFont.truetype(path, int(z * rng.uniform(.92, 1.1))); w = f.getlength(ch)
        if ch != ' ':
            g = Image.new('L', (int(w) + 40, int(z * 2)), 0); ImageDraw.Draw(g).text((20, z * 1.25), ch, font=f, fill=int(rng.uniform(205, 255)), anchor='ls')
            g = g.rotate(rng.uniform(-6, 6), Image.BICUBIC, center=(20 + w / 2, z * 1.1))
            im.paste(Image.new('RGB', g.size, ink), (int(x - 20), int(y - 4 - z * 1.25 + (x - x0) * slope + rng.uniform(-2.5, 2.5))), g)
        x += w * rng.uniform(.9, 1.06) + rng.uniform(-1, 2)
    return x
def dots(d, x0, x1, y): d.text((x0, y - 21), '.' * int((x1 - x0) / 5.6), font=sans(20), fill=(70, 70, 70))
def stamp(im, x, y, words, rng):
    r = 82; g = Image.new('L', (r * 2 + 20, r * 2 + 20), 0); d = ImageDraw.Draw(g); c = r + 10
    d.ellipse((10, 10, 2 * r + 10, 2 * r + 10), outline=190, width=4); d.ellipse((42, 42, 2 * r - 22, 2 * r - 22), outline=170, width=3)
    t = f'{words} POLICE STATION * '.upper(); f = sans(17, True)
    for i, ch in enumerate(t):
        a = 2 * math.pi * i / len(t) - math.pi; q = Image.new('L', (26, 26), 0); ImageDraw.Draw(q).text((13, 13), ch, font=f, fill=210, anchor='mm')
        q = q.rotate(-math.degrees(a) - 90 + 0, Image.BICUBIC); g.paste(q, (int(c + 66 * math.cos(a) - 13), int(c + 66 * math.sin(a) - 13)), q)
    ImageDraw.Draw(g).text((c, c), 'SPECIMEN', font=sans(13, True), fill=190, anchor='mm')
    g = g.rotate(rng.uniform(-14, 14), Image.BICUBIC); im.paste(Image.new('RGB', g.size, (92, 60, 140)), (x, y), g)

def fir(c):
    rng = random.Random(zlib.crc32(c['id'].encode())); im = Image.new('RGB', (W, H), (252, 252, 249)); d = ImageDraw.Draw(im); P = lambda x, y, t, b=False, z=22: d.text((x, y), t, font=sans(z, b), fill=(25, 25, 28))
    h, ink = c['hand'], INK[c['ink']]; w = lambda x, y, t: write(im, (x, y), t, h, ink, rng)
    P(28, 66, 'W.B.P. Form No. 27'); P(395, 100, 'FIRST INFORMATION REPORT', True, 30); P(28, 140, 'First Information of a cognizable crime reported under section 154 Cr. P. C. at P. S.')
    P(28, 178, '1.  Dist.'); P(300, 178, 'Sub-Divn.'); P(500, 178, 'P.S.'); P(760, 178, 'Year'); P(890, 178, 'FIR No.'); P(1050, 178, 'Date')
    for a, b in ((105, 295), (395, 495), (545, 755), (808, 885), (970, 1045), (1100, 1215)): dots(d, a, b, 200)
    w(110, 198, '24 Pgs (N)'); w(400, 198, 'BDN'); w(552, 198, c['station_written']);  w(808, 198, c.get('year_written', c['year'])); w(972, 198, c['case_no']); write(im, (1098, 198), c['date'], h, ink, rng, 30)
    P(28, 226, '2.  (i)  Act'); P(330, 226, 'Sections'); P(760, 226, '(ii)  Act'); P(945, 226, 'Sections'); dots(d, 150, 325, 248); dots(d, 425, 750, 248); dots(d, 850, 940, 248); dots(d, 1040, 1215, 248)
    w(170, 246, c.get('act', 'IPC')); write(im, (432, 246), '/'.join(c['sections']), h, ink, rng, c.get('small') or (HAND[h][1] if len(c['sections']) < 5 else int(HAND[h][1] * .72)))
    P(72, 262, '(iii)  Act'); P(330, 262, 'Sections'); P(640, 262, 'Other Acts & Sections'); dots(d, 170, 325, 284); dots(d, 425, 635, 284); dots(d, 870, 1215, 284)
    P(28, 312, '3.  (a)  General Diary Reference : Entry No.'); P(760, 312, 'Time'); dots(d, 485, 755, 334); dots(d, 820, 1215, 334); gd = rng.randint(200, 1900); w(520, 332, str(gd + 7 * (str(gd) == c['case_no']))); w(840, 332, f"{rng.randint(8, 21):02d}:{rng.choice(['05', '15', '30', '45'])} hrs")
    P(72, 350, '(b)  Occurrence of Offence : Day'); P(590, 350, 'Date'); P(850, 350, 'Time'); dots(d, 405, 585, 372); dots(d, 645, 845, 372); dots(d, 905, 1215, 372); w(420, 370, rng.choice(['Monday', 'Tuesday', 'Friday'])); w(660, 370, c['date'])
    P(72, 388, '(c)  Information Received Date'); P(850, 388, 'Time'); dots(d, 385, 845, 410); dots(d, 905, 1215, 410); w(420, 408, c['date'])
    P(28, 430, '4.  Type of Information : Written / Oral'); P(28, 474, '5.  Place of Occurrence : (a)  Direction and Distance from P.S.'); dots(d, 670, 1215, 496); w(690, 494, c['dist'])
    P(72, 514, '(a)  Address'); dots(d, 210, 1215, 536); dots(d, 100, 1215, 574); w(240, 534, c['place'])
    P(72, 600, '(b)  In case outside limit of this Police Station, then the name of P.S.'); dots(d, 780, 1215, 622)
    P(28, 660, '6.  Complainant / Informant :')
    for i, (k, v) in enumerate((('(a)  Name', c['complainant']), ("(b)  Father's / Husband's Name", c['father']), ('(c)  Date / Year of Birth', c['age']), ('(d)  Nationality', 'Indian'), ('(e)  Address', c['address']))):
        P(72, 698 + 40 * i, k); dots(d, 390, 1215, 720 + 40 * i); w(420, 717 + 40 * i, v)
    P(28, 912, '7.  Details of Known / Suspected / Unknown / Accused with full particulars'); P(72, 940, '(Attach separate sheet, if necessary)'); dots(d, 480, 1215, 962); dots(d, 72, 1215, 1000); w(490, 960, c['accused'])
    P(28, 1026, '8.  Reasons for delay in reporting by the Complainant / Informant'); dots(d, 700, 1215, 1048); dots(d, 72, 1215, 1086)
    P(28, 1112, '9.  Particulars of Properties stolen / involved ; (Attach separate sheet, if required)'); [dots(d, 72, 1215, y) for y in (1172, 1210)]; w(110, 1170, c['property'])
    P(28, 1236, '10.  Total value of Properties stolen / involved'); dots(d, 540, 1215, 1258); P(28, 1274, '11.  Inquest report / U.D. : Case No., if any'); dots(d, 500, 1215, 1296)
    P(28, 1312, '12.  FIR Contents : (Attach separate sheet, if required)'); w(640, 1332, 'Written complaint of the'); w(110, 1376, 'complainant is attached and treated as FIR.'); dots(d, 72, 1215, 1378)
    P(28, 1424, '13.  Action taken : Since the above report reveals commission of offence (s) u/s'); dots(d, 830, 1215, 1446); [dots(d, 72, 1215, y) for y in (1490, 1532)]
    w(842, 1444, '/'.join(c['sections'][:4])); r2 = '/'.join(c['sections'][4:]); w(110, 1488, (r2 + ' ' if r2 else '') + c.get('act', 'IPC'))
    P(72, 1560, 'registered the case and took up the investigation / directed'); dots(d, 690, 1215, 1582); w(710, 1580, c['io'])
    P(72, 1602, 'to take up the investigation / transferred to P.S.'); dots(d, 590, 900, 1624); P(905, 1602, 'on point of jurisdiction.'); P(72, 1640, 'FIR read over to the Complainant / Informant, admitted to be correctly recorded and a copy given free of cost.')
    P(690, 1760, 'Signature of the Officer-in-Charge, Police Station'); P(28, 1760, 'Signature / Thumb Impression of'); P(28, 1788, 'Complainant / Informant'); w(720, 1748, c['io'][3:]); w(60, 1745, c['complainant'].split()[0])
    P(690, 1800, 'Name :'); w(770, 1820, c['io']); stamp(im, 60, 20, c['station'], rng) if c.get('stamp', True) else None
    d.text((W / 2, H - 40), 'SPECIMEN FOR SOFTWARE TESTING. Every name and event is made up.' + c.get('tag', ''), font=sans(20, True), fill=(150, 40, 40), anchor='mm')
    return im

BOX = dict(top_sections=(424, 204, 756, 262), bottom_sections=(824, 1396, 1226, 1504), year=(800, 158, 890, 212), station=(540, 158, 757, 212))
def damage(im, kind, boxes, seed):
    rng = np.random.default_rng(seed); a = np.asarray(im).astype(float)
    for b in boxes:
        x0, y0, x1, y1 = BOX[b]; r = a[y0:y1, x0:x1]; h, w = r.shape[:2]
        if kind == 'blank': a[y0:y1, x0:x1] = np.array([250, 250, 247]) + rng.normal(0, 2, (h, w, 1))
        else:   # a water stain that really destroys the ink: no original pixel is reused
            up = lambda hh, ww: np.asarray(Image.fromarray((rng.random((hh, ww)) * 255).astype('uint8')).resize((w, h), Image.BICUBIC)).astype(float)[..., None] / 255
            blob = .45 * up(3, 7) + .3 * up(9, 26) + .25 * up(22, 70); new = np.array([196, 178, 150]) - (blob - .35) * np.array([150, 140, 120]) + rng.normal(0, 5, (h, w, 1)); yy, xx = np.mgrid[0:h, 0:w]
            m = np.clip(9 * (1 - ((xx / w * 2 - 1) ** 6 + (yy / h * 2 - 1) ** 6)) + 2 * (blob[..., 0] - .5), 0, 1)[..., None]; a[y0:y1, x0:x1] = r * (1 - m) + new * m
    return Image.fromarray(np.clip(a, 0, 255).astype('uint8'))
def finish(im, look, seed):
    rng = np.random.default_rng(seed); pr = random.Random(seed)
    if look == 'scan':
        im = im.rotate(pr.uniform(-.5, .5), Image.BICUBIC, fillcolor=(248, 248, 246)); a = np.asarray(im).astype(float) + rng.normal(0, 5, (im.height, im.width, 1))
    elif look == 'copy':    # photocopy of a photocopy
        g = np.asarray(im.convert('L').filter(ImageFilter.GaussianBlur(1.1))).astype(float); g = np.clip((g - 118) * 2.1, 0, 255); g[rng.random(g.shape) < .0012] = 40; a = np.repeat(g[..., None], 3, 2) + rng.normal(0, 6, (im.height, im.width, 1))
    else:                   # phone photo: tilt, uneven light, slight blur
        w, h = im.size; k = lambda v: pr.uniform(0, v); im = im.transform((w, h), Image.QUAD, (-k(.02) * w, -k(.012) * h, -k(.01) * w, h * (1 + k(.012)), w * (1 + k(.02)), h * (1 + k(.01)), w * (1 + k(.01)), -k(.01) * h), Image.BICUBIC, fillcolor=(96, 84, 70))
        yy, xx = np.mgrid[0:h, 0:w]; light = .74 + .3 * (xx / w * pr.uniform(.3, .8) + (1 - yy / h) * .4); a = np.asarray(im.filter(ImageFilter.GaussianBlur(.9))).astype(float) * light[..., None] * np.array([1, .975, .92]) + rng.normal(0, 5, (h, w, 1))
    return Image.fromarray(np.clip(a, 0, 255).astype('uint8'))

def order(o):
    w, h = 1240, 1754; im = Image.new('RGB', (w, h), (254, 254, 252)); d = ImageDraw.Draw(im); y = 90; K = (20, 20, 22)
    for t, z in ((o['court'], 27), ('Bidhannagar, North 24 Parganas', 23)): d.text((w / 2, y), t, font=serif(z, True), fill=K, anchor='mm'); y += 36
    y += 20; d.text((w / 2, y), 'ORDER ON BAIL AND RELEASE', font=serif(26, True), fill=K, anchor='mm'); d.line((430, y + 18, 810, y + 18), fill=K, width=2); y += 60
    def para(t, x=110, gap=20):
        nonlocal y; line = ''; f = serif(25)
        for word in t.split() + [None]:
            if word is None or f.getlength(line + ' ' + word) > w - x - 110: d.text((x, y), line, font=f, fill=K); y += 37; line = word or ''
            else: line = (line + ' ' + word).strip()
        y += gap
    sec = '/'.join(o['sections'])
    para(f"Bail Application No. {o['app']}", gap=0); para(f"Ref : {o['station']} P.S. Case No. {o['case_no']} of {o['year']} dated {o['date']}", gap=0); para(f"Under section(s) {sec} of the {o.get('act', 'Indian Penal Code')}"); para(f"State of West Bengal  versus  {o['accused']}"); para(f"Order dated {o['dated']}")
    para(f"The accused person, {o['accused']}, son of {o['father']}, has been produced from custody. Heard the learned advocate for the accused and the learned Assistant Public Prosecutor. Perused the case diary."); para('Considering the period of detention and the progress of the investigation, the prayer for bail is allowed.')
    s = {1: 'one surety', 2: 'two sureties'}[o['sureties']]
    para(f"The accused may be released on bail in connection with the above case, on furnishing a bond of Rs. {o['bond']:,}/- with {s} of like amount{' each' if o['sureties'] > 1 else ''}, one of whom must be local, to the satisfaction of this Court, subject to the following conditions :" if o['sureties'] > 1 else f"The accused may be released on bail in connection with the above case, on furnishing a bond of Rs. {o['bond']:,}/- with {s} of like amount, to the satisfaction of this Court, subject to the following conditions :")
    for i, c in enumerate(o['conditions'], 1): para(f'{i}.  {c}', 160, 4)
    y += 16; para('Issue release order to the Superintendent of the Correctional Home accordingly, if the accused is not wanted in any other case.')
    d.text((w - 420, y + 70), 'Sd/-  (Specimen)', font=serif(25), fill=K); d.text((w - 420, y + 106), 'Judicial Magistrate', font=serif(25), fill=K)
    d.text((w / 2, h - 50), 'SPECIMEN FOR SOFTWARE TESTING. Every name and event is made up.', font=sans(20, True), fill=(150, 40, 40), anchor='mm')
    return im

COND = ['The accused shall appear before the Investigating Officer once a week.', 'The accused shall not leave the district without permission of this Court.', 'The accused shall not contact or threaten any witness.', 'The accused shall attend every date fixed by this Court.']
def case(id, station, written, year, no, date, sections, hand, ink, look, people, place, prop, title, about, order=None, **k):
    comp, father, acc, afather, io = people
    c = dict(id=id, title=title, about=about, station=station, station_written=written, year=year, case_no=no, date=date, sections=sections, hand=hand, ink=ink, look=look, complainant=comp, father=father, accused=acc, afather=afather, io=io,
             place=place, dist='About 2 km, east', age='41 years', address='Flat 3, Block C, Specimen Lane', property=prop, **k)
    o = dict(court='IN THE COURT OF THE JUDICIAL MAGISTRATE, SPECIMEN COURT', app=f'{int(no) + 611}/{year}', station=station, case_no=no, year=year, date=date, sections=sections, accused=acc, father=afather, dated=f"{(int(date[:2]) + 9) % 27 + 1:02d}/{int(date[3:5]) + 1:02d}/{year}", bond=10000, sureties=1, conditions=COND[:3], look='scan'); o.update(order or {}); c['order'] = o
    return c
CASES = [
 case('case1', 'Lake Town', 'Lake Town', '2019', '214', '12/03/19', ['379', '411', '34'], 'bradley', 'blue', 'scan', ('Ananda Specimen', 'Bimal Specimen', 'Rafiq Example', 'Karim Example', 'SI T. Sample'), 'Near Specimen Market', 'One mobile phone, one purse', 'A section left out', 'The bail order leaves out one of the offences in the police report.', dict(sections=['379', '34'])),
 case('case2', 'Baguiati', 'Baguiati', '2018', '87', '05/02/18', ['279', '338', '427'], 'noteworthy', 'black', 'scan', ('Mitali Specimen', 'Arun Specimen', 'Joseph Example', 'Peter Example', 'SI A. Sample'), 'Specimen Road crossing', 'Damage to one motorcycle', 'Everything matches', 'The two papers agree, so only the bond is left.', dict(bond=5000)),
 case('case3', 'Electronics Complex', 'EC', '2020', '163', '21/08/20', ['420', '406', '120B'], 'chancery', 'blue', 'photo', ('Sourav Specimen', 'Dipak Specimen', 'Vikram Example', 'Mohan Example', 'SI R. Sample'), 'Specimen Tower, Sector V', 'Rs. 48,000 paid online', 'Wrong FIR number', 'Two digits are swapped in the FIR number on the order.', dict(case_no='136', sureties=2, bond=20000)),
 case('case4', 'Bidhannagar South', 'BDN(S)', '2019', '58', '17/06/19', ['341', '323', '506', '34'], 'bradley', 'black', 'scan', ('Farida Specimen', 'Salim Specimen', 'Gopal Example', 'Hari Example', 'ASI P. Sample'), 'CK Block, Specimen Park', 'Nil', 'Water damage', 'Water has destroyed the offence numbers in both places.', harm=('smudge', ['top_sections', 'bottom_sections'])),
 case('case5', 'Rajarhat', 'Rajarhat', '2017', '302', '29/11/17', ['380', '457'], 'savoye', 'blue', 'copy', ('Lakshmi Specimen', 'Ratan Specimen', 'Imran Example', 'Yusuf Example', 'SI K. Sample'), 'Specimen Pally, House 12', 'Gold chain, cash Rs. 9,000', 'Year left blank', 'The officer never filled in the year.', year_written=''),
 case('case6', 'Airport', 'Airport', '2018', '119', '08/09/18', ['420', '467', '468', '471', '120B', '34'], 'noteworthy', 'blue', 'photo', ('Ritu Specimen', 'Ashok Specimen', 'Suresh Example', 'Ramesh Example', 'SI D. Sample'), 'Specimen Travels, Gate 2', 'Forged tickets, 6 nos.', 'Six offences, one missing', 'A long list where the order drops 471.', dict(sections=['420', '467', '468', '120B', '34'], bond=25000, sureties=2)),
]
if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), 'samples'); os.makedirs(out, exist_ok=True); meta = []
    for c in CASES:
        seed = zlib.crc32(c['id'].encode()); im = fir(c)
        if c.get('harm'): im = damage(im, *c['harm'], seed)
        finish(im, c['look'], seed).save(f"{out}/{c['id']}_fir.jpg", quality=90); finish(order(c['order']), c['order']['look'], seed + 1).save(f"{out}/{c['id']}_order.jpg", quality=90)
        hidden = {b.split('_')[-1] for b in c.get('harm', (0, []))[1]} | ({'year'} if c.get('year_written') == '' else set()); o = c['order']
        meta.append(dict(id=c['id'], title=c['title'], about=c['about'], fir=f"{c['id']}_fir.jpg", order=f"{c['id']}_order.jpg", fault='miss' if set(c['sections']) - set(o['sections']) else 'number' if c['case_no'] != o['case_no'] else None,
                         truth=dict(fir={k: None if k in hidden else c[k] for k in ('station', 'year', 'case_no', 'sections')}, written={k: c[k] for k in ('station', 'year', 'case_no', 'sections')}, order={k: o[k] for k in ('station', 'year', 'case_no', 'sections', 'bond', 'sureties', 'conditions')})))
    json.dump(meta, open(f'{out}/cases.json', 'w'), indent=1); print(len(meta), 'cases')
