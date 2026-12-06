import json, glob, collections, sys
sys.stdout.reconfigure(encoding='utf-8')
d = 'data/exports/recall2/'
meta = json.load(open(d + 'meta.json', encoding='utf-8'))
lab = {x['id']: x['label'] for f in sorted(glob.glob(d + 'out_*.json')) for x in json.load(open(f, encoding='utf-8'))}
print('labelled', len(lab), 'of', len(meta), collections.Counter(lab.values()))
emp = [m for m in meta if lab.get(m['id']) == 'employer']
bar = [m for m in emp if m['label'] == 'barred']
nb = [m for m in emp if m['label'] != 'barred']
print('Haiku employer among ignored:', len(emp), '| barred:', len(bar), '| not barred:', len(nb))
print('not barred, by bot stage:', collections.Counter(m['source'] + '/' + m['label'] for m in nb))
print('\n--- barred but Haiku=employer: which barred word? (first 40 chars of reason) ---')
print(collections.Counter(m['reason'][:30] for m in bar).most_common(8))
print('\n--- NOT barred, Haiku=employer, bot ignored ---')
for m in nb:
    print('[%s/%s] %r' % (m['source'], m['label'], ' '.join(m['text'].split())[:105]))
