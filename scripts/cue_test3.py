import json, glob, sys, collections
sys.path.insert(0, '.')
sys.stdout.reconfigure(encoding='utf-8')
from classifier.keyword_classifier import score_message, has_seller_cue
from classifier.model_classifier import classify_message_model
d = 'data/exports/recall/'
meta = json.load(open(d + 'meta.json', encoding='utf-8'))
lab = {x['id']: x['label'] for f in sorted(glob.glob(d + 'out_*.json')) for x in json.load(open(f, encoding='utf-8'))}
c = collections.Counter()
for m in meta:
    r = score_message(m['text'])
    if r.label == 'freelancer' and not has_seller_cue(m['text']):
        lbl, p = classify_message_model(m['text'])
        c[(lab[m['id']], lbl)] += 1
        if lbl == 'employer': print('now goes to LLM:', lab[m['id']], repr(' '.join(m['text'].split())[:80]))
print('rules-freelancer w/o seller cue -> model label, by Haiku label:', dict(c))
