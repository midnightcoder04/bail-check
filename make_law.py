"""Builds law.json. Punishment, bail and arrest columns: First Schedule of the Code of Criminal Procedure, 1973 (devgan.in copy). New numbers: IPC-to-BNS comparison (latestlaws.com). Plain meanings are ours."""
import json, os
B, N, D = 'bailable', 'non-bailable', 'depends'
R = {  # section: (plain meaning, longest punishment, bail, police can arrest without a warrant, number in the Bharatiya Nyaya Sanhita)
 '34': ('Several people acting together with a shared plan. Each is treated as having done the act.', 'Same as the main offence', D, None, '3(5)'),
 '114': ('Being present and helping when the offence happens', 'Same as the main offence', D, None, '54'),
 '120B': ('Planning a crime together with others', 'Depends on the crime planned', D, None, '61(2)'),
 '143': ('Being part of an unlawful gathering', '6 months, or fine, or both', B, True, '189(2)'), '147': ('Rioting', '2 years, or fine, or both', B, True, '191(2)'),
 '148': ('Rioting with a deadly weapon', '3 years, or fine, or both', B, True, '191(3)'), '149': ('Everyone in an unlawful gathering is responsible for what it does', 'Same as the main offence', D, None, '190'),
 '186': ('Getting in the way of a public servant at work', '3 months, or fine, or both', B, False, '221'), '188': ('Disobeying an official order', '6 months, or fine, or both', B, True, '223'),
 '201': ('Hiding evidence of a crime', '7 years and fine, for the most serious crimes', B, False, '238'), '269': ('Carelessly risking the spread of a dangerous disease', '6 months, or fine, or both', B, True, '271'),
 '270': ('Deliberately risking the spread of a dangerous disease', '2 years, or fine, or both', B, True, '272'), '271': ('Breaking a quarantine rule', '6 months, or fine, or both', B, False, '273'),
 '279': ('Rash or careless driving on a public road', '6 months, or fine, or both', B, True, '281'), '290': ('Public nuisance', 'Fine', B, False, '292'),
 '302': ('Murder', 'Death or life imprisonment, and fine', N, True, '103(1)'), '304A': ('Causing a death by carelessness', '2 years, or fine, or both', B, True, '106(1)'), '307': ('Attempt to murder', 'Life imprisonment if someone is hurt, otherwise 10 years and fine', N, True, '109'),
 '323': ('Hurting someone on purpose', '1 year, or fine, or both', B, False, '115(2)'), '324': ('Hurting someone with a dangerous weapon', '3 years, or fine, or both', D, True, '118(1)'), '325': ('Causing a serious injury on purpose', '7 years and fine', B, True, '117(2)'),
 '326': ('Causing a serious injury with a dangerous weapon', 'Life imprisonment, or 10 years and fine', N, True, '118(2)'), '332': ('Hurting a public servant to stop them doing their duty', '3 years, or fine, or both', N, True, '121(1)'),
 '336': ('Doing something that puts others in danger', '3 months, or fine, or both', B, True, '125'), '337': ('Hurting someone by a dangerous act', '6 months, or fine, or both', B, True, '125(a)'), '338': ('Seriously injuring someone by a dangerous act', '2 years, or fine, or both', B, True, '125(b)'),
 '341': ('Blocking someone from going where they have a right to go', '1 month, or fine, or both', B, True, '126(2)'), '342': ('Locking someone up or confining them', '1 year, or fine, or both', B, True, '127(2)'), '353': ('Using force to stop a public servant doing their duty', '2 years, or fine, or both', N, True, '132'),
 '363': ('Kidnapping', '7 years and fine', B, True, '137(2)'), '379': ('Theft', '3 years, or fine, or both', N, True, '303(2)'), '380': ('Theft from a house, tent or vessel', '7 years and fine', N, True, '305'),
 '384': ('Extortion: getting something by threats', '3 years, or fine, or both', N, True, '308(2)'), '385': ('Threatening someone in order to extort', '2 years, or fine, or both', B, True, '308(3)'), '392': ('Robbery', '10 years and fine, or 14 years on a highway at night', N, True, '309(4)'),
 '399': ('Preparing for a gang robbery', '10 years and fine', N, True, '310(4)'), '402': ('Gathering to carry out a gang robbery', '7 years and fine', N, True, '310(5)'),
 '406': ('Keeping or misusing property that was trusted to you', '3 years, or fine, or both', N, True, '316(2)'), '409': ('Misuse of trusted property by an official, banker or agent', 'Life imprisonment, or 10 years and fine', N, True, '316(5)'),
 '411': ('Taking or keeping stolen property, knowing it is stolen', '3 years, or fine, or both', N, True, '317(2)'), '413': ('Regularly dealing in stolen property', 'Life imprisonment, or 10 years and fine', N, True, '317(4)'), '414': ('Helping to hide or sell stolen property', '3 years, or fine, or both', N, True, '317(5)'),
 '417': ('Cheating', '1 year, or fine, or both', B, False, '318(2)'), '419': ('Cheating by pretending to be someone else', '3 years, or fine, or both', B, True, '319(2)'), '420': ('Cheating someone into handing over money or property', '7 years and fine', N, True, '318(4)'),
 '427': ('Damaging property', '2 years, or fine, or both', B, False, '324(4) or 324(5), by amount of damage'), '447': ('Trespass', '3 months, or fine, or both', B, True, '329(3)'), '448': ('Trespass into a house', '1 year, or fine, or both', B, True, '329(4)'),
 '452': ('Entering a house ready to hurt someone', '7 years and fine', N, True, '333'), '454': ('Breaking into a house to commit a crime', '3 years and fine, or 10 years if for theft', N, True, '331(3)'), '457': ('Breaking into a house at night to commit a crime', '5 years and fine, or 14 years if for theft', N, True, '331(4)'),
 '465': ('Forgery: making a false document', '2 years, or fine, or both', B, False, '336(2)'), '467': ('Forging a valuable document or a will', 'Life imprisonment, or 10 years and fine', N, None, '338'), '468': ('Forging a document in order to cheat', '7 years and fine', N, True, '336(3)'),
 '471': ('Using a document you know is forged', 'Same as for the forgery', B, True, '340(2)'), '477A': ('Falsifying accounts', '7 years, or fine, or both', B, False, '344'),
 '498A': ('Cruelty to a wife by her husband or his relatives', '3 years and fine', N, None, '85'), '500': ('Defamation', '2 years, or fine, or both', B, False, '356(2)'), '504': ('Insulting someone to provoke a fight', '2 years, or fine, or both', B, False, '352'),
 '506': ('Threatening someone', '2 years, or 7 years for a threat to kill or seriously hurt', B, False, '351(2) or 351(3)'), '507': ('Threatening someone anonymously', '2 years on top of the sentence for section 506', B, False, '351(4)')}
if __name__ == '__main__':
    here = os.path.dirname(os.path.abspath(__file__)); src = os.path.join(here, '..', 'law_src', 'sched.json')
    if os.path.exists(src):     # compare the bail and arrest columns with the published schedule
        s = json.load(open(src)); bad = []
        for k, (m, p, bail, arrest, new) in R.items():
            if k not in s: print('not in schedule copy', k); continue
            _, cog, ba, _ = s[k][1]; sb = {x.lower() for x in ba.split() if 'ailable' in x}; sc = {x.lower().strip(';') for x in cog.split() if 'ognizable' in x}
            if bail != D and sb != {bail}: bad.append((k, 'bail', bail, sb))
            if arrest is not None and sc and sc != {'cognizable' if arrest else 'non-cognizable'}: bad.append((k, 'arrest', arrest, sc))
        print('differences from the schedule:', bad)
    json.dump({k: dict(meaning=m, punishment=p, bail=b, arrest=a, new=n) for k, (m, p, b, a, n) in R.items()}, open(os.path.join(here, 'law.json'), 'w'), indent=1); print(len(R), 'sections')
