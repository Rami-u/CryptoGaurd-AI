# Password Human Evaluation Guide

## 1. Purpose
This guide defines the independent human annotation process for evaluating Password Strength V1 (`password_model_pwlds.joblib`) and V2 (`password_model_v2.joblib`) on [password_human_evaluation_100.csv](file:///c:/Users/HP/.gemini/antigravity/scratch/Younes/CryptoGaurd-AI/data/templates/password_human_evaluation_100.csv) (`100` synthetic examples, `PW-001`–`PW-100`).

> [!IMPORTANT]
> **All 100 examples are synthetic, AI-generated, and currently marked `NOT_HUMAN_REVIEWED`.**
> **Do NOT use `zxcvbn` or any ML model to assign labels.** Annotators must classify each password independently using the realistic guessability and attack assumptions below.

---

## 2. Three-Class Annotation Rubric (Guessability & Attack Assumptions)

Assume an attacker can test online rate-limited guesses trivially and can run offline GPU dictionary + rule-mangling attacks (leetspeak, appended digits/years, keyboard walks, and common word combinations):

| Label | Definition & Criteria | Examples of Pattern Types |
| --- | --- | --- |
| **`weak`** | Vulnerable to rapid online guessing or standard offline dictionary/rule-mangling attacks; should trigger an amber block warning before AES encryption. | Under 8 characters; common dictionary words; simple leetspeak (`@→a`, `0→o`); keyboard walks (`qwerty`, `1q2w3e4r`); repeated digits/motifs (`111111`, `12121212`); name/season + year (`Alex1998`, `Summer25`). |
| **`medium`** | Resists basic online guessing and single-word dictionary attacks, but has structural predictability under targeted offline cracking; warrants caution for high-risk data. | 9–14 characters combining 2 unrelated words with digits/symbols (e.g., `Cedar-Bridge42`) or 1 word + mixed case + digits/symbols that is not a common dictionary base. |
| **`strong`** | Resists both online guessing and practical offline brute-force/mangling attacks; safe for high-risk data. | 4+ unrelated words with separators (`18+` chars) or `15+` random mixed-case/digit/symbol characters with no predictable dictionary/keyboard structure. |

---

## 3. Ambiguous / Borderline Cases (Medium vs. Strong)
- **Word + 2 digits + 1 symbol (`9–12` chars, e.g. `Word-42!`):** Annotate as `medium` (single dictionary root is vulnerable to rule-based mangling attacks, even with 4 character classes).
- **Two short capitalized words + 2 digits (`11–14` chars, e.g. `RiverBridge24`):** Annotate as `medium` unless 3+ unrelated words or `16+` characters.
- **Leetspeak dictionary word + digits (`8–11` chars, e.g. `P@ssw0rd1`):** Annotate as `weak` (predictable substitution).

---

## 4. Dual-Review Process & Inter-Annotator Agreement
1. **Primary Annotator:** Fills `human_label` (`weak` / `medium` / `strong`) and `annotator_id` (e.g., `STU-A`).
2. **Second Reviewer (Independent):** Without seeing `human_label` first, records `second_reviewer_label` (`weak` / `medium` / `strong`).
3. **Adjudication:** Both reviewers resolve any disagreement and set `review_status` to `AGREED` or `RESOLVED`.
4. **Inter-Annotator Agreement (Compute After Annotation Only):**
   - Report raw percent agreement: $P_o = \frac{\text{agreed rows}}{100}$.
   - Report unweighted Cohen's kappa ($\kappa = \frac{P_o - P_e}{1 - P_e}$) across `weak`, `medium`, `strong` before adjudication. **Do not fabricate agreement scores.**

---

## 5. Running the Isolated Evaluation Script
Once all 100 rows have `human_label`, `annotator_id`, and `review_status` set to `AGREED` or `RESOLVED` (the script refuses to run if any row is incomplete or unreviewed):
```powershell
.\.venv\Scripts\python.exe -m training.eval_password_human
```
It reports Accuracy, Macro-F1, Per-class Precision/Recall/F1, Confusion Matrix, and all misclassified examples for V1 and V2 separately without tuning thresholds.
