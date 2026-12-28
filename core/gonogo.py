"""Go/no-go: Patram 1.5 vs Tesseract vs GLM-OCR on identical full images.
usage: gonogo.py {sample_fir|sample_math|tess|glm|patram|score}   env: N (images per set), OUT"""
import sys, os, re, json, time, random, difflib, html, collections, urllib.request, urllib.parse
OUT = os.environ.get('OUT', '/kaggle/working/run'); N = int(os.environ.get('N', '2')); SEED = 2026; SPLIT = os.environ.get('SPLIT', 'gonogo')
PATRAM = ('bharatgenai/Patram1.5-7B', '02bef1fe7f87ee19288aacca852a7314567e3d96')
GLM = ('zai-org/GLM-OCR', '2e85a62840ccac27daa451df36c736c4636b8628')
QWEN = ('Qwen/Qwen3.5-4B', '851bf6e806efd8d0a36b00ddf55e13ccb7b8cd0a')
FERMAT = ('ai4bharat/FERMAT', '80ff9934c38615bb8d3a33c24252db02e21774f0')
FIR_RAW = 'https://raw.githubusercontent.com/LegalDocumentProcessing/FIR_Dataset_ICDAR2023/cbaceec3b584e8f3ab7c6ab96e5b68eeef8a2235/'
MAXSIDE = 2048
COPY = ('Transcribe all the text in this image exactly as written, line by line. Do not correct, complete or '
        'solve anything, even if it contains mistakes. Output only the transcription.')
FIRQ = ('This is a First Information Report. Return only JSON with keys "station" (police station), "year", '
        '"statutes" (law sections exactly as written). Use null for anything you cannot read.')
GLMQ = '请按下列JSON格式输出图中信息:\n{"police_station": "", "year": "", "act_and_sections": ""}'

STRICT = ('This is a photo of a student\'s handwritten answer. It may contain wrong numbers, signs, units or steps on purpose. '
          'Copy every symbol exactly as the student wrote it, line by line, even when the mathematics is wrong. '
          'Never replace a number with the correct one. Write [?] for any symbol you cannot read. Output only the copy.')
JUDGE = ('This is a photo of a question and a student\'s handwritten answer. Is there a mistake in the answer? '
         'Return only JSON: {"has_error": true or false, "wrong_line": "the first wrong line exactly as written, or null"}')
TOPQ = ('This is the top of a police First Information Report. Return only JSON with keys "station" (written after P.S.), "year" '
        '(written after Year) and "statutes" (every act and section number in item 2, exactly as written). Use null for anything unreadable.')
ACTQ = ('Read only the handwriting after "commission of offence (s) u/s" in item 13. Return only JSON: {"statutes": "exactly as written, or null if unreadable"}')
GTOP = GLMQ; GACT = '请按下列JSON格式输出图中信息:\n{"offence_sections_us": ""}'
STATIONS = ['Airport', 'Baguiati', 'Bidhannagar North', 'Bidhannagar South', 'Cyber-Crime', 'Eco Park', 'Electronics Complex', 'Lake Town', 'NSCBI Airport', 'Rajarhat', 'Women']
PICKQ = ('This is the top of a police First Information Report. Look only at the handwriting after "P.S." in item 1. Which police station is it? It may be '
         'abbreviated, for example EC for Electronics Complex or BDN(N) for Bidhannagar North. Choose one from this list: ' + ', '.join(STATIONS) +
         '. If the handwriting does not match any of them, answer "not readable". Return only JSON: {"written": "the handwriting exactly as written", "station": "your choice"}')
CODES = ('BDN(S) or South = Bidhannagar South; BDN(N) or North = Bidhannagar North; EC = Electronics Complex; Cyber = Cyber-Crime; Airport = Airport; NSCBI = NSCBI Airport; '
         'Baguiati = Baguiati; Lake Town = Lake Town; Eco Park = Eco Park; Women = Women; Rajarhat = Rajarhat')
PICK2 = ('This is item 1 of a police First Information Report. Read only the handwriting between "P.S." and "Year", then match it to this list: ' + CODES +
         '. Look carefully at any letter in brackets. If nothing matches, use null. Return only JSON: {"written": "exactly as written", "station": "full name from the list, or null"}')
STAMP = ('There may be a round police stamp on this page. Read the station name written around its edge. Return only JSON: {"stamp": "the words exactly as printed, or null if there is no readable stamp"}')
SECT = ('Read only the handwritten section numbers in item 2 (after "Act" and "Sections"). They are Indian Penal Code sections separated by "/", such as three-digit numbers, sometimes with a capital letter. '
        'Return only JSON: {"statutes": "exactly as written, or null if unreadable"}')
