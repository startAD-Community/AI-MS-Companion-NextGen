# PRD Mapping

## Core Module Mapping

| Module                     | Quick wins (MVP)                               | Enhanced features                               | PRD file               |
|---------------------------|------------------------------------------------|--------------------------------------------------|------------------------|
| Authentication & Profiles | Email/password, profile edit, reset, consent   | MFA, social, caregiver/clinician, consent UI     | authentication_prd.md  |
| Journaling & Logging      | Text/voice, categories, AI summary, charts     | Sentiment, auto-tags, analytics, wearables, share| journaling_prd.md      |
| AI Companion & Nudges     | Chat + RAG, daily nudges, routine suggestions  | Multi-agent, adaptive nudges, trial matching     | ai_companion_prd.md    |
| Data/Security/Compliance  | AES-256, TLS 1.3, consents, retention, audits  | Anonymisation, cross-border, dashboards, pipelines| data_prd.md            |

## Role-Based Feature Mapping

### Patient Role Features
| Feature | Status | PRD File | Implementation Priority |
|---------|--------|----------|------------------------|
| Dashboard | ✅ Completed | roles/patient/features/dashboard_prd.md | P0 - MVP |
| Journaling | 🔄 In Progress | roles/patient/features/journaling_prd.md | P0 - MVP |
| AI Companion | ⏳ Pending | roles/patient/features/ai_companion_prd.md | P0 - MVP |
| Medication Management | ⏳ Pending | roles/patient/features/medication_management_prd.md | P1 - Enhanced |

### Caregiver Role Features
| Feature | Status | PRD File | Implementation Priority |
|---------|--------|----------|------------------------|
| Patient Monitoring | ⏳ Pending | roles/caregiver/features/patient_monitoring_prd.md | P1 - Enhanced |
| Care Coordination | ⏳ Pending | roles/caregiver/features/care_coordination_prd.md | P1 - Enhanced |

### Clinician Role Features
| Feature | Status | PRD File | Implementation Priority |
|---------|--------|----------|------------------------|
| Patient Management | ⏳ Pending | roles/clinician/features/patient_management_prd.md | P1 - Enhanced |
| Clinical Analytics | ⏳ Pending | roles/clinician/features/clinical_analytics_prd.md | P2 - Advanced |

### Admin Role Features
| Feature | Status | PRD File | Implementation Priority |
|---------|--------|----------|------------------------|
| System Administration | ⏳ Pending | roles/admin/features/system_administration_prd.md | P1 - Enhanced |
| Compliance Management | ⏳ Pending | roles/admin/features/compliance_management_prd.md | P1 - Enhanced |

## Development Workflow

### 4-Step Process
1. **Plan** - Read PRDs, understand requirements, create implementation plan
2. **Build & Analyze** - Implement features, analyze against PRD requirements
3. **Test** - Test functionality, verify PRD alignment, check role-specific needs
4. **Debug & Iterate** - Fix issues, replan if needed, ensure working delivery

### Testing Requirements
- All role-based templates must load correctly
- Features must match their respective PRD requirements
- Authentication and redirection must work for all roles
- User experience must align with role-specific needs

**Usage**  
Use this to find the right PRD when implementing features. *main_prd.md* holds the overarching context. *roles/role_mapping.md* provides detailed feature mapping.

**Revision control**  
Update when modules or quick-win status change; include date/author.

