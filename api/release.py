"""Compares a police report with the bail order and lists what could hold up release. Plain code, no model."""
import json, os, re
HERE = os.path.dirname(os.path.abspath(__file__)); LAW = json.load(open(os.path.join(HERE, 'law.json')))
NAME = dict(station='Police station', year='Year', case_no='FIR number', sections='Offence sections')
SURE = ('accept', 'confirmed')
BACK = {n: (k, v) for k, v in LAW.items() for n in re.findall(r'\d+\w*(?:\(\w+\))?', v['new'] or '')[:2] if 'by amount' not in n}
def explain(secs, law='IPC'):
    """Under the new law we give only the plain meaning and the old number. Punishment and bail rules there were not checked."""
    if law == 'IPC': return [dict(section=s, **LAW[s]) if s in LAW else dict(section=s, meaning=None) for s in secs or []]
    if law == 'BNS': return [dict(section=s, meaning=BACK[s][1]['meaning'], old=BACK[s][0]) if s in BACK else dict(section=s, meaning=None) for s in secs or []]
    return [dict(section=s, meaning=None) for s in secs or []]
def show(v): return ', '.join(v) if isinstance(v, list) else str(v)
def key(f, v): return sorted(set(v)) if f == 'sections' else str(v).strip().lower().lstrip('0')
# Handwriting slips seen in at least 3 of our 53 development reports. Fixed before the bail orders for the 146 test reports were read.
MIXED = {frozenset(x) for x in ('23', '09', '49', '56', '39', '68', '37', '58', '14', '46', '06', '35')}
def alike(a, b):
    """True if one number could be a misreading of the other: a lost letter or bracket, one easily confused digit, or one lost digit."""
    if a == b: return False
    m, n = re.match(r'(\d+)(.*)', str(a)), re.match(r'(\d+)(.*)', str(b))
    if not m or not n: return False
    x, y = m[1], n[1]
    if x == y: return True
    if len(x) == len(y): d = [frozenset(p) for p in zip(x, y) if p[0] != p[1]]; return len(d) == 1 and d[0] in MIXED
    s, l = sorted((x, y), key=len); return len(s) >= 2 and len(l) - len(s) == 1 and any(l[:i] + l[i + 1:] == s for i in range(len(l)))
def check(fir, order, law='IPC'):
    """fir, order: {field: {'value':…, 'status':…}}. Nothing unconfirmed is ever compared as if it were known."""
    stop, look, ok, todo = [], [], [], []
    for f in ('station', 'case_no', 'year', 'sections'):
        a, b = fir[f], order[f]; unsure = [n for n, x in (('police report', a), ('bail order', b)) if x['status'] not in SURE or not x['value']]
        if unsure: look.append(dict(field=f, title=f"{NAME[f]}: not confirmed on the {' or the '.join(unsure)}", detail='Read it on the page and confirm it. It is not compared until then.')); continue
        va, vb = a['value'], b['value']
        if key(f, va) == key(f, vb): ok.append(dict(field=f, title=f'{NAME[f]} matches', detail=show(va))); continue
        if f in ('case_no', 'year') and a['status'] != 'confirmed' and alike(va, vb):
            look.append(dict(field=f, side=True, title=f'{NAME[f]}: {show(va)} on the police report, {show(vb)} on the bail order', detail='These numbers are easy to confuse in handwriting. Compare both papers, then confirm what the police report says.')); continue
        if f == 'sections':
            miss, extra = [s for s in va if s not in vb], [s for s in vb if s not in va]
            if a['status'] != 'confirmed':
                for x in list(miss):
                    y = next((e for e in extra if alike(x, e)), None)
                    if y:
                        miss.remove(x); extra.remove(y); part = re.match(r'\d+', x)[0] == re.match(r'\d+', y)[0]
                        look.append(dict(field=f, side=True, title=f'Section {x} on the police report, {y} on the bail order', detail=('Only the letter or the bracket differs. A missing sub-section can stop a release. ' if part else 'These numbers are easy to confuse in handwriting. ') + 'Compare both papers, then confirm what the police report says.'))
                if any(x.get('side') for x in look) and not miss and not extra: continue
            for x in list(miss):    # the same section with its letter or bracket lost is one mistake, not two
                y = next((e for e in extra if re.match(r'\d+', e)[0] == re.match(r'\d+', x)[0]), None)
                if y: miss.remove(x); extra.remove(y); stop.append(dict(field=f, title=f'Section {x} is written as {y} on the bail order', detail=f'The police report lists {show(va)}. The bail order lists {show(vb)}. The jail may refuse release until the court corrects the order.', miss=[x], as_=y))
            pl = lambda x: ('Section ' if len(x) == 1 else 'Sections ') + ', '.join(x)
            if miss: stop.append(dict(field=f, title=f'{pl(miss)} left out of the bail order', detail=f'The police report lists {show(va)}. The bail order covers only {show(vb)}. The jail may refuse release until the court corrects the order.', miss=miss))
            if extra: look.append(dict(field=f, title=f"{pl(extra)} on the bail order but not in the police report", detail='Police can add sections later. Ask for the latest case papers.'))
        else: stop.append(dict(field=f, title=f'{NAME[f]} does not match', detail=f'Police report: {show(va)}. Bail order: {show(vb)}.', a=show(va), b=show(vb)))
    b, s = order.get('bond', {}), order.get('sureties', {}); tag = lambda x: '' if x.get('status') in SURE else ' (check this on the order)'
    if b.get('value'): todo.append(dict(title=f"Furnish a bond of Rs {int(b['value']):,}{tag(b)}", detail='The person has to sign this before the court or jail accepts release.'))
    if s.get('value'): todo.append(dict(title=f"Bring {s['value']} {'surety' if int(s['value']) == 1 else 'sureties'}{tag(s)}", detail='A surety is someone who promises the amount if the person does not attend court. If none can be found, legal aid can ask the court to change this condition.'))
    verdict = 'stop' if stop else 'look' if look else 'match'
    return dict(verdict=verdict, stop=stop, look=look, ok=ok, todo=todo, letter=letter(fir, stop, law) if stop else None)
def letter(fir, stop, law='IPC'):
    act = '' if law == 'other' else ' ' + law
    v = lambda f: show(fir[f]['value']) if fir[f]['status'] in SURE and fir[f]['value'] else '________'; pts = []
    for i, x in enumerate(stop, 1):
        pts.append(f"{i}. " + (f"The order gives section {x['as_']}{act}. The FIR gives it as {x['miss'][0]}{act}." if x.get('as_') else f"The order leaves out section(s) {', '.join(x['miss'])}{act}, which the FIR lists. The FIR lists sections {v('sections')}{act}." if x['field'] == 'sections' else f"The order gives the FIR (P.S. case) number as {x['b']}. The FIR gives it as {x['a']}." if x['field'] == 'case_no' else f"The order gives the {NAME[x['field']].lower()} as {x['b']}. The FIR gives it as {x['a']}."))
    return ("To: The Court that passed the bail order\n\nSubject: Request to correct the bail order\n\n"
            f"Reference: FIR No. {v('case_no')} of {v('year')}, {v('station')} police station\nCourt case or bail application number: ________\nName of the person in custody: ________\nDate of the bail order: ________\n\n"
            "Bail has been granted in this case. The bail order does not match the FIR:\n\n" + '\n'.join(pts) + "\n\nPlease correct the order so that release is not delayed. A copy of the FIR and the order is attached.\n\nName and signature: ________\nDate: ________")