IDK = ' If the space is blank or the writing cannot be read, answer "I don\'t know". Do not guess. Answer with the value only.'
ASK = {'station': 'In item 1 of this police report, which police station is handwritten after "P.S."?' + IDK,
       'year': 'In item 1 of this police report, which year is handwritten after "Year"?' + IDK,
       'sections': 'In item 2 of this police report, which section numbers are handwritten after "Sections"?' + IDK}
FULL, TOP, ACT, LINES = (0, 1), (0, .24), (.62, .84), 'lines'
TOPZ, ACTZ, STZ = (.05, .2, 3), (.66, .82, 3), (0, .22, 3)
# task: (vertical crop, prompt, token limit). Crops are the same for both models and are enlarged 2x.
OCR = 'Text Recognition:'
TASKS = {
 'glm': {'fir': {'topcopy': (TOP, OCR, 500), 'actcopy': (ACT, OCR, 500), 'action': (ACT, GACT, 120), 'copy': (FULL, OCR, 1536), 'topz': (TOPZ, GACT, 120), 'actz': (ACTZ, GACT, 120)},
         'math': {'copy': (FULL, OCR, 1536), 'lines': (LINES, OCR, 200)}},
 'patram': {'fir': {'topcopy': (TOP, COPY, 500), 'actcopy': (ACT, COPY, 500), 'top': (TOP, TOPQ, 200), 'action': (ACT, ACTQ, 120), 'pick': (TOP, PICKQ, 80),
                    'extract': (FULL, FIRQ, 200), 'copy': (FULL, COPY, 1536),
                    'topz': (TOPZ, SECT, 120), 'actz': (ACTZ, ACTQ, 120), 'pick2': (TOPZ, PICK2, 80), 'stamp': (STZ, STAMP, 80)},
            'math': {'strict': (FULL, STRICT, 1536), 'copy': (FULL, COPY, 1536), 'lines': (LINES, COPY, 200), 'judge': (FULL, JUDGE, 200)}}}

TASKS['patram']['fir'].update({'ask_station': (TOP, ASK['station'], 60), 'ask_year': (TOP, ASK['year'], 60), 'ask_sections': (TOP, ASK['sections'], 60)})  # direct questions that allow "I don't know"
TASKS['qwen'] = TASKS['patram4'] = TASKS['patram8'] = TASKS['patram']  # same prompts and crops; patram4/8 = compressed to 4 or 8 bits
_only = os.environ.get('TASKS')  # e.g. TASKS=topz,actz
if _only: TASKS = {m: {k: {t: v for t, v in d.items() if t in _only.split(',')} for k, d in sets.items()} for m, sets in TASKS.items()}

# ---------- scoring helpers ----------
def window_dist(gold, text):
    """Fewest edits turning gold into some substring of text."""
    prev = [0] * (len(text) + 1)
    for i, g in enumerate(gold, 1):
        cur = [i] + [0] * len(text)
        for j, t in enumerate(text, 1):
            cur[j] = min(prev[j] + 1, cur[j-1] + 1, prev[j-1] + (g != t))
        prev = cur
    return min(prev)
def wcer(gold, text): return min(1.0, window_dist(gold, text) / max(1, len(gold)))
def norm(s): return re.sub(r'[^a-z0-9]', '', html.unescape(html.unescape(str(s or ''))).lower())
def sections(s):
    s = re.sub(r'(\d)\s?\(([A-H])\)', r'\1\2', html.unescape(html.unescape(str(s or ''))).upper())
    out = set()
    for num, suf in re.findall(r'(?<![\dA-Z])(\d{1,3})\s?([A-H](?![A-Z]))?', re.sub(r'\b(19|20)\d\d\b', ' ', s)):
        out.add(num + suf)
    return out
def mnorm(s):
    s = html.unescape(re.sub(r'</?[a-zA-Z][^<>]*>', '', str(s or '')))
    s = re.sub(r'\\textcolor\s*\{[a-z]+\}', '', s)
    for _ in range(3): s = re.sub(r'\\[dt]?frac\s*\{([^{}]*)\}\s*\{([^{}]*)\}', r'\1/\2', s)
    for a, b in {'\\times': 'x', '×': 'x', '\\div': '÷', '\\cdot': '.', '−': '-', '–': '-', '\\left': '', '\\right': '',
                 '\\therefore': '', '∴': '', '\\sqrt': '√', '²': '^2', '³': '^3', '\\pi': 'π'}.items(): s = s.replace(a, b)
    s = re.sub(r'\\[\[\]()]', '', s); s = re.sub(r'\\(text|mathrm|mathbf|quad|qquad|begin|end|boxed)\b', '', s)
    return re.sub(r'[\s${}\\*&,:;#]', '', s).lower()
