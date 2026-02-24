from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)
DB_PATH = DATA_DIR / "cart.db"
REVISION_DAYS = [1, 3, 7, 21, 30, 90, 180]
CATEGORIES = [
    "Banking",
    "RBI",
    "Economy",
    "Government Schemes",
    "Reports & Index",
    "Appointments",
    "International",
    "Miscellaneous",
]
