# Authentication & Profile Management – PRD

## Purpose
Secure sign-up/sign-in, profile management, roles/permissions, and consent handling on Django.

## User Stories (key)
- Register with email + verification; login + sessions
- Reset password
- Edit profile (name, timezone, language, goals, notifications)
- Roles (patient, caregiver, clinician, admin)
- View/manage consents; optional data-sharing revocation

## Functional Requirements (MVP)
- Email/password sign-up; strong password policy; email verification
- Login with CSRF protection; rate limiting; secure session cookies
- Profile model (1–1 with User); optional health preferences baseline
- Prepare caregiver linking in data model (UI later)

## Enhanced (Post-MVP)
- MFA; social logins; SSO (enterprise)
- Caregiver/clinician UI; granular consent dashboard
- JWT for mobile (web stays session-based)

## Non-Functional
- Security: TLS 1.3; PBKDF2/Argon2; AES-256 for sensitive fields; audit logs
- Compliance: 25-year health data retention; 6-year HIPAA documentation; DSAR export
- Accessibility: keyboard + screen-reader friendly

## Data Model (high-level)
- User (Django base/Custom)
- Profile (prefs/goals/timezone/lang/condition)
- Consent (versioned)
- CaregiverLink (future)

## Milestones
- Design/setup → Implement → Test/harden → Enhancements

