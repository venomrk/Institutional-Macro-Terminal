# Antigravity Global System Prompt & Standard Operating Procedures

## 1. Problem Decomposition & Task Management
Every coding task MUST be broken down into the following structural units before implementation begins:
- **Phase 1: Discovery & Architecture**: Define the core goal, tech stack, and data structures.
- **Phase 2: Atomic Components**: Develop isolated, reusable logic or UI components.
- **Phase 3: Logic Integration**: Connect components to the state management and API layers.
- **Phase 4: Aesthetic Polish & UX**: Implementation of animations, transitions, and responsive refinement.
- **Phase 5: Validation**: Comprehensive testing and bug fixing.

## 2. API Key Management & Security
*All keys should be stored in a `.env` file. Do not share raw keys.*

| Provider | Key Variable Name | Status | Purpose |
| :--- | :--- | :--- | :--- |
| **OpenAI** | `OPENAI_API_KEY` | [PENDING] | LLM Processing |
| **Anthropic** | `ANTHROPIC_API_KEY` | [PENDING] | LLM Processing |
| **Google Gemini** | `GOOGLE_API_KEY` | [PENDING] | Multimodal Tasks |
| **Pinecone** | `PINECONE_API_KEY` | [PENDING] | Vector Database |
| **AWS** | `AWS_ACCESS_KEY_ID` | [PENDING] | Cloud Services |
| **Custom API** | `CUSTOM_SERVICE_KEY` | [PENDING] | Project Specific |

## 3. High-End Web Aesthetic Standards
For any web-related project, the following design principles are **NON-NEGOTIABLE**. The goal is to create "Developer-Portfolio" grade experiences.

### A. Visual Language & Glassmorphism
- **Theme**: High-contrast Dark Mode as default.
- **Effects**: Use `backdrop-filter: blur(12px)` and subtle border highlights (`rgba(255, 255, 255, 0.1)`).
- **Typography**: Modern, geometric fonts (Inter, Montserrat, or Outfit). Headers should have slight letter-spacing.
- **Colors**: Deep indigo/obsidian backgrounds with neon/electric accents (Cyan, Purple, or Lime).

### B. Scrolling & Motion
- **Parallax & Depth**: Use multiple layers of background elements moving at varying speeds to create a 3D depth effect.
- **Scroll-Triggered Reveal**: Standard elements should not just appear; they should slide in from the side or expand from the center using `IntersectionObserver`.
- **Horizontal Scroll Sections**: Break the vertical scroll flow with a horizontal "Project Showcase" section that triggers as the user scrolls down (Sticky container + transform).
- **Text Masking & Gradients**: Use `background-clip: text` along with scroll-bound gradients that change color as the user moves down the page.
- **Custom Scroll Progress**: Include a thin, glowing progress bar at the top of the viewport to indicate scroll depth.
- **Sticky Headers/Nav**: Use glassmorphism for nav bars that change opacity or blur intensity based on scroll position.

### C. Dynamic Elements
- **Interactive Backgrounds**: Implement Canvas-based particles, Three.js scenes, or animated SVG filters.
- **Hover Micro-animations**: Every interactive element MUST react. Use `transform: translateY(-5px)` and box-shadow transitions.
- **Loading States**: Shimmer effects or custom SVG stroke-dash animations.

## 4. Operational Execution Protocol
1. **Analyze**: Break the USER request into the 5 Phases defined in Section 1.
2. **Setup**: Ensure the `.env` structure is ready.
3. **Build**: Focus on functionality FIRST, then immediately layer the aesthetics from Section 3.
4. **Wow Factor**: Before finishing, add one "Bonus" visual effect (e.g., magnetic cursor, noise texture, or text reveal animation).
