"""Which word patterns separate 'hiring' posts from 'selling my services' posts?
Uses the Haiku labels on the distinct ignored messages (data/exports/recall/). Not ground truth.
"""
import collections, glob, json, re, sys
sys.stdout.reconfigure(encoding='utf-8')
d = 'data/exports/recall/'
meta = json.load(open(d + 'meta.json', encoding='utf-8'))
lab = {}
for f in sorted(glob.glob(d + 'out_*.json')):
    for x in json.load(open(f, encoding='utf-8')):
        lab[x['id']] = x['label']
rows = [(m, lab[m['id']]) for m in meta if m['label'] != 'barred' and lab[m['id']] in ('employer', 'freelancer')]
R = lambda p: re.compile(p, re.I)
PHRASE = R(r'(?<!\w)(looking for|hiring|we need|i need|need(?:ed)?|wanted|recruit\w*|vacanc\w+|open(?:ing)? role)(?!\w)')
HIRER = {
    'requirements': R(r'requirement|you.?ll (?:be|do|need)|responsibilit|what we offer|we offer|your tasks|must have|apply'),
    'pay_offered': R(r'\$\s?\d+\s*(?:/|per|\+|a )?\s*(?:hour|hr|day|week|month|convo)|salary|per month|paid weekly|payout|commission|\d+\s*%'),
    'dm_to_apply': R(r'(?:dm|text|message|contact)\s+(?:me|@\w+)\s+(?:to apply|if (?:you.?re )?interested|for (?:details|more))|send (?:your )?(?:cv|resume)'),
    'wanted_title': R(r'(?:hiring|wanted|needed|recruit\w*)\s*[:\-–!]|\bnow hiring\b'),
}
SELLER = {
    'i_am': R(r"\b(?:i am|i'm|im|we are|we're|my name is)\b"),
    'my_exp': R(r"\b(?:i have|i've|my)\s+(?:\d+\+?\s*)?(?:years?|experience|portfolio|services|rates)|years? of experience|\d\+? years"),
    'available': R(r'available (?:for|now|to work)|open to (?:work|offers)|for hire|hire me|you.?ve found one|looking for (?:work|a job|clients|opportunit\w+|a (?:long|direct|team|new))'),
    'offer_services': R(r'\bi (?:help|can|will|do|offer|provide|manage|handle)\b|we (?:help|handle|offer|provide|manage)'),
}
def share(rx, subset):
    c = collections.Counter(l for t, l in subset if rx.search(t['text']))
    return c['employer'], c['freelancer']
phr = [(m, l) for m, l in rows if PHRASE.search(m['text'])]
print('messages with the phrase:', len(phr), dict(collections.Counter(l for _, l in phr)))
print('\ncue                  employer  freelancer   (among phrase messages)')
for name, rx in {**{'H:' + k: v for k, v in HIRER.items()}, **{'S:' + k: v for k, v in SELLER.items()}}.items():
    e, f = share(rx, phr)
    print('%-20s %6d %10d' % (name, e, f))

def hirer(t): return any(rx.search(t) for rx in HIRER.values())
def seller(t): return any(rx.search(t) for rx in SELLER.values())
print('\nrule: phrase AND hirer-cue AND NOT seller-cue  =>  employer')
tp = fp = fn = 0
hits = []
for m, l in phr:
    pred = hirer(m['text']) and not seller(m['text'])
    if pred and l == 'employer': tp += 1
    elif pred: fp += 1; hits.append(('FP', m))
    elif l == 'employer': fn += 1; hits.append(('FN', m))
print('caught %d of %d Haiku-employer, %d freelancer posts wrongly caught (precision %d/%d)' % (tp, tp + fn, fp, tp, tp + fp))
print('\nplain "phrase => employer" for comparison: caught %d, wrongly caught %d' % tuple(share(PHRASE, phr)))
for kind, m in hits:
    print(kind, repr(' '.join(m['text'].split())[:100]))

print('\n=== rule B: phrase within 40 chars before a VA-type role word, AND no seller cue ===')
ROLE = R(r'(?:looking for|hiring|need(?:ed)?|wanted|recruit\w*)\W[^.\n]{0,40}?\b(?:va|vas|virtual assistants?|assistants?|posters?|designers?|editors?|support|data entry|setters?|someone)\b')
tp = fp = fn = 0
out = []
for m, l in rows:
    t = m['text']
    pred = bool(ROLE.search(t)) and not seller(t)
    if pred and l == 'employer': tp += 1
    elif pred: fp += 1; out.append(('FP', m))
    elif l == 'employer' and PHRASE.search(t) and ROLE.search(t): out.append(('blocked-by-seller', m))
print('over ALL %d non-barred employer/freelancer rows: flagged %d employer, %d freelancer posts wrongly flagged' % (len(rows), tp, fp))
for k, m in out: print(k, repr(' '.join(m['text'].split())[:100]), '| bot said', m['source'], m['label'])
