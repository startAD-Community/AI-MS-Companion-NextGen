# Data, Security & Compliance – PRD

## Purpose
Define data inventory, storage, encryption, consent, retention, auditing, and incident response.

## Data Inventory
- Auth, profiles, journals (text/audio/summaries), AI logs (metadata), consents, system/audit logs

## Storage & Encryption
- PostgreSQL (structured), object storage for audio
- AES-256 at rest; managed keys (KMS/HSM), rotation
- TLS 1.3 + PFS; mTLS internal; anonymisation/pseudonymisation for analytics

## Consent & Usage
- Versioned consents at registration + feature gates
- UAE data sovereignty: local hosting; cross-border only encrypted + consented
- Retention: health data ≥25 years; HIPAA documentation 6 years
- Data minimisation principles

## Access Control & Auditing
- RBAC on PHI; immutable audit logs; periodic reviews
- Annual risk assessments; endpoint/device security; DR/backup plan

## Compliance Summary
- UAE Health Data Law: confidentiality, consent, local storage (unless encrypted + consent), ≥25-year retention
- HIPAA: 6-year documentation; encryption per NIST guidance
- Best practices: logging access, secure storage, continuous risk assessment

## Milestones
- Architecture/policy design → Implementation/config → Testing/auditing → Continuous improvement

