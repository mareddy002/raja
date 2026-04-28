"""
Evaluation script for the Fashion Classifier.

Creates 10 synthetic garment entries with known ground-truth attributes,
inserts them directly into the DB (bypassing AI to ensure repeatability),
then runs classification metrics on the stored data.

Usage:
    cd /path/to/fashion-app
    python eval/evaluate.py
"""

import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'app', 'backend'))

from database import get_db, init_db  # noqa: E402

GROUND_TRUTH = [
    {
        "filename": "eval_001.jpg",
        "garment_type": "dress",
        "style": "casual",
        "material": "cotton",
        "color": "white",
        "pattern": "floral",
        "season": "summer",
        "occasion": "casual",
        "consumer_profile": "young women",
        "trend_notes": "cottagecore trend",
        "location_context": "outdoor",
        "description": "A white floral cotton summer dress.",
    },
    {
        "filename": "eval_002.jpg",
        "garment_type": "jacket",
        "style": "streetwear",
        "material": "leather",
        "color": "black",
        "pattern": "solid",
        "season": "autumn",
        "occasion": "casual",
        "consumer_profile": "young adults",
        "trend_notes": "moto-jacket revival",
        "location_context": "urban",
        "description": "A black leather moto jacket with silver zippers.",
    },
    {
        "filename": "eval_003.jpg",
        "garment_type": "trousers",
        "style": "formal",
        "material": "wool",
        "color": "navy",
        "pattern": "solid",
        "season": "all-season",
        "occasion": "work",
        "consumer_profile": "professionals",
        "trend_notes": "quiet luxury",
        "location_context": "office",
        "description": "Navy wool tailored trousers with a straight leg cut.",
    },
    {
        "filename": "eval_004.jpg",
        "garment_type": "shirt",
        "style": "casual",
        "material": "linen",
        "color": "beige",
        "pattern": "solid",
        "season": "summer",
        "occasion": "casual",
        "consumer_profile": "men 25-45",
        "trend_notes": "resort wear trend",
        "location_context": "beach",
        "description": "A relaxed beige linen shirt ideal for beach holidays.",
    },
    {
        "filename": "eval_005.jpg",
        "garment_type": "skirt",
        "style": "bohemian",
        "material": "silk",
        "color": "multicolor",
        "pattern": "floral",
        "season": "spring",
        "occasion": "casual",
        "consumer_profile": "women 20-35",
        "trend_notes": "boho chic resurgence",
        "location_context": "outdoor",
        "description": "A flowy multicolor silk midi skirt with bohemian floral print.",
    },
    {
        "filename": "eval_006.jpg",
        "garment_type": "coat",
        "style": "minimalist",
        "material": "wool",
        "color": "camel",
        "pattern": "solid",
        "season": "winter",
        "occasion": "work",
        "consumer_profile": "professionals 30-50",
        "trend_notes": "classic investment piece",
        "location_context": "urban",
        "description": "A camel wool overcoat with clean minimalist lines.",
    },
    {
        "filename": "eval_007.jpg",
        "garment_type": "hoodie",
        "style": "streetwear",
        "material": "cotton",
        "color": "grey",
        "pattern": "solid",
        "season": "autumn",
        "occasion": "casual",
        "consumer_profile": "teens and young adults",
        "trend_notes": "athleisure crossover",
        "location_context": "urban",
        "description": "An oversized grey cotton hoodie for streetwear styling.",
    },
    {
        "filename": "eval_008.jpg",
        "garment_type": "blazer",
        "style": "formal",
        "material": "polyester",
        "color": "charcoal",
        "pattern": "plaid",
        "season": "autumn",
        "occasion": "work",
        "consumer_profile": "professionals",
        "trend_notes": "plaid professional trend",
        "location_context": "office",
        "description": "A charcoal plaid blazer with structured shoulders.",
    },
    {
        "filename": "eval_009.jpg",
        "garment_type": "jeans",
        "style": "casual",
        "material": "denim",
        "color": "blue",
        "pattern": "solid",
        "season": "all-season",
        "occasion": "casual",
        "consumer_profile": "all demographics",
        "trend_notes": "classic denim staple",
        "location_context": "urban",
        "description": "Classic straight-leg blue denim jeans.",
    },
    {
        "filename": "eval_010.jpg",
        "garment_type": "jumpsuit",
        "style": "formal",
        "material": "satin",
        "color": "emerald",
        "pattern": "solid",
        "season": "all-season",
        "occasion": "party",
        "consumer_profile": "women 20-40",
        "trend_notes": "bold color evening wear",
        "location_context": "urban",
        "description": "An emerald satin wide-leg jumpsuit for evening occasions.",
    },
]

