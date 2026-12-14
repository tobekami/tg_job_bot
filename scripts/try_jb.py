import asyncio, csv, glob, re, sys, collections
sys.path.insert(0, '.'); sys.stdout.reconfigure(encoding='utf-8'); csv.field_size_limit(10**7)
from classifier.pipeline import classify
seen = {}
for f in sorted(glob.glob('data/decisions*.csv')):
    for x in csv.DictReader(open(f, encoding='utf-8')):
        if re.search(r'jail[- ]?br(?:eak|oken)|(?<!\w)jb(?!\w)', x['text'], re.I):
            seen.setdefault(re.sub(r'\W+', '', x['text'].lower())[:60], x['text'])
async def main():
    res = await asyncio.gather(*[classify(t) for t in seen.values()])
    print('jailbreak posts:', len(res), dict(collections.Counter(d.label for d in res)), 'would DM:', sum(d.should_contact for d in res))
    for t, d in zip(seen.values(), res):
        if d.should_contact: print('  DM', ' '.join(t.split())[:130])
asyncio.run(main())
