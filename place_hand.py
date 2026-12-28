"""Places a person's real handwriting, photographed on plain paper, onto the blank report forms.
Each line is cut out of the photo by its own pen strokes and multiplied onto the form, so the pen marks stay as photographed. Nothing is redrawn.
usage: place_hand.py [forms_dir]   (reads photos/N.jpg and blank/handNN.png, writes handNN_fir.jpg)"""
import sys, os, json, zlib
import numpy as np
from PIL import Image
from scipy import ndimage as N
import make_samples as M, make_forms as B
# middle of every written line in each photo, as a fraction of the photo height, read off by eye
MID = {1: (2000, [235, 360, 482, 620, 785, 925, 1125, 1270, 1440, 1605, 1785]), 2: (1600, [155, 300, 433, 550, 715, 870, 1075, 1240]), 3: (1600, [285, 445, 568, 685, 862, 1020, 1195, 1350]),
       4: (2000, [420, 595, 735, 890, 1100, 1285, 1480, 1680]), 5: (1600, [278, 400, 512, 637, 820, 1005, 1170, 1325]), 6: (2000, [300, 440, 605, 735, 920, 1110, 1310, 1500, 1695]), 7: (1600, [195, 328, 437, 565, 725, 870, 1060, 1230]),
       8: (1600, [195, 330, 430, 545, 690, 845, 1025, 1180]), 9: (1600, [280, 440, 575, 735, 880, 1040, 1215]), 10: (1600, [255, 420, 535, 665, 850, 990, 1180, 1325])}
# where each item goes on the form: left edge, right edge, baseline, tallest it may be
SLOT = {'police station': [(552, 752, 200, 40)], 'year': [(806, 886, 200, 34)], 'FIR number': [(972, 1044, 200, 36)], 'date': [(1098, 1216, 200, 34), (660, 840, 372, 36), (420, 640, 410, 36)], 'sections': [(430, 748, 248, 42)],
        'sections again': [(838, 1212, 1446, 44)], 'complainant': [(420, 760, 720, 44)], 'accused': [(490, 830, 962, 44)], 'district': [(112, 292, 200, 38)], 'sub-division': [(398, 494, 200, 34)], 'act': [(180, 300, 248, 36)], 'corrected': [(430, 634, 286, 34)]}
def cut(path, h0, mids):
    im = Image.open(path).convert('L'); a = np.asarray(im).astype(float); k = im.height / h0; mids = np.array(mids) * k
    bg = N.gaussian_filter(N.maximum_filter(N.gaussian_filter(a, 2), int(55 * k)), 40 * k); t = np.clip(a / np.maximum(bg, 1), 0, 1)      # 1 = paper, 0 = ink
    hard = t < .62; lab, n = N.label(N.binary_dilation(hard, iterations=2)); out = [np.zeros(a.shape, bool) for _ in mids]
    for i, s in enumerate(N.find_objects(lab), 1):
        m = lab[s] == i; hgt = s[0].stop - s[0].start
        if (m & hard[s]).sum() < 45 * k * k: continue        # specks on the paper
        out[int(np.argmin(abs(mids - (s[0].start + s[0].stop) / 2)))][s] |= m
    res = []
    for m in out:
        y, x = np.where(m); b = (slice(y.min() - 3, y.max() + 4), slice(max(x.min() - 3, 0), x.max() + 4)); soft = N.binary_dilation(m[b], iterations=2)
        p = np.where(soft, t[b], 1.0); p = np.clip((p - .18) / (.84 - .18), 0, 1); res.append(p)
    return res
def body(p):
    """Height of the ordinary letters or digits, ignoring long strokes such as slashes."""
    lab, n = N.label(p < .5); h = [s[0].stop - s[0].start for s in N.find_objects(lab)]; return float(np.median([x for x in h if x > .35 * max(h)]))
def put(form, p, slot, ink):
    x0, x1, base, tall = slot; h, w = p.shape; z = min((x1 - x0) / w, tall / body(p) * .72, 1); q = Image.fromarray((p * 255).astype('uint8')).resize((max(1, round(w * z)), max(1, round(h * z))), Image.LANCZOS); q = np.asarray(q).astype(float) / 255
    rows = np.where((q < .5).sum(1) > .15 * (q < .5).sum(1).max())[0]; y = int(base - 2 - rows.max() * .97); y = min(y, base + 12 - q.shape[0]) if q.shape[0] > tall * 1.6 else y; r = form[y:y + q.shape[0], x0:x0 + q.shape[1]]; q = q[:r.shape[0], :r.shape[1], None]; r[:] = r * q + np.array(ink) * (1 - q)
if __name__ == '__main__':
    d = sys.argv[1] if len(sys.argv) > 1 else os.path.join(M.os.path.dirname(os.path.abspath(__file__)), 'forms'); extra = None
    for n, row in enumerate(B.ROWS, 1):
        names = [k for k, _ in B.lines(n, row)]
        if n == 6: names.insert(5, 'corrected')              # the crossed-out line stays in its place and the corrected one goes just below it
        parts = dict(zip(names, cut(f'{d}/photos/{n}.jpg', *MID[n]))); assert len(MID[n][1]) == len(names), n
        if n == 1: extra = {k: parts[k] for k in ('district', 'sub-division', 'act')}
        form = np.asarray(Image.open(f'{d}/blank/hand{n:02d}.png').convert('RGB')).astype(float).copy(); ink = M.INK['blue' if n % 2 else 'black']
        for k, p in {**extra, **parts}.items():
            for s in SLOT[k]: put(form, p, s, ink)
        M.finish(Image.fromarray(np.clip(form, 0, 255).astype('uint8')), ['photo', 'copy', 'scan'][n % 3], zlib.crc32(f'hand{n}'.encode())).save(f'{d}/hand{n:02d}_fir.jpg', quality=92)
    print('10 forms')