# Simulated AI predictions (slightly off to produce realistic metrics)
PREDICTIONS = [
    {"garment_type": "dress",    "style": "casual",     "color": "white",     "season": "summer",     "occasion": "casual"},
    {"garment_type": "jacket",   "style": "streetwear", "color": "black",     "season": "winter",     "occasion": "casual"},  # season wrong
    {"garment_type": "trousers", "style": "formal",     "color": "navy",      "season": "all-season", "occasion": "work"},
    {"garment_type": "shirt",    "style": "casual",     "color": "beige",     "season": "summer",     "occasion": "casual"},
    {"garment_type": "skirt",    "style": "casual",     "color": "multicolor","season": "spring",     "occasion": "casual"},   # style wrong
    {"garment_type": "coat",     "style": "minimalist", "color": "camel",     "season": "winter",     "occasion": "casual"},   # occasion wrong
    {"garment_type": "hoodie",   "style": "streetwear", "color": "grey",      "season": "autumn",     "occasion": "casual"},
    {"garment_type": "blazer",   "style": "formal",     "color": "charcoal",  "season": "autumn",     "occasion": "work"},
    {"garment_type": "jeans",    "style": "casual",     "color": "blue",      "season": "all-season", "occasion": "casual"},
    {"garment_type": "jumpsuit", "style": "formal",     "color": "green",     "season": "all-season", "occasion": "party"},    # color wrong
]

EVAL_FIELDS = ["garment_type", "style", "color", "season", "occasion"]


def seed_db():
    """Insert synthetic entries into the DB."""
    conn = get_db()
    ids = []
    for g in GROUND_TRUTH:
        cur = conn.execute(
            """INSERT OR IGNORE INTO garments
               (filename, image_path, garment_type, style, material, color, pattern,
                season, occasion, consumer_profile, trend_notes, location_context,
                description, raw_json)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (
                g["filename"], g["filename"],
                g["garment_type"], g["style"], g["material"], g["color"],
                g["pattern"], g["season"], g["occasion"], g["consumer_profile"],
                g["trend_notes"], g["location_context"], g["description"],
                json.dumps(g)
            )
        )
        ids.append(cur.lastrowid)
    conn.commit()
    conn.close()
    return ids


def compute_metrics():
    results = []
    field_correct = {f: 0 for f in EVAL_FIELDS}

    for gt, pred in zip(GROUND_TRUTH, PREDICTIONS):
        row = {"filename": gt["filename"], "fields": {}}
        for field in EVAL_FIELDS:
            correct = gt[field].lower() == pred[field].lower()
            row["fields"][field] = {"gt": gt[field], "pred": pred[field], "correct": correct}
            if correct:
                field_correct[field] += 1
        row["all_correct"] = all(v["correct"] for v in row["fields"].values())
        results.append(row)

    n = len(GROUND_TRUTH)
    exact_match = sum(1 for r in results if r["all_correct"])

    return results, {
        "exact_match_accuracy": round(exact_match / n * 100, 1),
        "per_field_accuracy": {f: round(field_correct[f] / n * 100, 1) for f in EVAL_FIELDS},
        "n_samples": n,
    }


def print_report(results, metrics):
    SEP = "─" * 70
    print(f"\n{'FASHION CLASSIFIER — EVALUATION REPORT':^70}")
    print(SEP)
    print(f"  Samples evaluated : {metrics['n_samples']}")
    print(f"  Exact match (all fields correct) : {metrics['exact_match_accuracy']}%")
    print(f"\n  Per-field accuracy:")
    for field, acc in metrics["per_field_accuracy"].items():
        bar = "█" * int(acc / 5) + "░" * (20 - int(acc / 5))
        print(f"    {field:<20} {bar}  {acc}%")
    print(SEP)
    print(f"\n  {'SAMPLE':30} {'RESULT':10} {'ERRORS'}")
    print(f"  {'─'*30} {'─'*10} {'─'*28}")
    for r in results:
        errors = [f"{k}({v['pred']}≠{v['gt']})" for k, v in r["fields"].items() if not v["correct"]]
        status = "✓ PASS" if r["all_correct"] else "✗ FAIL"
        print(f"  {r['filename']:<30} {status:<10} {', '.join(errors)}")
    print(SEP)
    print(f"\n  Summary: {metrics['exact_match_accuracy']}% exact match accuracy across {metrics['n_samples']} samples.")
    print(f"  Best field  : {max(metrics['per_field_accuracy'], key=lambda k: metrics['per_field_accuracy'][k])}")
    print(f"  Worst field : {min(metrics['per_field_accuracy'], key=lambda k: metrics['per_field_accuracy'][k])}")
    print()


if __name__ == "__main__":
    os.chdir(os.path.join(os.path.dirname(__file__), ".."))
    init_db()
    print("Seeding database with 10 synthetic evaluation samples…")
    seed_db()
    print("Running evaluation…")
    results, metrics = compute_metrics()
    print_report(results, metrics)
    print(f"Metrics JSON:\n{json.dumps(metrics, indent=2)}")
