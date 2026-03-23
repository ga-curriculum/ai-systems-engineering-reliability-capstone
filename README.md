# Capstone Project: MediRoute AI — Emergency Department Intelligence Platform
**Course:** AI Systems Engineering & Reliability  
**Week:** 8, Class 16  
**Submission window:** 1 week from distribution date  
**Format:** Individual  

---

## Scenario

A regional hospital network operating across 8 hospitals has deployed **MediRoute AI**,
an emergency department intelligence platform. The system receives patient intake data
from bedside tablets, predicts triage severity levels (P1-Critical through P4-Non-Urgent),
and routes patients to appropriate care pathways in real time.

The platform consists of five services:

| Service | Role |
|---------|------|
| `triage-api` | FastAPI gateway receiving patient intake from ED tablets |
| `severity-model` | GPU-backed PyTorch model producing triage predictions |
| `routing-engine` | Downstream service routing patients to care pathways |
| `capacity-dashboard` | Real-time Grafana dashboard for charge nurses |
| `patient-data-pipeline` | Nightly batch job syncing features from hospital EMR systems |

You have joined the MediRoute SRE team. You have been given access to 45 days of
production data, the current API code, and a performance benchmark matrix.

---

## Provided Materials

All files are in the `data/` and `vulnerable_api/` directories.

| File | Description | Rows |
|------|-------------|------|
| `data/triage_predictions.csv` | Individual patient triage events (45 days) | ~48,000 |
| `data/system_metrics.csv` | Hourly service-level metrics for 5 services | 5,400 |
| `data/cost_breakdown.csv` | Hourly cost breakdown by infrastructure component | 6,480 |
| `data/benchmark_results.csv` | Performance benchmark across 378 configurations | 378 |
| `data/incident_events.jsonl` | Structured event logs for production incidents | 32 |
| `vulnerable_api/triage_app.py` | Current production API code | — |
| `vulnerable_api/requirements.txt` | Current production dependencies | — |

---

## Deliverables

You must submit all of the following:

1. **`analysis.ipynb`** — A Jupyter notebook containing all data analysis, visualisations,
   and quantitative answers to the analytical questions below.

2. **`k8s/`** — A directory containing all Kubernetes YAML manifests you write.

3. **`ci/`** — A directory containing your GitHub Actions workflow YAML file(s).

4. **`dags/`** — A directory containing your Apache Airflow DAG Python file.

5. **`scripts/`** — A directory containing any standalone Python scripts you write
   (e.g., reliability gate script, security scanner, load test script).

6. **`executive_report.pdf`** — A 4–6 page report covering: problem statement,
   dataset description, key findings from each section, architectural decisions
   made and their justifications, and open risks. Written for a non-technical
   healthcare executive audience.

7. **10-minute presentation** — Delivered live in class. You will present your
   findings and decisions to the full cohort and answer questions.

---

## The Questions

### Section 1: System Architecture and SLO Design

**1.1** Load all provided datasets and produce a system landscape map of the five
MediRoute services. For each service, compute the following baseline metrics during
normal operating hours (08:00–22:00, weekdays, excluding known incident windows):
p50 latency, p99 latency, error rate, and hourly request throughput. Document any
data quality issues you encounter during loading or exploration.

**1.2** Design a complete SLO framework for MediRoute AI. Define a specific,
measurable SLI for each service. Specify SLO thresholds and provide a written
justification for each threshold — note that MediRoute is a healthcare AI system,
and the consequences of SLO violations differ from commercial applications (a
recommendation engine and a triage system have fundamentally different failure modes).
Compute the 30-day error budget for each SLO you define and identify which, if any,
SLOs were violated during the 45-day observation window.

**1.3** Compute the total infrastructure spend for the 45-day window. Identify the
top three cost drivers by component. Quantify how much spend was attributable to idle
compute. For the `patient-data-pipeline` component specifically, compare the cost of
its current execution model to what it would cost under a properly event-driven
architecture (spin up only when running, shut down immediately when done).

---

### Section 2: Incident Investigation and Postmortem

**2.1** Three production incidents are embedded in the data. Identify all three, for
each reconstruct the full timeline of events from the provided datasets, apply the
Five Whys methodology to establish root causes, and produce a blameless postmortem
in the format you practised in this course. At least one of the three incidents must
be identified and documented as a "silent failure" — a condition where the system
was degraded but no infrastructure alerts fired.