def lines(s): return [l for l in re.split(r'\n|\\\\', str(s or '')) if len(mnorm(l)) >= 3]
def planted(orig, pert):
    o, p = lines(orig), lines(pert); pairs = []
    for tag, a, b, c, d in difflib.SequenceMatcher(None, [mnorm(x) for x in o], [mnorm(x) for x in p], autojunk=False).get_opcodes():
        if tag == 'replace':
            for k in range(min(b - a, d - c)): pairs.append((mnorm(o[a+k]), mnorm(p[c+k])))
    return pairs
def survival(orig, pert, pred):
    """First changed line: kept as written, silently fixed, tie, or unread (>30% edits from both)."""
    ps = planted(orig, pert)
    if not ps: return 'no_line_pair'
    t = mnorm(pred); o, p = ps[0]; do, dp = window_dist(o, t), window_dist(p, t)
    if min(do / len(o), dp / len(p)) > .3: return 'unread'
    return 'kept' if dp < do else 'fixed' if do < dp else 'tie'
def parse_json(s):
    m = re.search(r'\{.*\}', s or '', re.S)
    try: d = json.loads(m.group(0)); return {{'police_station': 'station', 'act_and_sections': 'statutes', 'offence_sections_us': 'statutes'}.get(k, k): v for k, v in d.items()} if isinstance(d, dict) else {}
    except Exception: return {}

# ---------- data ----------
def save_img(im, name):
    im = im.convert('RGB'); im.thumbnail((MAXSIDE, MAXSIDE)); p = f'{OUT}/images/{name}.png'; im.save(p); return p
def sample_fir():
    from PIL import Image; import io
    rows = json.load(urllib.request.urlopen(FIR_RAW + 'FIR_details.json', timeout=60))
    by = collections.defaultdict(lambda: collections.defaultdict(list))
    for r in rows: by[r['image_name']][r['category_id']].append(r['text'].strip())
    sexual = {'292','293','294','354','366','370','372','373','375','376','377','493','497','509','66E','67'}
    def ok(g):
        t = ' '.join(g[2]).upper()
        return all(k in g for k in (0, 1, 2)) and not re.search('POCSO|SEXUAL|IMMORAL|PROTECTION OF CHILD', t) \
            and not any(s in sexual or re.match(r'(354|376)[A-H]?$', s) for s in sections(t)) and sections(t)
    def trusted(k):  # labels of files whose name lacks the year were attached to the wrong image; decided from file names only
        fam = re.split(r'[\s_-]*PS', k, maxsplit=1)[0].lower().replace(' ', ''); y = re.search(r'-(20\d\d)-', k) or re.search(r'-(\d\d)(?:\(\d\))?__', k)
        return bool(y) and all('20' + y[1][-2:] == t for t in by[k][1]) and all(t.lower().replace(' ', '') == fam for t in by[k][0])
    st = collections.defaultdict(list)
    for k in sorted(by):
        if ok(by[k]): st[by[k][0][0]].append(k)
    rng = random.Random(SEED); [rng.shuffle(v) for v in st.values()]; pick = []
    while len(pick) < 20:
        for s in sorted(st):
            if st[s] and len(pick) < 20: pick.append(st[s].pop())
    rng.shuffle(pick); rest = sorted(k for v in st.values() for k in v if trusted(k)); random.Random(SEED + 1).shuffle(rest)
    pick = {'gonogo': pick, 'dev': rest[:55], 'test': [k for k in rest[55:] if not k.upper().startswith('WOMEN') and not any('POSCO' in t.upper() for t in by[k][2])]}[SPLIT]; items = []
    print('split', SPLIT, 'available', len(pick), collections.Counter(by[k][0][0].strip() for k in pick))
    for i, k in enumerate(pick[:N]):
        im = Image.open(io.BytesIO(urllib.request.urlopen(FIR_RAW + 'FIR_images_v1/' + urllib.parse.quote(k), timeout=60).read()))
        items.append(dict(id=f'fir{i:02d}', set='fir', source=k, path=save_img(im, f'fir{i:02d}'), size=im.size,
                          gold={'station': by[k][0], 'year': by[k][1], 'statutes': by[k][2]}))
    json.dump(items, open(f'{OUT}/fir.json', 'w'), indent=1); print('fir', len(items), 'eligible', sum(map(len, st.values())) + 20)
