from __future__ import annotations

from datetime import date

from .classifier import classify_news_unit
from .db import (
    activate_premains,
    complete_premains_item,
    get_due_revisions,
    get_new_items_for_retention_check,
    get_stats,
    get_today_premains_items,
    get_used_question_types,
    init_db,
    insert_news_units,
    save_question_attempt,
    update_after_attempt,
)
from .pdf_processor import extract_text_from_pdf, split_into_news_units
from .question_engine import build_summary, generate_question


def ask_question(item, session_type: str, show_summary: bool = False) -> None:
    used = get_used_question_types(item["id"])
    question = generate_question(item, used)

    print("\n" + "=" * 72)
    print(f"News ID: {item['id']} | Category: {item['category']} | Importance: {item['importance']}")
    if show_summary:
        print(f"Quick summary: {build_summary(item['text'])}")
    print(question["question_text"])
    print("\nOptions:")
    for i, opt in enumerate(question["options"], start=1):
        print(f"  {i}. {opt}")

    selected = get_option_input()
    is_correct = selected == question["correct_option"]
    print("✅ Correct!" if is_correct else f"❌ Incorrect. Correct option was {question['correct_option']}.")

    save_question_attempt(
        news_id=item["id"],
        question_type=question["question_type"],
        question_text=question["question_text"],
        options_json=question["options_json"],
        correct_option=question["correct_option"],
        selected_option=selected,
        is_correct=is_correct,
        session_type=session_type,
    )
    update_after_attempt(item["id"], question["question_type"], is_correct)


def get_option_input() -> int:
    while True:
        raw = input("Select option (1-5): ").strip()
        if raw in {"1", "2", "3", "4", "5"}:
            return int(raw)
        print("Please enter a valid option from 1 to 5.")


def upload_pdf_flow() -> None:
    path = input("Enter PDF path: ").strip()
    try:
        raw_text = extract_text_from_pdf(path)
    except Exception as exc:
        print(f"Unable to read PDF: {exc}")
        return

    units = split_into_news_units(raw_text)
    if not units:
        print("No valid news units found. Try another PDF.")
        return

    classified = [classify_news_unit(unit) for unit in units]
    inserted = insert_news_units(classified)
    print(f"Added {inserted} news units to the system.")


def retention_check_flow() -> None:
    items = get_new_items_for_retention_check()
    if not items:
        print("No new items pending for retention check.")
        return

    print(f"Running retention check for {len(items)} new items.")
    for item in items:
        ask_question(item, session_type="retention_check", show_summary=False)


def revision_flow() -> None:
    today = date.today().isoformat()
    items = get_due_revisions(today)
    if not items:
        print("No due revision items for today.")
        return

    print(f"Today's revision queue: {len(items)} items.")
    for item in items:
        ask_question(item, session_type="revision", show_summary=True)


def stats_flow() -> None:
    stats = get_stats()
    print("\nRetention Analytics")
    print("-" * 40)
    print(f"Total news stored: {stats['total']}")
    print(f"Retention percentage: {stats['retention_percent']}%")
    print(f"RBI retention rate: {stats['rbi_rate']}%")
    print(f"Banking retention rate: {stats['banking_rate']}%")
    print("Weak categories:")
    if not stats["weak_categories"]:
        print("  None 🎉")
    else:
        for cat, count in stats["weak_categories"]:
            print(f"  - {cat}: {count}")


def premains_flow() -> None:
    exam_date = input("Enter exam date (YYYY-MM-DD): ").strip()
    try:
        activate_premains(exam_date)
    except ValueError:
        print("Invalid date format. Please use YYYY-MM-DD.")
        return

    today = date.today().isoformat()
    items = get_today_premains_items(today)
    if not items:
        print("Pre-mains mode activated, but no items scheduled for today.")
        return

    print(f"Pre-mains daily quiz loaded with {len(items)} items.")
    for item in items:
        ask_question(item, session_type="premains", show_summary=True)
        complete_premains_item(today, item["id"])


def main() -> None:
    init_db()
    while True:
        print("\n=== Current Affairs Retention Trainer (CART) ===")
        print("1. Upload new CA PDF")
        print("2. Run today's retention check")
        print("3. Run today's revision session")
        print("4. View retention statistics")
        print("5. Activate pre-mains mode")
        print("6. Exit")

        choice = input("Choose an option: ").strip()
        if choice == "1":
            upload_pdf_flow()
        elif choice == "2":
            retention_check_flow()
        elif choice == "3":
            revision_flow()
        elif choice == "4":
            stats_flow()
        elif choice == "5":
            premains_flow()
        elif choice == "6":
            print("Good luck with your exam preparation! 🚀")
            break
        else:
            print("Invalid choice. Please select from menu.")


if __name__ == "__main__":
    main()
