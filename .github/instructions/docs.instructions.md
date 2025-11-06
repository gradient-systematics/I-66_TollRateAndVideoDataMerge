---
applyTo: "docs/**"
---

# Documentation Guidance
- Keep documentation in Markdown with short, scannable headings and ASCII-only text unless the file already requires other characters.
- Link to canonical templates (for example `ROADMAP.md`, `PROMPT_TEMPLATES.md`, `MODEL_CONFIGURATIONS.md`) instead of duplicating their contents; summarize adaptations in-place.
- Maintain shared templates under `docs/templates/` and update the folder README when adding new assets or changing structure.
- Highlight upstream assumptions or unanswered questions so future editors can fill in the gaps rather than guessing.
- When documenting code behavior, reference the owning modules and entry points; note where orchestrator files live so readers can trace execution.
- Record substantive documentation updates in `CHANGE_LOG.md` and adjust `GENERAL_INSTRUCTIONS.md` if the process or structure changed.
- If you introduce new directories under `docs/`, add a local `README.md` describing their purpose and update any navigation indexes accordingly.
