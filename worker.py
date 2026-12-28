"""Keeps one model loaded and answers one question per line: {"path":…, "task":…} in, {"output":…, "seconds":…} out.
Prompts, crops, precision and greedy decoding are the ones used in the evaluation (core/gonogo.py).
usage: worker.py {patram|qwen}   env: BITS=0|8|4 for Patram"""
import sys, os, json, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'core'))
real = os.dup(1); os.dup2(2, 1); wire = os.fdopen(real, 'w')      # library chatter goes to stderr, only answers go to stdout
import torch, transformers as T, gonogo as G
from PIL import Image
from tasks import ORDER, EXACT
system = sys.argv[1]; bits = int(os.environ.get('BITS', '0')) if system == 'patram' else 0
name, rev = G.PATRAM if system == 'patram' else G.QWEN; kw = dict(revision=rev, trust_remote_code=system == 'patram')
proc = T.AutoProcessor.from_pretrained(name, **kw); extra = dict(device_map='auto')
if bits:    # compress only the text decoder, as in the compression test
    from accelerate import init_empty_weights; import re
    with init_empty_weights(): shell = T.AutoModelForImageTextToText.from_config(T.AutoConfig.from_pretrained(name, **kw), trust_remote_code=True)
    keep = sorted({'lm_head'} | {n for n, _ in shell.named_modules() if re.search('vis|image|project|connector|merger', n.split('.')[-1], re.I)})
    q = dict(load_in_4bit=True, bnb_4bit_quant_type='nf4', bnb_4bit_compute_dtype=torch.float16) if bits == 4 else dict(load_in_8bit=True)
    extra = dict(device_map={'': 0}, quantization_config=T.BitsAndBytesConfig(llm_int8_skip_modules=keep, **q))
model = T.AutoModelForImageTextToText.from_pretrained(name, dtype=torch.float16, **extra, **kw).eval()
class Loop(T.StoppingCriteria):     # stop when the model is stuck repeating the same passage
    def __call__(self, ids, scores, **k):
        x = ids[0, self.n:].tolist(); return torch.tensor([any(len(x) >= 4 * p and p * 4 >= 40 and x[-p:] == x[-2*p:-p] == x[-3*p:-2*p] == x[-4*p:-3*p] for p in range(1, 60))], device=ids.device)
def ask(im, q, limit):
    msg = [{'role': 'user', 'content': [{'type': 'image', 'image': im}, {'type': 'text', 'text': q}]}]
    inp = proc.apply_chat_template(msg, tokenize=True, add_generation_prompt=True, return_dict=True, return_tensors='pt', **({'enable_thinking': False} if system == 'qwen' else {})); inp.pop('token_type_ids', None)
    inp = {k: (v.to(model.device, torch.float16) if v.is_floating_point() else v.to(model.device)) if hasattr(v, 'to') else v for k, v in inp.items()}
    lp = Loop(); lp.n = inp['input_ids'].shape[1]
    with torch.inference_mode(): o = model.generate(**inp, max_new_tokens=limit, do_sample=False, stopping_criteria=[lp])
    return proc.decode(o[0][lp.n:], skip_special_tokens=True)
def run(path, task):
    crop, q, limit = {**G.TASKS['patram']['fir'], **ORDER, **EXACT}[task]; im = Image.open(path).convert('RGB'); im.thumbnail((G.MAXSIDE, G.MAXSIDE)); y0, y1 = crop[:2]; z = crop[2] if len(crop) > 2 else 2
    if crop != G.FULL: im = im.crop((0, int(y0 * im.height), im.width, int(y1 * im.height))); im = im.resize((im.width * z, im.height * z), Image.LANCZOS)
    return ask(im, q, limit)
def say(**k): wire.write(json.dumps(k, ensure_ascii=False) + '\n'); wire.flush()
say(ready=True, memory=[round(torch.cuda.memory_allocated(i) / 1e9, 1) for i in range(torch.cuda.device_count())], transformers=T.__version__)
for line in sys.stdin:
    r = json.loads(line); t = time.time()
    try: say(output=run(r['path'], r['task']), seconds=round(time.time() - t, 2))
    except Exception as e: say(output='', seconds=round(time.time() - t, 2), error=f'{type(e).__name__}: {e}'[:300])
print(system, 'peak GB', [round(torch.cuda.max_memory_allocated(i) / 1e9, 1) for i in range(torch.cuda.device_count())], file=sys.stderr, flush=True)
