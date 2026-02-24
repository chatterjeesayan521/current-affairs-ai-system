import re
from pathlib import Path


DATE_REGEX = re.compile(r"\b(\d{1,2}[/-]\d{1,2}[/-]\d{2,4}|\d{1,2}\s+[A-Za-z]{3,9}\s+\d{4})\b")


def extract_text_from_pdf(pdf_path: str) -> str:
    try:
        from pypdf import PdfReader
    except ModuleNotFoundError as exc:
        raise RuntimeError(
            "Missing dependency 'pypdf'. Install requirements with: pip install -r requirements.txt"
        ) from exc

    path = Path(pdf_path)
    if not path.exists():
        raise FileNotFoundError(f"PDF file not found: {pdf_path}")

    reader = PdfReader(str(path))
    pages = [page.extract_text() or "" for page in reader.pages]
    text = "\n".join(pages)
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def split_into_news_units(raw_text: str) -> list[dict[str, str]]:
    chunks = [c.strip() for c in re.split(r"\n\s*\n", raw_text) if len(c.strip()) > 120]
    units: list[dict[str, str]] = []

    for chunk in chunks:
        lines = [ln.strip("•- \t") for ln in chunk.splitlines() if ln.strip()]
        if not lines:
            continue
        title = lines[0][:140]
        body = " ".join(lines[1:]) if len(lines) > 1 else lines[0]
        full_text = f"{title}. {body}".strip()
        date_match = DATE_REGEX.search(chunk)
        news_date = date_match.group(0) if date_match else None
        units.append({"title": title, "text": full_text, "news_date": news_date})
    return units
