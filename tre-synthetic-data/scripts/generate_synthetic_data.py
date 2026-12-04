"""
Generate the synthetic demo datasets for the Global Health TRE.

Everything this script produces is FAKE. No real person, phone number or ID
appears anywhere. The charter requires synthetic data only (no real PHI in git).

Run from the repo root:
    python scripts/generate_synthetic_data.py

Outputs (in data/synthetic/):
    kisumu_baseline_raw.csv             what Dr. Kamau uploads (messy, has identifiers)
    kisumu_baseline_bad_shape.csv       fails the dataset check (no visit_date column)
    kisumu_baseline_dictionary.csv      one row per column  -> FieldDefinition
    kisumu_local_terms.csv              site abbreviations  -> LocalTerm
    kisumu_baseline_analysis.csv        de-identified + prepared -> what Dr. Kang explores
"""
import csv
import random
from datetime import date, timedelta
from pathlib import Path

SEED = 2026
N_ROWS = 240
OUT = Path(__file__).resolve().parent.parent / "data" / "synthetic"

rng = random.Random(SEED)

FIRST_F = ["Achieng", "Akinyi", "Atieno", "Awino", "Adhiambo", "Anyango", "Auma", "Nafula", "Wanjiku", "Mercy", "Faith", "Grace", "Lilian", "Beatrice", "Rose"]
FIRST_M = ["Otieno", "Odhiambo", "Ochieng", "Omondi", "Onyango", "Owino", "Juma", "Wafula", "Kiprono", "Brian", "Kevin", "Dennis", "Samuel", "Peter", "George"]
LAST = ["Okoth", "Ouma", "Oduor", "Opiyo", "Were", "Odera", "Obura", "Nyongesa", "Wekesa", "Mutua", "Kamau", "Otieno", "Owuor", "Oloo", "Achola"]
VILLAGES = ["Nyalenda A", "Nyalenda B", "Manyatta", "Obunga", "Kondele", "Bandani", "Migosi", "Kolwa", "Dunga", "Usoma"]
PHQ_ITEMS = [f"phq9_q{i}" for i in range(1, 10)]


def fake_phone():
    return "+2547" + "".join(str(rng.randint(0, 9)) for _ in range(8))


def fmt_date_messy(d):
    """Sites mix date formats. The prepare step must normalise them."""
    r = rng.random()
    if r < 0.70:
        return d.strftime("%d/%m/%Y")
    if r < 0.90:
        return d.isoformat()
    return d.strftime("%-d-%b-%y")


def yes_no_messy(v):
    """Some data clerks enter Swahili (Ndiyo = yes, La = no)."""
    if rng.random() < 0.30:
        return "Ndiyo" if v else "La"
    return "Yes" if v else "No"


def sex_messy(s):
    if rng.random() < 0.20:
        return "Mwanamke" if s == "F" else "Mwanaume"
    return s