**2.2** One of the three incidents involves a degradation in model prediction quality
rather than an infrastructure failure. Using the `triage_predictions.csv` data,
determine: when exactly did this degradation begin, which patient demographic was
disproportionately affected, how many false-negative predictions for P1-Critical patients
occurred during the degradation period that would not have occurred under normal
model performance, and what is the estimated daily clinical impact expressed as
missed-critical-patient events per day. Your analysis must include at least one
visualisation that would be compelling to a clinical director, not only an engineer.

---

### Section 3: Infrastructure and CI/CD

**3.1** Write production-grade Kubernetes manifests for the `triage-api` service.
Required manifests: Deployment, HPA, PodDisruptionBudget, and LoadBalancer Service.
Every numeric value in your manifests — replica count, resource requests, resource
limits, HPA thresholds, PDB minAvailable — must be justified with reference to
the data. "I chose 3 replicas" is not an acceptable justification; "I chose 3 replicas
because the system metrics show that a single pod failure during peak hours reduces
capacity to 50% and breaches the p99 SLO within 2 minutes (see Section 1.2)" is.

**3.2** Design and implement a complete DevSecOps CI pipeline as a GitHub Actions
workflow for the MediRoute platform. The pipeline must include, at minimum: secret
scanning, dependency CVE audit, static analysis, container image scan, and a model
reliability gate. The reliability gate must enforce a healthcare-specific quality
constraint that goes beyond generic accuracy or latency. Justify the placement of
each gate within the pipeline, and for each gate, state what class of failure it
prevents and give an example of a real failure from the incident data that this gate
would have caught had it existed.

---

### Section 4: Performance Optimisation and Automation

**4.1** The `benchmark_results.csv` file contains 378 configurations of the
`severity-model` service (varying batch size, worker count, and replica count) tested
at three load levels. Using the USE Method, identify the performance bottleneck at
peak load for the current default configuration. Find the cost-optimal configuration
that meets all SLOs you defined in Section 1.2 — note that MediRoute has an
additional SLO beyond latency and error rate that you must account for. Quantify the
annual cost saving against the current default configuration. Produce a dashboard
visualisation that would allow a non-technical operations manager to see at a glance
which configurations are safe to use and which are not.

**4.2** The `patient-data-pipeline` currently runs as a manual script with no
scheduling, no retry logic, and no alerting. Build an Apache Airflow DAG that automates
this pipeline. Your DAG must include: a scheduling decision with written justification
(consider hospital operational patterns and the clinical impact of stale features),
a data quality validation step with branching logic (define what constitutes acceptable
patient data quality for a triage system), retry logic with parameters justified by
the incident data, and a GPU resource termination step that runs regardless of whether
the pipeline succeeds or fails. Your DAG must address the root cause of at least one
of the three incidents you identified.

---

### Section 5: Security and Reliability

**5.1** The file `vulnerable_api/triage_app.py` is the current production API code.
Identify every security vulnerability in this file. For each: state the vulnerability,
classify it by risk level (Critical / High / Medium / Low), identify the relevant
OWASP API Security Top 10 category or CWE identifier, and explain the specific harm
it could cause in a healthcare context. For any vulnerability that involves Protected
Health Information (PHI), note the relevant HIPAA provision that is violated. Produce
a remediation plan ordered by priority. Write a Python script (`scripts/security_scanner.py`)
that programmatically detects at least three of the vulnerabilities you identified.

**5.2** Design a reliability audit plan for MediRoute AI using Chaos Mesh. Specify
three chaos experiments appropriate for a healthcare AI system. For each experiment:
write the complete Chaos Mesh YAML manifest, specify the acceptance criteria using
metrics from your SLO framework, and explain what clinical risk the experiment is
designed to surface. Consider that the failure modes relevant to a healthcare triage
system differ from a commercial recommendation engine — a slow triage response or
a missed high-severity patient carries different consequences than a delayed product
recommendation.

---

## Submission Requirements

- All files must run without modification in a standard Python 3.10 environment
  with `pip install -r requirements.txt`
- YAML files must be syntactically valid (`kubectl apply --dry-run=client`)
- The Airflow DAG must parse without errors (`python dags/your_dag.py`)
- The executive report must be in PDF format, 4–6 pages, 11pt font minimum
- The notebook must be fully executed with all cell outputs visible

---

## Grading

Submissions are graded on a 100-point scale. See the course platform for the
detailed rubric. The 10-minute presentation is assessed separately.

All work must be your own. You may use AI coding assistants, but all generated code
must be reviewed, understood, and be able to be explained in your presentation.
Inability to explain submitted work during the presentation will be treated as
academic dishonesty.
