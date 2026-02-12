---
name: Animated Websites (Level 3)
description: Build, refine, and deploy high-end animated websites using AI Studio and Vercel.
---

# Web Design Skill

## Goal
Create "Developer-Portfolio" grade websites with high-end animations, glassmorphism, and responsive design.

## Tools
- **AI Studio**: Initial frontend prototyping.
- **UI/UX Skills**: Anti-Gravity's internal refinement skill.
- **Vercel**: Deployment.

## Workflows

### 1. The "Anti-Gravity" Build Pipeline
1.  **Prototype (AI Studio)**:
    -   Generate the initial code in AI Studio.
    -   Prompt: "Build a [Type] website. Style: Glassmorphism, dark mode, neon accents. Libraries: React, Tailwind, Framer Motion."
2.  **Refine (Anti-Gravity)**:
    -   Import the code to Anti-Gravity.
    -   **Apply Global Standards**: "Review this code against `GLOBAL_PROMPT.md`. Fix accessibility, improve animations, and ensure mobile responsiveness."
    -   **UI Sniping**: "Integrate this button style [paste code/URL] into the Hero section."
3.  **Deploy**:
    -   Command: "Push to GitHub repo '[Repo Name]' and deploy to Vercel."

## Aesthetic Standards (Mandatory)
*Refer to `GLOBAL_PROMPT.md` for full details.*
- **Visuals**: Dark mode, glassmorphism (`backdrop-filter: blur`), smooth gradients.
- **Motion**: Parallax scrolling, scroll-triggered reveals (`IntersectionObserver`), magnetic buttons.
- **Typography**: Inter, Montserrat, or Outfit.

## SOPs
- Always run a "Mobile Responsiveness Check" before deploying.
- Ensure all images have `alt` tags for SEO.
