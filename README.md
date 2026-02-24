# Current Affairs Retention Training System (CART)

This project helps bank exam aspirants retain 6 months of current affairs using:
- **Spaced repetition**
- **Active recall questions**
- **Daily revision workflows**

## Features

- Upload current affairs PDF files and extract text.
- Automatically split content into independent **News Units**.
- Classify each unit into exam-friendly categories:
  - Banking
  - RBI
  - Economy
  - Government Schemes
  - Reports & Index
  - Appointments
  - International
  - Miscellaneous
- Assign importance score (1–5), with **RBI/Banking/Economy** prioritized.
- Store everything in a persistent **SQLite database**.
- Ask one statement-based 5-option question per unit for retention check.
- Run spaced revisions on: **Day 1, 3, 7, 21, 30, 90, 180**.
- Show concise summary before revision questions.
- Generate new question styles based on question history.
- Activate **Pre-Mains mode** with a 10-day high-frequency daily quiz plan.
- Analytics dashboard:
  - Total news stored
  - Retention percentage
  - Weak categories
  - RBI retention rate
  - Banking retention rate

---

## Project Structure

```text
ca-retention-system/
├── main.py
├── requirements.txt
├── data/                 # SQLite database created here automatically
└── cart_system/
    ├── cli.py
    ├── config.py
    ├── db.py
    ├── pdf_processor.py
    ├── classifier.py
    └── question_engine.py