def make_row(i):
    sex = "F" if rng.random() < 0.62 else "M"
    first = rng.choice(FIRST_F if sex == "F" else FIRST_M)
    age = rng.randint(18, 64)
    dob = date(2025, 1, 1) - timedelta(days=age * 365 + rng.randint(0, 364))
    visit = date(2025, 3, 3) + timedelta(days=rng.randint(0, 120))
    on_art = rng.random() < 0.86
    art_start = visit - timedelta(days=rng.randint(60, 3000)) if on_art else None

    # Viral load: mostly suppressed if on ART. "LDL" = lower than detectable limit.
    if not on_art:
        vl = str(rng.randint(5_000, 250_000))
    elif rng.random() < 0.55:
        vl = "LDL"
    elif rng.random() < 0.75:
        vl = str(rng.randint(20, 999))
    else:
        vl = str(rng.randint(1_000, 80_000))

    cd4 = rng.randint(80, 1200) if on_art else rng.randint(40, 650)

    # PHQ-9 depression items (0-3), correlated through a hidden "mood" level.
    mood = rng.random() ** 2.4  # skewed toward low depression
    phq = [min(3, max(0, round(mood * 3 + rng.gauss(0, 0.6)))) for _ in PHQ_ITEMS]

    missed_doses = min(7, max(0, round(rng.expovariate(1.3)))) if on_art else ""

    row = {
        "patient_id": f"KSM-{i:04d}",
        "ccc_number": f"13939-{rng.randint(10000, 99999)}",
        "participant_name": f"{first} {rng.choice(LAST)}",
        "phone_number": fake_phone(),
        "village": rng.choice(VILLAGES),
        "date_of_birth": fmt_date_messy(dob),
        "age": age,
        "sex": sex_messy(sex),
        "visit_date": fmt_date_messy(visit),
        "on_art": yes_no_messy(on_art),
        "art_start_date": fmt_date_messy(art_start) if art_start else "",
        "viral_load_copies_ml": vl,
        "cd4_count": cd4,
        "missed_doses_7d": missed_doses,
        "pmtct_enrolled": yes_no_messy(sex == "F" and rng.random() < 0.18) if sex == "F" else "",
        "ltfu_flag": yes_no_messy(rng.random() < 0.07),
        "transfer_status": rng.choices(["", "TI", "TO"], weights=[85, 10, 5])[0],
    }
    for name, val in zip(PHQ_ITEMS, phq):
        row[name] = val

    # Realistic mess: missing-value codes, blanks, "N/A".
    if rng.random() < 0.04:
        row["cd4_count"] = 99999  # site code for "not done"
    if rng.random() < 0.03:
        row["phq9_q9"] = ""
    if rng.random() < 0.03:
        row["viral_load_copies_ml"] = "N/A"
    return row


# ---------- data dictionary (drives FieldDefinition + de-identification) ----------
DICTIONARY = [
    # field, label, source label as written on site form, type, is_identifier, allowed / units, notes
    ("patient_id", "Study participant ID", "PID", "string", False, "KSM-0001..", "Study pseudonym; keep for joins"),
    ("ccc_number", "Clinic CCC number", "Nambari ya CCC", "string", True, "", "National HIV clinic number; directly identifying"),
    ("participant_name", "Participant name", "Jina", "string", True, "", "Direct identifier"),
    ("phone_number", "Phone number", "Simu", "string", True, "", "Direct identifier"),
    ("village", "Village", "Kijiji", "string", True, "", "Quasi-identifier at small-area level"),
    ("date_of_birth", "Date of birth", "Tarehe ya kuzaliwa", "date", True, "", "Quasi-identifier; age is kept instead"),
    ("age", "Age (years)", "Umri", "integer", False, "18-64", ""),
    ("sex", "Sex", "Jinsia", "category", False, "F, M", "Site also writes Mwanamke (F) / Mwanaume (M)"),
    ("visit_date", "Baseline visit date", "Tarehe ya ziara", "date", False, "2025", "Mixed formats in raw file"),
    ("on_art", "Currently on ART", "Anatumia ARV", "boolean", False, "Yes, No", "Site also writes Ndiyo / La"),
    ("art_start_date", "ART start date", "Tarehe ya kuanza ARV", "date", False, "", "Blank if not on ART"),
    ("viral_load_copies_ml", "Viral load (copies/mL)", "VL", "integer", False, "copies/mL", "LDL = below detectable limit; N/A = not done"),
    ("cd4_count", "CD4 count (cells/mm3)", "CD4", "integer", False, "cells/mm3", "99999 = test not done"),
    ("missed_doses_7d", "ART doses missed, last 7 days", "Dozi zilizokosa", "integer", False, "0-7", "Self-report"),
    ("pmtct_enrolled", "Enrolled in PMTCT", "PMTCT", "boolean", False, "Yes, No", "Women only"),
    ("ltfu_flag", "Previously lost to follow-up", "LTFU", "boolean", False, "Yes, No", ""),
    ("transfer_status", "Transfer status", "TI/TO", "category", False, "TI, TO, blank", "See local terms"),
] + [
    (f"phq9_q{i}", f"PHQ-9 item {i}", f"PHQ-9 swali {i}", "integer", False, "0-3", "Swahili-translated PHQ-9; 0=Not at all .. 3=Nearly every day")
    for i in range(1, 10)
]

