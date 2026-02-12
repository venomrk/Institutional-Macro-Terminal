# Anti-Gravity System Architecture

## 1. Overview
**Anti-Gravity** is a "master orchestrator" platform that turns your local environment into an AI-powered design agency. By integrating cloud services (Google Cloud, Fireflies, Gamma, NotebookLM) via the Model Context Protocol (MCP), it automates the creation of high-end visual and administrative assets.

## 2. Core Components

### A. Local Host Environment
- **Runtime**: Localhost (e.g., port 3000) for security and direct file system access.
- **Connectivity**: Uses API keys and `mcp_config.json` to bridge local operations with cloud AI models.

### B. The 5 Levels ("Infinity Stones")
1.  **Image Generation** (Level 1)
    -   **Engine**: Google's "Nano Banana" (Imagen/Gemini) models.
    -   **Workflow**: Text-to-Image generation, UI extraction & customization via AI Studio.
2.  **Presentations** (Level 2)
    -   **Engine**: Gamma (for decks) + Fireflies.ai (for transcripts).
    -   **Workflow**: Meeting transcript -> Claude Analysis -> Gamma Deck Generation.
3.  **Animated Websites** (Level 3)
    -   **Engine**: AI Studio (frontend) + Vercel (hosting).
    -   **Workflow**: AI Studio Prototype -> Anti-Gravity Refinement (UI/UX Skills) -> Vercel Deployment.
4.  **Infographics** (Level 4)
    -   **Engine**: NotebookLM.
    -   **Workflow**: Knowledge Base (PDFs/Docs) -> NotebookLM -> Visual Summary.
5.  **Documents & Administration** (Level 5)
    -   **Engine**: Microsoft Office Skills (Excel, Word).
    -   **Workflow**: Bank Data/Templates -> Brand Guidelines -> Invoice/Report Generation.

## 3. Configuration

### MCP (Model Context Protocol)
- **Role**: Universal translator between Anti-Gravity and external tools.
- **Limit**: Keep active tools under 50 to prevent context overflow.
- **Config**: `mcp_config.json` stores server definitions and arguments.

### Brand "Constitution"
- **File**: `prompts/brand_guidelines.md`
- **Role**: The single source of truth for all generated content.
- **Content**: Logos, color palettes, tone of voice, and formatting rules.

## 4. Best Practices
- **Lazy Loading**: Disable unused MCP servers to save resources.
- **SOP Creation**: Once a workflow works, ask Anti-Gravity to "save this as an SOP" to automate future executions.
- **Inspiration**: Use HTML extractors to "emulate" styles rather than copy-pasting directly.
