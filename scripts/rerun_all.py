"""Re-run every Haiku-labelled ignored message (recall/ + recall2/, de-duplicated) through the CURRENT
pipeline with the real LLM (batched + queued), and compare with Haiku's labels."""
import asyncio, collections, glob, json, sys, time
sys.path.insert(0, '.')
sys.stdout.reconfigure(encoding='utf-8')
from classifier.pipeline import classify

rows, seen = [], set()
for d in ('data/exports/recall/', 'data/exports/recall2/'):
    meta = json.load(open(d + 'meta.json', encoding='utf-8'))
    lab = {x['id']: x['label'] for f in sorted(glob.glob(d + 'out_*.json')) for x in json.load(open(f, encoding='utf-8'))}
    for m in meta:
        k = ' '.join(m['text'].split()).lower()
        if k in seen:
            continue
        seen.add(k)
        rows.append({'text': m['text'], 'haiku': lab[m['id']], 'old_label': m['label'], 'old_src': m['source']})


async def main():
    t0 = time.time()
    sem = asyncio.Semaphore(64)

    async def one(r):
        async with sem:
            return r, await classify(r['text'])
    res = await asyncio.gather(*[one(r) for r in rows])
    out = [dict(r, new=dec.label, src=dec.source, contact=dec.should_contact, reason=dec.reason[:90]) for r, dec in res]
    json.dump(out, open('data/exports/rerun_all.json', 'w', encoding='utf-8'), ensure_ascii=False)
    print('messages:', len(out), 'took %.0fs' % (time.time() - t0))
    print('LLM outage verdicts:', sum('unavailable' in x['reason'] for x in out))
    nb = [x for x in out if x['new'] != 'barred']
    emp = [x for x in nb if x['haiku'] == 'employer']
    flagged = [x for x in out if x['contact']]
    print('barred now: %d of %d' % (sum(x['new'] == 'barred' for x in out), len(out)))
    print('non-barred Haiku-employer: %d | flagged would-DM: %d of them' % (len(emp), sum(x['contact'] for x in emp)))
    print('would-DM total: %d  by Haiku label: %s' % (len(flagged), dict(collections.Counter(x['haiku'] for x in flagged))))
    print('\n--- would-DM where Haiku disagrees (possible false alarms) ---')
    for x in flagged:
        if x['haiku'] != 'employer':
            print(' ', x['haiku'], '|', ' '.join(x['text'].split())[:110])
    print('\n--- still missed: Haiku employer, not barred, not DMed, LLM stage (first 60) ---')
    n = 0
    for x in emp:
        if not x['contact'] and x['src'] == 'llm' and n < 60:
            print('  [%s] %s' % (x['new'], ' '.join(x['text'].split())[:105])); n += 1
asyncio.run(main())
