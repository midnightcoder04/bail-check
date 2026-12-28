"""FIR pipeline: combine Patram's two readings of the law sections, snap to real IPC sections, and mark each field accept / check / unreadable."""
import re, collections, difflib
import json, math, os
import gonogo as G
PRIOR = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'section_prior.json')))
LAM = .12
def lp(x): return LAM * math.log((PRIOR['counts'].get(x, 0) + .3) / PRIOR['n'])
SUFFIX = {'29':'A','52':'A','102':'','108':'A','109':'','114':'A','117':'A','120':'AB','121':'A','122':'','124':'A','130':'','138':'A','140':'','153':'AB','166':'AB','171':'ABCDEFGHI','174':'A','188':'','195':'A','201':'','212':'','216':'AB','225':'AB','228':'A','229':'A','236':'','263':'A','267':'','289':'','292':'A','294':'A','295':'A','298':'A','304':'AB','311':'','326':'AB','335':'','354':'ABCD','363':'A','364':'A','366':'AB','370':'A','376':'ABCDE','402':'','438':'','458':'','459':'','460':'','462':'AB','477':'A','489':'ABCDE','498':'A','505':'AB','509':'','510':'','511':''}
REPEALED = {'13','15','16','18','56','58','59','61','62','161','162','163','164','165','478','480'}
def valid(s):
    m = re.fullmatch(r'(\d{1,3})([A-I]?)', s)
    if not m or not 1 <= int(m[1]) <= 511 or m[1] in REPEALED: return False
    return not m[2] or m[2] in SUFFIX.get(m[1], '')
def span(text, where):
    """The sections part of a copied strip."""
    t = re.sub(r'</?[a-z][^<>]*>|[_…]+|\.{2,}', ' ', str(text or ''))
    if where == 'top':
        m = re.search(r'2\.?\s*\(?i\)?\s*\.?\s*Act(.*?)(?:General\s+D|\n\s*3\s*[.(]|Occurrence|$)', t, re.S | re.I)
        return m[1] if m else ''
    m = re.search(r'offence.{0,8}?u\s*[/\\|]?\s*[s\'’]+l?\s*[:.]?(.*?)(?:regist|investig|directed|$)', t, re.S | re.I)
    return m[1] if m else ''
def seq(text):
    """Ordered section numbers, with the usual handwriting slips for 120B repaired."""
    t = str(text if not isinstance(text, list) else '/'.join(map(str, text))).upper()
    t = re.sub(r'(\d)\s?\(\s?([A-I])\s?\)', r'\1\2', t); t = re.sub(r'\b(19|20)\d\d\b', ' ', t)
    t = re.sub(r'\b12[0O]\s?/?\s?[38B]\b|\b12[0O]\s+[BP]\b', '120B', t); t = re.sub(r'\b49[8B]\s?[A4]\b', '498A', t)
    t = re.sub(r'(\d)\s?([/|\\,\-])\s?(?=\d)', r'\1/', t)
    t = re.sub(r'(?<![\d/])[\s/]*\b[19IJLTGOSFD]\s?\.?\s?[PF]\s?\.?\s?[CLEG6](?![A-Z0-9])\.?', ' IPC ', t)
    t = re.sub(r'(\d{2,3})[1IL|]?\s?[1IJLTG]?\s?\.?\s?[PR]\s?\.?\s?[CLE]\b', r'\1 IPC', t)
    t = re.split(r'\bR\s?/\s?W\b|\bAND\b|&|\bACT\b', t)[0] if re.search(r'\d', re.split(r'\bR\s?/\s?W\b|\bAND\b|&|\bACT\b', t)[0]) else t
    t = re.sub(r'\((?:I{1,3}|[1L]{1,2}|FIR)\)', ' ', t); out = []
    for n, s in re.findall(r'(?<![\dA-Z])(\d{1,3})\s?([A-I](?![A-Z]))?', t):
        x = n + (s or '')
        if x not in out and int(n) > 9: out.append(x)
    return out[:16]
