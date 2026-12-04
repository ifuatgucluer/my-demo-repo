#!/usr/bin/env python3
"""Explainable AI-assisted categorization for everyday financial transactions."""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

CATEGORY_EXAMPLES = {
    "housing": "kira aidat emlak konut mortgage rent apartment",
    "groceries": "market alışverişi bakkal süpermarket manav gıda yiyecek groceries supermarket migros carrefour",
    "utilities": "elektrik su doğalgaz internet telefon fatura utility bill",
    "transport": "akaryakıt benzin mazot yakıt otobüs metro taksi ulaşım fuel transport petrol istasyonu",
    "health": "eczane doktor hastane ilaç sağlık pharmacy doctor hospital medicine",
    "education": "okul kurs kitap eğitim school course book education",
    "dining": "restoran lokanta yemek kahve cafe restaurant food delivery",
    "shopping": "giyim mağaza kıyafet elektronik alışveriş clothing shopping electronics",
    "subscriptions": "netflix spotify üyelik abonelik aylık ödeme streaming subscription",
    "financial": "banka komisyon faiz kredi kartı havale bank fee interest loan",
    "entertainment": "sinema tiyatro oyun konser eğlence cinema concert entertainment",
    "other": "diğer bilinmeyen other unknown",
}


def _clean(text: str) -> str:
    return re.sub(r"[^\w\s]", " ", str(text).lower(), flags=re.UNICODE)


def categorize_transactions(transactions: list[dict[str, Any]], *, min_confidence: float = 0.12) -> dict[str, Any]:
    """Categorize transactions using transparent TF-IDF similarity to category prototypes."""
    if not 0 <= min_confidence <= 1:
        raise ValueError("min_confidence must be between 0 and 1")
    if not transactions:
        return {"transactions": [], "category_totals": {}, "low_confidence_count": 0, "method": "tfidf-prototype"}
    descriptions = [str(item.get("description", "")).strip() for item in transactions]
    if any(not description for description in descriptions):
        raise ValueError("Each transaction requires a non-empty description.")
    categories = list(CATEGORY_EXAMPLES)
    vectorizer = TfidfVectorizer(ngram_range=(1, 2), token_pattern=r"(?u)\b\w+\b")
    matrix = vectorizer.fit_transform([_clean(CATEGORY_EXAMPLES[category]) for category in categories] + [_clean(text) for text in descriptions])
    prototype_matrix = matrix[: len(categories)]
    transaction_matrix = matrix[len(categories) :]
    similarities = cosine_similarity(transaction_matrix, prototype_matrix)
    categorized = []
    totals: dict[str, float] = {}
    low_confidence_count = 0
    for item, scores in zip(transactions, similarities):
        best_index = int(scores.argmax())
        confidence = float(scores[best_index])
        category = categories[best_index] if confidence >= min_confidence else "other"
        if category == "other" or confidence < 0.3:
            low_confidence_count += 1
        amount = float(item.get("amount", 0))
        if amount < 0:
            raise ValueError("Transaction amount cannot be negative.")
        totals[category] = totals.get(category, 0.0) + amount
        categorized.append({**item, "predicted_category": category, "confidence": round(confidence, 6), "review_required": confidence < 0.3})
    return {
        "transactions": categorized,
        "category_totals": {key: round(value, 2) for key, value in sorted(totals.items())},
        "low_confidence_count": low_confidence_count,
        "method": "tfidf-prototype",
        "policy": "Similarity to transparent category prototypes; review low-confidence predictions before financial reporting.",
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", default="reports/expense_categories.json")
    args = parser.parse_args()
    payload = json.loads(Path(args.input).read_text(encoding="utf-8"))
    report = categorize_transactions(payload if isinstance(payload, list) else payload["transactions"])
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
