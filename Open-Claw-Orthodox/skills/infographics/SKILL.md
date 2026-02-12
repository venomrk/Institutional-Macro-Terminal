---
name: Infographics (Level 4)
description: Create educational visual content from knowledge bases using NotebookLM.
---

# Infographics Skill

## Goal
Transform complex documents, PDF knowledge bases, and notes into visual infographics.

## Tools
- **NotebookLM**: Knowledge processing and synthesis.
- **MCP**: Connection to NotebookLM.
- **Anti-Gravity Chat**: Command interface.

## Workflows

### 1. Knowledge to Visual
1.  **Ingest**:
    -   Upload PDFs/Docs to a specific Notebook in NotebookLM (e.g., "Market Research 2026").
    -   Connect Anti-Gravity: "Connect to 'Market Research 2026' notebook via MCP."
2.  **Synthesize**:
    -   Command: "Identify the top 10 key insights from this notebook."
3.  **Generate**:
    -   Command: "Create an infographic based on these 10 insights. Style: Modern, clean, data-heavy."
    -   *Note*: If direct generation isn't supported by the API, prompt for a "Visual Description" and use the **Image Generation Skill** to create the final asset.

## Best Practices
- **Source Verification**: Ensure the Notebook source material is accurate before generating.
- **Iterative Refinement**: "Focus on insight #3, expand it into a detailed chart description."