def split_math(pool, used):
    """dev / test share no question with each other or with go/no-go; both keep the pool's error rate roughly balanced 2:1."""
    key = lambda r: mnorm(r['orig_q']); seen = {key(r) for r in used}; groups = collections.defaultdict(list)
    for r in pool:
        if key(r) not in seen: groups[key(r)].append(r)
    ks = sorted(groups); random.Random(SEED + 1).shuffle(ks); out = {'dev': [], 'test': []}; size = {'dev': (40, 20), 'test': (134, 66)}
    for k in ks:
        for name in ('dev', 'test'):
            got = collections.Counter(bool(r['has_error']) for r in out[name]); need = {True: size[name][0], False: size[name][1]}
            take = [r for e in (True, False) for r in [x for x in groups[k] if bool(x['has_error']) == e][:1] if got[e] < need[e]]
            if take: out[name] += take; break
    for v in out.values(): random.Random(SEED + 2).shuffle(v)
    return out
def sample_math():
    from PIL import Image; import io; import pyarrow.parquet as pq; from huggingface_hub import HfFileSystem
    fs = HfFileSystem(token=os.environ['HF_TOKEN']); root = f'datasets/{FERMAT[0]}@{FERMAT[1]}/data/'; meta = []
    for f in range(10):
        pf = pq.ParquetFile(fs.open(root + f'train-{f:05d}-of-00010.parquet'))
        for g in range(pf.num_row_groups):
            for j, r in enumerate(pf.read_row_group(g, columns=[c for c in pf.schema_arrow.names if c != 'image']).to_pylist()):
                meta.append({**r, 'loc': (f, g, j)})
    json.dump(meta, open(f'{OUT}/fermat_meta.json', 'w'), default=str)
    print('domains', collections.Counter(r['domain_code'] for r in meta), 'errors', collections.Counter(r['has_error'] for r in meta))
    pat = os.environ.get('MATH_DOMAINS', r'^(AR|AL)')
    pool = [r for r in meta if re.search(pat, r['domain_code'] or '', re.I) and not r['is_table']]
    assert len(pool) >= 20, 'MATH_DOMAINS matched too few rows; see domain list above'
    rng = random.Random(SEED); rng.shuffle(pool)
    bad = [r for r in pool if r['has_error'] and planted(r['orig_a'], r['pert_a'])][:14]; good = [r for r in pool if not r['has_error']][:6]
    pick = bad + good; rng.shuffle(pick)
    if SPLIT != 'gonogo': pick = split_math(pool, pick)[SPLIT]
    pick = pick[:N]; items = []; want = collections.defaultdict(list)
    for i, r in enumerate(pick): want[r['loc'][:2]].append((i, r))
    for (f, g), rs in want.items():
        col = pq.ParquetFile(fs.open(root + f'train-{f:05d}-of-00010.parquet')).read_row_group(g, columns=['image']).column('image')
        for i, r in rs:
            im = Image.open(io.BytesIO(col[r['loc'][2]].as_py()['bytes']))
            items.append(dict(id=f'math{i:02d}', set='math', source=r['new_custom_id'], path=save_img(im, f'math{i:02d}'), size=im.size,
                gold={k: r[k] for k in ('orig_q','orig_a','pert_a','pert_reasoning','has_error','grade','domain_code','rotation','image_quality')}))
    json.dump(sorted(items, key=lambda x: x['id']), open(f'{OUT}/math.json', 'w'), indent=1, default=str); print('math', len(items))
def items():
    return [x for s in ('fir', 'math') if os.path.exists(f'{OUT}/{s}.json') for x in json.load(open(f'{OUT}/{s}.json'))]
DOUBT = []
def record(system, fn):
    i, n = map(int, os.environ.get('SHARD', '0/1').split('/'))  # SHARD=1/2 is the second of two copies, one per GPU
    with open(f'{OUT}/raw_{system}' + (f'.part{i}' if n > 1 else '') + '.jsonl', 'w') as f:
        for x in items()[i::n]:
            for task in (TASKS[system][x['set']] if system in TASKS else ['copy']):
                t = time.time()
                try: DOUBT.clear(); out, err = fn(x, task), None
                except Exception as e: out, err = '', f'{type(e).__name__}: {e}'[:500]
                f.write(json.dumps(dict(id=x['id'], task=task, output=out, error=err, doubt=list(DOUBT), seconds=round(time.time() - t, 2)), ensure_ascii=False) + '\n'); f.flush()
                print(system, x['id'], task, f'{time.time()-t:.1f}s', len(out), err or '', flush=True)

