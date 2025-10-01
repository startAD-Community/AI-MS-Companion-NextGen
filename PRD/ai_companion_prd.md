# AI Companion & Motivational Support – PRD

## Purpose
Empathetic conversational agent for Q&A, motivational nudges, and routine guidance; orchestrated via LangGraph (memory, moderation, streaming, multi-agent flows).

## Goals & KPIs
- ≥90% helpful response rating; <5s avg latency
- Increased journaling adherence; <1% flagged unsafe outputs
- Scales to thousands of concurrent users

## Functional Requirements (MVP)
- Chat (text/voice); markdown rendering; streaming
- Curated MS knowledge base + retrieval
- Empathetic tone + safety guardrails
- Contextual memory (profile + journaling summaries)
- Daily motivational nudges; basic routine tips

## Multi-Agent (Enhanced)
- Agents: conversation, knowledge, journal-summariser, motivator, routine-planner, safety
- Sequential/parallel/hierarchical control flows; memory persistence; quality loops
- Future: clinical-trial matching agent (consent-gated)

## Journaling Integration
- Summaries ingested into state; trend detection triggers nudges

## Non-Functional
- Safety/ethics disclosures; human-in-the-loop updates
- Privacy: encrypt transcripts; RBAC; UAE residency/consent where applicable
- Performance: caching; async operations; 10k+ concurrent targets
- I18N: English/Arabic MVP

## Milestones
- Design & research → Core impl → User testing → Multi-agent upgrade → Trial-matching R&D

