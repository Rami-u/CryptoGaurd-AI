# PII Human Evaluation Guide

## 1. Purpose
This guide defines the manual human review and annotation workflow for CryptoGuard AI's Sensitive-Data / PII Detector using [pii_human_evaluation_150.csv](file:///c:/Users/HP/.gemini/antigravity/scratch/Younes/CryptoGaurd-AI/data/templates/pii_human_evaluation_150.csv) (`150` diverse synthetic examples, `PII-001`–`PII-150`).

> [!IMPORTANT]
> All 150 examples are **AI-generated synthetic placeholders** (`annotation_status = AI_GENERATED_NOT_HUMAN_REVIEWED`). Human annotation fields (`binary_pii_label`, `annotator_id`, `reviewer_agreement`) are intentionally empty. Do **not** use model predictions as ground truth or claim AI-generated examples are human-validated until human reviewers verify and sign off every row.

---

## 2. Privacy & Safety Rules
1. **Never enter real personal data.** Use only fictional names, `@example.org/.test/.net` emails, `555`/fictional phone numbers, Luhn test cards, and synthetic IDs.
2. **Preserve Arabic & mixed Arabic/English text** in UTF-8 without stripping diacritics or Arabic numerals (`٠–٩`).

---

## 3. Annotation Rules & Ambiguous Cases
- **Binary PII Label (`binary_pii_label`):**
  - `pii`: Contains any personal contact, identity, credential, financial, or government identifier (`name`, `email`, `international_phone`, `egyptian_phone`, `street_address`, `account_id`, `employee_id`, `pin`, `iban`, `multiple_pii`, or PII in `arabic_or_mixed`).
  - `no_pii`: Benign operational, scheduling, or numeric text (e.g., `Order 1234567890123456`, `room 314`, `19 December`, `49 milliseconds`).
- **Ambiguous Cases:**
  1. **Benign IDs vs. Account/Employee IDs:** Order/invoice numbers (`Order 1234567890123456`) with no customer/account context are `no_pii`; explicit account/employee identifiers (`ACCT-TEST-84721`, `EMP-DEMO-1042`) are `pii`.
  2. **International Phone Numbers:** Formats like `+1 202-555-0147` or `+44 20 7946 0958` are still `pii` in human ground truth even though CryptoGuard AI's rule engine only flags Egyptian mobile numbers (`010/011/012/015`).
  3. **Arabic Contextual PII:** Arabic names (`نور علي`) are `pii` in ground truth, even though Arabic contextual ML is out of scope per Spec §2 non-goals.

---

## 4. Exact Entity-Span Annotation Instructions (`expected_entity_span`)
1. Record **0-indexed Python slice offsets** `start:end` so that `text[start:end]` equals the exact PII substring (excluding trailing periods/commas unless part of the entity).
   - *Single span example:* `"Email test@example.org today."` → `6:22` (`text[6:22] == "test@example.org"`).
2. For **multiple entities** in one sentence, separate spans with a semicolon (`;`) in appearance order.
   - *Multi-span example:* `"Contact Sara at sara@example.test now."` → `8:12;16:33`.
3. For **`no_pii`** examples, enter `none`.
   - *No-PII example:* `"Meeting tomorrow at noon."` → `none`.

---

## 5. Second-Review Process & Inter-Annotator Agreement
1. **Primary Annotator:** Verifies `expected_pii_category` and `expected_entity_span`, assigns `binary_pii_label` (`pii` or `no_pii`), and enters `annotator_id` (e.g., `STU-A`).
2. **Second Reviewer:** Independently checks `binary_pii_label` and `expected_entity_span`, records `reviewer_agreement` (`AGREE` or `DISAGREE` before adjudication), resolves any disagreement with the primary annotator, and updates `annotation_status` from `AI_GENERATED_NOT_HUMAN_REVIEWED` to `AGREED` or `RESOLVED`.
3. **Inter-Annotator Agreement (Compute After Review Only):**
   - Compute raw agreement $P_o$ and Cohen's kappa ($\kappa$) on `binary_pii_label` across all 150 rows prior to adjudication, plus exact-span agreement rate. **Never fabricate agreement values.**

---

## 6. Running the Isolated Evaluation Script
Once all 150 rows have `binary_pii_label`, `annotator_id`, `reviewer_agreement`, and `annotation_status` set to `AGREED` or `RESOLVED` (the script refuses to run if any row is incomplete or unreviewed):
```powershell
.\.venv\Scripts\python.exe -m training.eval_pii_human
```
