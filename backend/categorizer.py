"""Transaction categorization using Scikit-learn TF-IDF + LogisticRegression
with a keyword fallback rule for the 5 LedgerMind proposal categories.
"""

from __future__ import annotations

import re
from functools import lru_cache

VALID_CATEGORIES = (
    "Food and supplies",
    "Office expenses",
    "Equipment",
    "Transportation",
    "Other expenses",
)

# Synthetic labeled training examples aligned with the proposal categories.
TRAINING_DATA: list[tuple[str, str]] = [
    # Food and supplies
    ("GREENVALLEY FOODS CATERING", "Food and supplies"),
    ("CITY BREW SUPPLIES COFFEE", "Food and supplies"),
    ("FRESHMART WHOLESALE GROCERY", "Food and supplies"),
    ("QUICKCAFE SUPPLIES SNACKS", "Food and supplies"),
    ("URBAN PANTRY LTD", "Food and supplies"),
    ("BAKERY COFFEE MEETING SNACKS", "Food and supplies"),
    ("GROCERY MART OFFICE TEA MILK", "Food and supplies"),
    ("RESTAURANT TEAM LUNCH CATERING", "Food and supplies"),
    ("SUPERMARKET WATER BOTTLES PANTRY", "Food and supplies"),
    # Office expenses
    ("ACME OFFICE SUPPLIES", "Office expenses"),
    ("METRO STATIONERY HUB", "Office expenses"),
    ("PAKPRINT SOLUTIONS PRINTING", "Office expenses"),
    ("SUMMIT PAPER MILLS", "Office expenses"),
    ("POS OFFICE DEPOT NOTEBOOKS", "Office expenses"),
    ("COURIER PRINTER INK REFILL", "Office expenses"),
    ("BRIGHTSPARK ELECTRICIANS OFFICE REPAIR", "Office expenses"),
    ("STATIONERY PENS FOLDERS PAPER", "Office expenses"),
    ("PRINTING TONER CARTRIDGE", "Office expenses"),
    # Equipment
    ("TECHCORE HARDWARE LTD LAPTOP", "Equipment"),
    ("NOVA TECH DISPLAYS MONITOR", "Equipment"),
    ("HARDWARE STORE ERGONOMIC CHAIR", "Equipment"),
    ("OFFICE DESK FURNITURE EQUIPMENT", "Equipment"),
    ("COMPUTER KEYBOARD MOUSE SERVER", "Equipment"),
    ("NETWORK ROUTER SWITCH HARDWARE", "Equipment"),
    ("PRINTER SCANNER MACHINE", "Equipment"),
    # Transportation
    ("SWIFTRIDE LOGISTICS DELIVERY", "Transportation"),
    ("APEX FUEL STATION PETROL", "Transportation"),
    ("EXPRESS COURIER CO SHIPPING", "Transportation"),
    ("UBER BUSINESS RIDE DOWNTOWN", "Transportation"),
    ("PETROL PUMP CITY HIGHWAY", "Transportation"),
    ("TAXI RIDE AIRPORT TRAVEL", "Transportation"),
    ("DIESEL FUEL STATION", "Transportation"),
    ("FREIGHT LOGISTICS TRANSPORT", "Transportation"),
    # Other expenses
    ("CLOUDDESK SOFTWARE INC SUBSCRIPTION", "Other expenses"),
    ("CARD CLOUDDESK SOFTWARE INC", "Other expenses"),
    ("CLOUD SOFTWARE SAAS SUBSCRIPTION", "Other expenses"),
    ("DELTA MAINTENANCE SERVICES", "Other expenses"),
    ("SOFTWARE LICENSE ANNUAL FEE", "Other expenses"),
    ("INTERNET BROADBAND BILL", "Other expenses"),
    ("INSURANCE PREMIUM PAYMENT", "Other expenses"),
    ("BANK SERVICE CHARGE FEE", "Other expenses"),
    ("CONSULTING LEGAL FEE", "Other expenses"),
]

KEYWORD_RULES: list[tuple[str, tuple[str, ...]]] = [
    (
        "Food and supplies",
        ("food", "catering", "coffee", "brew", "cafe", "bakery", "grocery", "pantry", "snack", "tea", "milk", "freshmart"),
    ),
    (
        "Office expenses",
        ("office", "stationery", "paper", "print", "ink", "toner", "notebook", "electrician", "pakprint"),
    ),
    (
        "Equipment",
        ("hardware", "laptop", "computer", "monitor", "display", "chair", "desk", "server", "router", "techcore", "nova tech"),
    ),
    (
        "Transportation",
        ("fuel", "petrol", "diesel", "uber", "taxi", "ride", "courier", "logistics", "transport", "shipping", "swiftride"),
    ),
    (
        "Other expenses",
        ("software", "cloud", "subscription", "maintenance", "license", "internet", "insurance", "legal", "consulting"),
    ),
]


def _normalize(text: str) -> str:
    return re.sub(r"[^a-z0-9\s]+", " ", (text or "").lower()).strip()


def _keyword_fallback(text: str) -> str:
    cleaned = _normalize(text)
    for category, keywords in KEYWORD_RULES:
        if any(re.search(rf"\b{re.escape(keyword)}s?\b", cleaned) for keyword in keywords):
            return category
    return "Other expenses"


@lru_cache(maxsize=1)
def _build_model():
    """Train the baseline Scikit-learn pipeline once per process (if installed)."""
    try:
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.linear_model import LogisticRegression
        from sklearn.pipeline import Pipeline

        texts = [_normalize(t) for t, _ in TRAINING_DATA]
        labels = [label for _, label in TRAINING_DATA]
        pipeline = Pipeline(
            [
                ("tfidf", TfidfVectorizer(ngram_range=(1, 2), min_df=1)),
                ("clf", LogisticRegression(max_iter=500, random_state=42)),
            ]
        )
        pipeline.fit(texts, labels)
        return pipeline
    except Exception:
        return None


def categorize_transaction(description: str, tx_type: str = "debit") -> str:
    """Categorize a transaction description into one of the 5 expense groups or Income."""
    if (tx_type or "").lower() == "credit":
        return "Income"

    cleaned = _normalize(description)
    if not cleaned:
        return "Other expenses"

    # Prefer keyword match when description strongly matches a known term,
    # otherwise use the trained Scikit-learn model.
    model = _build_model()
    if model is not None:
        try:
            probs = model.predict_proba([cleaned])[0]
            best_idx = int(probs.argmax())
            best_prob = float(probs[best_idx])
            if best_prob >= 0.35:
                return str(model.classes_[best_idx])
        except Exception:
            pass

    return _keyword_fallback(cleaned)
