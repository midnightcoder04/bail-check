"""Builds stand-in answers from the known truth, to test the app without a GPU. Never shipped as real readings."""
import json, os, sys, shutil
here = os.path.dirname(os.path.abspath(__file__)); src = sys.argv[2] if len(sys.argv) > 2 else os.path.join(here, '..', 'samples'); out = sys.argv[1]; shutil.copytree(src, out, dirs_exist_ok=True); ans = {}
for c in json.load(open(f'{src}/cases.json')):
    t, o = c['truth']['fir'], c['truth']['order']; s = '/'.join(t['sections'] or []); J = json.dumps
    top = f"FIRST INFORMATION REPORT\n1. Dist. P.S. <u>{t['station']}</u> Year <u>{t['year'] or ''}</u> FIR No. <u>{t['case_no']}</u>\n2. (i) Act IPC Sections <u>{s}</u> General Diary"; act = f'13. commission of offence (s) u/s {s} registered the case'
    f = dict(pick2=J(dict(written=t['station'], station=t['station'])), pick=J(dict(written=t['station'], station=t['station'])), stamp=J(dict(stamp=t['station'])), top=J(dict(station=t['station'], year=t['year'], statutes=s or None)), extract=J(dict(station=t['station'], year=t['year'], statutes=s or None)),
             action=J(dict(statutes=s or None)), topz=J(dict(statutes=s or None)), actz=J(dict(statutes=s or None)), topcopy=top, actcopy=act, copy=top + '\n' + act, ask_sections="I don't know", ask_year="I don't know", ask_station="I don't know")
    if c.get('law'): f.update({k: J(dict(act=c['law'], sections=s)) for k in ('exact_top', 'exact_act')})
    od = dict(station=o['station'], case_no=o['case_no'], year=o['year'], statutes='/'.join(o['sections']), bond=f"Rs. {o['bond']:,}/-", sureties={1: 'one', 2: 'two'}[o['sureties']], conditions=o['conditions'])
    text = f"Ref : {o['station']} P.S. Case No. {o['case_no']} of {o['year']} dated\nUnder section(s) {od['statutes']} of the {dict(BNS='Bharatiya Nyaya Sanhita, 2023', NDPS='NDPS Act, 1985').get(c.get('law'), 'Indian Penal Code') if c.get('law') != 'UP Act' else 'UP Act 3 of 2021'}\n furnishing a bond of Rs. {o['bond']:,}/- with {od['sureties']} {'surety' if o['sureties'] == 1 else 'sureties'} of like amount"
    a = lambda d: {k: dict(output=v, seconds=3.0) for k, v in d.items()}
    ans[c['fir']] = dict(patram=a(f), qwen=a(f)); ans[c['order']] = dict(patram=a(dict(order=J(od), ordercopy=text)), qwen=a(dict(order=J(od))))
json.dump(dict(meta=dict(standin=True), answers=ans), open(f'{out}/answers.json', 'w'))
