"""Cut a photo of handwriting into text-line strips (no model)."""
import numpy as np
from PIL import Image, ImageFilter
def cut(im, max_lines=24):
    g0 = im.convert('L'); s = 900 / g0.width; g = g0.resize((900, max(1, int(g0.height * s))))
    a = np.asarray(g, float); bg = np.asarray(g.filter(ImageFilter.MedianFilter(5)).filter(ImageFilter.GaussianBlur(18)), float)
    ink = (a < bg * .82)
    for y in range(ink.shape[0]):                       # drop ruled lines: rows where ink forms very long runs
        r = ink[y]; d = np.flatnonzero(np.diff(np.r_[0, r.astype(int), 0])); runs = d[1::2] - d[::2]
        for st, ln in zip(d[::2], runs):
            if ln > 140: r[st:st+ln] = False
    p = ink[:, 20:-20].sum(1).astype(float); k = np.ones(5) / 5; p = np.convolve(p, k, 'same')
    on = p > 3; bands = []; y = 0; H = len(on)
    while y < H:
        if on[y]:
            e = y
            while e < H and on[e]: e += 1
            if p[y:e].sum() > 120: bands.append([y, e])
            y = e
        else: y += 1
    if not bands: return [im]
    med = np.median([b - a for a, b in bands]); out = [bands[0]]
    for b in bands[1:]:                                  # join fraction parts and dots: tiny gap, or one side too thin
        l = out[-1]; gap = b[0] - l[1]
        if gap < .22 * med and (l[1] - l[0] < .75 * med or b[1] - b[0] < .75 * med): l[1] = b[1]
        else: out.append(b)
    pad = max(8, .3 * med); return [im.crop((0, int(max(0, a - pad) / s), im.width, int(min(H, b + pad) / s))) for a, b in out][:max_lines]
if __name__ == '__main__':
    import sys
    for p in sys.argv[2:]:
        c = cut(Image.open(p).convert('RGB')); w = 600; c = [x.resize((w, max(1, x.height * w // x.width))) for x in c]
        m = Image.new('RGB', (w, sum(x.height + 6 for x in c)), 'red'); y = 0
        for x in c: m.paste(x, (0, y)); y += x.height + 6
        n = p.split('/')[-1]; m.save(f'{sys.argv[1]}/{n}'); print(n, len(c))
