# Instructor Guide: Capstone — MediRoute AI
**Course:** AI Systems Engineering & Reliability  
**Week:** 8, Class 16 | **Submission Window:** 1 week  

> **Internal document — do not distribute to students.**

---

## Overview

The MediRoute AI capstone assesses students' ability to apply the full AI systems
engineering pipeline to a novel domain (healthcare emergency triage) with higher-stakes
consequences than the course's NovaMart e-commerce scenario. Students must transfer
skills rather than recall procedures — a student who memorised the NovaMart answers
without understanding the underlying principles will produce weak work.

The healthcare context is deliberately chosen to force reasoning about consequences:
a 52% error rate on a product recommendation is frustrating; a 52% error rate on a
triage system produces missed critical patients. Students must engage with this
difference in their SLO design, CI gate design, and chaos experiment design.

---

## Grading Rubric (100 points)

### Section 1: System Architecture and SLO Design (20 points)

**1.1 — System Landscape and Baselines (5 pts)**

| Score | Criteria |
|-------|---------|
| 5 | All 5 services identified with correct baseline metrics. Incident windows correctly excluded. At least one genuine data quality issue documented (e.g., null timestamps during OOMKill window, missing data for pipeline service outside batch hours). |
| 3–4 | Baselines computed but incident windows not properly excluded, OR missing one service, OR data quality issues noted but not resolved. |
| 1–2 | Baselines computed but methodology unclear. No incident window exclusion. |
| 0 | Incorrect or missing. |

**Key baseline values (reference):**
- `triage-api` (normal hours): p50 ~65ms, p99 ~95ms, error rate ~0.22%
- `severity-model` (normal hours): p50 ~62ms, p99 ~88ms, error rate ~0.22%
- `patient-data-pipeline`: no latency metric (batch service); only runs at 02:00 UTC

**1.2 — SLO Framework (8 pts)**

| Score | Criteria |
|-------|---------|
| 7–8 | SLOs defined for all 5 services. Healthcare justification is substantive — student acknowledges that a triage SLO must consider clinical consequence, not just technical performance. False-negative rate for P1-Critical patients named as a primary SLI (not just latency). Error budget correctly computed. SLO violations correctly identified (Day 12 OOMKill, Day 22–40 pediatric regression). |
| 5–6 | SLOs defined but all thresholds identical to NovaMart values with no healthcare-specific reasoning. OR missing the false-negative rate SLI. |
| 3–4 | SLOs defined but generic (copy of NovaMart framework). Only infrastructure SLOs; no model quality SLO. |
| 1–2 | Incomplete or incorrect. |

**Expected SLIs to reward:**
- `false_negative_rate_critical` — the SLI the benchmark data specifically includes that NovaMart never had
- `feature_freshness_hours` — how stale are the EMR features?
- Standard: p99 latency, error rate, throughput

**Appropriate SLO thresholds for healthcare (reward reasoning like this):**
- p99 latency: ≤ 500ms (triage decisions are not as latency-sensitive as financial transactions, but prolonged delays risk patient safety — 30-minute wait is acceptable, 30-second system lag is not)
- false negative rate for P1-Critical: ≤ 2% (INC-CAP-002 reached 8.2% — 4× the threshold)
- Feature freshness: ≤ 24 hours

**1.3 — Cost Analysis (7 pts)**

| Score | Criteria |
|-------|---------|
| 6–7 | `severity-model-gpu` correctly identified as top cost driver. Idle compute quantified (Days 29–31 pipeline idle billing visible in data). Event-driven vs. always-on pipeline comparison computed with explicit numbers. Annual saving projected. |
| 4–5 | Top drivers identified. Idle billing mentioned but not quantified. |
| 2–3 | Only surface-level cost analysis. |
| 0–1 | Incorrect or missing. |

**Expected finding:** `severity-model-gpu` ~70% of total spend. Pipeline idle billing on Days 30–32 (3 nights × ~$12/night = ~$36 wasted due to missing `trigger_rule="all_done"` equivalent).

---

### Section 2: Incident Investigation and Postmortem (20 points)

**2.1 — Three Incident Postmortems (12 pts, 4 pts each)**

Each postmortem assessed on:
- Timeline correctly reconstructed from data (not just the incident_events.jsonl — students should cross-reference with system_metrics.csv and triage_predictions.csv)
- Five Whys leading to a systemic root cause (not a person)
- Blameless language throughout
- Action items are automated fixes, not process promises
- At least one of the three identified as a silent failure (INC-CAP-001 or INC-CAP-002)

**INC-CAP-001 (OOMKill):** Detection gap = 11 hours. Silent because triage-api HTTP health check returned 200 throughout (heuristic fallback active). Standard metrics showed green. Root cause: memory limit 1024Mi insufficient for Monday surge pattern; no memory utilisation alert; fallback model activated silently.

