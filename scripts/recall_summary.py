import json, glob, collections, re, sys
sys.stdout.reconfigure(encoding='utf-8')
d = 'data/exports/recall/'
meta = json.load(open(d + 'meta.json', encoding='utf-8'))
lab = {}
for f in sorted(glob.glob(d + 'out_*.json')):
    for x in json.load(open(f, encoding='utf-8')):
        lab[x['id']] = x['label']

def bot(m):
    # what the bot concluded for an ignored message, collapsed to employer/freelancer/other
    return 'freelancer' if m['label'] == 'freelancer' else 'other'

print('== Haiku (rows) vs bot (columns), 909 distinct ignored messages ==')
cm = collections.Counter((lab[m['id']], bot(m)) for m in meta)
for h in ('employer', 'freelancer', 'other'):
    print('  Haiku %-10s -> bot freelancer %4d | bot other/barred/vetoed %4d' % (h, cm[(h, 'freelancer')], cm[(h, 'other')]))
print()
print('== same, barred removed (the barred filter is a design choice) ==')
nb = [m for m in meta if m['label'] != 'barred']
cm2 = collections.Counter((lab[m['id']], bot(m)) for m in nb)
print('  non-barred rows:', len(nb))
for h in ('employer', 'freelancer', 'other'):
    print('  Haiku %-10s -> bot freelancer %4d | bot other/vetoed %4d' % (h, cm2[(h, 'freelancer')], cm2[(h, 'other')]))
print()
print('== does "looking for / hiring / need" separate employer from freelancer? (non-barred, Haiku labels) ==')
pat = re.compile(r'(?<!\w)(looking for|hiring|need(?:ed)?|wanted)(?!\w)', re.I)
for name, rows in (('contains phrase', [m for m in nb if pat.search(m['text'])]),
                   ('no phrase', [m for m in nb if not pat.search(m['text'])])):
    print('  %-16s n=%3d  %s' % (name, len(rows), dict(collections.Counter(lab[m['id']] for m in rows))))
print()
print('== phrase + "i am / i\'m / we are" self-intro, Haiku freelancer samples ==')
n = 0
for m in nb:
    if pat.search(m['text']) and lab[m['id']] == 'freelancer' and n < 8:
        print('  ', repr(' '.join(m['text'].split())[:130])); n += 1
