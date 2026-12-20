"""The form, written once as data. build_form.py turns it into the XLSForm file.

Every user-facing string has an English and a Hausa version.
"""

LANGS = ["English", "Hausa"]

# code, English name, Hausa name
COMMODITIES = [
    ("al", "Artemether-lumefantrine (AL)", "Artemether-lumefantrine (AL)"),
    ("rdt", "Malaria rapid test kits (RDT)", "Gwajin zazzabin cizon sauro (RDT)"),
    ("oxy", "Oxytocin", "Oxytocin"),
    ("ors", "Oral rehydration salts (ORS)", "Maganin kara ruwan jiki (ORS)"),
    ("zinc", "Zinc tablets", "Kwayoyin Zinc"),
]

# list name -> list of (value, English, Hausa)
CHOICES = {
    "yes_no": [("yes", "Yes", "Eh"), ("no", "No", "A'a")],
    "role": [
        ("in_charge", "Officer in charge", "Shugaban asibiti"),
        ("pharmacy", "Pharmacy or store staff", "Ma'aikacin kantin magani ko rumbun ajiya"),
        ("chew", "Community health worker (CHEW)", "Ma'aikacin lafiya na al'umma (CHEW)"),
        ("other", "Other", "Wani daban"),
    ],
    "closed_reason": [
        ("holiday", "Public holiday or closed today", "Hutu ko an rufe yau"),
        ("strike", "Strike", "Yajin aiki"),
        ("no_staff", "No staff on duty", "Babu ma'aikata a bakin aiki"),
        ("other", "Other reason", "Wani dalili daban"),
    ],
}

# Columns of the survey sheet, other than the translated ones
BASE_COLS = ["type", "name", "relevance", "constraint", "required", "calculation", "appearance"]
TRANSLATED = ["label", "hint", "constraint message"]


def q(type_, name, label=None, hint=None, relevance="", constraint="", cmsg=None,
      required="", calculation="", appearance=""):
    """One survey row. label, hint and cmsg are (English, Hausa) pairs."""
    row = {"type": type_, "name": name, "relevance": relevance, "constraint": constraint,
           "required": required, "calculation": calculation, "appearance": appearance}
    for key, pair in (("label", label), ("hint", hint), ("constraint message", cmsg)):
        for lang, text in zip(LANGS, pair or ("", "")):
            row[f"{key}:{lang}"] = text
    return row


def survey():
    rows = [
        q("start", "start"), q("end", "end"), q("today", "today"),
        q("note", "intro",
          ("Facility stock check. This is a sample form with made-up data.",
           "Binciken kayan magani a asibiti. Wannan samfurin fom ne mai bayanan karya.")),
        q("select_one yes_no", "consent",
          ("Does the officer agree to take part?", "Shin jami'in ya amince ya shiga?"),
          required="yes"),
        q("begin group", "main", ("Facility stock check", "Binciken kayan magani"),
          relevance="${consent}='yes'"),
    ]
    # Facility ID, then details preloaded from facilities.csv
    rows += [
        q("text", "facility_id", ("Facility ID", "Lambar asibiti"),
          hint=("Valid IDs run from 1001 to 1012.", "Lambobin da suka dace sun fara daga 1001 zuwa 1012."),
          required="yes"),
    ]
    for col in ("facility_name", "lga", "facility_type"):
        rows.append(q("calculate", col, calculation=f"pulldata('facilities', '{col}', 'facility_id_key', ${{facility_id}})"))
    rows += [
        q("note", "id_not_found",
          ("This ID is not on the facility list. Check the number and try again.",
           "Wannan lambar ba ta cikin jerin asibitoci. Duba lambar ka sake gwadawa."),
          relevance="${facility_id} != '' and ${facility_name} = ''"),
        q("select_one yes_no", "id_confirm",
          ("Is this the right facility? ${facility_name}, ${lga} (${facility_type})",
           "Wannan ne asibitin da ake nufi? ${facility_name}, ${lga} (${facility_type})"),
          relevance="${facility_name} != ''", required="yes"),
        q("begin group", "visit", ("Visit details", "Bayanan ziyara"),
          relevance="${id_confirm}='yes'"),
        q("select_one role", "respondent_role", ("Role of the officer answering", "Matsayin jami'in da ke amsawa"),
          required="yes"),
        q("text", "respondent_role_other", ("Specify the role", "Fadi matsayin"),
          relevance="${respondent_role}='other'", required="yes"),
        q("select_one yes_no", "facility_open", ("Is the facility open today?", "Shin asibitin a bude yake yau?"),
          required="yes"),
        q("select_one closed_reason", "closed_reason", ("Why is it closed?", "Me ya sa aka rufe?"),
          relevance="${facility_open}='no'", required="yes"),
        q("text", "closed_reason_other", ("Specify the reason", "Fadi dalilin"),
          relevance="${facility_open}='no' and ${closed_reason}='other'", required="yes"),
        q("begin group", "stock", ("Stock on the shelf today", "Kayan da ke rumbun ajiya yau"),
          relevance="${facility_open}='yes'"),
    ]
    for code, en, ha in COMMODITIES:
        rows += [
            q("begin group", f"{code}_grp", (en, ha)),
            q("calculate", f"{code}_prev",
              calculation=f"pulldata('facilities', '{code}_prev', 'facility_id_key', ${{facility_id}})"),
            q("select_one yes_no", f"{code}_in_stock",
              (f"Is {en} in stock today?", f"Akwai {ha} a rumbun ajiya yau?"), required="yes"),
            q("integer", f"{code}_qty",
              ("How many units are in stock?", "Raka nawa ne ke rumbun ajiya?"),
              hint=(f"Last visit: ${{{code}_prev}} units.", f"Ziyarar da ta gabata: raka ${{{code}_prev}}."),
              relevance=f"${{{code}_in_stock}}='yes'",
              constraint=". >= 1 and . <= 100000",
              cmsg=("Enter a number from 1 to 100000.", "Shigar da lamba daga 1 zuwa 100000."),
              required="yes"),
            q("select_one yes_no", f"{code}_qty_check",
              ("This is much higher than the last visit. Is the number right?",
               "Wannan ya fi na ziyarar da ta gabata nesa. Lambar daidai ce?"),
              relevance=f"${{{code}_in_stock}}='yes' and ${{{code}_prev}} > 0 and ${{{code}_qty}} > 3 * ${{{code}_prev}}",
              constraint=". = 'yes'",
              cmsg=("Go back and correct the number.", "Koma ka gyara lambar."),
              required="yes"),
            q("integer", f"{code}_days_out",
              ("How many days in the last 30 days was it out of stock?",
               "Kwanaki nawa cikin kwanaki 30 da suka wuce babu shi?"),
              relevance=f"${{{code}_in_stock}}='no'",
              constraint=". >= 1 and . <= 30",
              cmsg=("Enter a number from 1 to 30.", "Shigar da lamba daga 1 zuwa 30."),
              required="yes"),
            q("end group", f"{code}_grp_end"),
        ]
    rows += [
        q("end group", "stock_end"),
        q("text", "comments", ("Any comments? (optional)", "Akwai wani sharhi? (ba dole ba)"),
          appearance="multiline"),
        q("end group", "visit_end"),
        q("end group", "main_end"),
    ]
    return rows


def settings():
    return {
        "form_title": "Facility stock check (sample)",
        "form_id": "facility_stock_check",
        "version": "2026122001",
        "default_language": "English",
        "submission_url": "",
        "public_key": "",
    }
