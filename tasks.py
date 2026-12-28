"""The questions asked about a bail order. The police-report questions live in core/gonogo.py and are unchanged."""
import gonogo as G
ORDERQ = ('This is a court order granting bail. Return only JSON with keys "station" (police station of the case), "case_no" (P.S. case number, digits only), "year" (year of the case), '
          '"statutes" (every section number, exactly as written), "bond" (bond amount in rupees), "sureties" (how many sureties are required), "conditions" (list of the conditions, in the order\'s own words). '
          'Use null for anything that is not written or cannot be read. Do not guess.')
EXACTQ = ('Copy {what} on this police form character by character. Keep every slash, every letter, and every bracket together with what is inside it. Also copy the name of the Act written next to it. '
          'Return only JSON: {{"act": "...", "sections": "..."}}. Use null for anything that is blank or cannot be read.')
EXACT = {'exact_top': (G.TOPZ, EXACTQ.format(what='the handwriting after "Sections" in item 2'), 120), 'exact_act': (G.ACTZ, EXACTQ.format(what='the handwriting after "u/s" in item 13'), 120)}
ORDER = {'order': (G.FULL, ORDERQ, 500), 'ordercopy': (G.FULL, G.COPY, 1536)}