def fuse(reads):
    """reads: list of (weight, sequence). Aligns every reading to the strongest one and votes per position."""
    reads = [(w, s) for w, s in reads if s]
    if not reads: return [], 0, 0
    score = lambda s: sum(w * difflib.SequenceMatcher(None, s, r).ratio() for w, r in reads) - .6 * sum(not valid(x) for x in s)
    base = max((s for _, s in reads), key=score); votes = [collections.Counter() for _ in base]; extra = collections.Counter(); tot = sum(w for w, _ in reads)
    for w, r in reads:
        for tag, a, b, c, d in difflib.SequenceMatcher(None, base, r, autojunk=False).get_opcodes():
            if tag == 'equal' or (tag == 'replace' and b - a == d - c):
                for k in range(b - a): votes[a + k][r[c + k]] += w
            elif tag in ('insert', 'replace'):
                for x in r[c:d]: extra[x] += w
    out, agree = [], []
    for v, x in zip(votes, base):
        best = max(v, key=lambda y: (v[y] / tot + lp(y) - (2 if not valid(y) else 0), y == x))
        if valid(best): out.append(best); agree.append(v[best] / tot)
        else: agree.append(0)
    for x, w in extra.items():
        if w > tot / 2 and valid(x) and x not in out: out.append(x); agree.append(w / tot)
    return out, min(agree, default=0), tot

# ---------- station ----------
ALIAS = {'Airport': ['airport', 'airportpolicestation'], 'Baguiati': ['baguiati', 'baguiatipolicestation', 'baguihati'], 'Bidhannagar North': ['bdnn', 'bdnnorth', 'northbdn', 'bidhannagarnorth', 'northbidhannagar', 'north'],
         'Bidhannagar South': ['bdns', 'bdnsouth', 'southbdn', 'bidhannagarsouth', 'southbidhannagar', 'south'], 'Cyber-Crime': ['cybercrime', 'cyber', 'cybercrimeps'], 'Eco Park': ['ecopark'],
         'Electronics Complex': ['ec', 'electronicscomplex'], 'Lake Town': ['laketown'], 'NSCBI Airport': ['nscbiairport', 'nscbi', 'netajisubhas'], 'Rajarhat': ['rajarhat'], 'Women': ['women', 'bdnwomen', 'womenps', 'bidhannagarwomen']}
def match(written, floor=.72):
    w = re.sub(r'(policestation|policecommissionerate|police|station|commissionerate|ps)$', '', re.sub(r'[^a-z]', '', str(written or '').lower()))
    if len(w) < 2: return None, 0
    best = max(((difflib.SequenceMatcher(None, w, a).ratio(), k) for k, v in ALIAS.items() for a in v)); s, k = best
    for word, st in (('women', 'Women'), ('south', 'Bidhannagar South'), ('nscbi', 'NSCBI Airport'), ('cyber', 'Cyber-Crime')):
        if word in w: return st, .95
    return (k, s) if s >= floor and (len(w) > 3 or s == 1) else (None, 0)
def ps_span(text):
    m = re.search(r'P\s?\.?\s?S\s?\.?(.{2,60}?)Year', re.sub(r'</?[a-z][^<>]*>|[_…]+|\.{2,}', ' ', str(text or '')), re.S)
    return m[1] if m else None
def station(pick2, pick, stamp, extra=()):
    """pick2/pick: parsed answers; stamp: words on the round stamp. Returns station, share of votes."""
    v = collections.Counter(); names = {k.lower(): k for k in ALIAS}
    def add(k, w):
        if k: v[k] += w
    k, s = match(pick2.get('written')); add(k, 1.2 * s); add(names.get(str(pick2.get('station')).lower()), .4)
    k, s = match(stamp.get('stamp')); add(k, 1.3 * s if k in ('Bidhannagar South', 'Women', 'Airport', 'NSCBI Airport', 'Electronics Complex', 'Cyber-Crime') else 1.0 * s)
    w = .3 if pick.get('written') == 'BDN(N)' else .8                       # this prompt tended to repeat its own example
    add(names.get(str(pick.get('station')).lower()), w)
    for e in extra: k, q = match(e); add(k, .7 * q)
    if not v: return None, 0
    b = max(v, key=v.get); return b, v[b] / max(2.0, sum(v.values()))
