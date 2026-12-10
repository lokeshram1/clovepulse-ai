# Interview notes

## Why choose this problem?

Review operations are a concrete setting for demonstrating an end-to-end AI system: data quality, classification, uncertainty, evidence retrieval, statistical monitoring, reporting, and human oversight all affect whether a model output can be acted on. The prototype emphasizes traceability and limitations rather than presenting a single accuracy score as the product.

## Why synthetic data?

Healthcare feedback can contain sensitive information. Synthetic records let the project demonstrate engineering patterns without accessing patient records, assuming consent, or implying a real clinic relationship. Synthetic labels and distributions are intentionally not presented as representative of real users or real-world performance.

## How sentiment classification works

The baseline uses rating-derived polarity rules. The optional trained classifier uses a TF-IDF text representation and LogisticRegression. A train/test split and versioned model metadata record the training time, row count, and evaluation metrics. Rating-derived targets create label leakage risk and do not amount to independent human annotation, so results should be treated as a pipeline smoke test.

## How aspect classification works

Aspect detection scans review text for a maintained keyword dictionary such as wait time, scheduling, communication, cleanliness, and insurance. The service can report detected aspects and keyword-evidence scores. These scores are not calibrated probabilities; vocabulary gaps, ambiguity, and multiple meanings can cause errors.

## How anomalies are detected

Reviews are aggregated by location, service, aspect, and month. Months below the configured minimum sample count are labeled insufficient and excluded from current-period alerting. With enough history, changes are compared with rolling means using z-scores. When history is short or variance is zero, Tukey IQR fences provide a fallback. Severity combines statistical evidence and recurrence. The alert identifies an unusual metric; it does not establish why it changed.

## Why z-score and IQR?

Z-scores give an interpretable standard-deviation distance when a location has enough historical observations and a usable variance estimate. IQR fences are a robust fallback for short history and reduce reliance on a normal-distribution assumption. Neither method solves seasonality, multiple-testing effects, sparse segments, or biased review participation; context and human review remain necessary.

## How RAG retrieval works

The local retriever indexes review text and operational metadata with TF-IDF, applies known location/service/aspect/date/sentiment filters, ranks candidates with cosine similarity, and returns review, anomaly, or monthly-metric source IDs. The assistant composes a deterministic local response from retrieved excerpts and aggregate facts. An optional compatible external model is only used when explicitly configured and requested.

## How hallucination risk is reduced

The workflow limits answers to retrieved data, attaches evidence IDs, reports confidence and limitations, refuses weak-evidence questions, avoids making causal claims from correlations, and rejects clinical or sensitive-data requests. Evaluation checks citations and forbidden claims with deterministic heuristics. These controls reduce some failure modes but cannot prove every statement is entailed by evidence.

## How evidence citations work

Each retrieved record has a stable source ID. The API returns sources with metadata and excerpts, and `/api/v1/assistant/sources/{source_id}` resolves an ID. Report evidence similarly stores a review or alert reference. This makes it possible to inspect which synthetic record supported a response instead of relying on an untraceable summary.

## How model performance is evaluated

The suite uses versioned synthetic examples and deterministic metrics: accuracy, macro/weighted precision/recall/F1, confusion matrix, per-class and per-aspect scores, low-confidence share, anomaly confusion metrics, retrieval Precision@k/Recall@k/MRR, citation/safety checks, report calculations, and local latency/reliability. Quality gates default to warnings unless explicitly configured. Since sentiment labels are rating-derived and fixtures are small, these measurements are regression checks, not generalization estimates.

## Why omit authentication?

Stage 9 authentication and role-based access were explicitly kept out of scope. A local shared review token demonstrates a constrained update flow, not identity verification, authorization policy, or a trustworthy audit system. It should not protect a shared or production deployment.

## How the system could scale

Separate API, worker, and model-serving responsibilities; use a managed relational database with explicit migrations; queue ingestion, retraining, report, and evaluation work; cache embeddings and aggregates; add observability, rate limits, retries, backups, idempotent jobs, model registry/version rollback, and retention controls. Scaling decisions should follow measured workload and threat modeling, not a prototype assumption.

## How authorized real data could be integrated

Only after a formal purpose, legal basis/consent, data minimization, de-identification, access controls, retention policy, vendor review, and governance approval. Use a secure ingestion channel, validate schemas, separate identifiers from analysis text, log access, test redaction and re-identification risk, and retain only what is justified. This prototype's regex redaction is not sufficient anonymization.

## What must change before production

Add strong identity and role controls, secure secrets management, audit logging, encryption, robust privacy/data-retention controls, safe deployment architecture, monitoring/alerting, backups, rate limits, migrations, threat modeling, accessibility testing, human-labeled representative evaluation, calibration/fairness/drift checks, clinical-scope review, and incident response. Obtain independent security/privacy reviews. Do not deploy this repository as-is.
