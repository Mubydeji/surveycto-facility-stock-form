"""Offline checks of the form file. No SurveyCTO server needed."""
import csv
import re
import sys
from pathlib import Path

import pytest
from openpyxl import load_workbook
from pyxform.xls2xform import convert

ROOT = Path(__file__).resolve().parent.parent
FORM = ROOT / "form" / "facility_stock_check.xlsx"
CSV = ROOT / "form" / "media" / "facilities.csv"
sys.path.insert(0, str(ROOT / "form"))
import spec  # noqa: E402


def sheet(name):
    ws = load_workbook(FORM)[name]
    rows = list(ws.iter_rows(values_only=True))
    head = rows[0]
    return [dict(zip(head, ["" if v is None else v for v in r])) for r in rows[1:]]


@pytest.fixture(scope="module")
def survey():
    return sheet("survey")


@pytest.fixture(scope="module")
def facilities():
    return list(csv.DictReader(open(CSV, encoding="utf-8")))


def test_form_converts_to_xform():
    result = convert(xlsform=str(FORM), warnings=[])
    # SurveyCTO names languages in plain words; pyxform prefers codes such as "English (en)".
    real = [w for w in (result.warnings or []) if "language declarations" not in w]
    assert real == []
    assert "facility_stock_check" in result.xform


def test_file_author_is_clean():
    p = load_workbook(FORM).properties
    assert p.creator == "Mubarak Adedeji" and p.lastModifiedBy == "Mubarak Adedeji"


def test_every_shown_field_has_both_languages(survey):
    for row in survey:
        if row["type"] in ("note", "text", "integer") or row["type"].startswith("select_one"):
            en, ha = row["label:English"], row["label:Hausa"]
            assert en and ha, f"{row['name']}: missing a label"
            assert en != ha or row["name"].endswith(("_grp",)) or "Oxytocin" in en, f"{row['name']}: Hausa label is a copy of English"
        if row["constraint"]:
            assert row["constraint message:English"] and row["constraint message:Hausa"], row["name"]
        if row["hint:English"]:
            assert row["hint:Hausa"], row["name"]


def test_every_choice_has_both_languages():
    for row in sheet("choices"):
        assert row["label:English"] and row["label:Hausa"], row


def test_hausa_keeps_the_same_placeholders(survey):
    for row in survey:
        for key in ("label", "hint"):
            en = set(re.findall(r"\$\{\w+\}", row[f"{key}:English"]))
            ha = set(re.findall(r"\$\{\w+\}", row[f"{key}:Hausa"]))
            assert en == ha, f"{row['name']}: placeholders differ between languages"


def test_field_names_are_unique_and_references_resolve(survey):
    names = [r["name"] for r in survey if r["type"] not in ("end group",)]
    assert len(names) == len(set(names))
    seen = set()
    for r in survey:
        text = " ".join(str(r[k]) for k in ("relevance", "constraint", "calculation", "label:English", "hint:English"))
        for ref in re.findall(r"\$\{(\w+)\}", text):
            assert ref in names, f"{r['name']} uses unknown field {ref}"
            assert ref in seen or ref == r["name"], f"{r['name']} uses {ref} before it is defined"
        if r["type"] != "end group":
            seen.add(r["name"])


def test_choice_lists_exist(survey):
    lists = {r["list_name"] for r in sheet("choices")}
    for r in survey:
        if r["type"].startswith("select_one"):
            assert r["type"].split()[1] in lists


def test_group_begin_and_end_match(survey):
    depth = 0
    for r in survey:
        depth += r["type"] == "begin group"
        depth -= r["type"] == "end group"
        assert depth >= 0
    assert depth == 0


def test_preloaded_columns_exist_in_the_csv(survey, facilities):
    cols = set(facilities[0])
    assert "facility_id_key" in cols
    for r in survey:
        m = re.match(r"pulldata\('(\w+)', '(\w+)', '(\w+)',", r["calculation"])
        if m:
            file, ret, key = m.groups()
            assert file == "facilities" and CSV.name == "facilities.csv"
            assert ret in cols and key == "facility_id_key", r["name"]
    for c in cols:
        assert re.fullmatch(r"\w+", c), f"CSV column '{c}' has a space or symbol"


