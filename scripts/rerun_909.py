"""Re-run the 909 Haiku-labelled ignored messages through the CURRENT pipeline (real LLM) and compare."""
import asyncio, glob, json, sys, collections
sys.path.insert(0, '.')
sys.stdout.reconfigure(encoding='utf-8')
from classifier.pipeline import classify
from classifier.llm_classifier import classify_message_llm
d = 'data/exports/recall/'
meta = json.load(open(d + 'meta.json', encoding='utf-8'))
lab = {x['id']: x['label'] for f in sorted(glob.glob(d + 'out_*.json')) for x in json.load(open(f, encoding='utf-8'))}

_lock = asyncio.Lock()
async def slow_llm(text):
    # Gemini free tier allows 15 calls/minute; an employer verdict costs two calls (verdict + DM).
    async with _lock:
        v = await classify_message_llm(text)
        await asyncio.sleep(9 if v.get('label') == 'employer' else 5)
        return v

async def main():
    sem = asyncio.Semaphore(8)
    async def one(m):
        async with sem:
            return m, await classify(m['text'], llm=slow_llm)
    res = await asyncio.gather(*[one(m) for m in meta])
    out = [(m, dec, lab[m['id']]) for m, dec in res]
    json.dump([{'id': m['id'], 'new': dec.label, 'src': dec.source, 'contact': dec.should_contact, 'haiku': h,
                'reason': dec.reason[:80], 'text': m['text'][:160]} for m, dec, h in out],
              open(d + 'rerun.json', 'w', encoding='utf-8'), ensure_ascii=False)
    flagged = [(m, dec, h) for m, dec, h in out if dec.should_contact]
    print('flagged would-DM:', len(flagged), ' Haiku labels of those:', dict(collections.Counter(h for _, _, h in flagged)))
    nb = [(m, dec, h) for m, dec, h in out if dec.label != 'barred']
    barred_now = sum(dec.label == 'barred' for _, dec, _ in out)
    print('barred now:', barred_now, 'of', len(out), '(was', sum(m['label'] == 'barred' for m in meta), ')')
    for m, dec, h in flagged:
        print(' DM ', h, '|', ' '.join(m['text'].split())[:100])
asyncio.run(main())
