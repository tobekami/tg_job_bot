"""Write data/phone_jobs.md: every distinct HIRING post in the logs that asks for a jailbroken phone or an
iPhone/iOS device, so the owner can read what these jobs are like. Self-adverts are left out."""
import csv, glob, re, sys, collections
sys.path.insert(0, '.'); sys.stdout.reconfigure(encoding='utf-8'); csv.field_size_limit(10**7)
from classifier.review import monthly_pay

JB = re.compile(r'jail[- ]?br(?:eak|oken)|(?<!\w)jb(?!\w)', re.I)
IOS = re.compile(r'(?<!\w)(?:iphones?|ios)(?!\w)', re.I)
HIRE = re.compile(r"hiring|we need|i need|wanted|recruit|recrut|on a une place|looking for (?:an? |experienced )?(?:[\w/]+ ){0,3}(?:vas?|manager|farmers?)\b|need(?:ed)?\b|\bvas? (?:wanted|needed)|join (?:our|the)", re.I)
SELF = re.compile(r"\b(?:i am|i'm|i’m|im a|my name|hire me|dm if you are hiring|dm me if you(?:'|’)?re hiring|i have|i can|looking for a job|your next va|i scale|i handle|i offer)\b", re.I)

found = {}
for f in sorted(glob.glob('data/decisions*.csv')):
    for x in csv.DictReader(open(f, encoding='utf-8')):
        t = x['text']
        kind = 'Jailbroken phone' if JB.search(t) else 'iPhone / iOS' if IOS.search(t) else None
        if not kind or not HIRE.search(t) or SELF.search(t):
            continue
        key = re.sub(r'\W+', '', re.sub(r'@\w+|https?://\S+', '', t.lower()))[:60]
        found.setdefault(key, [kind, 0, t, f.split('decisions')[-1]])
        found[key][1] += 1

with open('data/phone_jobs.md', 'w', encoding='utf-8') as out:
    out.write('# Jailbreak and iPhone/iOS job posts seen by the bot\n\nPay is what the poster claims. Text is cut at 500 characters (that is all the log keeps).\n')
    for kind in ('Jailbroken phone', 'iPhone / iOS'):
        group = sorted((v for v in found.values() if v[0] == kind), key=lambda v: -v[1])
        out.write(f'\n## {kind}: {len(group)} distinct posts\n')
        for i, (_, count, text, _f) in enumerate(group, 1):
            pay = monthly_pay(text)
            out.write(f'\n### {i}. seen {count}x' + (f', ~${pay:,.0f}/month claimed' if pay else '') + '\n\n')
            out.write('\n'.join('> ' + line for line in text.splitlines()) + '\n')
        print(kind, len(group))
        for _, count, text, _f in group[:22]:
            print(f'  {count}x ', ' '.join(text.split())[:260])
