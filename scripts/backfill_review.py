"""Fill data/review.csv from the decision logs you already have (text there is cut at 500 characters)."""
import csv, glob, sys
sys.path.insert(0, '.')
csv.field_size_limit(10**7)
from classifier.keyword_classifier import score_message
from classifier.review import make_review_log

log = make_review_log('data/review.csv')
added = 0
for f in sorted(glob.glob('data/decisions*.csv')):
    for x in csv.DictReader(open(f, encoding='utf-8')):
        r = score_message(x['text'])
        if r.label == 'barred':
            added += log(x['text'], ', '.join(r.reasons))
print('added', added)
