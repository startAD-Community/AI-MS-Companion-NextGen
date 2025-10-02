# Journaling & Logging – PRD

## Purpose
Daily voice/text entries for symptoms, mood, and triggers, with AI summaries and simple stats. Feeds the AI companion for personalised support.

## User Stories (key)
- Record text/voice entries; categories (fatigue, pain, etc.)
- Severity sliders; triggers; treatments; tags
- View charts; search/filter; set reminders
- Export/share securely; control data access

## Functional Requirements (MVP)
- Rich-text + Markdown basics; predefined symptom fields
- Mood/energy scores; tagging
- Voice recording + transcription; editable transcript
- AI summary per entry; UTC timestamps (user-TZ aware)
- Reminders (email/push), timeline + basic charts, export PDF/CSV

## Enhanced (Post-MVP)
- Sentiment analysis; auto-tagging; predictive analytics
- Wearable integration; richer sharing (clinician portals)
- Multi-agent longitudinal analysis and lifestyle suggestions

## Non-Functional
- Security: AES-256 at rest; TLS 1.3 transit; audit access
- Compliance: 25-year health data retention; 6-year HIPAA docs
- Scale: async transcription/summaries; mobile-optimised; offline drafts

## Data Model (high-level)
- JournalEntry (text, mood/energy, tags, audio, transcript, ai_summary, optional symptom linking)
- SymptomEntry (dedicated symptom tracking, can link to journal entries)
- ReminderSetting
- ShareLink

## Integration with AI
- Summaries + trends drive nudges and routine suggestions (consent-aware)

