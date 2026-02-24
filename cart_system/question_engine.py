import json
import random
from textwrap import shorten

QUESTION_TYPES = ["inference", "application", "incorrect_statement", "policy_impact", "elimination"]


def build_summary(text: str, width: int = 220) -> str:
    return shorten(text.replace("\n", " "), width=width, placeholder="...")


def generate_question(news: dict, used_types: set[str]) -> dict:
    remaining = [q for q in QUESTION_TYPES if q not in used_types]
    qtype = random.choice(remaining if remaining else QUESTION_TYPES)

    title = news["title"]
    category = news["category"]
    summary = build_summary(news["text"], width=180)

    stem = {
        "inference": f"Considering the update '{title}', which inference is MOST appropriate for exam analysis?",
        "application": f"If a bank officer applies the development in '{title}', what is the most practical implication?",
        "incorrect_statement": f"With reference to '{title}', identify the statement that is LEAST accurate.",
        "policy_impact": f"What is the likely medium-term impact of '{title}' on {category.lower()} trends?",
        "elimination": f"In SBI/IBPS mains style elimination, which option best aligns with '{title}'?",
    }[qtype]

    correct = f"It reflects a broader policy direction connected to {category} and may influence upcoming exam scenarios."
    distractors = [
        "It has no relation with banking awareness and can be skipped safely.",
        "It is only a static-GK fact with zero policy linkage.",
        "It applies only to state boards, not to national-level bank exams.",
        "It became irrelevant immediately after announcement.",
    ]

    options = distractors + [correct]
    random.shuffle(options)
    correct_idx = options.index(correct) + 1

    question_text = f"{stem}\nContext: {summary}"
    return {
        "question_type": qtype,
        "question_text": question_text,
        "options": options,
        "correct_option": correct_idx,
        "options_json": json.dumps(options),
    }