def test_csv_ids_are_unique_and_match_the_hint(facilities):
    ids = [int(f["facility_id_key"]) for f in facilities]
    assert len(ids) == len(set(ids)) and min(ids) == 1001 and max(ids) == 1012
    hint = next(r for r in spec.survey() if r["name"] == "facility_id")["hint:English"]
    assert "1001 to 1012" in hint


def test_csv_holds_no_real_names(facilities):
    assert all(f["facility_name"].startswith("Demo facility") for f in facilities)


# Skip logic: evaluate each relevance expression for a made-up answer set.

def _py(expr, values):
    expr = re.sub(r"\$\{(\w+)\}", lambda m: f"V[{m.group(1)!r}]", expr)
    expr = re.sub(r"(?<![!<>=])=(?!=)", "==", expr)
    return bool(eval(expr, {"V": values}))  # noqa: S307 (own form file, fixed expressions)


def shown(survey, answers):
    """Names of the fields a user would see, given answers. Groups hide what is inside them."""
    stack, out = [], set()
    for r in survey:
        t = r["type"]
        if t == "end group":
            stack.pop()
            continue
        visible = all(stack) and (not r["relevance"] or _py(r["relevance"], answers))
        if t == "begin group":
            stack.append(visible)
        elif t not in ("start", "end", "today", "calculate") and visible:
            out.add(r["name"])
    return out


class Values(dict):
    def __missing__(self, key):
        return ""


def answers(**kw):
    base = Values(consent="yes", facility_id="1001", facility_name="Demo facility 01", lga="Kubau",
                  facility_type="Dispensary", id_confirm="yes", respondent_role="in_charge",
                  facility_open="yes")
    for c, _, _ in spec.COMMODITIES:
        base.update({f"{c}_prev": 40, f"{c}_in_stock": "yes", f"{c}_qty": 50})
    base.update(kw)
    return base


def test_no_consent_ends_the_form(survey):
    seen = shown(survey, answers(consent="no"))
    assert seen == {"intro", "consent"}


def test_unknown_id_shows_the_warning_only(survey):
    seen = shown(survey, answers(facility_name="", id_confirm=""))
    assert "id_not_found" in seen and "id_confirm" not in seen and "facility_open" not in seen


def test_wrong_facility_stops_the_visit(survey):
    seen = shown(survey, answers(id_confirm="no"))
    assert "facility_open" not in seen and "al_qty" not in seen


def test_open_facility_gets_stock_questions(survey):
    seen = shown(survey, answers())
    assert {"al_in_stock", "al_qty", "zinc_qty"} <= seen
    assert not {"closed_reason", "al_days_out", "al_qty_check"} & seen


def test_closed_facility_skips_stock_and_asks_why(survey):
    seen = shown(survey, answers(facility_open="no"))
    assert "closed_reason" in seen and "closed_reason_other" not in seen
    assert not any(n.endswith(("_in_stock", "_qty", "_days_out")) for n in seen)
    assert "closed_reason_other" in shown(survey, answers(facility_open="no", closed_reason="other"))


def test_stockout_asks_days_not_quantity(survey):
    seen = shown(survey, answers(al_in_stock="no"))
    assert "al_days_out" in seen and "al_qty" not in seen and "al_qty_check" not in seen
    assert "rdt_qty" in seen


def test_large_jump_asks_for_a_check(survey):
    assert "al_qty_check" in shown(survey, answers(al_qty=200))
    assert "al_qty_check" not in shown(survey, answers(al_qty=120))      # exactly 3 times is allowed
    assert "al_qty_check" not in shown(survey, answers(al_qty=500, al_prev=0))  # no earlier figure


def test_role_other_asks_to_specify(survey):
    assert "respondent_role_other" in shown(survey, answers(respondent_role="other"))
    assert "respondent_role_other" not in shown(survey, answers())


def test_file_matches_the_spec(survey):
    """The committed .xlsx must come from spec.py. Run form/build_form.py after changing the spec."""
    expected = spec.survey()
    assert [r["name"] for r in survey] == [r["name"] for r in expected]
    for got, want in zip(survey, expected):
        for key, value in want.items():
            assert got[key] == value, f"{want['name']}.{key}"
