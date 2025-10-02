# AI-Powered MS Companion – Main PRD

## Overview & Vision
An AI companion for people with MS to unify: adaptive routines, voice/text journaling, motivational support, and clinical-grade data protection on a Django + LangGraph/LangChain stack.

## Market Context & Needs
- Community and guidance demand (e.g., AI mentors, forums, digital binders).
- Gaps: integrated motivational coaching + personalised AI guidance.
- Compliance drivers: UAE Health Data Law; HIPAA documentation/retention; encryption standards.

## Objectives
- Trustworthy, empathetic support
- Streamlined journaling + AI summaries
- Adaptive motivational nudges
- Strong privacy/compliance (UAE + HIPAA)
- Modular design for future integrations

## Core Modules (see individual PRDs)
- Authentication & Profiles
- Journaling & Logging
- AI Companion & Nudges
- Data, Security & Compliance

## Architecture (high-level)
- Backend: Django (REST/GraphQL), PostgreSQL, encrypted fields
- AI: LangGraph (multi-agent, memory, moderation, streaming)
- Frontend: React / PWA
- Security: AES-256 at rest, TLS 1.3 in transit, audit logging, data-sovereignty

## Roadmap (high-level)
- P0: Planning & research
- P1: MVP (auth, basic journaling, chat + retrieval, daily nudges, consent)
- P2: Beta & feedback
- P3: Enhancements (multi-agent orchestration, caregiver roles, analytics)
- P4: Clinical-trial matching exploration

## Data Privacy & Compliance (summary)
- Consent & confidentiality; UAE residency (encrypted if cross-border)
- Retention: 25 years (health data), 6 years (HIPAA docs)
- Encryption: AES-256 (rest), TLS 1.3 (transit)
- Audit & risk management

## Mapping of Detailed PRDs

### Core Module PRDs
- authentication_prd.md
- journaling_prd.md
- ai_companion_prd.md
- data_prd.md
- prd_mapping.md

### Role-Based PRDs
- roles/patient_prd.md
- roles/caregiver_prd.md
- roles/clinician_prd.md
- roles/admin_prd.md
- roles/role_mapping.md

### Feature-Specific PRDs
- roles/patient/features/ (4 features)
- roles/caregiver/features/ (2 features)
- roles/clinician/features/ (2 features)
- roles/admin/features/ (2 features)

## Development Workflow
1. **Plan** - Read PRDs, understand requirements, create implementation plan
2. **Build & Analyze** - Implement features, analyze against PRD requirements
3. **Test** - Test functionality, verify PRD alignment, check role-specific needs
4. **Debug & Iterate** - Fix issues, replan if needed, ensure working delivery

