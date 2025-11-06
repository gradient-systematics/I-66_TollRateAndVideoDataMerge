---
applyTo: "**/ARCHITECTURE.md"
---

# Architecture Editing Guidelines
- Keep the narrative high-level; describe components, data flow, and integrations without duplicating implementation detail from the code.
- Maintain a consistent section layout so readers can scan quickly:
	1. Overview diagram or textual summary
	2. Component table (location, responsibility, inputs/outputs)
	3. Agent & automation notes (link to `PROMPT_TEMPLATES.md`, `AGENT_WORKFLOWS.md`)
	4. Data flow walkthrough (inputs → processing → outputs)
	5. External integrations and authentication
	6. Deployment considerations (environments, scaling)
	7. Observability/logging expectations
	8. Change history referencing roadmap or decision log items
- Update diagrams or component tables whenever the structure changes; link to supporting docs instead of embedding large images.
- Ensure terminology matches the folder structure and module names defined in `GENERAL_INSTRUCTIONS.md`.
- Note assumptions, risks, or pending decisions inline and follow up in `DECISION_LOG.md` if they affect architecture choices.
- Record architecture updates in `CHANGE_LOG.md` and cross-link to the relevant roadmap phase or user stories.
