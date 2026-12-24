# Stock check form for clinics (sample)

A small SurveyCTO phone form for checking medicine stock in a clinic. It skips questions that do not apply, fills in facility details from a file, and works in English and Hausa. Built by Mubarak Adedeji. All data in this repo is made up.

![CI](https://github.com/Mubydeji/surveycto-facility-stock-form/actions/workflows/ci.yml/badge.svg)

## What the form does

An enumerator enters a facility ID. The form looks up the facility name, LGA and type, and last visit's stock for each commodity, from a CSV file that ships with the form. It asks the enumerator to confirm the facility, then asks whether the facility is open today.

| Situation | What the form does |
|---|---|
| Officer does not consent | Ends after the consent question |
| ID is not on the list | Shows a warning and goes no further |
| Enumerator says it is the wrong facility | Goes no further |
| Facility is closed | Skips all stock questions, asks why it is closed (and for details if "other") |
| Commodity is in stock | Asks the quantity (1 to 100000) |
| Quantity is more than 3 times last visit's | Asks the enumerator to confirm the number before moving on |
| Commodity is out of stock | Asks for days out of stock in the last 30 days (1 to 30) instead of a quantity |

Five commodities: artemether-lumefantrine (AL), malaria rapid tests, oxytocin, oral rehydration salts and zinc.

## Files

| File | What it is |
|---|---|
| `form/facility_stock_check.xlsx` | The form (XLSForm: survey, choices and settings sheets) |
| `form/media/facilities.csv` | Preloaded data: 12 made-up facilities with last visit's stock |
| `form/spec.py` | The form written as data. The `.xlsx` is built from this |
| `form/build_form.py` | Rebuilds the `.xlsx` and the CSV from the spec |
| `tests/test_form.py` | Offline checks (see below) |

## Use it on SurveyCTO

1. On your server, go to Design and choose New form, then Upload form definition, and upload `form/facility_stock_check.xlsx`.
2. When asked for attachments, add `form/media/facilities.csv`. Keep the name `facilities.csv`, because the form looks for that name.
3. Deploy the form and try it with IDs 1001 to 1012.

I have not run this form on a live SurveyCTO server. The offline tests below cover the structure and the skip logic. Please test it on a server before field use.

## Tests

    make test

The tests need no server. They check that:
- the form converts to a valid XForm (using the pyxform library);
- every question, choice, hint and error message has an English and a Hausa version, and the two versions use the same `${field}` placeholders;
- every field reference points to a field that exists and is defined earlier;
- every `pulldata()` call names a column that exists in the CSV, and the CSV has no spaces in its column names;
- the skip logic behaves as the table above says, for made-up answer sets (consent refused, wrong ID, closed facility, stock-out, large jump, "other" role);
- the `.xlsx` matches `form/spec.py`, and the file's author is Mubarak Adedeji.

CI runs these tests on Python 3.11 to 3.13, scans the history for secrets, and checks the commit history on a fresh clone.

## Change the form

Edit `form/spec.py`, run `make build`, then `make test`.

## Hausa text

I drafted the Hausa text. A native Hausa speaker has not reviewed it. Have one check it before any field use, especially the medicine names and the two error messages.

## Licence

MIT. See `LICENSE`.
