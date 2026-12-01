# Synthetic demo data: Kisumu HIV + mental health baseline

**Everything in this folder is fake.** The names, phone numbers, CCC numbers and IDs are randomly generated. The charter requires synthetic data only, with no real PHI in git.

The data imitates what Dr. Amina Kamau (coordinator) would upload from a Kenyan HIV clinic. It is a baseline visit with HIV clinical measures plus a Swahili-translated PHQ-9 depression questionnaire. That matches the pains in Dr. Kang's interview: translated instruments, messy Excel exports and SPSS cleanup.

Regenerate it with `python scripts/generate_synthetic_data.py`. The script is seeded, so the output is identical every time.

| File | Rows | Role in the TRE | Used by |
|---|---|---|---|
| `kisumu_baseline_raw.csv` | 240 | The upload. It has identifiers and realistic mess: mixed date formats, Swahili Yes/No (Ndiyo/La), `LDL`, `N/A`, the code `99999` | UC-1 Upload, TRE-02; check passes, so the dataset becomes **Checked** |
| `kisumu_baseline_bad_shape.csv` | 3 | Missing the `visit_date` column | UC-2 Check, so the dataset becomes **CheckFailed**; test S1-UT-03 |
| `kisumu_baseline_dictionary.csv` | 26 | One row per column, with `is_identifier` true/false | `FieldDefinition`, UC-5 Prepare, TRE-07/08 |
| `kisumu_local_terms.csv` | 9 | Site abbreviations (CCC, LDL, LTFU, TI/TO…) | `LocalTerm`, UC-3, TRE-05 |
| `kisumu_baseline_analysis.csv` | 240 | De-identified and prepared. The 5 identifier columns are removed, dates are ISO format, Swahili is normalised to English, and `vl_suppressed`, `phq9_total` and `phq9_severity` are added | UC-8 Explore, UC-9 Chart, TRE-12/13/14 |

## The dataset check rule

The required columns are `patient_id`, `age` and `visit_date`.

## Identifier columns removed by de-identification

`ccc_number`, `participant_name`, `phone_number`, `village`, `date_of_birth`

## Charts the explore screen can demo

- Bar chart: count of participants by `phq9_severity`
- Bar chart: viral suppression (`vl_suppressed`) by `sex`
- Scatter plot: `cd4_count` against `phq9_total`
- Line chart: number of visits per week from `visit_date`