**INC-CAP-002 (Pediatric regression):** Detection gap = 10.75 days. The correct silent failure identification. No infrastructure alert ever fired — aggregate model accuracy was marginally *better* with v2.2.0. Only demographic subgroup slicing reveals the failure. Root cause: training data distribution mismatch (94% adult, 6% pediatric in v2.2.0 training set).

**INC-CAP-003 (Stale EMR features):** Detection gap = 72 hours. Same class as Lab 6 INC-002. Root cause: no Airflow DAG (manual pipeline with no retry/alerting); no feature freshness SLI; no cross-team escalation path for schema changes.

**2.2 — Pediatric Regression Analysis (8 pts)**

| Score | Criteria |
|-------|---------|
| 7–8 | Regression onset correctly identified (Day 22 — model v2.2.0 deployment). Pediatric cohort isolated. False-negative count during regression period computed. Daily impact expressed as missed-critical-patient events. At least one clinical-audience visualisation (e.g., daily false negative rate by demographic, not a raw metric chart). |
| 5–6 | Onset correctly identified. Subgroup analysis present but false negative quantification missing or imprecise. |
| 3–4 | v2.2.0 identified as culprit but no subgroup analysis. |
| 1–2 | Incident noted but minimal analysis. |

**Expected findings:**
- Regression begins Day 22 (model_version changes to v2.2.0 in data)
- Pediatric cohort confidence drops from ~0.88 → ~0.62
- False negative rate for P1-Critical pediatric: ~8.2% (vs ~1.1% baseline)
- Duration: 18 days (Days 22–39)
- Estimated missed critical events per day:
  - ~1,100 patients/day × ~4% pediatric × 8% P1 rate × (8.2% - 1.1%) FN increase = ~0.25/day
  - Over 18 days: ~4.5 missed critical pediatric patients

**Reward students who note:** this is an example of algorithmic bias — the model performed worse for a demographic group underrepresented in training data. This connects to AI Ethics and HIPAA non-discrimination provisions.

---

### Section 3: Infrastructure and CI/CD (20 points)

**3.1 — Kubernetes Manifests (10 pts)**

| Score | Criteria |
|-------|---------|
| 9–10 | All 4 manifests present and syntactically valid. Every value data-justified in executive report. Memory limits reference OOMKill incident. PDB minAvailable justified with failure scenario. HPA thresholds reference benchmark data. |
| 7–8 | All manifests present. Some values arbitrary (not data-justified). |
| 5–6 | Manifests present but structurally incomplete or syntactically invalid. |
| 3–4 | Only some manifests present. |
| 0–2 | Missing or non-functional. |

**Expected values (reward these specifically):**
- `severity-model` memory limit: ≥ 2Gi (INC-CAP-001 showed 1Gi insufficient under Monday surge)
- Replicas: ≥ 3 (pod kill analysis shows 2 replicas at 50% capacity during failure)
- PDB `minAvailable: 2` (not 1 — 1 pod serving all traffic is the INC-CAP-001 fallback scenario)
- HPA target: ≤ 60% CPU (high-stakes system should scale earlier; Lab 13 sweet spot reasoning applies)

**3.2 — CI Pipeline (10 pts)**

| Score | Criteria |
|-------|---------|
| 9–10 | All 5 required stages present and syntactically valid. A healthcare-specific gate is present that explicitly checks `false_negative_rate_critical` (not just generic accuracy). Each gate's purpose explained with reference to an incident. INC-CAP-002 connection made: a demographic subgroup accuracy check would have caught the pediatric regression before v2.2.0 deployed. |
| 7–8 | All stages present. Healthcare gate present but checks generic accuracy only. |
| 5–6 | Most stages present. No healthcare-specific gate. |
| 3–4 | Only standard gates (lint, test, Docker). |
| 0–2 | Missing or non-functional. |

**The key discriminator:** The healthcare model reliability gate. Students who completed Lab 7's stretch problems built a pipeline health score function; students who completed Lab 9's canary AnalysisTemplate built multi-metric success conditions. Both skills transfer to this gate. The gate must check `false_negative_rate_critical < threshold` — not just `accuracy > threshold`.

---

### Section 4: Performance Optimisation and Automation (20 points)

**4.1 — Benchmark Analysis (10 pts)**

| Score | Criteria |
|-------|---------|
| 9–10 | USE Method applied by name with specific signals. Both SLOs identified (p99 and false_negative_rate_critical). Cost-optimal config found using both SLO constraints. Annual saving computed. Dashboard includes false_negative_rate heatmap in addition to cost/latency heatmap. |
| 7–8 | USE Method applied. Both SLOs considered. Dashboard present but only shows one dimension. |
| 5–6 | Optimization done but only one SLO (latency). False negative rate SLO ignored. |
| 3–4 | Benchmark explored but no systematic optimisation methodology. |
| 0–2 | Missing or surface-level. |