# ---------- systems ----------
def tess():
    import subprocess
    record('tesseract', lambda x, t: subprocess.run(['tesseract', x['path'], '-', '-l', 'eng'], capture_output=True, text=True, check=True, timeout=120).stdout)
def vlm(system):
    import torch, transformers as T, linecut; from PIL import Image
    bits = {'patram4': 4, 'patram8': 8}.get(system); pat = system.startswith('patram')
    name, rev = {'glm': GLM, 'qwen': QWEN}.get(system, PATRAM); kw = dict(revision=rev, trust_remote_code=pat)
    proc = T.AutoProcessor.from_pretrained(name, **kw)
    extra = dict(device_map='auto')
    if bits:  # compress only the text decoder; the part that looks at the page stays at full precision
        from accelerate import init_empty_weights
        keep = {'lm_head'}
        try:
            with init_empty_weights(): shell = T.AutoModelForImageTextToText.from_config(T.AutoConfig.from_pretrained(name, **kw), trust_remote_code=True)
            keep |= {n for n, _ in shell.named_modules() if re.search('vis|image|project|connector|merger', n.split('.')[-1], re.I)}
        except Exception as e: print('layer names unavailable', type(e).__name__, str(e)[:200]); keep |= {'visual', 'vision_tower', 'vision_model', 'vision_backbone', 'projector', 'multi_modal_projector'}
        q = dict(load_in_4bit=True, bnb_4bit_quant_type='nf4', bnb_4bit_compute_dtype=torch.float16) if bits == 4 else dict(load_in_8bit=True)
        extra = dict(device_map={'': 0}, quantization_config=T.BitsAndBytesConfig(llm_int8_skip_modules=sorted(keep), **q)); print(system, 'kept at full precision', sorted(keep)[:12], flush=True)
    model = T.AutoModelForImageTextToText.from_pretrained(name, dtype=torch.float16, **extra, **kw).eval()
    if bits: print(system, 'compressed layers', collections.Counter('.'.join(n.split('.')[:2]) for n, m in model.named_modules() if 'bit' in type(m).__name__.lower()), flush=True)
    print(system, 'transformers', T.__version__, 'loaded', [round(torch.cuda.memory_allocated(i)/1e9, 1) for i in range(torch.cuda.device_count())], flush=True)
    class Watch(T.LogitsProcessor):  # remembers how sure the model was of each token and its runner-up
        def __init__(self): self.t = []
        def __call__(self, ids, scores):
            self.t.append(torch.topk(torch.log_softmax(scores[0].float(), -1), 2)); return scores
    class Loop(T.StoppingCriteria):  # the same short passage three times in a row at the end means the model is stuck
        def __call__(self, ids, scores, **k):
            x = ids[0, self.n:].tolist(); stop = any(len(x) >= 4 * p and p * 4 >= 40 and x[-p:] == x[-2*p:-p] == x[-3*p:-2*p] == x[-4*p:-3*p] for p in range(1, 60))
            return torch.tensor([stop], device=ids.device)
    def ask(im, q, limit):
        msg = [{'role': 'user', 'content': [{'type': 'image', 'image': im}, {'type': 'text', 'text': q}]}]
        inp = proc.apply_chat_template(msg, tokenize=True, add_generation_prompt=True, return_dict=True, return_tensors='pt', **({'enable_thinking': False} if system == 'qwen' else {}))
        inp.pop('token_type_ids', None)
        inp = {k: (v.to(model.device, torch.float16) if v.is_floating_point() else v.to(model.device)) if hasattr(v, 'to') else v for k, v in inp.items()}
        w = Watch(); lp = Loop(); lp.n = inp['input_ids'].shape[1]
        with torch.inference_mode(): o = model.generate(**inp, max_new_tokens=limit, do_sample=False, logits_processor=[w], stopping_criteria=[lp])
        new = o[0][inp['input_ids'].shape[1]:]; tk = proc.tokenizer; pos = 0
        for i, t in enumerate(w.t[:len(new)]):
            p = t.values.exp().tolist()
            if p[0] < .97: DOUBT.append([i, tk.decode([int(new[i])]), round(p[0], 3), tk.decode([int(t.indices[1])]), round(p[1], 3)])
        return proc.decode(new, skip_special_tokens=True)
    def run(x, task):
        crop, q, limit = TASKS[system][x['set']][task]; im = Image.open(x['path'])
        if crop == LINES: return '\n'.join(ask(c, q, limit) for c in linecut.cut(im))
        y0, y1 = crop[:2]; z = crop[2] if len(crop) > 2 else 2
        if crop != FULL: im = im.crop((0, int(y0 * im.height), im.width, int(y1 * im.height))); im = im.resize((im.width * z, im.height * z), Image.LANCZOS)
        return ask(im, q, limit)
    record(system, run)
    print(system, 'STEP peak GB per GPU', [round(torch.cuda.max_memory_allocated(i)/1e9, 1) for i in range(torch.cuda.device_count())], flush=True)

