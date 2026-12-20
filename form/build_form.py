"""Build form/facility_stock_check.xlsx and form/media/facilities.csv from spec.py.

    python form/build_form.py
"""
import csv
import random
import sys
from pathlib import Path

from openpyxl import Workbook

sys.path.insert(0, str(Path(__file__).parent))
import spec  # noqa: E402

HERE = Path(__file__).parent
AUTHOR = "Mubarak Adedeji"

LGAS = ["Kubau", "Jema'a", "Chikun", "Kaduna North", "Makarfi", "Kaduna South"]
TYPES = ["Primary health centre", "Health clinic", "Dispensary"]


def facilities():
    """Made-up facilities. Seeded, so the file is the same every build."""
    rng = random.Random(2026)
    rows = []
    for i in range(12):
        row = {
            "facility_id_key": 1001 + i,
            "facility_name": f"Demo facility {i + 1:02d}",
            "lga": LGAS[i % len(LGAS)],
            "facility_type": TYPES[i % len(TYPES)],
        }
        for code, _, _ in spec.COMMODITIES:
            row[f"{code}_prev"] = rng.choice([0, 0, 12, 25, 40, 60, 90, 150])
        rows.append(row)
    return rows


def survey_columns():
    cols = ["type", "name"]
    for key in spec.TRANSLATED:
        cols += [f"{key}:{lang}" for lang in spec.LANGS]
    return cols + ["relevance", "constraint", "required", "calculation", "appearance"]


def build():
    wb = Workbook()
    ws = wb.active
    ws.title = "survey"
    cols = survey_columns()
    ws.append(cols)
    for row in spec.survey():
        ws.append([row.get(c, "") for c in cols])

    ch = wb.create_sheet("choices")
    ch.append(["list_name", "value"] + [f"label:{lang}" for lang in spec.LANGS])
    for list_name, items in spec.CHOICES.items():
        for value, en, ha in items:
            ch.append([list_name, value, en, ha])

    st = wb.create_sheet("settings")
    s = spec.settings()
    st.append(list(s))
    st.append(list(s.values()))

    p = wb.properties
    p.creator = AUTHOR
    p.lastModifiedBy = AUTHOR
    p.title = "Facility stock check (sample)"
    p.description = p.subject = p.keywords = p.category = ""
    wb.save(HERE / "facility_stock_check.xlsx")

    rows = facilities()
    (HERE / "media").mkdir(exist_ok=True)
    with open(HERE / "media" / "facilities.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    build()
    print("Built form/facility_stock_check.xlsx and form/media/facilities.csv")
