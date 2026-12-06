import csv, collections, sys
sys.stdout.reconfigure(encoding='utf-8')
r = list(csv.DictReader(open('data/decisions.csv', encoding='utf-8')))
print('rows', len(r), 'from', r[0]['time'][:16], 'to', r[-1]['time'][:16])
print(collections.Counter(x['outcome'] for x in r))
print(collections.Counter(x['source'] for x in r))
llm = [x for x in r if x['source'] == 'llm']
print('reached LLM:', len(llm), collections.Counter(x['label'] for x in llm))
print('LLM outages:', sum('unavailable' in x['reason'] for x in r))
# consistency: same text, different final label?
by = collections.defaultdict(set)
for x in r: by[' '.join(x['text'].split()).lower()].add(x['label'])
print('texts seen with >1 different label:', sum(len(v) > 1 for v in by.values()))
print('--- would_contact ---')
for x in r:
    if x['outcome'] == 'would_contact':
        print(x['time'][11:16], '|', ' '.join(x['text'].split())[:140])