LOCAL_TERMS = [
    ("CCC", "Comprehensive Care Centre: the HIV clinic within a Kenyan health facility. CCC number = the patient's clinic number."),
    ("LDL", "Lower than Detectable Limit: the lab could not detect virus. Treat as suppressed, not as missing."),
    ("LTFU", "Lost to follow-up: patient missed clinic contact for a defined period (site uses 90 days)."),
    ("TI", "Transfer in: patient moved to this clinic from another facility."),
    ("TO", "Transfer out: patient moved from this clinic to another facility."),
    ("PMTCT", "Prevention of Mother-To-Child Transmission programme."),
    ("Ndiyo / La", "Swahili for Yes / No, entered by some data clerks."),
    ("Mwanamke / Mwanaume", "Swahili for woman / man (sex field)."),
    ("99999", "Site code meaning 'test not done' in numeric lab fields. Not a real value."),
]


def to_iso(s):
    if not s:
        return ""
    for fmt in ("%d/%m/%Y", "%Y-%m-%d", "%d-%b-%y"):
        try:
            from datetime import datetime
            return datetime.strptime(s, fmt).date().isoformat()
        except ValueError:
            pass
    return ""


def prepare(row):
    """What process (de-identify) + prepare would produce for the analysis object."""
    identifiers = {f for f, *_rest in DICTIONARY if _rest[3]}
    out = {k: v for k, v in row.items() if k not in identifiers}
    out["sex"] = {"Mwanamke": "F", "Mwanaume": "M"}.get(out["sex"], out["sex"])
    for k in ("on_art", "pmtct_enrolled", "ltfu_flag"):
        out[k] = {"Ndiyo": "Yes", "La": "No"}.get(out[k], out[k])
    for k in ("visit_date", "art_start_date"):
        out[k] = to_iso(out[k])
    vl = out["viral_load_copies_ml"]
    out["vl_suppressed"] = "" if vl in ("N/A", "") else ("Yes" if vl == "LDL" or int(vl) < 1000 else "No")
    out["viral_load_copies_ml"] = "" if vl in ("N/A", "LDL") else vl
    if out["cd4_count"] == 99999:
        out["cd4_count"] = ""
    items = [out[q] for q in PHQ_ITEMS]
    out["phq9_total"] = "" if "" in items else sum(items)
    t = out["phq9_total"]
    out["phq9_severity"] = "" if t == "" else (
        "None-minimal" if t <= 4 else "Mild" if t <= 9 else "Moderate" if t <= 14 else "Moderately severe" if t <= 19 else "Severe")
    return out


def write_csv(path, rows, fields=None):
    fields = fields or list(rows[0].keys())
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    raw = [make_row(i) for i in range(1, N_ROWS + 1)]
    write_csv(OUT / "kisumu_baseline_raw.csv", raw)

    # Matches A6 test fixture S1-UT-03: header patient_id,age only, 3 rows -> CheckFailed
    write_csv(OUT / "kisumu_baseline_bad_shape.csv",
              [{"patient_id": r["patient_id"], "age": r["age"]} for r in raw[:3]])

    write_csv(OUT / "kisumu_baseline_dictionary.csv",
              [dict(zip(["field_name", "label", "source_label", "data_type", "is_identifier", "allowed_values", "notes"],
                        (f, l, s, t, str(i).lower(), a, n))) for f, l, s, t, i, a, n in DICTIONARY])

    write_csv(OUT / "kisumu_local_terms.csv",
              [{"term": t, "definition": d} for t, d in LOCAL_TERMS])

    write_csv(OUT / "kisumu_baseline_analysis.csv", [prepare(r) for r in raw])
    print(f"Wrote 5 files to {OUT}")


if __name__ == "__main__":
    main()