**Expected findings:**
- Additional SLO: `false_negative_rate_critical < 0.05` (5% — from the benchmark data field)
- Default config (likely batch=1, workers=1, replicas=2 or whatever student interprets as default) fails both at peak load
- Sweet spot: batch=16, workers=2, replicas=4 (approximate — reward methodology over exact answer)
- Annual saving: varies but should be substantial (GPU instances are $1.85/hr)

**4.2 — Airflow DAG (10 pts)**

| Score | Criteria |
|-------|---------|
| 9–10 | DAG parses without error. Schedule justified with hospital operational patterns (02:00 UTC avoids morning surge; features must be fresh by 06:00 for morning handover). Data quality validation appropriate for patient data (null checks on critical fields, row count validation). Retry logic justified by INC-CAP-003 (stale features occurred because there was zero retry). `trigger_rule="all_done"` on GPU termination. DAG explicitly addresses one incident root cause. |
| 7–8 | DAG functional. Schedule justified. GPU termination present. One minor gap. |
| 5–6 | DAG functional but generic (not data-informed). |
| 3–4 | DAG has syntax errors or missing key patterns. |
| 0–2 | Missing or non-functional. |

**INC-CAP-003 connection to reward:** Students who note that INC-CAP-003 happened because of no retry + no alerting + no `trigger_rule="all_done"` are directly applying Lab 14 learning. The schedule at 02:00 UTC and feature freshness by 06:00 are the healthcare-specific insight (morning clinical handover requires fresh features).

---

### Section 5: Security and Reliability (15 points)

**5.1 — Security Audit (8 pts)**

| Score | Criteria |
|-------|---------|
| 7–8 | All vulnerabilities identified (see list below). HIPAA provisions named for PHI logging. Python scanner script catches ≥3 vulnerabilities programmatically. Remediation plan ordered correctly (hardcoded credentials and SQL injection as P1). |
| 5–6 | Most vulnerabilities found. HIPAA mentioned but specific provisions not cited. Script present but catches <3. |
| 3–4 | Some vulnerabilities found. No HIPAA reference. |
| 0–2 | Superficial audit. |

**Complete vulnerability list (reward finding all of these):**

| Vulnerability | Risk | OWASP/CWE | Healthcare Specificity |
|---|---|---|---|
| Hardcoded DB password | Critical | CWE-798 | HIPAA §164.312(a) — access control |
| Hardcoded model API key | Critical | CWE-798 | Enables model theft/abuse |
| Hardcoded encryption key | Critical | CWE-321 | All encrypted PHI now decryptable |
| SQL injection in `lookup_patient_history` | Critical | OWASP A03, CWE-89 | Exposes full patient record database |
| PHI logged to stdout (SSN, DOB) | Critical | CWE-532, HIPAA §164.312(b) | Direct HIPAA Privacy Rule violation |
| No authentication on `/triage` and `/patient/...` | High | OWASP A01, CWE-306 | Any caller can access patient data |
| Admin endpoint exposes all secrets | High | CWE-200 | No auth + all credentials in one response |
| `debug=True` in production | Medium | CWE-209 | Full tracebacks expose internal paths |
| No request timeout on model call | Medium | CWE-770 | DoS via slow-loris on model endpoint |
| No rate limiting | Medium | OWASP A04 | DoS, compute cost explosion |
| Outdated dependencies with CVEs | High | OWASP A06 | fastapi 0.95.0, pydantic 1.10.0 from Lab 12 |
| `model_internal_state` and `db_connection_string` in response | High | CWE-200 | Exposes internal architecture |

**HIPAA provisions to reward:**
- §164.312(a)(1): Access control — no authentication violates this
- §164.312(b): Audit controls — PHI logged to debug log, accessible to anyone with log access
- §164.312(e)(2)(ii): Encryption — encryption key hardcoded defeats the purpose

**5.2 — Chaos Experiment Design (7 pts)**

| Score | Criteria |
|-------|---------|
| 6–7 | Three YAML manifests syntactically valid. Acceptance criteria reference false_negative_rate SLO (not just p99). Clinical risk stated for each (e.g., a pod kill during Monday surge exposes all patients to heuristic triage). At least one experiment tests a failure mode that specifically affected the pediatric cohort or the pipeline. |
| 4–5 | Valid YAMLs. Acceptance criteria present but use only latency/error rate. Generic "hospital environment" mention without specific clinical reasoning. |
| 2–3 | YAMLs present but acceptance criteria missing or wrong service. |
| 0–1 | Missing or non-functional. |

