"""Split the exported messages into chunks for LLM labelling, and merge the answers back.

    python scripts/label_chunks.py split [--size 130]   -> data/exports/chunks/chunk_NN.tsv
    python scripts/label_chunks.py merge                -> fills `label` in data/exports/messages_labelled.csv

Each chunk line:  <row id> TAB <text, newlines flattened, cut at 600 chars>
Each answer line: <row id> TAB <employer|freelancer|other|unsure>   (data/exports/chunks/labels_NN.tsv)
"""
import argparse
import csv
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXPORTS = ROOT / "data" / "exports"
CHUNKS = EXPORTS / "chunks"
VALID = {"employer", "freelancer", "other"}   # 'unsure' stays blank on purpose


def flat(text, limit=600):
    return " ⏎ ".join(text.split("\n")).replace("\t", " ").strip()[:limit]


def split(size):
    CHUNKS.mkdir(parents=True, exist_ok=True)
    for old in CHUNKS.glob("*.tsv"):
        old.unlink()
    with open(EXPORTS / "messages.csv", encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    for n, start in enumerate(range(0, len(rows), size), 1):
        lines = [f"{i}\t{flat(r['text'])}" for i, r in enumerate(rows[start:start + size], start)]
        (CHUNKS / f"chunk_{n:02d}.tsv").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"{len(rows)} rows -> {n} chunks of up to {size}")


def merge():
    with open(EXPORTS / "messages.csv", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        fields, rows = reader.fieldnames, list(reader)
    answers, bad = {}, 0
    for path in sorted(CHUNKS.glob("labels_*.tsv")):
        for line in path.read_text(encoding="utf-8").splitlines():
            parts = line.strip().split("\t")
            if len(parts) != 2 or not parts[0].isdigit():
                bad += 1
                continue
            answers[int(parts[0])] = parts[1].strip().lower()
    for i, r in enumerate(rows):
        lab = answers.get(i, "")
        r["label"] = lab if lab in VALID else ""
    counts = Counter(r["label"] or ("unsure" if answers.get(i) == "unsure" else "missing/invalid")
                     for i, r in enumerate(rows))
    out = EXPORTS / "messages_labelled.csv"
    with open(out, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    print(f"{len(rows)} rows; answers received for {len(answers)}; malformed lines {bad}")
    print(dict(counts))
    print(f"wrote {out}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["split", "merge"])
    ap.add_argument("--size", type=int, default=130)
    a = ap.parse_args()
    split(a.size) if a.cmd == "split" else merge()
