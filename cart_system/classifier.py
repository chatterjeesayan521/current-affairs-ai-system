from __future__ import annotations

KEYWORDS = {
    "RBI": ["rbi", "repo rate", "reverse repo", "monetary policy", "marginal standing facility"],
    "Banking": ["bank", "npa", "basel", "priority sector", "digital rupee", "payment bank"],
    "Economy": ["gdp", "inflation", "fiscal", "current account", "budget", "core sector"],
    "Government Schemes": ["yojana", "scheme", "pm", "mission", "beneficiary", "subsidy"],
    "Reports & Index": ["report", "index", "ranking", "survey", "score", "published"],
    "Appointments": ["appointed", "chairman", "ceo", "director", "secretary", "governor"],
    "International": ["un", "imf", "world bank", "g20", "bilateral", "summit"],
}


PRIORITY_IMPORTANCE = {
    "RBI": 5,
    "Banking": 5,
    "Economy": 4,
    "Government Schemes": 3,
    "Reports & Index": 3,
    "Appointments": 2,
    "International": 2,
    "Miscellaneous": 1,
}


def classify_news_unit(unit: dict[str, str]) -> dict[str, str | int]:
    text = f"{unit['title']} {unit['text']}".lower()
    best_cat = "Miscellaneous"
    best_score = 0

    for category, keywords in KEYWORDS.items():
        score = sum(1 for kw in keywords if kw in text)
        if score > best_score:
            best_score = score
            best_cat = category

    return {
        **unit,
        "category": best_cat,
        "importance": PRIORITY_IMPORTANCE[best_cat],
    }