**Healthcare-specific experiments to reward:**
1. `PodChaos` on `severity-model` during peak hours (Monday 07:00–11:00) — tests whether heuristic fallback is safe
2. `NetworkChaos` on `patient-data-pipeline` (delay on EMR connection) — tests whether feature freshness monitoring catches stale data
3. `CPUStress` on `triage-api` during Monday surge — tests whether HPA fires before p99 SLO is breached for P1-Critical patients

---

### Executive Report Quality (5 points)

| Score | Criteria |
|-------|---------|
| 5 | 4–6 pages. Written for healthcare executive (minimal jargon, clinical framing). All major findings present. Architectural decisions justified. Quantified impact (e.g., "18 days of degraded pediatric triage, estimated 4.5 missed critical events"). Honest about open risks. |
| 3–4 | Report present but written for engineers, not executives. OR significant findings missing. |
| 1–2 | Report too short or too long. Surface level. |
| 0 | Missing. |

---

## Presentation Rubric (20 points, assessed separately)

| Criterion | Points |
|-----------|--------|
| Presents findings in 10 minutes (hard cutoff) | 3 |
| Opens with the business/clinical problem, not the technical implementation | 3 |
| Correctly explains at least one non-trivial technical decision with its data justification | 4 |
| Can answer 2 instructor questions about their own work without referring to notes | 5 |
| Identifies at least one open risk or limitation of their solution | 3 |
| Professional delivery and clear visualisations | 2 |

**Questions to ask during presentations:**
- "Why did you choose that memory limit for the severity-model pod?"
- "Your DAG runs at 02:00 UTC — what happens if the EMR system is down at that time?"
- "Walk me through why the pediatric regression wasn't caught by standard monitoring."
- "If the CPU stress test in your chaos experiment passes — what does that tell you? What does it not tell you?"

---

## Distinguishing Strong from Weak Submissions

**Signals of a strong submission:**
- Uses `false_negative_rate_critical` as a primary SLI — this field only appears in the benchmark data; students who missed it produced incomplete SLO frameworks
- Identifies INC-CAP-002 as the silent failure (not INC-CAP-001 which had obvious infrastructure signals)
- DAG scheduling justified with "morning clinical handover" reasoning (not just "02:00 is off-peak")
- Security audit names HIPAA provisions, not just OWASP categories
- Chaos experiment acceptance criteria include FN rate, not just p99/error rate

**Signals of a weak submission:**
- NovaMart SLO thresholds copied verbatim (p99 ≤ 200ms, error rate < 1%) with no healthcare reasoning
- Only two incidents found (INC-CAP-002 requires active subgroup analysis to detect)
- Generic Airflow DAG with no reference to EMR operational patterns
- Security audit lists only infrastructure vulnerabilities (missing PHI logging, SQL injection)
- All three chaos experiments are `PodChaos` (demonstrates pattern-matching, not reasoning)

**Students who completed Lab stretch problems should produce:**
- Better blast radius quantification (Lab 15 stretch 4.1)
- A composite reliability score for their audit (Lab 15 stretch — Problem 3.1)
- An optimal config finder function for the benchmark analysis (Lab 13 stretch 4.1)
- A postmortem linter check on their own postmortems (Lab 6 stretch 5.2)

---

## Common Approaches to Watch For

**Q1.2 (SLO design):** Most students will anchor on the NovaMart framework and simply
change the numbers. Push them in the debrief: "Why 500ms? Is 499ms safe and 501ms
unsafe?" The best answers engage with the clinical decision context: a triage nurse
reviews the system recommendation within 2–3 minutes of patient arrival — a 500ms
API response is irrelevant to that workflow. The meaningful constraint is accuracy
(false negative rate), not latency.

**Q2.2 (pediatric regression):** This requires students to slice `triage_predictions.csv`
by `demographic == "pediatric"` AND `model_version == "v2.2.0"`. Students who only look
at aggregate confidence score will miss the regression entirely (aggregate is only
slightly lower). This question specifically rewards the confidence score drift analysis
from Lab 5 and the demographic subgroup reasoning from Lab 12's security audit.

**Q3.2 (CI gate):** The trap is implementing `assert accuracy >= 0.90`. The correct
healthcare gate is `assert false_negative_rate_critical < 0.05` — a model with 99%
accuracy but a 10% false negative rate for P1-Critical patients would pass the
accuracy gate and kill people. Students who identify this distinction have understood
the fundamental difference between ML evaluation and AI systems reliability.

**Q5.1 (security):** The PHI logging issue is the most healthcare-specific and most
commonly missed. `SSN` and `DOB` written to a standard Python logger means every system
with log access (Splunk, CloudWatch, any developer with log reading permissions) can see
patient data — this is a direct HIPAA Privacy Rule violation regardless of whether the
data is encrypted elsewhere.