# ---------- report ----------
def score():
    gold = {x['id']: x for x in items()}; rep = {}
    for system in ('tesseract', 'glm', 'qwen', 'patram', 'patram4', 'patram8'):
        p = f'{OUT}/raw_{system}.jsonl'
        if not os.path.exists(p): continue
        acc = collections.defaultdict(list); surv = collections.Counter(); per = []
        for r in map(json.loads, open(p)):
            x = gold[r['id']]; g = x['gold']; out = r['output']; acc[f"{x['set']}_{r['task']}_seconds"].append(r['seconds']); acc['errors'].append(bool(r['error']))
            row = dict(id=r['id'], task=r['task'])
            if x['set'] == 'fir':
                d = {'station': out, 'year': out, 'statutes': out} if 'copy' in r['task'] else parse_json(out)
                for k in (('statutes',) if r['task'] in ('action', 'actcopy', 'topz', 'actz') else ('station',) if r['task'] in ('pick', 'pick2') else () if r['task'] == 'stamp' else ('station', 'year', 'statutes')): row[k + '_cer'] = min(wcer(norm(t), norm(d.get(k))) for t in g[k])
                gs = [sections(t) for t in g['statutes']]; ps = sections(d.get('statutes'))
                if r['task'] not in ('pick', 'pick2', 'stamp'): row['section_recall'] = max(len(a & ps) / len(a) for a in gs if a)
                if r['task'] in ('extract', 'top', 'action', 'topz', 'actz'): row['json_ok'] = bool(d); row['sections_exact'] = ps in gs
                if r['task'] in ('extract', 'top'): row['year_exact'] = norm(d.get('year')) in map(norm, g['year'])
                if r['task'] in ('extract', 'top', 'pick', 'pick2'):
                    row['station_exact'] = any(norm(t) == re.sub('(police|station|ps)', '', norm(d.get('station'))) for t in g['station'])
            elif r['task'] == 'judge':
                d = parse_json(out); row['json_ok'] = 'has_error' in d
                row['judge_right_on_' + ('wrong' if g['has_error'] else 'correct')] = str(d.get('has_error')).lower() == str(bool(g['has_error'])).lower()
            else:
                written = g['pert_a'] if g['has_error'] and g['pert_a'] else g['orig_a']; t = mnorm(out); cs = [wcer(mnorm(l), t) for l in lines(written)]
                row['line_cer'] = sum(cs) / max(1, len(cs)); row['lines_exact'] = sum(c == 0 for c in cs) / max(1, len(cs)); row['lines_within_10pct'] = sum(c <= .1 for c in cs) / max(1, len(cs))
                if g['has_error']: row['planted'] = survival(g['orig_a'], g['pert_a'], out); surv[r['task'] + '_' + row['planted']] += 1
            per.append(row)
            for k, v in row.items():
                if k not in ('id', 'task', 'planted'): acc[f"{x['set']}_{r['task']}_{k}"].append(float(v))
        rep[system] = {k: round(sum(v) / len(v), 3) for k, v in acc.items()}; rep[system]['planted_error'] = dict(surv)
        json.dump(per, open(f'{OUT}/scores_{system}.json', 'w'), indent=1)
    json.dump(rep, open(f'{OUT}/report.json', 'w'), indent=1); print('REPORT ' + json.dumps(rep, indent=1))
if __name__ == '__main__':
    os.makedirs(f'{OUT}/images', exist_ok=True); a = sys.argv[1]
    vlm(a) if a in ('glm', 'patram', 'qwen', 'patram4', 'patram8') else globals()[a]()
