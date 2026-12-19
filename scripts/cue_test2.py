import sys, collections
sys.argv = ['x']
exec(open('scripts/cue_test.py', encoding='utf-8').read().split("def hirer")[0].replace("print(", "(lambda *a, **k: None)("))
fix = lambda t: t.replace('’', "'")
def seller(t): return any(rx.search(fix(t)) for rx in SELLER.values())
rf = [(m, lab[m['id']]) for m in meta if m['source'] == 'rules' and m['label'] == 'freelancer']
print('rules said freelancer (non-barred, distinct):', len(rf), dict(collections.Counter(l for _, l in rf)))
for has in (True, False):
    sub = [(m, l) for m, l in rf if seller(m['text']) == has]
    print('  seller cue present=%s  n=%d  Haiku: %s' % (has, len(sub), dict(collections.Counter(l for _, l in sub))))
print('rules/freelancer, NO seller cue, Haiku=employer:')
for m, l in rf:
    if l == 'employer' and not seller(m['text']): print('  ', repr(' '.join(m['text'].split())[:90]))
