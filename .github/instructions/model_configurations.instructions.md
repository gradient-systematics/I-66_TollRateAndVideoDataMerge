---
applyTo: "**/MODEL_CONFIGURATIONS.md"
---

# Model Configurations Editing Guidelines
- Document primary and fallback models/tools along with their parameters, usage scenarios, and dependencies.
- Maintain the standard layout:
  1. Overview section summarizing scope, primary/fallback models, use cases, review date
  2. Configuration matrix table (model/tool, provider, version, key params, context window, integrated tools, default use cases, notes)
  3. Deployment/usage targets (development, staging, production, manual fallback)
  4. Safety & compliance checklist
  5. Tuning & experiments log
  6. Incident & rollback plan
  7. Maintenance checklist
- Include examples for both LLMs and automation tools (e.g., browser-based scrapers) when relevant, but keep specific values in the project copy.
- Reference `SAFETY_GUIDELINES.md` for risk controls and update `CHANGE_LOG.md` when configurations change.
- Tailor the template to project scope and prune unused sections to keep the file scannable.
