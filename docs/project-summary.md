# ClovePulse AI project summary

## Summary

ClovePulse AI is an independent, local-first portfolio prototype that demonstrates how synthetic review data could flow through validation, NLP classification, human review, anomaly detection, evidence-grounded question answering, monthly reporting, and regression evaluation. It is not officially connected to Clove Dental, does not use real patient records, does not provide medical advice, and has not been deployed.

## Architecture summary

A Next.js/TypeScript UI calls a FastAPI `/api/v1` service. The service validates CSV uploads, performs basic pattern redaction, stores review/prediction/anomaly data in SQLite, and exposes typed contracts. NLP uses rating-derived sentiment labels and keyword-based aspects; uncertain predictions can be corrected by a human. The assistant retrieves evidence locally with TF-IDF and cosine similarity. Reports and anomaly analysis use stored aggregate data. The unified evaluation runner uses versioned JSON datasets and temporary persistence, then writes metric artifacts for the evaluation API/dashboard.

## Key engineering decisions

- Synthetic fixtures instead of patient data to keep the prototype demonstrable without real health records.
- Local deterministic RAG as the default; external LLM use is optional and off unless explicitly configured.
- Confidence-based human review with original model outputs retained.
- Minimum sample guards and explicit insufficient-data states for anomalies/reports.
- Evidence source IDs and citations in assistant/report output.
- Pydantic API contracts, TypeScript client types, environment-driven thresholds, and consistent JSON error responses.
- Evaluation with deterministic metrics and limitations rather than unsupported production claims.

## Evaluation summary

The Stage 8 runner evaluates sentiment/aspects, anomaly scenarios, retrieval and answer behavior, report calculations, safety boundaries, and local API latency using versioned synthetic fixtures. Artifacts are stored under `backend/artifacts/evaluation/`. Results are regression checks only; rating-derived labels and small synthetic samples do not measure real-world performance.

## Limitations

No authentication or role-based access, production monitoring, deployed environment, representative human-labeled dataset, calibrated confidence, or clinical use is included. Regex PII removal is basic and cannot guarantee de-identification. Optional external LLM mode sends retrieved text to its configured provider. Local latency does not establish production capacity, and statistical anomalies do not prove causation.

## Future roadmap

1. Threat-model and complete security/privacy/accessibility review.
2. Add authentication, roles, reviewer identity verification, and immutable audit history.
3. Build an authorized-data governance plan before considering any real data.
4. Collect representative human labels and test calibration, subgroup behavior, drift, and retrieval quality.
5. Add migrations, operational observability, deployment automation, backup/recovery, and monitored staging before a production decision.
