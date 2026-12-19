"""Demand report over data/posts.csv. Writes data/market_report.md and data/market_jobs.csv
(one row per distinct job, to sort and filter yourself). Sends nothing."""
import collections
import csv
import re
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from market.analyze import category, days_per_week, flags, hourly, hours_per_day, is_job, pay, quoted_hourly  # noqa: E402

FLOOR, MAX_HOURS = 2.0, 5

csv.field_size_limit(10 ** 7)
sys.stdout.reconfigure(encoding="utf-8")
jobs, total = {}, 0
with open(ROOT / "data" / "posts.csv", encoding="utf-8", newline="") as f:
    for r in csv.DictReader(f):
        total += 1
        t = r["text"]
        if not is_job(t):
            continue
        key = re.sub(r"\W+", "", re.sub(r"@\w+|https?://\S+|t\.me/\S+", "", t.lower()))[:80]
        j = jobs.setdefault(key, {"text": t, "times": 0, "last": r["posted"], "contacts": set()})
        j["times"] += 1
        j["last"] = max(j["last"], r["posted"])
        j["contacts"].update(x.lower() for x in re.findall(r"@\w{4,}|t\.me/[\w+]+", t))
posted = sorted(j["last"] for j in jobs.values())

for j in jobs.values():
    t = j["text"]
    j.update(flags(t))
    j.update(category=category(t), hours=hours_per_day(t), days=days_per_week(t), hourly=hourly(t), quoted=quoted_hourly(t), pay=pay(t))
    j["phone_no_laptop"] = j["phone"] and not j["laptop_or_pc"]


def advertisers(group):
    """Distinct contact handles; posts without one count once each (ad variants inflate post counts)."""
    seen, n = set(), 0
    for j in group:
        if not j["contacts"]:
            n += 1
        elif not j["contacts"] & seen:
            n += 1
        seen |= j["contacts"]
    return n


def share(group, key):
    return f"{100 * sum(bool(j[key]) for j in group) / len(group):.0f}%"


def meets_floor(j):
    short = (j["hours"] and j["hours"] <= MAX_HOURS) or (not j["hours"] and j["flexible_or_part_time"])
    if not short or j["country_limited"]:
        return False
    month = j["pay"].get("month")
    return (j["hourly"] or 0) >= FLOOR or (not j["hours"] and month is not None and month >= FLOOR * 4 * 26)


all_jobs = list(jobs.values())
cats = collections.defaultdict(list)
for j in all_jobs:
    cats[j["category"]].append(j)
order = sorted(cats, key=lambda c: -advertisers(cats[c]))

out = [f"# What jobs are being advertised\n\n{total:,} posts stored, {len(all_jobs):,} distinct job ads "
       f"(newest sighting of each between {posted[0][:10]} and {posted[-1][:10]}). Pay and hours are what the ad CLAIMS. "
       "Read automatically, so treat small differences as noise.\n\n## Demand by kind of work\n\n"
       "| Kind of work | Advertisers | Distinct ads | Times posted | Ads stating hours | Ads quoting an hourly wage | Median quoted $/hour |\n|---|---|---|---|---|---|---|"]
for c in order:
    g = cats[c]
    rates = [j["quoted"] for j in g if j["quoted"]]
    out.append(f"| {c} | {advertisers(g)} | {len(g)} | {sum(j['times'] for j in g)} | {share(g, 'hours')} | "
               f"{len(rates)} of {len(g)} | {f'${statistics.median(rates):.2f}' if rates else '-'} |")
out.append("\n## What they ask for (share of distinct ads that mention it)\n\n"
           "| Kind of work | Phone, no laptop named | Laptop/PC | MacBook | iPhone | Jailbreak | Android OK | Experience asked | Training / newbies | "
           "Part-time / flexible | Full-time | Paid by results | Country limit | Not English |\n" + "|---" * 14 + "|")
keys = ["phone_no_laptop", "laptop_or_pc", "macbook", "iphone", "jailbreak", "android_ok", "experience_asked", "no_experience_ok",
        "flexible_or_part_time", "full_time", "paid_by_results", "country_limited", "non_english"]
for c in order + ["ALL"]:
    g = all_jobs if c == "ALL" else cats[c]
    out.append(f"| {c} | " + " | ".join(share(g, k) for k in keys) + " |")
hours = collections.Counter(j["hours"] for j in all_jobs if j["hours"])
out.append(f"\n## Hours per day, where stated ({sum(hours.values())} of {len(all_jobs)} ads)\n\n"
           + ", ".join(f"{h}h: {n}" for h, n in sorted(hours.items())))
good = sorted((j for j in all_jobs if meets_floor(j)), key=lambda j: -j["times"])
out.append(f"\n## Ads that claim to meet your floor: {len(good)} of {len(all_jobs)}\n\n"
           f"At least ${FLOOR:.0f}/hour (or ${FLOOR * 4 * 26:.0f}+/month when hours are not given), "
           f"{MAX_HOURS}h a day or less (or flexible), no country limit.\n")
by_cat = collections.Counter(j["category"] for j in good)
out.append(", ".join(f"{c}: {n}" for c, n in by_cat.most_common()) + "\n")
for j in good[:60]:
    out.append(f"### {j['category']} | {'$%.2f/h quoted' % j['quoted'] if j['quoted'] else '$%.2f/h worked out from weekly or monthly claim' % j['hourly'] if j['hourly'] else 'monthly pay'} | "
               f"{str(j['hours']) + 'h/day' if j['hours'] else 'flexible'} | posted {j['times']}x\n\n"
               + "\n".join("> " + line for line in j["text"][:700].splitlines()) + "\n")
(ROOT / "data" / "market_report.md").write_text("\n".join(out), encoding="utf-8")

with open(ROOT / "data" / "market_jobs.csv", "w", encoding="utf-8-sig", newline="") as f:
    cols = ["category", "quoted", "hourly", "hours", "days", "times", "last"] + keys
    w = csv.writer(f)
    w.writerow(cols + ["meets_floor", "text"])
    for j in sorted(all_jobs, key=lambda j: -j["times"]):
        w.writerow([j[c] for c in cols] + [meets_floor(j), j["text"]])
print("\n".join(out[:out.index(next(x for x in out if x.startswith("\n## Ads that claim")))]))
print("meets floor:", len(good), dict(by_cat))
