---
name: Presentations (Level 2)
description: Programmatically create slide decks from meeting transcripts using Gamma and Fireflies.
---

# Presentation Skill

## Goal
Automate the creation of implementation, pitch, and review decks.

## Tools
- **Gamma**: Slide generation engine.
- **Fireflies.ai**: Meeting transcription (via MCP).
- **Claude/Gemini**: Content synthesis.

## Workflows

### 1. Meeting to Deck (The "Anti-Gravity" Flow)
1.  **Capture**: Ensure Fireflies recorded the meeting.
2.  **Ingest**:
    -   Command: "Retrieve the transcript from the meeting '[Meeting Name]' via Fireflies MCP."
3.  **Synthesize**:
    -   Prompt: "Analyze this transcript. Extract the key action items and proposal details. Structure them into a 10-slide outline for a [Target Audience] deck."
4.  **Generate**:
    -   Command: "Generate a presentation using Gamma based on this outline. Use the 'Deep Ocean' theme (or brand equivalent)."

### 2. Pitch Deck from Scratch
**Prompt Template**:
> "Create a 12-slide pitch deck for [Product Name].
> Target Audience: Investors.
> Key Value Prop: [Value].
> Visual Style: Minimalist, tech-forward.
> Content Density: Low text, high visual impact."

## Configuration
- **Gamma API Key**: Ensure this is set in your environment.
- **Logos**: Host your logo on a public URL and instruct Gamma to "Insert [Logo URL] on the top right of every slide."
