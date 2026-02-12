---
name: Image Generation (Level 1)
description: Create custom images using Google's models and build custom generation apps.
---

# Image Generation Skill

## Goal
Create high-quality, brand-aligned images for social media, thumbnails, and websites.

## Tools
- **Engine**: Google's "Nano Banana" (Imagen/Gemini) models.
- **Interface**: Anti-Gravity Chat.

## Workflows

### 1. Basic Generation
**Trigger**: Direct chat prompt.
**Prompt Template**:
> "Create [number] variations of an image depicting [subject]. Style: [Style description from Brand Guidelines]. Aspect Ratio: [16:9 for thumbnails / 1:1 for social]."

### 2. Custom App Builder (Advanced)
**Goal**: Create a dedicated UI for generating specific types of images.
1.  **Extract**: Use an HTML extractor to grab a UI you like (e.g., from a design site).
2.  **Customize**:
    -   Paste code into Anti-Gravity.
    -   Prompt: "Modify this UI to be an image generation app connecting to my Google Image API key."
3.  **Sync**: Push to GitHub and deploy locally or via Vercel for a permanent tool.

## Best Practices
- **Iterate**: Use "Make it more [adjective]" to refine results.
- **Brand Consistency**: Always reference the "Visual Identity" section of `brand_guidelines.md`.
